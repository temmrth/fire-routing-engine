from dataclasses import dataclass
from typing import List


@dataclass
class Manager:
    id: str
    name: str
    position: str  # Спец | Ведущий спец | Глав спец
    skills: List[str]  # ["VIP", "ENG", "KZ"]
    office_id: str
    current_load: int
