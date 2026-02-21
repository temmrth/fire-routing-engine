"""Routing log repository — saves audit records of every routing call."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.db_models import RoutingLogORM
from app.routing.router import RoutingResult


def create_log(db: Session, result: RoutingResult) -> None:
    """Persist a routing result as an audit log entry."""
    entry = RoutingLogORM(
        ticket_id=result.ticket_id,
        office_id=result.office.id if result.office else None,
        manager_id=result.manager.id if result.manager else None,
        success=result.success,
        created_at=datetime.utcnow(),
    )
    db.add(entry)
    db.commit()
