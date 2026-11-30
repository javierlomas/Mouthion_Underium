"""Habitación: mapa de casillas, salidas, entidades y su simulación.

Formato del mapa (una cadena por fila ``y``, un carácter por columna ``x``):

* ``.`` suelo normal
* ``_`` agujero (sin suelo: caer es mortal)
* ``^`` pinchos (suelo mortal)
* ``1``-``9`` columna sólida de altura n * 0.5 casillas
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from game.config import DEATH_Z, DOOR_CLEARANCE, GATE_SPEED, PULSE_RANGE, PULSE_SPEED, WALL_HEIGHT
from game.core import physics
from game.core.entities import (
    Body,
    Crate,
    Enemy,
    Gate,
    Lever,
    Plate,
    Platform,
    Pulse,
    Receptor,
    Zapper,
    make_entity,
)
from game.core.geometry import EPS, Box

FULL = ((-100.0, 100.0),)  # intervalo de una casilla completamente sólida
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}


@dataclass
class Exit:
    """Hueco en el borde de la habitación que lleva a otra habitación."""

    side: str  # N (y=0), S (y=d), W (x=0), E (x=w)
    at: int  # casilla a lo largo de la pared
    z: float  # altura del suelo de la puerta
    to: str  # id de la habitación destino

    def outside_cell(self, w: int, d: int) -> tuple[int, int]:
        """Casilla exterior (fuera del mapa) que ocupa el hueco de la puerta."""
        return {
            "W": (-1, self.at),
            "E": (w, self.at),
            "N": (self.at, -1),
            "S": (self.at, d),
        }[self.side]

    def inside_cell(self, w: int, d: int) -> tuple[int, int]:
        """Casilla interior junto a la puerta (donde aparece quien entra)."""
        return {
            "W": (0, self.at),
            "E": (w - 1, self.at),
            "N": (self.at, 0),
            "S": (self.at, d - 1),
        }[self.side]


@dataclass
class StaticBlock:
    """Bloque fijo (columnas del mapa o bloques flotantes como techos)."""

    box: Box
    style: str


class Room:
    """Estado completo de una habitación."""

    def __init__(self, data: dict, skip_uids: frozenset[str] | set[str] = frozenset()) -> None:
        self.id: str = data["id"]
        self.name: str = data.get("name", self.id.upper())
        self.theme: str = data.get("theme", "teal")
        self.hint: str = data.get("hint", "")
        self.wall_h: float = float(data.get("wall_h", WALL_HEIGHT))
        rows: list[str] = data["map"]
        self.d = len(rows)
        self.w = len(rows[0])
        self.floor: list[list[str]] = []  # tipo de suelo por casilla: '.', '_' o '^'
        self.heights: list[list[float]] = []  # altura de la columna en cada casilla
        for row in rows:
            if len(row) != self.w:
                raise ValueError(f"{self.id}: filas de distinta longitud")
            ftypes, hs = [], []
            for ch in row:
                if ch.isdigit():
                    ftypes.append(".")
                    hs.append(int(ch) * 0.5)
                elif ch in "._^":
                    ftypes.append(ch)
                    hs.append(0.0)
                else:
                    raise ValueError(f"{self.id}: carácter de mapa desconocido {ch!r}")
            self.floor.append(ftypes)
            self.heights.append(hs)

        self.exits = [
            Exit(e["side"], int(e["at"]), float(e.get("z", 0.0)), e["to"])
            for e in data.get("exits", [])
        ]

        # --- Bloques estáticos ---
        self.blocks: list[StaticBlock] = []
        for y in range(self.d):
            for x in range(self.w):
                h = self.heights[y][x]
                if h > 0:
                    self.blocks.append(StaticBlock(Box(x, y, 0.0, 1.0, 1.0, h), "stone"))
        for b in data.get("blocks", []):
            box = Box(int(b["x"]), int(b["y"]), float(b["z"]), 1.0, 1.0, float(b["h"]))
            self.blocks.append(StaticBlock(box, b.get("style", "metal")))

        self._build_intervals()

        # --- Entidades ---
        self.entities: list[Body] = []
        for i, spec in enumerate(data.get("entities", [])):
            uid = f"{self.id}:{spec['type']}:{i}"
            if uid in skip_uids:
                continue
            self.entities.append(make_entity(spec, uid, self.cell_top))

        self.actors: list[Body] = []  # personajes presentes (los gestiona World)
        self.signals: dict[str, bool] = {}
        self.time = 0.0

    # ------------------------------------------------------------------
    # Geometría estática
    # ------------------------------------------------------------------
    def _build_intervals(self) -> None:
        """Precalcula los intervalos sólidos de cada casilla y de los huecos de puerta."""
        self._intervals: dict[tuple[int, int], list[tuple[float, float]]] = {}
        for y in range(self.d):
            for x in range(self.w):
                ivs: list[tuple[float, float]] = []
                if self.floor[y][x] != "_":
                    ivs.append((-1.0, self.heights[y][x]))
                self._intervals[(x, y)] = ivs
        for b in self.blocks:
            if b.box.z > 0 or self.floor[int(b.box.y)][int(b.box.x)] == "_":
                key = (int(b.box.x), int(b.box.y))
                self._intervals[key].append((b.box.z, b.box.max_z))
        self._door_intervals: dict[tuple[int, int], tuple[tuple[float, float], ...]] = {}
        for ex in self.exits:
            cell = ex.outside_cell(self.w, self.d)
            self._door_intervals[cell] = ((-100.0, ex.z), (ex.z + DOOR_CLEARANCE, 100.0))

    def intervals_at(self, cx: int, cy: int):
        """Intervalos verticales sólidos de una casilla (fuera del mapa todo es pared)."""
        if 0 <= cx < self.w and 0 <= cy < self.d:
            return self._intervals[(cx, cy)]
        return self._door_intervals.get((cx, cy), FULL)

    def in_bounds(self, cx: int, cy: int) -> bool:
        return 0 <= cx < self.w and 0 <= cy < self.d

    def cell_top(self, cx: int, cy: int) -> float:
        """Altura de la superficie sobre la que se apoyaría un objeto en esa casilla."""
        if not self.in_bounds(cx, cy):
            return 0.0
        return self.heights[cy][cx]

    def floor_type(self, cx: int, cy: int) -> str:
        if not self.in_bounds(cx, cy):
            return "_"
        return self.floor[cy][cx]

    def solid_bodies(self):
        """Entidades y personajes que bloquean el movimiento."""
        for e in self.entities:
            if e.is_solid():
                yield e
        for a in self.actors:
            if not a.removed:
                yield a

    # ------------------------------------------------------------------
    # Salidas
    # ------------------------------------------------------------------
    def exit_for(self, side: str, along: float) -> Exit | None:
        """Salida del lado ``side`` cuyo hueco contiene la coordenada ``along``."""
        for ex in self.exits:
            if ex.side == side and ex.at - EPS <= along <= ex.at + 1 + EPS:
                return ex
        return None

    def arrival(self, from_room: str, side: str) -> tuple[float, float, float, tuple[int, int]]:
        """Punto de llegada (centro x, centro y, z, orientación) al entrar desde ``from_room``.

        ``side`` es el lado de ESTA habitación por el que se entra.
        """
        for ex in self.exits:
            if ex.to == from_room and ex.side == side:
                inset = 0.55
                if side == "W":
                    return (inset, ex.at + 0.5, ex.z, (1, 0))
                if side == "E":
                    return (self.w - inset, ex.at + 0.5, ex.z, (-1, 0))
                if side == "N":
                    return (ex.at + 0.5, inset, ex.z, (0, 1))
                return (ex.at + 0.5, self.d - inset, ex.z, (0, -1))
        raise KeyError(f"{self.id}: no hay puerta {side} hacia {from_room}")

    # ------------------------------------------------------------------
    # Señales
    # ------------------------------------------------------------------
    def condition(self, cond: str, shards: int) -> bool:
        """Evalúa una condición: nombre de señal o ``shards:N`` (fragmentos mínimos)."""
        if cond.startswith("shards:"):
            return shards >= int(cond.split(":", 1)[1])
        return self.signals.get(cond, False)

    def _compute_signals(self) -> None:
        sig: dict[str, bool] = {}
        weights = [
            b
            for b in list(self.entities) + list(self.actors)
            if b.weighty and not b.removed and b.on_ground
        ]
        for e in self.entities:
            if isinstance(e, Plate):
                e.pressed = any(abs(b.z - e.z) < 0.08 and b.overlaps_xy(e) for b in weights)
                sig[e.signal] = sig.get(e.signal, False) or e.pressed
            elif isinstance(e, (Lever, Receptor)):
                sig[e.signal] = sig.get(e.signal, False) or e.on
        self.signals = sig

    # ------------------------------------------------------------------
    # Simulación
    # ------------------------------------------------------------------
    def update_platforms(self, dt: float) -> None:
        """Mueve las plataformas y arrastra a los cuerpos que van encima."""
        for p in self.entities:
            if not isinstance(p, Platform):
                continue
            if p.wait_t > 0:
                p.wait_t -= dt
                continue
            nxt = p.index + p.step
            tx, ty, tz = p.path[nxt]
            dx, dy, dz = tx - p.x, ty - p.y, tz - p.z
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            stepd = p.speed * dt
            if dist <= stepd:
                mx, my, mz = dx, dy, dz
                p.index = nxt
                if p.index in (0, len(p.path) - 1):
                    p.step = -p.step
                p.wait_t = p.wait
            else:
                mx, my, mz = dx / dist * stepd, dy / dist * stepd, dz / dist * stepd
            riders = [
                b
                for b in list(self.entities) + list(self.actors)
                if b is not p and b.ground is p and b.on_ground
            ]
            p.x += mx
            p.y += my
            p.z += mz
            for r in riders:
                if mz:
                    r.z = p.max_z
                physics.move_horizontal(self, r, "x", mx, False)
                physics.move_horizontal(self, r, "y", my, False)

    def update_devices(self, dt: float, shards: int, events: list) -> None:
        """Simula todo lo que no es un personaje controlado."""
        self.time += dt
        for e in list(self.entities):
            if e.removed:
                continue
            if isinstance(e, Zapper):
                e.update_state(self.time)
            elif isinstance(e, Receptor) and e.timer > 0 and e.on:
                e.remaining -= dt
                if e.remaining <= 0:
                    e.on = False
                    events.append(("sound", "switch_off"))
            elif isinstance(e, Crate):
                physics.step_body(self, e, dt, can_step=False)
                if e.z < DEATH_Z:
                    self._respawn_crate(e)
            elif isinstance(e, Enemy):
                self._update_enemy(e, dt, events)
            elif isinstance(e, Pulse):
                self._update_pulse(e, dt, events)
        self.entities = [e for e in self.entities if not e.removed]
        self._compute_signals()
        self._update_gates(dt, shards, events)

    def _respawn_crate(self, crate: Crate) -> None:
        """Una caja caída al vacío se pierde; la habitación puede reiniciarse con R."""
        crate.removed = True

    def _update_enemy(self, e: Enemy, dt: float, events: list) -> None:
        if e.frozen > 0:
            e.frozen -= dt
            e.vx = e.vy = 0.0
            if e.frozen <= 0:
                events.append(("sound", "unfreeze"))
        elif e.ai == "patrol" and len(e.path) > 1:
            tx, ty = e.path[e.target]
            dx, dy = tx - e.x, ty - e.y
            dist = math.hypot(dx, dy)
            if dist < 0.05:
                self._advance_patrol(e)
                e.vx = e.vy = 0.0
            else:
                sp = min(e.speed, dist / dt)
                e.vx, e.vy = dx / dist * sp, dy / dist * sp
        elif e.ai == "chaser":
            target = None
            best = 6.0
            for a in self.actors:
                dist = math.hypot(a.cx - e.cx, a.cy - e.cy)
                if dist < best and abs(a.z - e.z) < 1.2:
                    target, best = a, dist
            if target is not None and best > 0.05:
                e.vx = (target.cx - e.cx) / best * e.speed
                e.vy = (target.cy - e.cy) / best * e.speed
            else:
                e.vx = e.vy = 0.0
        blocked_x = e.vx and physics.move_horizontal(self, e, "x", e.vx * dt, False)
        blocked_y = e.vy and physics.move_horizontal(self, e, "y", e.vy * dt, False)
        if (blocked_x or blocked_y) and e.ai == "patrol" and e.frozen <= 0:
            # Un obstáculo hace que la patrulla dé media vuelta.
            e.step = -e.step
            self._advance_patrol(e)
        e.vz = max(e.vz - 32.0 * dt, -18.0)
        physics.move_vertical(self, e, e.vz * dt)
        if e.z < DEATH_Z:
            e.removed = True

    @staticmethod
    def _advance_patrol(e: Enemy) -> None:
        n = len(e.path)
        if n < 2:
            return
        if e.loop:
            e.target = (e.target + e.step) % n
            return
        nxt = e.target + e.step
        if nxt < 0 or nxt >= n:
            e.step = -e.step
            nxt = e.target + e.step
        e.target = nxt

    def _update_pulse(self, p: Pulse, dt: float, events: list) -> None:
        step = PULSE_SPEED * dt
        p.x += p.direction[0] * step
        p.y += p.direction[1] * step
        p.traveled += step
        if p.traveled > PULSE_RANGE:
            p.removed = True
            return
        for e in self.entities:
            if e is p or e.removed or not e.is_solid() or not p.overlaps(e):
                continue
            if isinstance(e, Enemy):
                e.freeze()
                events.append(("sound", "freeze"))
            elif isinstance(e, Receptor):
                e.hit()
                events.append(("sound", "switch"))
            else:
                events.append(("sound", "fizz"))
            p.removed = True
            return
        cx0, cy0 = math.floor(p.x), math.floor(p.y)
        for cx in (cx0, math.floor(p.max_x - EPS)):
            for cy in (cy0, math.floor(p.max_y - EPS)):
                for z0, z1 in self.intervals_at(cx, cy):
                    if z0 < p.max_z - EPS and p.z < z1 - EPS:
                        p.removed = True
                        events.append(("sound", "fizz"))
                        return

    def _update_gates(self, dt: float, shards: int, events: list) -> None:
        movers = [b for b in list(self.entities) + list(self.actors) if b.dynamic and not b.removed]
        for g in self.entities:
            if not isinstance(g, Gate):
                continue
            sat = all(self.condition(c, shards) for c in g.requires)
            want_open = sat if g.mode == "open" else not sat
            if g.latch and g.opened_once:
                want_open = True
            if want_open and g.mode == "open" and sat:
                g.opened_once = True
            target = 0.0 if want_open else g.full_h
            was_moving = g.moving
            if g.h > target:
                g.h = max(target, g.h - GATE_SPEED * dt)
                g.moving = True
            elif g.h < target:
                new_h = min(target, g.h + GATE_SPEED * dt)
                probe = Box(g.x, g.y, g.z, g.w, g.d, new_h)
                if not any(probe.overlaps(b) for b in movers):
                    g.h = new_h
                g.moving = True
            else:
                g.moving = False
            if g.moving and not was_moving:
                events.append(("sound", "gate"))
