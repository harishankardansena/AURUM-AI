from pathlib import Path
from pydantic_settings import BaseSettings

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "aurum_db"
    JWT_SECRET: str = "change-this-to-a-long-random-secret"
    JWT_EXPIRE_MINUTES: int = 10080
    AI_ENGINE_URL: str = "https://slather-slogan-childlike.ngrok-free.dev"
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    KAGGLE_API_TOKEN: str = ""
    GEMINI_API_KEY: str = ""

    class Config:
        env_file = str(ENV_PATH)
        extra = "ignore"


settings = Settings()
