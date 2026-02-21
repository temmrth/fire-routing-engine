"""Seed initial data: offices and managers.

Called once at application startup if the database is empty.
"""

from sqlalchemy.orm import Session

from app.models.manager import Manager
from app.models.office import Office
from app.repositories.manager_repo import create_manager
from app.repositories.office_repo import create_office
from app.models.db_models import OfficeORM


def seed_db(db: Session) -> None:
    """Insert default offices and managers if not already present."""
    # Check if already seeded
    if db.query(OfficeORM).count() > 0:
        return

    # ── Offices ─────────────────────────────────────────────────────────────
    offices = [
        Office(id="office-almaty", name="Алматы", latitude=43.2220, longitude=76.8512),
        Office(id="office-astana", name="Астана",  latitude=51.1801, longitude=71.4460),
    ]
    for office in offices:
        create_office(db, office)

    # ── Managers ─────────────────────────────────────────────────────────────
    managers = [
        # Алматы
        Manager(
            id="mgr-001", name="Айгерим Бекова",
            position="Глав спец",
            skills=["RU", "KZ", "VIP"],
            office_id="office-almaty", current_load=0,
        ),
        Manager(
            id="mgr-002", name="Дмитрий Соколов",
            position="Ведущий спец",
            skills=["RU", "ENG", "VIP"],
            office_id="office-almaty", current_load=0,
        ),
        Manager(
            id="mgr-003", name="Камила Нурланова",
            position="Спец",
            skills=["RU", "KZ"],
            office_id="office-almaty", current_load=0,
        ),
        # Астана
        Manager(
            id="mgr-004", name="Ержан Сейтов",
            position="Глав спец",
            skills=["RU", "KZ", "VIP"],
            office_id="office-astana", current_load=0,
        ),
        Manager(
            id="mgr-005", name="Наталья Иванова",
            position="Ведущий спец",
            skills=["RU", "ENG"],
            office_id="office-astana", current_load=0,
        ),
        Manager(
            id="mgr-006", name="Бауыржан Алиев",
            position="Спец",
            skills=["RU", "KZ"],
            office_id="office-astana", current_load=0,
        ),
    ]
    for manager in managers:
        create_manager(db, manager)

    print("[seed] Seeded 2 offices and 6 managers.")
