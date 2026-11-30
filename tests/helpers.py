"""Utilidades para construir salas de prueba y "pilotar" personajes en los tests."""

from __future__ import annotations

import math

from game.config import DT
from game.core.input_state import InputState
from game.core.room import Room
from game.core.world import World


def make_room(rows: list[str], entities=None, exits=None, blocks=None, rid="t1") -> Room:
    return Room(
        {
            "id": rid,
            "name": "TEST",
            "map": rows,
            "entities": entities or [],
            "exits": exits or [],
            "blocks": blocks or [],
        }
    )


def world_with_room(room: Room, chars: dict[str, tuple[float, float, float]]) -> World:
    """Mundo con una sala de prueba y los personajes indicados dentro."""
    w = World()
    w.rooms[room.id] = room
    for name, ch in w.chars.items():
        if name in chars:
            x, y, z = chars[name]
            ch.room_id = room.id
            ch.place_center(x, y, z)
            room.actors.append(ch)
            ch.take_snapshot(False)
        else:
            ch.room_id = "elsewhere"
    w.active = next(iter(chars))
    w.events.clear()
    return w


class Pilot:
    """Conduce al personaje controlado con órdenes de alto nivel."""

    def __init__(self, world: World) -> None:
        self.w = world

    @property
    def ch(self):
        return self.w.controlled

    def tick(self, move=(0.0, 0.0), pressed=()) -> None:
        self.w.step(DT, InputState(move, set(pressed)))
        assert self.w.state not in ("gameover",), "Game over inesperado"
        assert self.w.deaths == 0, f"Muerte inesperada en {self.ch.room_id} ({self.ch!r})"

    def wait(self, seconds: float) -> None:
        for _ in range(int(seconds / DT)):
            self.tick()

    def press(self, action: str) -> None:
        self.tick(pressed={action})

    def settle(self) -> None:
        """Espera a que el personaje esté quieto en el suelo."""
        for _ in range(240):
            self.tick()
            if self.ch.on_ground and abs(self.ch.vx) < 0.01 and abs(self.ch.vy) < 0.01:
                return
        raise AssertionError("El personaje no se asienta")

    def goto(self, x: float, y: float, tol: float = 0.05, timeout: float = 10.0) -> None:
        """Camina en línea recta hasta el punto (centro del personaje)."""
        for _ in range(int(timeout / DT)):
            ch = self.ch
            dx, dy = x - ch.cx, y - ch.cy
            dist = math.hypot(dx, dy)
            if dist < tol:
                self.settle()
                return
            speed = self.w.stats_for(ch).speed
            frac = min(1.0, dist * 6 / speed)
            self.tick((dx / dist * frac, dy / dist * frac))
        ch = self.ch
        raise AssertionError(
            f"goto({x},{y}) no llega: está en ({ch.cx:.2f},{ch.cy:.2f},{ch.z:.2f}) "
            f"sala {ch.room_id}"
        )

    def face(self, dx: int, dy: int) -> None:
        for _ in range(2):
            self.tick((dx * 0.15, dy * 0.15))

    def hop(self, dx: float, dy: float, frames: int = 50) -> None:
        """Salta en una dirección manteniendo el movimiento y espera a aterrizar."""
        self.tick((dx, dy), {"jump"})
        for _ in range(frames):
            self.tick((dx, dy))
        self.settle()

    def run_jump(self, dx: int, dy: int, edge: float, frames: int = 50) -> None:
        """Corre en un eje y salta cuando el centro supera ``edge`` (salto con carrerilla)."""
        for _ in range(600):
            ch = self.ch
            pos = ch.cx * dx if dx else ch.cy * dy
            if pos >= edge * (dx or dy):
                break
            self.tick((dx, dy))
        self.hop(dx, dy, frames)

    def walk_until_room(self, dx: float, dy: float, room_id: str, timeout: float = 6.0) -> None:
        for _ in range(int(timeout / DT)):
            if self.ch.room_id == room_id:
                self.settle()
                return
            self.tick((dx, dy))
        ch = self.ch
        raise AssertionError(
            f"No se llega a {room_id}: en {ch.room_id} ({ch.cx:.2f},{ch.cy:.2f},{ch.z:.2f})"
        )

    def wait_until(self, cond, timeout: float = 15.0, what: str = "condición") -> None:
        for _ in range(int(timeout / DT)):
            if cond():
                return
            self.tick()
        raise AssertionError(f"Tiempo agotado esperando {what}")
