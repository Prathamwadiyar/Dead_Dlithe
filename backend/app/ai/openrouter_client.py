import httpx
from app.config import settings


class OpenRouterError(RuntimeError):
    pass


async def generate_completion(
    model_id: str,
    messages: list[dict[str, str]],
) -> tuple[str, dict]:
    """
    Calls OpenRouter chat completions API with timeout and error handling.
    Returns (assistant_text, token_usage).
    """
    if not settings.openrouter_api_key:
        raise OpenRouterError(
            "OPENROUTER_API_KEY is not configured on the server. Set it in backend/.env to enable AI responses."
        )

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://atlas.dev",
        "X-Title": "ATLAS Codebase Analyst",
    }

    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.2,
    }

    try:
        async with httpx.AsyncClient(timeout=float(settings.ai_request_timeout_seconds)) as client:
            resp = await client.post(
                f"{settings.openrouter_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code == 429:
                raise OpenRouterError("OpenRouter rate limit exceeded. Please retry shortly.")
            if resp.status_code >= 400:
                raise OpenRouterError(f"OpenRouter API error ({resp.status_code}): {resp.text[:300]}")

            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return content, usage
    except httpx.RequestError as exc:
        raise OpenRouterError(f"OpenRouter request failed: {exc}") from exc
