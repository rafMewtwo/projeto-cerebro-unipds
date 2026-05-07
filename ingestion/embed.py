"""
Embedder — gera embeddings em batch com bge-m3 (1024 dims).
"""
from sentence_transformers import SentenceTransformer
import numpy as np

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print("[embed] carregando bge-m3...")
        _model = SentenceTransformer("BAAI/bge-m3")
        print("[embed] modelo carregado.")
    return _model


def embed_chunks(chunks: list[dict], batch_size: int = 32) -> list[dict]:
    """Adiciona 'embedding' (lista de floats) a cada chunk."""
    model = get_model()
    texts = [c["content"] for c in chunks]

    print(f"[embed] gerando embeddings para {len(texts)} chunks (batch={batch_size})...")
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        normalize_embeddings=True,
    )

    for chunk, emb in zip(chunks, embeddings):
        chunk["embedding"] = emb.tolist()

    print("[embed] embeddings prontos.")
    return chunks
