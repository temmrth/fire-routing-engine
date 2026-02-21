"""FastAPI application exposing RoutingEngine — now backed by a database."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import init_db
from app.models.manager import Manager
from app.models.office import Office
from app.models.ticket import Ticket
from app.repositories.manager_repo import get_all_managers, update_manager_load
from app.repositories.office_repo import get_all_offices
from app.repositories.routing_log_repo import create_log
from app.routing.router import RoutingEngine, RoutingResult


# ── Lifespan: init DB on startup ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="FIRE Routing Engine API", lifespan=lifespan)

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_engine(db: Session) -> tuple[RoutingEngine, list[Office], list[Manager]]:
    """Load data from DB and return a ready RoutingEngine plus the raw lists."""
    offices = get_all_offices(db)
    managers = get_all_managers(db)
    engine = RoutingEngine(offices=offices, managers=managers)
    return engine, offices, managers


def _persist_result(db: Session, result: RoutingResult) -> None:
    """Save routing log and persist updated manager load to DB."""
    create_log(db, result)
    if result.manager:
        update_manager_load(db, result.manager.id, result.manager.current_load)


# ── Frontend routes ───────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(request: Request):
    """Render dashboard."""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "active_page": "dashboard"},
    )


@app.get("/route-page", response_class=HTMLResponse, include_in_schema=False)
def route_page(request: Request):
    """Render route ticket form."""
    return templates.TemplateResponse(
        "route.html",
        {"request": request, "active_page": "route", "result": None, "form_data": {}},
    )


@app.get("/managers", response_class=HTMLResponse, include_in_schema=False)
def managers_page(request: Request, db: Session = Depends(get_db)):
    """Render managers list — loaded from database."""
    managers = get_all_managers(db)
    return templates.TemplateResponse(
        "managers.html",
        {"request": request, "active_page": "managers", "managers": managers},
    )


@app.post("/route-form", response_class=HTMLResponse, include_in_schema=False)
async def route_form(
    request: Request,
    id: str = Form(...),
    segment: str = Form(...),
    language: str = Form(...),
    type: str = Form(...),
    priority: int = Form(...),
    latitude: str = Form(""),
    longitude: str = Form(""),
    db: Session = Depends(get_db),
):
    """Handle form submission, route the ticket and render result."""
    lat = float(latitude) if latitude.strip() else None
    lon = float(longitude) if longitude.strip() else None

    ticket = Ticket(
        id=id, segment=segment, language=language,
        type=type, priority=priority, latitude=lat, longitude=lon,
    )

    engine, _, _ = _build_engine(db)
    result = engine.route(ticket)
    _persist_result(db, result)

    form_data = {
        "id": id, "segment": segment, "language": language,
        "type": type, "priority": str(priority),
        "latitude": latitude, "longitude": longitude,
    }

    return templates.TemplateResponse(
        "route.html",
        {"request": request, "active_page": "route", "result": result, "form_data": form_data},
    )


# ── REST API ──────────────────────────────────────────────────────────────────

router = APIRouter(prefix="/api/v1")


# Pydantic schemas

class TicketRequest(BaseModel):
    id: str
    segment: str
    language: str
    type: str
    priority: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class OfficeResponse(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float


class ManagerResponse(BaseModel):
    id: str
    name: str
    position: str
    skills: List[str]
    office_id: str
    current_load: int


class RoutingResultResponse(BaseModel):
    ticket_id: str
    office: Optional[OfficeResponse] = None
    manager: Optional[ManagerResponse] = None
    success: bool


def _result_to_response(result: RoutingResult) -> RoutingResultResponse:
    return RoutingResultResponse(
        ticket_id=result.ticket_id,
        office=OfficeResponse(
            id=result.office.id,
            name=result.office.name,
            latitude=result.office.latitude,
            longitude=result.office.longitude,
        ) if result.office else None,
        manager=ManagerResponse(
            id=result.manager.id,
            name=result.manager.name,
            position=result.manager.position,
            skills=result.manager.skills,
            office_id=result.manager.office_id,
            current_load=result.manager.current_load,
        ) if result.manager else None,
        success=result.success,
    )


@router.get("/health", tags=["health"])
def health() -> dict:
    """Health/status check."""
    return {"service": "FIRE Routing Engine", "status": "running"}


@router.get("/offices", response_model=List[OfficeResponse], tags=["data"])
def list_offices(db: Session = Depends(get_db)) -> List[OfficeResponse]:
    """Return all offices from the database."""
    return [
        OfficeResponse(id=o.id, name=o.name, latitude=o.latitude, longitude=o.longitude)
        for o in get_all_offices(db)
    ]


@router.get("/managers", response_model=List[ManagerResponse], tags=["data"])
def list_managers(db: Session = Depends(get_db)) -> List[ManagerResponse]:
    """Return all managers from the database."""
    return [
        ManagerResponse(
            id=m.id, name=m.name, position=m.position,
            skills=m.skills, office_id=m.office_id, current_load=m.current_load,
        )
        for m in get_all_managers(db)
    ]


@router.post("/route", response_model=RoutingResultResponse, tags=["routing"])
def route_ticket(body: TicketRequest, db: Session = Depends(get_db)) -> RoutingResultResponse:
    """Route a ticket to an eligible manager (reads from DB, persists result)."""
    ticket = Ticket(
        id=body.id, segment=body.segment, language=body.language,
        type=body.type, priority=body.priority,
        latitude=body.latitude, longitude=body.longitude,
    )
    engine, _, _ = _build_engine(db)
    result = engine.route(ticket)
    _persist_result(db, result)
    return _result_to_response(result)


app.include_router(router)
