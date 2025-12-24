"""
Gerenciamento de conexão com PostgreSQL (Neon)

Referências RAG:
- RDB1: PostgreSQL 17 com pgcrypto
- RDB3: timestamptz em UTC
- R33: Nada acontece fora de um vínculo

Ref: FASE 2 — Núcleo do backend
FASE 6 — Suporte a AsyncSession adicionado
"""
from contextlib import contextmanager, asynccontextmanager
from typing import Generator, AsyncGenerator
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# Engine SYNC com pool configurado (RDB1)
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_pre_ping=settings.DB_POOL_PRE_PING,
    echo=settings.LOG_LEVEL == "DEBUG",
    future=True,
    # Garantir timezone UTC (RDB3)
    connect_args={
        "options": "-c timezone=utc"
    }
)

# SessionLocal para dependency injection (SYNC)
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
    expire_on_commit=False
)

# Engine ASYNC (para services que usam AsyncSession)
# Converter URL de postgresql:// para postgresql+asyncpg://
async_database_url = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+psycopg://"
).replace(
    "postgres://", "postgresql+psycopg://"
)

try:
    async_engine = create_async_engine(
        async_database_url,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
        echo=settings.LOG_LEVEL == "DEBUG",
    )

    # AsyncSessionLocal para dependency injection (ASYNC)
    AsyncSessionLocal = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False
    )
except Exception as e:
    logger.warning(f"AsyncSession not available: {e}. Using sync session fallback.")
    async_engine = None
    AsyncSessionLocal = None


def get_db() -> Generator[Session, None, None]:
    """
    Dependency para obter sessão de banco

    Uso: Depends(get_db) nos routers

    Garantias:
    - Commit automático se não houver exceção
    - Rollback automático em caso de erro
    - Sessão sempre fechada (finally)

    Referência RAG:
    - RF21: Em conflito, integridade prevalece
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        db.close()


@contextmanager
def db_context() -> Generator[Session, None, None]:
    """
    Context manager para uso fora de rotas (scripts, testes, etc.).
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency para obter sessão ASYNC de banco
    
    Uso: Depends(get_async_db) nos routers com services async
    
    FASE 6: Suporte a AsyncSession para services que usam SQLAlchemy async
    """
    if AsyncSessionLocal is None:
        raise RuntimeError("AsyncSession not available. Install psycopg[async] or asyncpg.")
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Async database error: {e}")
            raise


@asynccontextmanager
async def async_db_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager para uso fora de rotas.
    """
    if AsyncSessionLocal is None:
        raise RuntimeError("AsyncSession not available.")
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_db_with_context(user_id: str | None = None, org_id: str | None = None):
    """
    Dependency com contexto de execução (user_id, org_id).
    Útil para auditoria e multi-tenancy futuros.
    """
    def _inner() -> Generator[Session, None, None]:
        db = SessionLocal()
        # Contexto disponível via info (para triggers/logs)
        db.info["user_id"] = user_id
        db.info["org_id"] = org_id
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    return _inner


def healthcheck_db() -> dict:
    """
    Healthcheck do banco de dados

    Verifica:
    - Conexão ativa
    - Versão do PostgreSQL
    - Extensão pgcrypto (RDB1)

    Returns:
        dict: Status da conexão
    """
    try:
        with engine.connect() as conn:
            # Testar conexão
            result = conn.execute(text("SELECT version()"))
            pg_version = result.scalar()

            # Verificar pgcrypto (RDB1)
            result = conn.execute(text(
                "SELECT COUNT(*) FROM pg_extension WHERE extname = 'pgcrypto'"
            ))
            has_pgcrypto = result.scalar() > 0

            # Verificar alembic_version
            result = conn.execute(text(
                "SELECT version_num FROM alembic_version LIMIT 1"
            ))
            alembic_version = result.scalar()

            return {
                "status": "healthy",
                "pg_version": pg_version.split()[1] if pg_version else "unknown",
                "pgcrypto_enabled": has_pgcrypto,
                "alembic_version": alembic_version
            }
    except Exception as e:
        logger.error(f"Database healthcheck failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
