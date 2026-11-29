import re
from sqlalchemy.orm import Session

from .models import  Document, DocumentChunk
from .embeddings import generate_embedding
from sqlalchemy import func

def search_chunks(
        query: str,
        db: Session,
        user_id: int,
        top_k: int = 5
):
    query_embedding = generate_embedding(query)

    results = (
        db.query(
            DocumentChunk,
            DocumentChunk.embedding.cosine_distance(query_embedding).label(
                "distance"
            )
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .filter(
            Document.user_id == user_id,
            DocumentChunk.embedding.is_not(None)
        )
        .order_by("distance")
        .limit(top_k)
        .all()
    )

    return results

def keyword_search(
        query: str,
        db: Session,
        user_id: int,
        top_k: int = 5
):
    stop_words = {
        "which", "what", "when", "where", "who",
        "why", "how", "were", "was", "are", "is",
        "the", "a", "an", "in", "on", "at", "to",
        "of", "for", "and", "or", "with", "by",
        "from", "has", "have", "had", "do", "does",
        "did", "used"
    }

    search_terms = [
        word
        for word in re.findall(r"[A-Za-z0-9_]+", query.lower())
        if word not in stop_words
    ]

    if not search_terms:
        return []

    search_query = func.to_tsquery(
        "english",
        " | ".join(search_terms)
    )

    rank = func.ts_rank_cd(
        DocumentChunk.search_vector,
        search_query
    ).label("rank")

    results = (
        db.query(
            DocumentChunk,
            rank
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .filter(
            Document.user_id == user_id,
            DocumentChunk.search_vector.op("@@")(search_query)
        )
        .order_by(rank.desc())
        .limit(top_k)
        .all()
    )

    return results

def hybrid_search(
        query: str,
        db: Session,
        user_id: int,
        top_k: int = 5
):
    vector_results = search_chunks(
        query=query,
        db=db,
        user_id=user_id,
        top_k=top_k
    )

    keyword_results = keyword_search(
        query=query,
        db=db,
        user_id=user_id,
        top_k=top_k
    )

    rrf_scores = {}
    chunks = {}

    k =60

    for rank, (chunk,distance) in enumerate(vector_results, start=1):
        rrf_scores[chunk.id] = (
            rrf_scores.get(chunk.id, 0) + 1 / (k + rank)
        )
        chunks[chunk.id] = chunk

    for rank, (chunk, keyword_score) in enumerate(keyword_results, start=1):
        rrf_scores[chunk.id] = (
            rrf_scores.get(chunk.id,0) + 1 / (k + rank)
        )
        chunks[chunk.id] = chunk

    ranked_chunks = sorted(
        rrf_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    stop_words = {
        "which", "what", "when", "where", "who", "why", "how",
        "were", "was", "are", "is", "the", "a", "an",
        "in", "on", "at", "to", "of", "for", "and", "or",
        "with", "by", "from", "has", "have", "had",
        "do", "does", "did", "used", "use",
        "technology", "technologies", "build", "built"
    }

    query_terms = {
        word
        for word in re.findall(r"[A-Za-z0-9_]+", query.lower())
        if word not in stop_words
    }

    if query_terms:
        exact_matches = []

        for chunk_id, score in ranked_chunks:
            content_terms = set(
                re.findall(
                    r"[A-Za-z0-9_]+",
                    chunks[chunk_id].content.lower()
                )
            )
            if query_terms.issubset(content_terms):
                exact_matches.append((chunk_id, score))

        if exact_matches:
            ranked_chunks = exact_matches

        elif ranked_chunks:
            ranked_chunks = ranked_chunks[:1]

    return [
    (chunks[chunk_id], score)
    for chunk_id, score in ranked_chunks[:top_k]
]