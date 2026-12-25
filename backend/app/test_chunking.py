import pytest

from backend.app.chunking import chunk_text


def test_normal_text_creates_multiple_chunks():
    text = " ".join(["DocuMind processes documents for semantic search."] * 30)

    chunks = chunk_text(text, chunk_size=500, overlap=50)

    assert len(chunks) > 1


def test_chunks_respect_maximum_size():
    text = " ".join(["DocuMind processes documents for semantic search."] * 30)

    chunks = chunk_text(text, chunk_size=500, overlap=50)

    assert all(len(chunk) <= 500 for chunk in chunks)


def test_chunks_preserve_expected_overlap():
    text = "abcdefghij " * 20

    chunks = chunk_text(text, chunk_size=40, overlap=10)

    assert len(chunks) > 1

    for previous, current in zip(chunks, chunks[1:]):
        assert previous[-10:] == current[:10]


def test_empty_text_returns_empty_list():
    assert chunk_text("") == []


def test_whitespace_text_returns_empty_list():
    assert chunk_text("  \n   \n   ") == []


def test_invalid_chunk_size_raises_error():
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=0)


def test_invalid_overlap_raises_error():
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=100, overlap=100)


def test_project_section_is_preserved():
    project_text = """
    Introduction to DocuMind.

    PROJECT DETAILS SECTION |
    Project Title: DocuMind
    Description: A RAG-powered SaaS application.
    """

    chunks = chunk_text(project_text)

    expected_project_block = (
        "PROJECT DETAILS SECTION |\n"
        "Project Title: DocuMind\n"
        "Description: A RAG-powered SaaS application."
    )

    assert expected_project_block in chunks


def test_long_project_section_respects_chunk_size():
    long_description = (
        "DocuMind helps users search documents using RAG. " * 20
    )

    project_text = (
        "PROJECT DETAILS SECTION |\n"
        "Project Title: DocuMind\n"
        f"Description: {long_description}"
    )

    chunks = chunk_text(
        project_text,
        chunk_size=100,
        overlap=20
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_overlap_does_not_start_mid_word():
    word = "ExtraordinaryDocumentProcessing"
    text = " ".join([word] * 20)

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20
    )

    assert len(chunks) > 1

    for chunk in chunks[1:]:
        assert chunk.startswith(word), (
            f"Chunk starts in the middle of a word: {chunk[:40]}"
        )