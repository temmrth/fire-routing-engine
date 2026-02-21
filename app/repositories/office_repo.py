"""Office repository — CRUD operations for the offices table."""

from typing import List

from sqlalchemy.orm import Session

from app.models.db_models import OfficeORM
from app.models.office import Office


def _orm_to_dataclass(orm: OfficeORM) -> Office:
    return Office(
        id=orm.id,
        name=orm.name,
        latitude=orm.latitude,
        longitude=orm.longitude,
    )


def get_all_offices(db: Session) -> List[Office]:
    """Load all offices from DB and return as dataclass list."""
    rows = db.query(OfficeORM).all()
    return [_orm_to_dataclass(r) for r in rows]


def get_office_by_id(db: Session, office_id: str) -> Office | None:
    row = db.query(OfficeORM).filter(OfficeORM.id == office_id).first()
    return _orm_to_dataclass(row) if row else None


def create_office(db: Session, office: Office) -> Office:
    """Insert a new office row. Skips if id already exists."""
    if db.query(OfficeORM).filter(OfficeORM.id == office.id).first():
        return office
    orm = OfficeORM(
        id=office.id,
        name=office.name,
        latitude=office.latitude,
        longitude=office.longitude,
    )
    db.add(orm)
    db.commit()
    db.refresh(orm)
    return _orm_to_dataclass(orm)
