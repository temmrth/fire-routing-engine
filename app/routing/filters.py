from typing import List
from app.models.ticket import Ticket
from app.models.manager import Manager


def apply_business_filters(ticket: Ticket, managers: List[Manager]) -> List[Manager]:
    """
    Apply business rules filters to managers list based on ticket properties.
    """
    filtered = managers

    # 1️⃣ VIP / Priority filter
    if ticket.segment in ["VIP", "Priority"]:
        filtered = [m for m in filtered if "VIP" in m.skills]

    # 2️⃣ Смена данных → только Глав спец
    if ticket.type == "Смена данных":
        filtered = [m for m in filtered if m.position == "Глав спец"]

    # 3️⃣ Language filter
    if ticket.language == "ENG":
        filtered = [m for m in filtered if "ENG" in m.skills]

    if ticket.language == "KZ":
        filtered = [m for m in filtered if "KZ" in m.skills]

    return filtered
