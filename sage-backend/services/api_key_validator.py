"""Service for validating API keys using List Models API."""

from google import genai


class APIKeyValidator:
    async def validate_api_key(self, api_key: str) -> bool:
        if not api_key or not api_key.strip():
            return False

        try:
            client = genai.Client(api_key=api_key)
            list(client.models.list())
        except Exception:
            return False
        else:
            return True
