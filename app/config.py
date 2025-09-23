import os
from pydantic_settings import BaseSettings
from pydantic import EmailStr
from fastapi_mail import ConnectionConfig

class Settings(BaseSettings):
    SECRET_KEY: str = "supersecret"
    DATABASE_URL: str = "postgresql://postgres:1234@localhost:5432/contacts_db"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://localhost:6379"
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    MAIL_USERNAME: str = "velva61@ethereal.email"
    MAIL_PASSWORD: str = "tBaCmpZ4Ch7anRvxaw"
    MAIL_FROM: EmailStr = "velva61@ethereal.email"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.ethereal.email"
    MAIL_FROM_NAME: str = "FastAPI App"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    MAIL_USE_CREDENTIALS: bool = True
    MAIL_TEMPLATE_FOLDER: str = "app/templates/email"

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

if os.path.exists(settings.MAIL_TEMPLATE_FOLDER):
    mail_config = ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        TEMPLATE_FOLDER=settings.MAIL_TEMPLATE_FOLDER,
        VALIDATE_CERTS=False
    )
else:
    mail_config = None
