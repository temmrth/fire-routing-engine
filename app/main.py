"""Application entry point: creates tables and seeds initial data on startup."""

from app.database import engine, SessionLocal, Base
from app.seed import seed_db

# Import ORM models so SQLAlchemy discovers them before create_all
import app.models.db_models  # noqa: F401


def init_db() -> None:
    """Create all tables and seed default data if the database is empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_db(db)
    finally:
        db.close()
