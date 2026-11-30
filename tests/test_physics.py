"""Tests de geometría, colisiones y saltos de cada personaje."""

import pytest
from helpers import Pilot, make_room, world_with_room

from game.core.characters import COMBINED_STATS, ORBIT_STATS, TREAD_STATS
from game.core.geometry import Box


def test_box_overlap_and_touching():
    a = Box(0, 0, 0, 1, 1, 1)
    assert a.overlaps(Box(0.5, 0.5, 0.5, 1, 1, 1))
    assert not a.overlaps(Box(1, 0, 0, 1, 1, 1)), "tocarse no es solaparse"
    assert not a.overlaps(Box(0, 0, 1, 1, 1, 1))


def test_character_lands_on_floor():
    room = make_room(["....", "....", "....", "...."])
    w = world_with_room(room, {"orbit": (1.5, 1.5, 1.0)})
    p = Pilot(w)
    p.wait(1.0)
    assert w.controlled.on_ground
    assert w.controlled.z == pytest.approx(0.0, abs=1e-6)


def test_walls_block_movement():
    room = make_room(["....", "....", "....", "...."])
    w = world_with_room(room, {"tread": (1.5, 1.5, 0.0)})
    p = Pilot(w)
    for _ in range(120):
        p.tick((1, 0))
    ch = w.controlled
    assert ch.max_x == pytest.approx(4.0, abs=1e-3)


@pytest.mark.parametrize(
    "stats,height,expected",
    [
        (ORBIT_STATS, 1.5, True),
        (ORBIT_STATS, 2.0, False),
        (TREAD_STATS, 0.5, True),
        (TREAD_STATS, 1.0, False),
        (COMBINED_STATS, 1.5, True),
        (COMBINED_STATS, 2.0, False),
    ],
)
def test_jump_heights(stats, height, expected):
    """La altura de salto decide qué bloques puede escalar cada personaje."""
    digit = str(int(height * 2))
    room = make_room(["......" + digit * 2] * 3)
    name = "orbit" if stats is ORBIT_STATS else "tread"
    w = world_with_room(room, {name: (4.5, 1.5, 0.0)})
    if stats is COMBINED_STATS:
        w.chars["orbit"].room_id = room.id
        w.chars["orbit"].place_center(4.5, 1.5, 0.6)
        room.actors.append(w.chars["orbit"])
        w.chars["orbit"].ground = w.chars["tread"]
        w.toggle_combine()
        assert w.combined
    p = Pilot(w)
    p.settle()
    p.goto(5.6, 1.5)
    p.hop(1, 0, frames=40)
    on_top = w.controlled.z == pytest.approx(height, abs=0.01)
    assert on_top is expected


def test_falling_into_hole_kills():
    room = make_room(["..__", "..__"])
    w = world_with_room(room, {"tread": (0.5, 0.5, 0.0)})
    from game.config import DT
    from game.core.input_state import InputState

    for _ in range(300):
        w.step(DT, InputState((1, 0)))
        if w.state == "dying":
            break
    assert w.state == "dying"
    assert w.deaths == 1


def test_gap_of_two_tiles_is_jumpable():
    """Un hueco de 2 casillas se salta con cualquiera de los dos personajes."""
    for name in ("orbit", "tread"):
        room = make_room([".." + "__" + "..."] * 3)
        w = world_with_room(room, {name: (0.5, 1.5, 0.0)})
        p = Pilot(w)
        p.settle()
        p.run_jump(1, 0, edge=1.9, frames=45)
        assert w.controlled.cx > 4.0, name


def test_step_up_small_ledges_without_jumping():
    room = make_room(["......"] * 2, blocks=[{"x": 3, "y": 0, "z": 0, "h": 0.25}])
    room.blocks.clear()  # bloque de 0.25 en el suelo: se sube andando
    room._intervals[(3, 0)] = [(-1.0, 0.25)]
    w = world_with_room(room, {"tread": (1.5, 0.5, 0.0)})
    p = Pilot(w)
    p.settle()
    for _ in range(60):
        p.tick((1, 0))
    assert w.controlled.cx > 3.5
