import math
import pytest

from backend.app.embeddings import generate_embedding


def test_embedding_has_384_dimensions():
    embedding = generate_embedding(
        "DocuMind is a RAG-powered SaaS application."
    )

    assert len(embedding) == 384


def test_embedding_contains_finite_numbers():
    embedding = generate_embedding(
        "Document search using semantic embeddings."
    )

    assert all(
        isinstance(value, float) and math.isfinite(value)
        for value in embedding
    )


def test_same_input_produces_consistent_embedding():
    text = "DocuMind processes PDF documents."

    first = generate_embedding(text)
    second = generate_embedding(text)

    assert first == second


def test_different_inputs_produce_different_embeddings():
    first = generate_embedding("Python backend development.")
    second = generate_embedding("Bananas and tropical fruits.")

    assert first != second


def test_empty_text_raises_error():
    with pytest.raises(ValueError, match="cannot be empty"):
        generate_embedding("")


def test_whitespace_text_raises_error():
    with pytest.raises(ValueError, match="cannot be empty"):
        generate_embedding("  ")