from sqlalchemy.orm import Session
from .search import hybrid_search
from .models import Document

def retrieve_context(
        query: str,
        db: Session,
        user_id: int,
        top_k: int = 5
):
    results = hybrid_search(
        query=query,
        db=db,
        user_id=user_id,
        top_k=top_k
    )

    context = []
    seen_contents = set()

    for chunk, score in results:
        normalized_content = " ".join(
            (chunk.content or "").split()
        ).casefold()

        if normalized_content in seen_contents:
            continue

        seen_contents.add(normalized_content)

        document = db.query(Document).filter(
            Document.id == chunk.document_id,
            Document.user_id == user_id
        ).first()

        context.append({
            "content": chunk.content,
            "document_id": chunk.document_id,
            "document_title": document.title if document else "Unknown document",
            "relevance_score": float(score)
        })

    return context