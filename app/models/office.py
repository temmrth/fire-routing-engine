from dataclasses import dataclass


@dataclass
class Office:
    id: str
    name: str
    latitude: float
    longitude: float
