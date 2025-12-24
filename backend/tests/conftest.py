"""
Fixtures de teste com isolamento transacional via savepoint.
Ref: FASE 2 — Núcleo do backend (tests/conftest.py template)

Cada teste roda dentro de um savepoint que é revertido ao final,
garantindo isolamento total sem alteração permanente no banco.

Suporta testes síncronos (Session) e assíncronos (AsyncSession).
"""

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.db import engine
from app.core.config import settings
from app.main import app

# AsyncEngine para testes assíncronos
# Converte sslmode=require para ssl=True (asyncpg usa formato diferente)
async_db_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
# Remove parâmetros incompatíveis com asyncpg
if "sslmode=" in async_db_url:
    async_db_url = async_db_url.split("?")[0]  # Remove query params
    async_db_url += "?ssl=require"

async_engine = create_async_engine(
    async_db_url,
    pool_pre_ping=True,
    future=True,
)


@pytest.fixture(scope="function")
def db() -> Session:
    """
    Fixture com isolamento transacional real via savepoint.
    - Conexão e transação raiz aberta
    - Session ligada à conexão da transação raiz
    - Savepoint para cada teste
    - Rollback automático ao final
    """
    # Conexão e transação raiz
    connection = engine.connect()
    transaction = connection.begin()

    # Session ligada à conexão da transação raiz
    TestingSessionLocal = sessionmaker(
        bind=connection,
        autocommit=False,
        autoflush=False,
        future=True,
    )
    session = TestingSessionLocal()

    # Savepoint para cada teste
    nested = connection.begin_nested()

    # Recria savepoint após commits dentro do teste
    @sa.event.listens_for(session, "after_transaction_end")
    def restart_savepoint(sess: Session, trans):
        nonlocal nested
        if trans.nested and not trans._parent.nested:
            nested = connection.begin_nested()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
async def async_db() -> AsyncSession:
    """
    Fixture async com isolamento transacional via savepoint.
    Para uso em testes assíncronos (async def test_*).
    
    - Conexão async e transação raiz aberta
    - AsyncSession ligada à conexão da transação raiz
    - Savepoint para cada teste
    - Rollback automático ao final
    """
    # Conexão e transação raiz
    async with async_engine.connect() as connection:
        async with connection.begin() as transaction:
            # AsyncSession ligada à conexão da transação raiz
            TestingAsyncSessionLocal = async_sessionmaker(
                bind=connection,
                class_=AsyncSession,
                expire_on_commit=False,
            )
            session = TestingAsyncSessionLocal()

            # Savepoint para cada teste
            async with connection.begin_nested():
                try:
                    yield session
                finally:
                    await session.close()
                    await transaction.rollback()


@pytest.fixture(scope="function")
def client(db: Session):
    """
    TestClient com override de get_db para usar a sessão isolada.
    """
    from app.core.db import get_db

    def override_get_db():
        try:
            yield db
        finally:
            pass  # Não fecha, a fixture db gerencia

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
