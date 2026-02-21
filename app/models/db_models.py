"""SQLAlchemy ORM models for offices, managers, and routing logs."""

import json
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class OfficeORM(Base):
    __tablename__ = "offices"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    managers = relationship("ManagerORM", back_populates="office", cascade="all, delete-orphan")
    logs = relationship("RoutingLogORM", back_populates="office")

    def __repr__(self) -> str:
        return f"<OfficeORM id={self.id!r} name={self.name!r}>"


class ManagerORM(Base):
    __tablename__ = "managers"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    position = Column(String, nullable=False)   # Спец | Ведущий спец | Глав спец
    _skills = Column("skills", Text, nullable=False, default="[]")
    office_id = Column(String, ForeignKey("offices.id"), nullable=False, index=True)
    current_load = Column(Integer, nullable=False, default=0)

    office = relationship("OfficeORM", back_populates="managers")
    logs = relationship("RoutingLogORM", back_populates="manager")

    @property
    def skills(self) -> list:
        return json.loads(self._skills)

    @skills.setter
    def skills(self, value: list) -> None:
        self._skills = json.dumps(value, ensure_ascii=False)

    def __repr__(self) -> str:
        return f"<ManagerORM id={self.id!r} name={self.name!r}>"


class RoutingLogORM(Base):
    """Audit log — one row per routing call."""

    __tablename__ = "routing_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String, nullable=False, index=True)
    office_id = Column(String, ForeignKey("offices.id"), nullable=True)
    manager_id = Column(String, ForeignKey("managers.id"), nullable=True)
    success = Column(Boolean, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    office = relationship("OfficeORM", back_populates="logs")
    manager = relationship("ManagerORM", back_populates="logs")

    def __repr__(self) -> str:
        return f"<RoutingLogORM ticket={self.ticket_id!r} success={self.success}>"
