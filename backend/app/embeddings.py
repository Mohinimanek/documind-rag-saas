from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")


def generate_embedding(text):
    if not isinstance(text, str):
        raise TypeError("Embedding input must be a string.")

    if not text.strip():
        raise ValueError("Embedding input cannot be empty.")

    embedding = model.encode(text)

    return embedding.tolist()
