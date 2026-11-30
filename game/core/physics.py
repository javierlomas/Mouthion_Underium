"""Movimiento con colisiones.

La geometría estática de una habitación se guarda por casillas: cada casilla
tiene una lista de intervalos verticales sólidos (z0, z1). Así comprobar si una
caja choca con el escenario solo exige mirar las 1-4 casillas que pisa.

Los cuerpos se mueven eje a eje (x, luego y, luego z). Si al moverse en un eje
aparecen solapamientos, se recoloca la caja pegada al obstáculo. Es el método
clásico de los juegos de plataformas: sencillo, estable y preciso.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from game.config import GRAVITY, MAX_FALL, STEP_HEIGHT
from game.core.geometry import EPS, Box, overlap_values

if TYPE_CHECKING:
    from game.core.entities import Body
    from game.core.room import Room


def _cell_range(lo: float, size: float) -> range:
    """Casillas enteras que ocupa un intervalo [lo, lo + size)."""
    return range(math.floor(lo + EPS), math.floor(lo + size - EPS) + 1)


def hits_at(room: Room, body: Box, ignore: tuple = ()) -> list[Box]:
    """Lista de cajas sólidas (estáticas o entidades) que solapan con ``body``."""
    out: list[Box] = []
    top = body.z + body.h
    for cx in _cell_range(body.x, body.w):
        for cy in _cell_range(body.y, body.d):
            for z0, z1 in room.intervals_at(cx, cy):
                if z0 < top - EPS and body.z < z1 - EPS:
                    out.append(Box(cx, cy, z0, 1.0, 1.0, z1 - z0))
    for other in room.solid_bodies():
        if other is body or other in ignore:
            continue
        if body.overlaps(other):
            out.append(other)
    return out


def is_free(room: Room, body: Box, ignore: tuple = ()) -> bool:
    """True si la caja no choca con nada."""
    return not hits_at(room, body, ignore)


def _overlaps_with(body: Box, axis: str, value: float, other: Box) -> bool:
    """¿Solaparía ``body`` con ``other`` si su coordenada ``axis`` valiera ``value``?"""
    x = value if axis == "x" else body.x
    y = value if axis == "y" else body.y
    z = value if axis == "z" else body.z
    return overlap_values(x, y, z, body.w, body.d, body.h, other)


def move_horizontal(
    room: Room, body: Body, axis: str, delta: float, can_step: bool = True, ignore: tuple = ()
) -> bool:
    """Mueve ``body`` en el eje horizontal ``axis``. Devuelve True si chocó.

    Si el obstáculo es un escalón pequeño (<= STEP_HEIGHT) y el cuerpo está en
    el suelo, lo sube automáticamente en lugar de detenerse.
    """
    if delta == 0.0:
        return False
    old = getattr(body, axis)
    setattr(body, axis, old + delta)
    # Se ignoran los solapamientos que ya existían antes de moverse: así un
    # cuerpo que haya quedado incrustado nunca se queda atascado.
    hits = [h for h in hits_at(room, body, ignore) if not _overlaps_with(body, axis, old, h)]
    if not hits:
        return False
    if can_step and body.on_ground:
        top = max(h.z + h.h for h in hits)
        if 0.0 < top - body.z <= STEP_HEIGHT:
            old_z = body.z
            body.z = top
            if is_free(room, body, ignore):
                return False
            body.z = old_z
    size = body.size(axis)
    if delta > 0:
        new = min(h.lo(axis) for h in hits) - size
        new = max(new, old)
    else:
        new = max(h.hi(axis) for h in hits)
        new = min(new, old)
    setattr(body, axis, new)
    return True


def move_vertical(room: Room, body: Body, delta: float, ignore: tuple = ()) -> None:
    """Mueve ``body`` en z, detecta el aterrizaje y los golpes contra el techo."""
    old = body.z
    body.z = old + delta
    hits = [h for h in hits_at(room, body, ignore) if not _overlaps_with(body, "z", old, h)]
    body.on_ground = False
    if not hits:
        body.ground = None
        return
    if delta <= 0:
        support = max(hits, key=lambda h: h.z + h.h)
        body.z = max(support.z + support.h, body.z)
        body.vz = 0.0
        body.on_ground = True
        body.ground = support if hasattr(support, "kind") else None
    else:
        body.z = min(h.z for h in hits) - body.h
        body.vz = 0.0


def step_body(room: Room, body: Body, dt: float, can_step: bool = True, ignore: tuple = ()) -> None:
    """Un paso completo de física: horizontal (x, y) con colisiones y gravedad."""
    if body.vx and move_horizontal(room, body, "x", body.vx * dt, can_step, ignore):
        body.vx = 0.0
    if body.vy and move_horizontal(room, body, "y", body.vy * dt, can_step, ignore):
        body.vy = 0.0
    body.vz = max(body.vz - GRAVITY * dt, -MAX_FALL)
    move_vertical(room, body, body.vz * dt, ignore)


def support_height(room: Room, body: Box) -> float | None:
    """Altura de la superficie más alta que hay bajo el cuerpo (para su sombra).

    Devuelve None si debajo solo hay vacío.
    """
    probe = Box(body.x, body.y, -50.0, body.w, body.d, body.z + 50.0 + EPS)
    best: float | None = None
    for h in hits_at(room, probe, ignore=(body,)):
        top = h.z + h.h
        if top <= body.z + 0.01 and (best is None or top > best):
            best = top
    return best
