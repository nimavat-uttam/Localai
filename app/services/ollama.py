import logging
import time
import httpx
from fastapi import HTTPException
from ..config import settings

log = logging.getLogger("localai.ai")


def _post(path: str, payload: dict) -> dict:
    start = time.perf_counter()
    try:
        r = httpx.post(settings.ollama_url + path, json=payload, timeout=settings.ai_timeout)
        r.raise_for_status()
        return r.json()
    except httpx.TimeoutException:
        raise HTTPException(504, "The AI model timed out")
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama is unavailable")
    except (httpx.HTTPError, ValueError):
        log.exception("Ollama request failed")
        raise HTTPException(502, "Ollama error. Check that the model is pulled")
    finally:
        log.info("model=%s path=%s seconds=%.2f", payload["model"], path, time.perf_counter() - start)


def chat(messages: list[dict]) -> str:
    data = _post("/api/chat", {
        "model": settings.llm_model, "messages": messages, "stream": False,
        "options": {"temperature": settings.temperature, "num_ctx": settings.num_ctx}})
    return data["message"]["content"]


def embed(texts: list[str]) -> list[list[float]]:
    vectors = []
    for i in range(0, len(texts), 32):
        vectors += _post("/api/embed", {"model": settings.embed_model, "input": texts[i:i + 32]})["embeddings"]
    return vectors


def status() -> dict:
    try:
        r = httpx.get(settings.ollama_url + "/api/tags", timeout=3)
        r.raise_for_status()
        names = [m["name"] for m in r.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return {"available": False, "llm_ready": False, "embed_ready": False}

    def ready(model):
        return (model if ":" in model else model + ":latest") in names

    return {"available": True, "llm_ready": ready(settings.llm_model), "embed_ready": ready(settings.embed_model)}
