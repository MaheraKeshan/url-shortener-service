
from sqlalchemy import text
from sqlalchemy.pool import QueuePool

from app.database import (
    SessionLocal,
    create_database_engine,
    engine as application_engine,
    get_db,
)


def test_application_engine_uses_sqlite():
    assert application_engine.dialect.name == "sqlite"


def test_sqlite_engine_configuration(tmp_path):
    database_path = tmp_path / "sqlite-test.db"

    test_engine = create_database_engine(
        f"sqlite:///{database_path.as_posix()}"
    )

    try:
        assert test_engine.dialect.name == "sqlite"

        with test_engine.connect() as connection:
            foreign_keys = connection.execute(
                text("PRAGMA foreign_keys")
            ).scalar_one()

            busy_timeout = connection.execute(
                text("PRAGMA busy_timeout")
            ).scalar_one()

        assert foreign_keys == 1
        assert busy_timeout == 5000

    finally:
        test_engine.dispose()


def test_postgresql_engine_pool_configuration():
    test_engine = create_database_engine(
        "postgresql+psycopg://user:password@localhost:5432/test_db"
    )

    try:
        assert test_engine.dialect.name == "postgresql"
        assert isinstance(test_engine.pool, QueuePool)

        assert test_engine.pool.size() == 5
        assert test_engine.pool._max_overflow == 10
        assert test_engine.pool._timeout == 30
        assert test_engine.pool._recycle == 1800
        assert test_engine.pool._pre_ping is True

    finally:
        test_engine.dispose()


def test_get_db_closes_session(monkeypatch):
    class FakeSession:
        closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()

    monkeypatch.setattr(
        "app.database.SessionLocal",
        lambda: fake_session,
    )

    generator = get_db()

    assert next(generator) is fake_session
    assert fake_session.closed is False

    try:
        next(generator)
    except StopIteration:
        pass

    assert fake_session.closed is True


def test_session_factory_uses_application_engine():
    assert SessionLocal.kw["bind"] is application_engine
    assert SessionLocal.kw["autoflush"] is False
    assert SessionLocal.kw["expire_on_commit"] is False
