import httpx
from app.config import settings


class OllamaUnavailableError(RuntimeError):
    pass


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generates embeddings using Ollama's nomic-embed-text model.
    """
    if not texts:
        return []

    url = f"{settings.ollama_base_url.rstrip('/')}/api/embed"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                json={"model": settings.ollama_embed_model, "input": texts},
            )
            if resp.status_code >= 400:
                raise OllamaUnavailableError(f"Ollama returned status {resp.status_code}: {resp.text}")
            data = resp.json()
            embeddings = data.get("embeddings")
            if not embeddings or len(embeddings) != len(texts):
                raise OllamaUnavailableError("Unexpected embedding response from Ollama.")
            return embeddings
    except httpx.RequestError as exc:
        raise OllamaUnavailableError(f"Ollama is unreachable at {settings.ollama_base_url}: {exc}") from exc


async def check_ollama_health() -> bool:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
            return resp.status_code == 200
    except httpx.RequestError:
        return False
