from typing import List, Optional

from app.models.manager import Manager


class RoundRobinSelector:
    """
    Selects between the 2 managers with lowest load, alternating on each call.
    Updates load after each assignment.
    """

    def __init__(self) -> None:
        self._index = 0

    def select(self, managers: List[Manager]) -> Optional[Manager]:
        """
        Select one manager from the 2 with lowest load, alternating between them.
        Increments the selected manager's load.
        """
        if not managers:
            return None

        top_two = sorted(
            managers,
            key=lambda m: (m.current_load, m.id),
        )[:2]

        manager = top_two[self._index % len(top_two)]
        self._index += 1

        manager.current_load += 1
        return manager
