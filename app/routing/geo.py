from typing import List, Optional
from app.models.ticket import Ticket
from app.models.office import Office
from app.utils.distance import haversine_distance


def find_nearest_office(ticket: Ticket, offices: List[Office]) -> Optional[Office]:
    """
    Returns the nearest office based on ticket coordinates.
    If ticket has no coordinates, return None.
    """
    if ticket.latitude is None or ticket.longitude is None:
        return None

    nearest_office = None
    min_distance = float("inf")

    for office in offices:
        distance = haversine_distance(
            ticket.latitude,
            ticket.longitude,
            office.latitude,
            office.longitude,
        )
        if distance < min_distance:
            min_distance = distance
            nearest_office = office

    return nearest_office
