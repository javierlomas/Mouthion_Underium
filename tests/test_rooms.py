"""Validación de los datos de las habitaciones (JSON)."""

from collections import deque

import pytest

from game.core.entities import Pickup
from game.core.loader import all_room_ids, build_room, game_data, room_data
from game.core.room import OPPOSITE

ROOMS = all_room_ids()


def test_vertical_slice_size():
    assert 10 <= len(ROOMS) <= 15


@pytest.mark.parametrize("rid", ROOMS)
def test_room_loads_and_entities_in_bounds(rid):
    room = build_room(rid)
    assert room.id == rid
    for spec in room_data(rid).get("entities", []):
        assert 0 <= spec["x"] < room.w and 0 <= spec["y"] < room.d, spec
    assert room.name and room.theme


@pytest.mark.parametrize("rid", ROOMS)
def test_exits_are_bidirectional_and_standable(rid):
    room = build_room(rid)
    for ex in room.exits:
        target = build_room(ex.to)
        back = [e for e in target.exits if e.to == rid and e.side == OPPOSITE[ex.side]]
        assert len(back) == 1, f"{rid}->{ex.to} sin puerta de vuelta"
        assert back[0].z == ex.z, f"{rid}->{ex.to}: alturas de puerta distintas"
        # La casilla interior de la puerta tiene suelo justo a la altura de la puerta.
        cx, cy = ex.inside_cell(room.w, room.d)
        assert room.floor_type(cx, cy) != "_", f"{rid}: puerta {ex.side} sobre un agujero"
        assert room.cell_top(cx, cy) == ex.z, f"{rid}: puerta {ex.side}{ex.at} mal apoyada"
        floating = [
            b for b in room.blocks if (int(b.box.x), int(b.box.y)) == (cx, cy) and b.box.z > 0
        ]
        assert not floating, f"{rid}: bloque sobre la entrada {ex.side}"


def test_all_rooms_reachable_from_both_starts():
    start = game_data()["start"]
    graph = {rid: {ex.to for ex in build_room(rid).exits} for rid in ROOMS}
    for spec in start.values():
        seen = {spec["room"]}
        queue = deque([spec["room"]])
        while queue:
            cur = queue.popleft()
            for nxt in graph[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        assert game_data()["final_room"] in seen
    every = set()
    for spec in start.values():
        every.add(spec["room"])
    for rid in ROOMS:
        for nxt in graph[rid]:
            every.add(nxt)
    assert every == set(ROOMS), "hay habitaciones aisladas"


def test_enough_shards_exist():
    total = sum(
        1
        for rid in ROOMS
        for e in build_room(rid).entities
        if isinstance(e, Pickup) and e.item == "shard"
    )
    assert total >= game_data()["shards_required"] + 1, "debe sobrar al menos un fragmento"


def test_final_room_has_core():
    room = build_room(game_data()["final_room"])
    assert any(e.kind == "core" for e in room.entities)


def test_at_least_five_puzzle_rooms():
    """Salas con mecanismos (placas, palancas, receptores o plataformas)."""
    puzzle_kinds = {"plate", "lever", "receptor", "platform"}
    count = sum(
        1
        for rid in ROOMS
        if any(e["type"] in puzzle_kinds for e in room_data(rid).get("entities", []))
    )
    assert count >= 5
