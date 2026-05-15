from fastapi import Header, HTTPException

from app.config import get_settings


def resolve_api_key(x_gemini_api_key: str | None = Header(default=None, alias="X-Gemini-Api-Key")) -> str:
    settings = get_settings()
    key = (x_gemini_api_key or "").strip() or settings.gemini_api_key.strip()
    if not key:
        raise HTTPException(
            status_code=401,
            detail="Gemini API key required. Pass X-Gemini-Api-Key header or set GEMINI_API_KEY in .env",
        )
    return key
