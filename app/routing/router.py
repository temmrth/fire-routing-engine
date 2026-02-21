import logging
import random
from dataclasses import dataclass
from typing import List, Optional

from app.models.manager import Manager
from app.models.office import Office
from app.models.ticket import Ticket
from app.routing.geo import find_nearest_office
from app.routing.filters import apply_business_filters
from app.routing.round_robin import RoundRobinSelector

logger = logging.getLogger(__name__)


@dataclass
class RoutingResult:
    """Structured result of a routing operation."""

    ticket_id: str
    office: Optional[Office]
    manager: Optional[Manager]
    success: bool

    @classmethod
    def no_office(cls, ticket_id: str) -> "RoutingResult":
        """Ticket has no coordinates or no offices available."""
        return cls(ticket_id=ticket_id, office=None, manager=None, success=False)

    @classmethod
    def no_managers(cls, ticket_id: str, office: Office) -> "RoutingResult":
        """No eligible managers for the office/filters."""
        return cls(ticket_id=ticket_id, office=office, manager=None, success=False)

    @classmethod
    def assigned(cls, ticket_id: str, office: Office, manager: Manager) -> "RoutingResult":
        """Manager successfully assigned."""
        return cls(ticket_id=ticket_id, office=office, manager=manager, success=True)


class RoutingEngine:
    """
    Routes tickets to managers by:
    1. Finding nearest office
    2. Filtering managers by office
    3. Applying business filters
    4. Round Robin selection (placeholder)
    """

    def __init__(self, offices: List[Office], managers: List[Manager]) -> None:
        self.offices = offices
        self.managers = managers
        self._round_robin = RoundRobinSelector()

    def route(self, ticket: Ticket) -> RoutingResult:
        """
        Route a ticket to an eligible manager.
        Returns a structured RoutingResult.
        """
        # 1. Find nearest office (or fallback if no coordinates)
        office = None
        if ticket.latitude is None or ticket.longitude is None:
            office = self._get_fallback_office()
            if office is not None:
                logger.info(
                    "fallback_office_used",
                    extra={"ticket_id": ticket.id, "reason": "no_coordinates", "office_id": office.id},
                )
        if office is None:
            office = find_nearest_office(ticket, self.offices)
        if office is None:
            logger.warning(
                "routing_failed",
                extra={
                    "ticket_id": ticket.id,
                    "reason": "no_office",
                    "detail": "ticket has no coordinates or no offices available",
                },
            )
            return RoutingResult.no_office(ticket.id)

        logger.info("office_selected", extra={"ticket_id": ticket.id, "office_id": office.id, "office_name": office.name})

        # 2. Filter managers by office
        office_managers = self._filter_managers_by_office(office)
        if not office_managers:
            logger.warning(
                "routing_failed",
                extra={"ticket_id": ticket.id, "reason": "no_managers", "detail": "no managers in office", "office_id": office.id},
            )
            return RoutingResult.no_managers(ticket.id, office)

        # 3. Apply business filters
        eligible_managers = apply_business_filters(ticket, office_managers)
        logger.info(
            "eligible_managers",
            extra={"ticket_id": ticket.id, "eligible_count": len(eligible_managers), "office_id": office.id},
        )
        if not eligible_managers:
            logger.warning(
                "routing_failed",
                extra={
                    "ticket_id": ticket.id,
                    "reason": "no_managers",
                    "detail": "no eligible managers after business filters",
                    "office_id": office.id,
                },
            )
            return RoutingResult.no_managers(ticket.id, office)

        # 4. Manager selection (priority override or round robin)
        if ticket.priority >= 8:
            selected = self._select_lowest_load(eligible_managers)
            if selected is not None:
                logger.info(
                    "priority_override_used",
                    extra={"ticket_id": ticket.id, "manager_id": selected.id, "priority": ticket.priority},
                )
        else:
            selected = self._select_round_robin(eligible_managers)

        if selected is None:
            logger.warning(
                "routing_failed",
                extra={"ticket_id": ticket.id, "reason": "selection_failed", "office_id": office.id},
            )
            return RoutingResult.no_managers(ticket.id, office)

        logger.info(
            "manager_selected",
            extra={"ticket_id": ticket.id, "manager_id": selected.id, "manager_name": selected.name, "office_id": office.id},
        )
        return RoutingResult.assigned(ticket.id, office, selected)

    def _get_fallback_office(self) -> Optional[Office]:
        """Random 50/50 between first 2 offices when ticket has no coordinates."""
        if not self.offices:
            return None
        if len(self.offices) == 1:
            return self.offices[0]
        return random.choice(self.offices[:2])

    def _filter_managers_by_office(self, office: Office) -> List[Manager]:
        """Filter managers belonging to the given office."""
        return [m for m in self.managers if m.office_id == office.id]

    def _select_lowest_load(self, managers: List[Manager]) -> Optional[Manager]:
        """Select single manager with lowest current_load. Increments load."""
        if not managers:
            return None
        selected = min(managers, key=lambda m: (m.current_load, m.id))
        selected.current_load += 1
        return selected

    def _select_round_robin(self, managers: List[Manager]) -> Optional[Manager]:
        """Select a manager using Round Robin (2 lowest-load, alternate)."""
        return self._round_robin.select(managers)
