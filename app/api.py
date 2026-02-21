"""FastAPI application exposing RoutingEngine."""

from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.models.manager import Manager
from app.models.office import Office
from app.models.ticket import Ticket
from app.routing.router import RoutingEngine, RoutingResult

app = FastAPI(title="FIRE Routing Engine API")

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# --- Frontend routes ---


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
def managers_page(request: Request):
    """Render managers list."""
    return templates.TemplateResponse(
        "managers.html",
        {"request": request, "active_page": "managers", "managers": _managers},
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
):
    """Handle form submission and render result."""
    lat = float(latitude) if latitude.strip() else None
    lon = float(longitude) if longitude.strip() else None

    ticket = Ticket(
        id=id,
        segment=segment,
        language=language,
        type=type,
        priority=priority,
        latitude=lat,
        longitude=lon,
    )
    result = _engine.route(ticket)

    form_data = {
        "id": id,
        "segment": segment,
        "language": language,
        "type": type,
        "priority": str(priority),
        "latitude": latitude,
        "longitude": longitude,
    }

    return templates.TemplateResponse(
        "route.html",
        {"request": request, "active_page": "route", "result": result, "form_data": form_data},
    )


router = APIRouter(prefix="/api/v1")


# --- Pydantic schemas ---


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


# --- Engine (inject offices/managers in production) ---

_offices: List[Office] = []
_managers: List[Manager] = []
_engine = RoutingEngine(offices=_offices, managers=_managers)


def _result_to_response(result: RoutingResult) -> RoutingResultResponse:
    return RoutingResultResponse(
        ticket_id=result.ticket_id,
        office=OfficeResponse(
            id=result.office.id,
            name=result.office.name,
            latitude=result.office.latitude,
            longitude=result.office.longitude,
        )
        if result.office
        else None,
        manager=ManagerResponse(
            id=result.manager.id,
            name=result.manager.name,
            position=result.manager.position,
            skills=result.manager.skills,
            office_id=result.manager.office_id,
            current_load=result.manager.current_load,
        )
        if result.manager
        else None,
        success=result.success,
    )


@router.get("/health", tags=["health"])
def health() -> dict:
    """Health/status check."""
    return {"service": "FIRE Routing Engine", "status": "running"}


@router.post("/route", response_model=RoutingResultResponse, tags=["routing"])
def route_ticket(body: TicketRequest) -> RoutingResultResponse:
    """Route a ticket to an eligible manager."""
    ticket = Ticket(
        id=body.id,
        segment=body.segment,
        language=body.language,
        type=body.type,
        priority=body.priority,
        latitude=body.latitude,
        longitude=body.longitude,
    )
    result = _engine.route(ticket)
    return _result_to_response(result)


app.include_router(router)
