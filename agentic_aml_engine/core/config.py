import os

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    def load_dotenv():
        return False

# Load environment variables from the .env file
load_dotenv()


class Config:
    """Application configuration and environment variables."""

    # LLM Provider Selection (gemini or openai)
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()

    # API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Database Configuration
    DB_PATH = os.getenv("DB_PATH", "aml_mvp.duckdb")

    @classmethod
    def validate_config(cls):
        """Ensures the required API keys are present for the selected provider."""
        if cls.LLM_PROVIDER == "gemini" and not cls.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing in the environment variables.")
        if cls.LLM_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is missing in the environment variables.")


try:
    Config.validate_config()
except ValueError:
    pass