"""Unit tests for RoutingEngine."""

import pytest
from unittest.mock import patch

from app.models.manager import Manager
from app.models.office import Office
from app.models.ticket import Ticket
from app.routing.router import RoutingEngine, RoutingResult


def _office_a() -> Office:
    return Office(id="office-a", name="Office A", latitude=55.75, longitude=37.62)


def _office_b() -> Office:
    return Office(id="office-b", name="Office B", latitude=51.16, longitude=71.47)


def _manager(id: str, office_id: str, skills=None, position="Спец", load=0) -> Manager:
    return Manager(
        id=id,
        name=f"Manager {id}",
        position=position,
        skills=skills or ["RU"],
        office_id=office_id,
        current_load=load,
    )


def _ticket(
    id="t1",
    segment="Mass",
    language="RU",
    type="Жалоба",
    priority=5,
    lat=55.75,
    lon=37.62,
) -> Ticket:
    return Ticket(
        id=id,
        segment=segment,
        language=language,
        type=type,
        priority=priority,
        latitude=lat,
        longitude=lon,
    )


class TestVIPFiltering:
    """VIP segment → only managers with VIP skill."""

    def test_vip_ticket_selects_only_vip_manager(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", skills=["VIP", "RU"]),
            _manager("m2", "office-a", skills=["RU"]),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(segment="VIP")

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m1"
        assert "VIP" in result.manager.skills

    def test_priority_segment_also_requires_vip(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", skills=["VIP", "RU"]),
            _manager("m2", "office-a", skills=["RU"]),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(segment="Priority")

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m1"


class TestLanguageFiltering:
    """Language filter: ENG/KZ → managers must have that skill."""

    def test_eng_ticket_selects_eng_manager(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", skills=["ENG", "RU"]),
            _manager("m2", "office-a", skills=["RU"]),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(language="ENG")

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m1"
        assert "ENG" in result.manager.skills

    def test_kz_ticket_selects_kz_manager(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", skills=["KZ", "RU"]),
            _manager("m2", "office-a", skills=["RU"]),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(language="KZ")

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m1"
        assert "KZ" in result.manager.skills


class TestSmenaDannihFiltering:
    """Смена данных → only Глав спец."""

    def test_smena_dannih_selects_only_glav_spec(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", position="Глав спец"),
            _manager("m2", "office-a", position="Спец"),
            _manager("m3", "office-a", position="Ведущий спец"),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(type="Смена данных")

        result = engine.route(ticket)

        assert result.success
        assert result.manager.position == "Глав спец"
        assert result.manager.id == "m1"


class TestNoOffice:
    """No office available."""

    def test_no_offices_returns_no_office(self):
        managers = [_manager("m1", "office-a")]
        engine = RoutingEngine(offices=[], managers=managers)
        ticket = _ticket()

        result = engine.route(ticket)

        assert not result.success
        assert result.office is None
        assert result.manager is None
        assert result.ticket_id == ticket.id

    def test_no_coords_and_no_offices_returns_no_office(self):
        engine = RoutingEngine(offices=[], managers=[])
        ticket = _ticket(lat=None, lon=None)

        result = engine.route(ticket)

        assert not result.success
        assert result.office is None


class TestNoManagersInOffice:
    """No managers assigned to the selected office."""

    def test_office_has_no_managers(self):
        office = _office_a()
        managers = [_manager("m1", "office-b")]  # different office
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket()

        result = engine.route(ticket)

        assert not result.success
        assert result.office is not None
        assert result.office.id == "office-a"
        assert result.manager is None


class TestNoManagersAfterFilters:
    """Managers exist but none pass business filters."""

    def test_vip_ticket_no_vip_managers(self):
        office = _office_a()
        managers = [_manager("m1", "office-a", skills=["RU"])]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(segment="VIP")

        result = engine.route(ticket)

        assert not result.success
        assert result.office is not None
        assert result.manager is None

    def test_eng_ticket_no_eng_managers(self):
        office = _office_a()
        managers = [_manager("m1", "office-a", skills=["RU"])]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(language="ENG")

        result = engine.route(ticket)

        assert not result.success
        assert result.manager is None

    def test_smena_dannih_no_glav_spec(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", position="Спец"),
            _manager("m2", "office-a", position="Ведущий спец"),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(type="Смена данных")

        result = engine.route(ticket)

        assert not result.success
        assert result.manager is None


class TestRoundRobinAlternation:
    """Round Robin alternates between 2 lowest-load managers."""

    def test_round_robin_selects_different_managers(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", load=0),
            _manager("m2", "office-a", load=0),
            _manager("m3", "office-a", load=0),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(priority=5)

        r1 = engine.route(ticket)
        r2 = engine.route(_ticket(id="t2"))

        assert r1.success and r2.success
        assert r1.manager.id != r2.manager.id


class TestPriorityOverride:
    """Priority >= 8 → lowest-load manager, skip Round Robin."""

    def test_high_priority_selects_lowest_load(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", load=5),
            _manager("m2", "office-a", load=0),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(priority=8)

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m2"
        assert result.manager.current_load == 1

    def test_high_priority_same_load_uses_id_ordering(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", load=0),
            _manager("m2", "office-a", load=0),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(priority=9)

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m1"  # min by (load, id)

    def test_priority_9_also_triggers_override(self):
        office = _office_a()
        managers = [
            _manager("m1", "office-a", load=10),
            _manager("m2", "office-a", load=0),
        ]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(priority=9)

        result = engine.route(ticket)

        assert result.success
        assert result.manager.id == "m2"


class TestFallbackOffice:
    """Fallback when ticket has no coordinates."""

    def test_one_office_selects_it(self):
        office = _office_a()
        managers = [_manager("m1", "office-a")]
        engine = RoutingEngine(offices=[office], managers=managers)
        ticket = _ticket(lat=None, lon=None)

        result = engine.route(ticket)

        assert result.success
        assert result.office.id == "office-a"
        assert result.manager is not None

    def test_two_offices_randomly_picks_first_or_second(self):
        office_a = _office_a()
        office_b = _office_b()
        managers = [
            _manager("m1", "office-a"),
            _manager("m2", "office-b"),
        ]
        engine = RoutingEngine(offices=[office_a, office_b], managers=managers)
        ticket = _ticket(lat=None, lon=None)

        with patch("app.routing.router.random.choice", side_effect=[office_a]):
            result = engine.route(ticket)

        assert result.success
        assert result.office.id == "office-a"
