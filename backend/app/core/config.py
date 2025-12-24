"""
Configurações do sistema usando Pydantic Settings
Todas as configurações via variáveis de ambiente (12-factor app)

Ref: FASE 2 — Núcleo do backend
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

# Raiz do projeto (onde está o .env)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


class Settings(BaseSettings):
    """
    Configurações globais do HB Tracking Backend

    Referências RAG:
    - R34: Clube único na V1
    - RDB1: PostgreSQL 17 (Neon)
    """

    # Environment
    ENV: Literal["local", "staging", "production"] = "local"

    # API
    API_VERSION: str = "v1"
    API_TITLE: str = "HB Tracking API"
    API_DESCRIPTION: str = "Sistema de Gestão de Handebol"
    API_VERSION_NUMBER: str = "1.0.0"

    # Database (RDB1)
    DATABASE_URL: str
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_PRE_PING: bool = True

    # Security
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_MINUTES: int = 30

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        """Converte CORS_ORIGINS de string para lista"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    # Logging
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @property
    def is_production(self) -> bool:
        return self.ENV == "production"

    @property
    def is_local(self) -> bool:
        return self.ENV == "local"


# Singleton instance
settings = Settings()
