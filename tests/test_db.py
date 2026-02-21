"""Integration tests for database layer (uses SQLite in-memory)."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
import app.models.db_models  # noqa: F401 — register ORM models

from app.models.manager import Manager
from app.models.office import Office
from app.repositories.manager_repo import create_manager, get_all_managers, update_manager_load
from app.repositories.office_repo import create_office, get_all_offices
from app.seed import seed_db


@pytest.fixture()
def db():
    """In-memory SQLite session for each test."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestOfficeRepository:
    def test_create_and_get_office(self, db):
        office = Office(id="o1", name="Test Office", latitude=43.0, longitude=76.0)
        create_office(db, office)

        result = get_all_offices(db)
        assert len(result) == 1
        assert result[0].id == "o1"
        assert result[0].name == "Test Office"

    def test_create_office_idempotent(self, db):
        office = Office(id="o1", name="X", latitude=1.0, longitude=2.0)
        create_office(db, office)
        create_office(db, office)  # second call should be a no-op

        assert len(get_all_offices(db)) == 1


class TestManagerRepository:
    def test_create_and_get_manager(self, db):
        create_office(db, Office(id="o1", name="A", latitude=1.0, longitude=2.0))
        mgr = Manager(id="m1", name="Alice", position="Спец",
                      skills=["RU", "VIP"], office_id="o1", current_load=0)
        create_manager(db, mgr)

        result = get_all_managers(db)
        assert len(result) == 1
        assert result[0].id == "m1"
        assert "VIP" in result[0].skills

    def test_update_manager_load(self, db):
        create_office(db, Office(id="o1", name="A", latitude=1.0, longitude=2.0))
        create_manager(db, Manager(id="m1", name="Bob", position="Спец",
                                   skills=["RU"], office_id="o1", current_load=0))

        update_manager_load(db, "m1", 5)

        managers = get_all_managers(db)
        assert managers[0].current_load == 5


class TestSeedDb:
    def test_seed_creates_offices_and_managers(self, db):
        seed_db(db)

        offices = get_all_offices(db)
        managers = get_all_managers(db)

        assert len(offices) == 2
        assert len(managers) == 6

    def test_seed_idempotent(self, db):
        seed_db(db)
        seed_db(db)  # second call should not duplicate data

        assert len(get_all_offices(db)) == 2
        assert len(get_all_managers(db)) == 6

    def test_seed_office_names(self, db):
        seed_db(db)
        offices = get_all_offices(db)
        names = {o.name for o in offices}
        assert "Алматы" in names
        assert "Астана" in names

    def test_seed_manager_skills(self, db):
        seed_db(db)
        managers = get_all_managers(db)
        all_skills = [s for m in managers for s in m.skills]
        assert "VIP" in all_skills
        assert "KZ" in all_skills
        assert "ENG" in all_skills
