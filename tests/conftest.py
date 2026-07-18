"""Shared fixtures: in-memory SQLite DB and an API client with the DB overridden.

Env vars are pinned before any app import so cached Settings pick them up.
No network (AWS/Anthropic/Postgres) is ever touched in tests.
"""

import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ.pop("ANTHROPIC_MODEL", None)

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, CostRecord


@pytest.fixture()
def demo_mode(monkeypatch):
    """Enable DEMO_MODE for the duration of a test (settings cache handled)."""
    from app.config import get_settings

    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()
    yield
    monkeypatch.delenv("DEMO_MODE", raising=False)
    get_settings.cache_clear()


@pytest.fixture()
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture()
def db(session_factory):
    session = session_factory()
    yield session
    session.close()


@pytest.fixture()
def client(session_factory):
    from fastapi.testclient import TestClient

    from app.db.session import get_db
    from app.main import app

    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def add_cost(db, service: str, day: date, amount: float, provider: str = "aws") -> None:
    db.add(CostRecord(provider=provider, service=service, usage_date=day, amount=amount))
