from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.settings import get_settings


def create_sqlalchemy_engine(database_url: str | None = None) -> Engine:
    settings = get_settings()
    resolved_database_url = database_url or settings.database_url
    return create_engine(
        resolved_database_url,
        echo=settings.database_echo,
        pool_pre_ping=True,
    )


@lru_cache
def get_engine() -> Engine:
    return create_sqlalchemy_engine()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def get_db_session() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
