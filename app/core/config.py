from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    ENV: str = "development"
    DATABASE_URL: str

    # Twilio
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_API_KEY: Optional[str] = None
    TWILIO_API_SECRET: Optional[str] = None
    TWILIO_TWIML_APP_SID: Optional[str] = None

    # OpenAI (GPT-4o Realtime)
    OPENAI_API_KEY: Optional[str] = None

    # SendGrid
    SENDGRID_API_KEY: Optional[str] = None

    # JWT for admin/dashboard
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
