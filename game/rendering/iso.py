"""Proyección isométrica 2:1.

    pantalla_x = ox + (x - y) * 16
    pantalla_y = oy + (x + y) * 8 - z * 16

El eje x del mundo baja hacia la derecha en pantalla, el eje y baja hacia la
izquierda y z sube. La esquina (0, 0) de la habitación queda arriba del todo.
"""

from __future__ import annotations

from game.config import LOGICAL_W, PLAY_H, TILE_H, TILE_W, Z_PX

HALF_W = TILE_W // 2  # 16
HALF_H = TILE_H // 2  # 8


def room_origin(w: int, d: int, wall_h: float) -> tuple[int, int]:
    """Origen de pantalla de la esquina (0, 0, 0) para centrar la habitación.

    Se redondea a múltiplos de 4 para que las tramas del modo mono encajen
    entre baldosas vecinas.
    """
    ox = LOGICAL_W // 2 - (w - d) * HALF_H
    total_h = (w + d) * HALF_H + wall_h * Z_PX + 10
    top = (PLAY_H - total_h) // 2
    oy = int(top + wall_h * Z_PX + 6)
    return (ox // 4) * 4, (oy // 4) * 4


def project(ox: float, oy: float, x: float, y: float, z: float) -> tuple[float, float]:
    """Proyecta un punto del mundo a coordenadas de pantalla (sin redondear)."""
    return ox + (x - y) * HALF_W, oy + (x + y) * HALF_H - z * Z_PX


def box_blit_pos(ox: float, oy: float, x, y, z, d, h) -> tuple[int, int]:
    """Esquina superior izquierda donde pegar la imagen de una caja."""
    return round(ox + (x - y - d) * HALF_W), round(oy + (x + y) * HALF_H - (z + h) * Z_PX)


def box_screen_rect(ox, oy, x0, y0, z0, x1, y1, z1) -> tuple[int, int, int, int]:
    """Rectángulo de pantalla (x, y, ancho, alto) que cubre la proyección de una caja."""
    left = ox + (x0 - y1) * HALF_W
    right = ox + (x1 - y0) * HALF_W
    top = oy + (x0 + y0) * HALF_H - z1 * Z_PX
    bottom = oy + (x1 + y1) * HALF_H - z0 * Z_PX
    return int(left), int(top), int(right - left) + 1, int(bottom - top) + 1
