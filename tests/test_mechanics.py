"""Tests de mecánicas: cajas, placas, palancas, pulso, enemigos, combinación y puertas."""

import pytest
from helpers import Pilot, make_room, world_with_room

from game.core.entities import Crate, Enemy, Gate, Receptor

FLAT = ["........"] * 6


def gate_of(room) -> Gate:
    return next(e for e in room.entities if isinstance(e, Gate))


def test_plate_with_crate_opens_gate():
    room = make_room(
        FLAT,
        entities=[
            {"type": "crate", "x": 3, "y": 1},
            {"type": "plate", "x": 1, "y": 1, "id": "p1"},
            {"type": "gate", "x": 6, "y": 4, "h": 1.5, "requires": ["p1"]},
        ],
    )
    w = world_with_room(room, {"tread": (2.5, 1.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.press("interact")
    assert w.controlled.carrying is not None, "Tread debe coger la caja cercana"
    p.goto(1.5, 1.5)
    p.press("interact")
    assert w.controlled.carrying is None
    assert w.controlled.z == pytest.approx(0.5), "al dejar la caja, Tread queda encima"
    p.goto(4.5, 3.5)
    p.wait(0.5)
    assert gate_of(room).h == pytest.approx(0.0), "la placa pisada por la caja abre la puerta"


def test_orbit_cannot_carry_and_tread_cannot_pulse():
    room = make_room(FLAT, entities=[{"type": "crate", "x": 3, "y": 1}])
    w = world_with_room(room, {"orbit": (2.5, 1.5, 0.0), "tread": (5.5, 4.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.press("interact")
    assert w.chars["orbit"].carrying is None
    p.press("switch")
    assert w.active == "tread"
    before = len(room.entities)
    p.press("pulse")
    assert len(room.entities) == before, "Tread no dispara pulsos"


def test_lever_toggles_gate():
    room = make_room(
        FLAT,
        entities=[
            {"type": "lever", "x": 2, "y": 1, "id": "l1"},
            {"type": "gate", "x": 6, "y": 4, "h": 1.5, "requires": ["l1"]},
        ],
    )
    w = world_with_room(room, {"orbit": (1.5, 1.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.press("interact")
    p.wait(0.6)
    assert gate_of(room).h == 0.0
    p.press("interact")
    p.wait(0.6)
    assert gate_of(room).h == pytest.approx(1.5)


def test_pulse_freezes_enemy_and_frozen_enemy_is_a_step():
    room = make_room(
        FLAT,
        entities=[{"type": "enemy", "x": 5, "y": 1, "ai": "patrol", "path": [[5, 1]]}],
    )
    w = world_with_room(room, {"orbit": (1.5, 1.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.face(1, 0)
    p.press("pulse")
    p.wait(0.8)
    enemy = next(e for e in room.entities if isinstance(e, Enemy))
    assert enemy.frozen > 0
    p.goto(4.55, 1.5)
    p.hop(1, 0, frames=20)
    assert w.controlled.ground is enemy, "Orbit puede subirse a un enemigo congelado"
    assert w.state == "play"


def test_enemy_contact_kills():
    room = make_room(
        FLAT,
        entities=[{"type": "enemy", "x": 4, "y": 1, "ai": "chaser", "speed": 2.0}],
    )
    w = world_with_room(room, {"tread": (1.5, 1.5, 0.0)})
    from game.config import DT
    from game.core.input_state import InputState

    for _ in range(300):
        w.step(DT, InputState())
        if w.state == "dying":
            break
    assert w.state == "dying"


def test_receptor_timer_and_bridge():
    room = make_room(
        ["......", "______", "......"],
        entities=[
            {"type": "receptor", "x": 5, "y": 0, "id": "r1", "timer": 2.0},
            {
                "type": "gate",
                "x": 1,
                "y": 1,
                "z": -0.5,
                "h": 0.5,
                "requires": ["r1"],
                "mode": "close",
                "style": "bridge",
            },
        ],
    )
    w = world_with_room(room, {"orbit": (1.5, 0.5, 0.0)})
    bridge = gate_of(room)
    receptor = next(e for e in room.entities if isinstance(e, Receptor))
    p = Pilot(w)
    p.settle()
    assert bridge.h == 0.0
    p.face(1, 0)
    p.press("pulse")
    p.wait(0.6)
    assert receptor.on and bridge.h == pytest.approx(0.5)
    p.wait(2.0)
    assert not receptor.on and bridge.h == 0.0


def test_combine_and_separate():
    room = make_room(FLAT)
    w = world_with_room(room, {"orbit": (2.5, 2.5, 0.0), "tread": (3.3, 2.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.press("combine")
    assert w.combined
    assert w.controlled.name == "tread"
    assert w.controlled.h == pytest.approx(1.45)
    assert w.chars["orbit"] not in room.actors
    p.press("combine")
    assert not w.combined
    assert w.active == "orbit"
    orbit, tread = w.chars["orbit"], w.chars["tread"]
    assert orbit.z == pytest.approx(tread.max_z)


def test_combine_requires_proximity():
    room = make_room(FLAT)
    w = world_with_room(room, {"orbit": (0.5, 0.5, 0.0), "tread": (5.5, 4.5, 0.0)})
    Pilot(w).press("combine")
    assert not w.combined


def test_combined_does_not_fit_low_duct():
    """Por un conducto con techo a 1.0 pasan por separado, pero no unidos."""
    rows = ["........"] * 3
    blocks = [{"x": 4, "y": y, "z": 1.0, "h": 1.0} for y in range(3)]
    for name, combine, expected in (
        ("tread", False, True),
        ("orbit", False, True),
        ("tread", True, False),
    ):
        room = make_room(rows, blocks=blocks)
        chars = {name: (1.5, 1.5, 0.0)}
        if combine:
            chars = {"tread": (1.5, 1.5, 0.0), "orbit": (2.2, 1.5, 0.0)}
        w = world_with_room(room, chars)
        p = Pilot(w)
        p.settle()
        if combine:
            p.press("combine")
            assert w.combined
        for _ in range(150):
            p.tick((1, 0))
        assert (w.controlled.cx > 5.0) is expected, (name, combine)


def test_crates_stack_by_dropping_onto_crate():
    room = make_room(
        FLAT, entities=[{"type": "crate", "x": 1, "y": 1}, {"type": "crate", "x": 4, "y": 1}]
    )
    w = world_with_room(room, {"tread": (2.5, 1.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.press("interact")  # coge la caja más cercana
    assert w.controlled.carrying is not None
    p.goto(4.5, 2.6)
    p.hop(0, -1, frames=10)  # salto corto: Tread es rápido y se pasaría de largo
    assert w.controlled.z == pytest.approx(0.5)
    p.press("interact")
    assert w.controlled.z == pytest.approx(1.0)
    crates = [e for e in room.entities if isinstance(e, Crate)]
    assert sorted(round(c.z, 2) for c in crates) == [0.0, 0.5]


def test_door_transition_between_rooms():
    from game.core.loader import build_room

    w = world_with_room(build_room("r01"), {"orbit": (7.4, 3.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.walk_until_room(1, 0, "r03")
    ch = w.controlled
    assert ch.room_id == "r03"
    assert ch.cx < 1.0
    assert ch.snapshot["room"] == "r03"
    assert any(ev[0] == "room_enter" for ev in w.events) or "r03" in w.visited


def test_reset_room_restores_entry_point():
    room = make_room(FLAT, entities=[{"type": "crate", "x": 3, "y": 1}])
    w = world_with_room(room, {"tread": (1.5, 1.5, 0.0)})
    p = Pilot(w)
    p.settle()
    p.goto(2.5, 1.5)
    p.press("interact")
    assert w.controlled.carrying is not None
    w.rooms.pop(room.id)
    import game.core.world as world_mod

    original = world_mod.build_room
    world_mod.build_room = lambda rid, skip=frozenset(): make_room(
        FLAT, entities=[{"type": "crate", "x": 3, "y": 1}], rid=rid
    )
    try:
        w.rooms[room.id] = room
        w.reset_room(room.id)
    finally:
        world_mod.build_room = original
    ch = w.controlled
    assert (ch.cx, ch.cy) == pytest.approx((1.5, 1.5))
    assert ch.carrying is None
    assert any(isinstance(e, Crate) for e in w.rooms[room.id].entities)


def test_pickups_shard_and_battery():
    room = make_room(
        FLAT, entities=[{"type": "shard", "x": 2, "y": 1}, {"type": "battery", "x": 4, "y": 1}]
    )
    w = world_with_room(room, {"tread": (0.5, 1.5, 0.0)})
    lives = w.lives
    p = Pilot(w)
    p.goto(4.5, 1.5)
    assert w.shards == 1
    assert w.lives == lives + 1


def test_zapper_kills_only_when_on():
    room = make_room(
        FLAT, entities=[{"type": "zapper", "x": 3, "y": 1, "period": 2.0, "on": 1.0, "phase": 1.0}]
    )
    w = world_with_room(room, {"tread": (3.5, 1.5, 0.0)})
    from game.config import DT
    from game.core.input_state import InputState

    for _ in range(int(0.8 / DT)):
        w.step(DT, InputState())
    assert w.state == "play", "apagada no mata"
    for _ in range(int(0.6 / DT)):
        w.step(DT, InputState())
    assert w.state == "dying", "encendida mata"
