import os
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, make_engine
from app.main import app

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://salon:salon@localhost:5433/salon_test"
)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    # Build the test database with the real migrations, so the overlap constraint exists.
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(config, "head")

    test_engine = make_engine(TEST_DATABASE_URL)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE bookings, services RESTART IDENTITY"))
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    # Every request in the test uses the test session instead of the real database.
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def open_day() -> date:
    """A day at least two days ahead when the salon is open, so no slot is in the past."""
    settings = get_settings()
    day = datetime.now(ZoneInfo(settings.salon_timezone)).date() + timedelta(days=2)
    while day.weekday() in settings.closed_weekdays:
        day += timedelta(days=1)
    return day
