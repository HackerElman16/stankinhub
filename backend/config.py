import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("stankinhub.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("stankinhub.config")

class Config:
    # Flask settings
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")
    SECRET_KEY = os.getenv("SECRET_KEY", "stankin-super-secret-key-change-in-prod")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))

    # Database
    DB_PATH = os.getenv("DB_PATH", "stankinhub.db")

    # JWT Settings (1 week expiry)
    JWT_SECRET = os.getenv("JWT_SECRET", "jwt-super-secret-key-change-in-prod")
    JWT_ACCESS_TOKEN_EXPIRES_DAYS = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_DAYS", 7))

    # Telegram Bot
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "StankinHubBot")

    # Ollama Settings
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma4:e2b")
    OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", 90))
    OLLAMA_RETRY_COUNT = int(os.getenv("OLLAMA_RETRY_COUNT", 3))
    OLLAMA_RETRY_DELAY = int(os.getenv("OLLAMA_RETRY_DELAY", 2))

    # Cloud AI Fallbacks (Gemini and OpenAI)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Cache
    MATCH_CACHE_HOURS = int(os.getenv("MATCH_CACHE_HOURS", 6))

    @classmethod
    def validate(cls):
        """Validates critical environment variables for production environment."""
        if cls.FLASK_ENV == "production":
            critical_vars = {
                "TELEGRAM_BOT_TOKEN": cls.TELEGRAM_BOT_TOKEN,
                "SECRET_KEY": cls.SECRET_KEY,
                "JWT_SECRET": cls.JWT_SECRET
            }
            missing = [k for k, v in critical_vars.items() if not v or "change-in-prod" in str(v)]
            if missing:
                logger.warning(
                    f"Production environment warning: The following variables are missing or use default insecure values: {', '.join(missing)}. Please set them in your .env file."
                )
            else:
                logger.info("Configuration loaded and validated successfully.")
        else:
            logger.info(f"Configuration loaded in '{cls.FLASK_ENV}' mode.")

# Validate on import
Config.validate()
