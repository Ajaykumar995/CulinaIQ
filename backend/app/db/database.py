"""SQLAlchemy database engine, session factory, and Base class."""

import socket

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()


def _resolve_ipv4_connect_args(host: str, port: int) -> dict:
    """Resolve DB host to IPv4 so hosts with AAAA records don't fail on IPv4-only containers."""
    try:
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        if infos:
            return {"hostaddr": infos[0][4][0]}
    except OSError:
        pass
    return {}


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    connect_args=_resolve_ipv4_connect_args(settings.DB_HOST, settings.DB_PORT),
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency that yields a database session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
