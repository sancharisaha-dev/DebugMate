"""Settings loaded from .env."""
import os

from dotenv import load_dotenv


load_dotenv()
JWT_SECRET = os.getenv("JWT_ACCESS_SECRET", "")
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_ACCESS_SECRET must be at least 32 characters")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is required")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
JWT_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))
AI_LIMIT_PER_MINUTE = int(os.getenv("AI_LIMIT_PER_MINUTE", "10"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./debugmate.db").replace(
    "postgresql://", "postgresql+psycopg://", 1)
