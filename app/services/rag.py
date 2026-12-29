from functools import lru_cache
from io import BytesIO
import chromadb
from chromadb.config import Settings as ChromaSettings
from fastapi import HTTPException
from pypdf import PdfReader
from ..config import settings
from . import ollama


@lru_cache
def collection():
    client = chromadb.PersistentClient(settings.chroma_dir, settings=ChromaSettings(anonymized_telemetry=False))
    return client.get_or_create_collection("chunks", metadata={"hnsw:space": "cosine"})


def extract_chunks(data: bytes, size=1000, overlap=150) -> tuple[int, list[tuple[int, str]]]:
    try:
        reader = PdfReader(BytesIO(data))
        count = len(reader.pages)
        if count > settings.max_pdf_pages:
            raise HTTPException(413, "PDF has too many pages")
        texts = [" ".join((p.extract_text() or "").split()) for p in reader.pages]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read this PDF (corrupt or encrypted)")
    chunks = [(n, t[i:i + size]) for n, t in enumerate(texts, 1)
              for i in range(0, len(t), size - overlap)]
    if not chunks:
        raise HTTPException(422, "No extractable text (scanned PDFs need OCR)")
    return count, chunks


def index(user_id: int, document_id: int, chunks: list[tuple[int, str]]):
    texts = [t for _, t in chunks]
    collection().add(
        ids=[f"{document_id}-{i}" for i in range(len(chunks))],
        documents=texts, embeddings=ollama.embed(texts),
        metadatas=[{"user_id": user_id, "document_id": document_id, "page": p} for p, _ in chunks])


def search(user_id: int, document_id: int, question: str, k=4) -> list[tuple[int, str]]:
    result = collection().query(
        query_embeddings=ollama.embed([question]), n_results=k,
        where={"$and": [{"user_id": user_id}, {"document_id": document_id}]})
    return [(m["page"], text) for m, text in zip(result["metadatas"][0], result["documents"][0])]


def remove(document_id: int):
    collection().delete(where={"document_id": document_id})
