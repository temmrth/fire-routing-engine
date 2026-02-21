"""Manager repository — CRUD operations for the managers table."""

from typing import List

from sqlalchemy.orm import Session

from app.models.db_models import ManagerORM
from app.models.manager import Manager


def _orm_to_dataclass(orm: ManagerORM) -> Manager:
    return Manager(
        id=orm.id,
        name=orm.name,
        position=orm.position,
        skills=orm.skills,  # property returns parsed list
        office_id=orm.office_id,
        current_load=orm.current_load,
    )


def get_all_managers(db: Session) -> List[Manager]:
    """Load all managers from DB and return as dataclass list."""
    rows = db.query(ManagerORM).all()
    return [_orm_to_dataclass(r) for r in rows]


def create_manager(db: Session, manager: Manager) -> Manager:
    """Insert a new manager row. Skips if id already exists."""
    if db.query(ManagerORM).filter(ManagerORM.id == manager.id).first():
        return manager
    orm = ManagerORM(
        id=manager.id,
        name=manager.name,
        position=manager.position,
        office_id=manager.office_id,
        current_load=manager.current_load,
    )
    orm.skills = manager.skills  # uses property setter → JSON
    db.add(orm)
    db.commit()
    db.refresh(orm)
    return _orm_to_dataclass(orm)


def update_manager_load(db: Session, manager_id: str, new_load: int) -> None:
    """Persist updated current_load after routing."""
    db.query(ManagerORM).filter(ManagerORM.id == manager_id).update(
        {"current_load": new_load}
    )
    db.commit()
