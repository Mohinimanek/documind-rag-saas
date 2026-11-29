from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import os
from pypdf import PdfReader
import uuid
import hashlib

from .database import get_db
from .models import Document, DocumentChunk, UserAccount
from .chunking import chunk_text
from .embeddings import generate_embedding
from .search import search_chunks
from .rag import retrieve_context
from .llm import generate_answer
from fastapi.middleware.cors import CORSMiddleware
from .auth import router as auth_router
from .auth import get_current_user
from sqlalchemy.exc import IntegrityError

app = FastAPI()
app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

UPLOAD_DIR = "uploads"
MAX_FILE_SIZE = 10 * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)

class User(BaseModel):
    name:str

class DocumentCreate(BaseModel):
    title:str
    description:str

class AskRequest(BaseModel):
    question: str
    top_k: int = Field(default=5, ge=1, le=20)

@app.get("/")
def home():
    return{"message":"DocuMind is ready!"}

@app.get("/health")
def health_check():
    return{"status":"healthy"}

@app.get("/about")
def about():
    return{"project":"DocuMind","Version":"1.0"}

@app.post("/hello")
def hello_user(user:User):
    return{"message":f"Hello, {user.name}"}

@app.post("/documents")
def create_document(
    document: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    new_document = Document(
        user_id=current_user.id,
        title=document.title,
        description=document.description
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    return{
        "message": "Document received",
        "id": new_document.id,
        "user_id": new_document.user_id,
        "title": new_document.title,
        "description": new_document.description
    }

@app.get("/documents")
def get_documents(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).all()

    return [
        {
            "id": document.id,
            "user_id": document.user_id,
            "title": document.title,
            "description": document.description
        }
        for document in documents
    ]

@app.put("/documents/{document_id}")
def update_document(
    document_id: int,
    document: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    existing_document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not existing_document:
        raise HTTPException(
            status_code=404,
            detail="Document Not Found"
        )

    existing_document.title = document.title
    existing_document.description = document.description

    db.commit()
    db.refresh(existing_document)

    return{
        "message": "Document updated",
        "id": existing_document.id,
        "user_id": existing_document.user_id,
        "title": existing_document.title,
        "description": existing_document.description
    }

@app.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    existing_document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not existing_document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    stored_file_path = existing_document.file_path

    db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).delete(synchronize_session=False)

    db.delete(existing_document)
    db.commit()
    if stored_file_path and os.path.isfile(stored_file_path):
        try:
            os.remove(stored_file_path)

        except OSError as error:
            print(f"Could not delete uploaded file: {error}")

    return{
        "message": "Document and its chunks deleted successfully",
        "id": document_id
    }

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only PDF files are allowed."
        )

    file_signature = await file.read(5)
    await file.seek(0)

    if file_signature != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file signature."
        )

    original_filename = os.path.basename(file.filename)

    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit"
        )

    file_content = await file.read()
    file_hash = hashlib.sha256(file_content).hexdigest()
    await file.seek(0)

    existing_document = db.query(Document).filter(
        Document.user_id == current_user.id,
        Document.file_hash == file_hash
    ).first()

    if existing_document:
        raise HTTPException(
            status_code=409,
            detail="This PDF has already been uploaded"
        )

    user_upload_dir = os.path.join(
        UPLOAD_DIR,
        str(current_user.id)
    )

    os.makedirs(user_upload_dir, exist_ok=True)

    stored_filename = f"{uuid.uuid4()}.pdf"
    file_path = os.path.join(user_upload_dir, stored_filename)

    try:
        with open(file_path, "wb") as buffer:
            buffer.write(await file.read())

    except Exception as error:
        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        raise HTTPException(
            status_code=500,
            detail="Failed to save uploaded PDF"
        ) from error

    try:
        reader = PdfReader(file_path)

        text = ""

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    except Exception as error:
        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted PDF file"
        ) from error

    if not text.strip():
        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        raise HTTPException(
            status_code=400,
            detail="No extractable text found in PDF. Empty or scanned PDFs are not supported yet."
        )

    try:
        new_document = Document(
            user_id=current_user.id,
            title=original_filename,
            description="Uploaded PDF document",
            content=text,
            file_path=file_path,
            file_hash=file_hash
        )

        db.add(new_document)
        db.flush()

        chunks = chunk_text(text)

        for chunk in chunks:
            embedding = generate_embedding(chunk)

            new_chunk = DocumentChunk(
                document_id=new_document.id,
                content=chunk,
                embedding=embedding
            )

            db.add(new_chunk)

        db.commit()

    except IntegrityError as error:
        db.rollback()

        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        if "unique_user_document_hash" in str(error.orig):
            raise HTTPException(
                status_code=409,
                detail="This PDF has already been uploaded."
            ) from error

        raise HTTPException(
            status_code=500,
            detail="Database integrity error while processing PDF."
        ) from error

    except Exception as error:
        db.rollback()

        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        raise HTTPException(
            status_code=500,
            detail="Failed to process PDF upload"
        ) from error

    return{
        "message": "Document uploaded successfully",
        "document_id": new_document.id,
        "user_id": current_user.id,
        "filename": original_filename,
        "pages": len(reader.pages),
        "characters": len(text),
        "chunks_created": len(chunks),
        "text_preview": text[:500]
    }

@app.get("/search")
def search_documents(
    query: str,
    top_k: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    results = search_chunks(
        query=query,
        db=db,
        top_k=top_k,
        user_id=current_user.id
    )

    return[
        {
            "chunk_id": result_chunk.id,
            "document_id": result_chunk.document_id,
            "content": result_chunk.content,
            "distance": float(distance)
        }
        for result_chunk, distance in results
    ]

@app.post("/ask")
def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    context = retrieve_context(
        query=request.question,
        db=db,
        user_id=current_user.id,
        top_k=request.top_k
    )

    answer = generate_answer(
        question=request.question,
        context=context
    )

    return{
        "question": request.question,
        "answer": answer,
        "sources": context
    }