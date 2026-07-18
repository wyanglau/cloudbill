"""Thin wrapper around the Claude API. Returns None client when no key is configured,
so callers can degrade to deterministic fallbacks."""

from dataclasses import dataclass

from app.config import get_settings


class AIServiceError(Exception):
    """The Claude API call failed or returned an unusable response."""


@dataclass(frozen=True)
class AIClient:
    api_key: str
    model: str
    max_tokens: int = 1024

    def complete(self, system: str, user: str) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key)
        try:
            response = client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except anthropic.RateLimitError as exc:
            raise AIServiceError("Claude API rate limit reached; retry shortly.") from exc
        except anthropic.APIConnectionError as exc:
            raise AIServiceError("Could not reach the Claude API (network error).") from exc
        except anthropic.APIStatusError as exc:
            raise AIServiceError(f"Claude API error ({exc.status_code}): {exc.message}") from exc

        texts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
        if not texts:
            raise AIServiceError("Claude returned no text content")
        return "\n".join(texts).strip()


def get_ai_client() -> AIClient | None:
    settings = get_settings()
    if not settings.anthropic_api_key:
        return None
    return AIClient(api_key=settings.anthropic_api_key, model=settings.anthropic_model)
