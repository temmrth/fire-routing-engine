from dataclasses import dataclass
from typing import Optional


@dataclass
class Ticket:
    id: str
    segment: str  # Mass | VIP | Priority
    language: str  # RU | ENG | KZ
    type: str  # Жалоба | Смена данных | ...
    priority: int  # 1-10
    latitude: Optional[float]
    longitude: Optional[float]
