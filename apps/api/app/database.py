from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


def make_engine(url: str) -> Engine:
    # Postgres stores timestamptz in UTC but sends it back in the session time zone.
    # Setting it to the salon's zone makes the API return local times like 10:00+05:30.
    timezone = get_settings().salon_timezone
    return create_engine(
        url,
        connect_args={"options": f"-c timezone={timezone}"},
        # Test each pooled connection before use; without it, the first request after
        # a Postgres restart fails with "terminating connection".
        pool_pre_ping=True,
    )


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, closed when the request ends."""
    with SessionLocal() as session:
        yield session
