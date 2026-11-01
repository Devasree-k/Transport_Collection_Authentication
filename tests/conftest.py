from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.api.dependencies.database import get_database
from app.database.base import Base

# Import all models so SQLAlchemy registers their tables.
from main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as db:
        try:
            yield db
        finally:
            await db.rollback()

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db_session):

    async def override_get_db():

        yield db_session

    app.dependency_overrides[get_database] = override_get_db

    transport = ASGITransport(app=app)  # to make connection with fastapi and test code

    async with AsyncClient(  # asynchronous HTTP client provided by HTTPX.
        transport=transport,
        base_url="http://test",
    ) as test_client:
        yield test_client

        app.dependency_overrides.clear()
