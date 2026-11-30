"""Geometría básica: cajas 3D alineadas con los ejes (AABB).

Todo objeto físico del juego es una caja definida por su esquina mínima
(x, y, z) y sus dimensiones (w = ancho en x, d = fondo en y, h = alto en z).
"""

from __future__ import annotations

EPS = 1e-4  # tolerancia numérica para evitar falsos solapamientos al tocarse


class Box:
    """Caja alineada con los ejes. Es la base de todos los cuerpos del juego."""

    __slots__ = ("x", "y", "z", "w", "d", "h")

    def __init__(self, x: float, y: float, z: float, w: float, d: float, h: float) -> None:
        self.x = x
        self.y = y
        self.z = z
        self.w = w
        self.d = d
        self.h = h

    # --- Límites de la caja ---
    @property
    def max_x(self) -> float:
        return self.x + self.w

    @property
    def max_y(self) -> float:
        return self.y + self.d

    @property
    def max_z(self) -> float:
        return self.z + self.h

    @property
    def cx(self) -> float:
        """Centro en x."""
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        """Centro en y."""
        return self.y + self.d / 2

    def lo(self, axis: str) -> float:
        """Coordenada mínima en el eje indicado ('x', 'y' o 'z')."""
        return getattr(self, axis)

    def hi(self, axis: str) -> float:
        """Coordenada máxima en el eje indicado."""
        return getattr(self, axis) + self.size(axis)

    def size(self, axis: str) -> float:
        """Dimensión de la caja en el eje indicado."""
        return {"x": self.w, "y": self.d, "z": self.h}[axis]

    def as_tuple(self) -> tuple[float, float, float, float, float, float]:
        return (self.x, self.y, self.z, self.w, self.d, self.h)

    def overlaps(self, other: Box) -> bool:
        """True si las dos cajas se solapan de verdad (tocarse no cuenta)."""
        return overlap_values(self.x, self.y, self.z, self.w, self.d, self.h, other)

    def overlaps_xy(self, other: Box, margin: float = 0.0) -> bool:
        """Solapamiento solo en planta (ignora la altura). ``margin`` amplía la caja."""
        return (
            self.x - margin < other.x + other.w - EPS
            and other.x < self.x + self.w + margin - EPS
            and self.y - margin < other.y + other.d - EPS
            and other.y < self.y + self.d + margin - EPS
        )

    def __repr__(self) -> str:
        return f"Box({self.x:.2f},{self.y:.2f},{self.z:.2f},{self.w:.2f},{self.d:.2f},{self.h:.2f})"


def overlap_values(x: float, y: float, z: float, w: float, d: float, h: float, other: Box) -> bool:
    """Comprueba el solapamiento de una caja dada por valores con otra caja."""
    return (
        x < other.x + other.w - EPS
        and other.x < x + w - EPS
        and y < other.y + other.d - EPS
        and other.y < y + d - EPS
        and z < other.z + other.h - EPS
        and other.z < z + h - EPS
    )
