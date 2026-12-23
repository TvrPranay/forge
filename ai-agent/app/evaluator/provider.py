"""One call shape over the supported AI providers."""
import json
import time
from urllib.error import HTTPError, URLError

from app.core.config import Settings

from .http import fetch_json


class ProviderError(Exception):
    pass


def complete(settings: Settings, system: str, prompt: str) -> tuple[str, dict]:
    """Returns (text, usage). Retries rate limits and server errors."""
    key = settings.api_key.get_secret_value()
    if settings.provider == "anthropic":
        url = (settings.provider_base_url or "https://api.anthropic.com") + "/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        body = {"model": settings.model, "max_tokens": settings.max_output_tokens, "system": system,
                "messages": [{"role": "user", "content": prompt}]}
    else:
        url = (settings.provider_base_url or "https://api.openai.com/v1") + "/chat/completions"
        headers = {"Authorization": f"Bearer {key}", "content-type": "application/json"}
        body = {"model": settings.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    for attempt in range(3):
        try:
            data = fetch_json(url, limit=2_000_000, headers=headers, data=json.dumps(body).encode(), timeout=180)
            break
        except HTTPError as error:
            if error.code != 429 and error.code < 500 or attempt == 2:
                raise ProviderError(f"The AI provider returned an error ({error.code}).") from None
        except (URLError, TimeoutError, OSError, ValueError):
            if attempt == 2:
                raise ProviderError("The AI provider could not be reached.") from None
        time.sleep(2 ** attempt)
    try:
        if settings.provider == "anthropic":
            text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
            tokens = data["usage"]["input_tokens"], data["usage"]["output_tokens"]
        else:
            text = data["choices"][0]["message"]["content"]
            tokens = data["usage"]["prompt_tokens"], data["usage"]["completion_tokens"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("The AI provider sent an unexpected response.") from None
    priced = settings.input_price_per_mtok or settings.output_price_per_mtok
    cost = (tokens[0] * settings.input_price_per_mtok + tokens[1] * settings.output_price_per_mtok) / 1e6
    return text, {"input_tokens": tokens[0], "output_tokens": tokens[1], "estimated_cost_usd": round(cost, 4) if priced else None}
