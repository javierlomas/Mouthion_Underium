"""Sprites originales definidos como matrices de roles y generadores procedurales.

Este módulo solo produce "rejillas de roles" (listas de cadenas). No conoce
colores: ``assets.py`` las colorea según el modo gráfico. Así un mismo dibujo
sirve para PCW MONO y para ENHANCED COLOUR.

Roles: ``.`` transparente, ``K`` contorno, ``D`` oscuro, ``M`` medio,
``L`` claro, ``W`` brillo, ``A`` acento 1, ``B`` acento 2 / surcos.
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Personajes (diseños originales)
# ---------------------------------------------------------------------------
# Orbit: droide esférico flotante con antena y un gran ojo-lente.
ORBIT_FRONT = [
    "........K.......",
    ".......KWK......",
    "........K.......",
    "........K.......",
    ".....KKKKKK.....",
    "...KKWWLLLLKK...",
    "..KWWLLLLLLMMK..",
    "..KWLKKKLLLLMK..",
    ".KLLKAAAKLLLLMK.",
    ".KLLKAWAKLLLLMK.",
    ".KLLKAAAKLLLMMK.",
    ".KLLLKKKLLLLMDK.",
    "..KLLLLLLLLMDK..",
    "..KMLLLLLLMMDK..",
    "...KKMMMMMDDK...",
    ".....KKKKKK.....",
    "....KBBBBBBK....",
    "...KBBKKKKBBK...",
    "....KK....KK....",
]

ORBIT_BACK = [
    "........K.......",
    ".......KWK......",
    "........K.......",
    "........K.......",
    ".....KKKKKK.....",
    "...KKWWLLLLKK...",
    "..KWWLLLLLLMMK..",
    "..KWLLLLLLLLMK..",
    ".KLLLLLLLLLLMMK.",
    ".KLLLKDKDKDLMMK.",
    ".KLLLLLLLLLLMMK.",
    ".KLLLLLLLLLMMDK.",
    "..KLLLLLLLLMDK..",
    "..KMLLLLLLMMDK..",
    "...KKMMMMMDDK...",
    ".....KKKKKK.....",
    "....KBBBBBBK....",
    "...KBBKKKKBBK...",
    "....KK....KK....",
]

# Tread: droide bajo con orugas y una visera sensora; arriba es plano.
_TREAD_TRACKS = [
    ".KKKKKKKKKKKKKKKKKK.",
    "KDDBDDBDDBDDBDDBDDDK",
    "KBKKKKKKKKKKKKKKKKBK",
    "KDKMKMKMKMKMKMKMKKDK",
    "KBKKKKKKKKKKKKKKKKBK",
    ".KDDBDDBDDBDDBDDBDK.",
    "..KKKKKKKKKKKKKKKK..",
]

TREAD_FRONT = [
    "....KKKKKKKKKKKK....",
    "...KLLLLLLLLLLLLK...",
    "..KLWWLLLLLLLLLLMK..",
    "..KLKKKKKLLLLLLLMK..",
    "..KKAWAAKLLLLLLMMK..",
    "..KLKKKKKLLLLLLMMK..",
    "..KMMMMMMMMMMMMMDK..",
    *_TREAD_TRACKS,
]

TREAD_BACK = [
    "....KKKKKKKKKKKK....",
    "...KLLLLLLLLLLLLK...",
    "..KLWWLLLLLLLLLLMK..",
    "..KLLLLLLLLKDKDLMK..",
    "..KLLLLLLLLKDKDMMK..",
    "..KLLLLLLLLLLLLMMK..",
    "..KMMMMMMMMMMMMMDK..",
    *_TREAD_TRACKS,
]

# Centinela: erizo mecánico con un único ojo (patrulla).
SENTRY = [
    "...K...KK...K...",
    "....K.KMMK.K....",
    ".....KMLLMK.....",
    "..KKKMLLLLMKKK..",
    ".K.KMLLLLLLMK.K.",
    "..KMLLKKKKLLMK..",
    "KKMLLKAAAAKLLMKK",
    "..KMLKAWWAKLMDK.",
    "..KMLKAAAAKLMDK.",
    "KKMMLLKKKKLLMDKK",
    "..KMMLLLLLLMMDK.",
    ".K.KMMMMMMMDDK.K",
    "..KKKMMMMMDDKKK.",
    ".....KMDDDK.....",
    "....K.KKKK.K....",
    "...K...KK...K...",
]

# Ácaro: pequeño robot rastreador que persigue a los protagonistas.
MITE = [
    "...KKKKKK...",
    "..KMLLLLMK..",
    ".KMLWKKWLMK.",
    ".KMLLLLLLMK.",
    "KKMMMMMMMMKK",
    "K.KDDDDDDK.K",
    ".K.KK..KK.K.",
    "K..........K",
]
MITE_2 = MITE[:6] + ["K..KK..KK..K", ".K........K."]

SHARD = [
    "....KK....",
    "...KWLK...",
    "...KWLK...",
    "..KWLLMK..",
    "..KWLLMK..",
    ".KWLLLMDK.",
    ".KWLLLMDK.",
    "KWLLLLMMDK",
    ".KLLLLMDK.",
    ".KLLLMMDK.",
    "..KLLMDK..",
    "..KLMMDK..",
    "...KMDK...",
    "....KK....",
]

BATTERY = [
    "...KKKK...",
    "...KWWK...",
    ".KKKKKKKK.",
    ".KLLLLLMK.",
    ".KLLLAAMK.",
    ".KLLAALMK.",
    ".KLAAAAMK.",
    ".KLLAALMK.",
    ".KLAALMMK.",
    ".KMMMMMDK.",
    ".KBBBBBDK.",
    ".KKKKKKKK.",
]

LEVER_HANDLE = [
    "KK.....",
    "KWK....",
    ".KLK...",
    "..KMK..",
    "...KMK.",
    "....KK.",
]

PULSE = [
    "..KK..",
    ".KWLK.",
    "KWWLLK",
    "KWLLMK",
    ".KLMK.",
    "..KK..",
]

CORE_CRYSTAL = [
    "......KK......",
    ".....KWLK.....",
    "....KWLLMK....",
    "...KWLLLLMK...",
    "..KWLLAALLMK..",
    ".KWLLAWWALLMK.",
    "KWLLLAWWALLLMK",
    "KLLLLLAALLLLMK",
    ".KLLLLLLLLLMK.",
    "..KLLLLLLLMK..",
    "...KLLLLLMK...",
    "....KLLLMK....",
    ".....KLMK.....",
    "......KK......",
]


def flip(grid: list[str]) -> list[str]:
    """Espejo horizontal de una rejilla."""
    return [row[::-1] for row in grid]


def tread_frame(grid: list[str], frame: int) -> list[str]:
    """Animación de orugas: en el fotograma impar se intercambian B y D en las orugas."""
    if frame % 2 == 0:
        return grid
    top = len(grid) - len(_TREAD_TRACKS)
    swapped = [r.translate(str.maketrans("BD", "DB")) for r in grid[top:]]
    return grid[:top] + swapped


# ---------------------------------------------------------------------------
# Cajas isométricas procedurales
# ---------------------------------------------------------------------------
def box_size(w: float, d: float, h: float) -> tuple[int, int]:
    """Tamaño en píxeles de la imagen de una caja de w x d x h casillas."""
    return round((w + d) * 16), round((w + d) * 8 + h * 16)


def _frac(v: float) -> float:
    return v - math.floor(v)


def _face_role(style: str, face: int, a: float, b: float, w: float, d: float, h: float) -> str:
    """Rol de un píxel interior según el estilo, la cara y sus coordenadas locales.

    face 1 = arriba (a=x, b=y); face 2 = cara +y (a=x, b=z); face 3 = cara +x (a=y, b=z).
    """
    base = {1: "L", 2: "M", 3: "D"}[face]
    if style == "stone":
        if face == 1:
            return "M" if _frac(a) < 0.06 or _frac(b) < 0.06 else base
        row = math.floor(b * 2)
        if _frac(b * 2) < 0.1:
            return "B"
        if _frac(a * 2 + (0.5 if row % 2 else 0.0)) < 0.06:
            return "B"
        return base
    if style == "metal":
        if face == 1:
            near = min(a, w - a) < 0.14 and min(b, d - b) < 0.14
            return "W" if near else base
        return "B" if _frac(a * 2) < 0.06 or b > h - 0.08 else base
    if style == "crate":
        if face == 1:
            ln, ld = a, b
            lw, ldd = w, d
        else:
            ln, ld = a, b
            lw, ldd = (w if face == 2 else d), h
        if ln < 0.08 or ln > lw - 0.08 or ld < 0.08 or ld > ldd - 0.08:
            return "D" if face != 3 else "B"
        diag = abs(ln / lw - ld / ldd) < 0.09 or abs(ln / lw - (1 - ld / ldd)) < 0.09
        return "B" if diag else base
    if style == "bars":
        if face == 1:
            return base
        if b > h - 0.12 or b < 0.08 or abs(b - h / 2) < 0.05:
            return base
        return base if _frac(a * 4) < 0.45 else "."
    if style == "block":
        if face == 1:
            edge = min(a, w - a, b, d - b) < 0.1
            return "A" if edge else base
        return "A" if _frac(a * 2 + b * 2) < 0.3 else base
    if style == "bridge":
        if face == 1:
            return "B" if _frac(a * 4) < 0.12 else base
        return base
    if style == "platform":
        if face == 1:
            edge = min(a, w - a, b, d - b) < 0.12
            if edge:
                return "A" if _frac((a + b) * 3) < 0.5 else "K"
            return base
        return "D"
    if style == "wall":
        if face == 1:
            return "W"
        if b > h - 0.12:
            return "L"
        return "B" if _frac(a) < 0.04 or _frac(b * 2) < 0.03 else base
    if style == "floor0" or style == "floor1":
        if face == 1:
            if _frac(a) < 0.04 or _frac(b) < 0.04:
                return "D"
            return "L" if style == "floor0" else "M"
        return "D" if face == 3 else "M"
    if style == "door":
        if face == 1:
            return "W"
        return "B" if _frac(b * 4) < 0.15 else "L"
    if style in ("receptor0", "receptor1"):
        if face == 1:
            return "W" if math.hypot(a - w / 2, b - d / 2) < 0.18 else base
        span = w if face == 2 else d
        r = math.hypot(a - span / 2, (b - h / 2) * 1.2)
        if r < 0.26:
            if r > 0.2:
                return "K"
            return "B" if style == "receptor1" else "A"
        return "B" if _frac(b * 4) < 0.08 and style == "receptor1" else base
    return base


def box_grid(w: float, d: float, h: float, style: str = "stone") -> list[str]:
    """Rejilla de roles de una caja isométrica con tres caras visibles.

    Cada píxel se proyecta "al revés" sobre la caja para saber a qué cara
    pertenece; después se marcan los contornos comparando con los vecinos.
    """
    pw, ph = box_size(w, d, h)
    faces = [[0] * pw for _ in range(ph)]
    coords: list[list[tuple[float, float]]] = [[(0.0, 0.0)] * pw for _ in range(ph)]
    for v in range(ph):
        for u in range(pw):
            uu, vv = u + 0.5, v + 0.5
            # Cara superior (z = h).
            p = (uu - d * 16) / 16
            q = vv / 8
            x, y = (p + q) / 2, (q - p) / 2
            if 0 <= x <= w and 0 <= y <= d:
                faces[v][u] = 1
                coords[v][u] = (x, y)
                continue
            # Cara +y (plano y = d).
            x = uu / 16
            if 0 <= x <= w:
                z = h - (vv - (x + d) * 8) / 16
                if 0 <= z <= h:
                    faces[v][u] = 2
                    coords[v][u] = (x, z)
                    continue
            # Cara +x (plano x = w).
            y = w + d - uu / 16
            if 0 <= y <= d:
                z = h - (vv - (w + y) * 8) / 16
                if 0 <= z <= h:
                    faces[v][u] = 3
                    coords[v][u] = (y, z)
    # Roles interiores.
    roles = [["."] * pw for _ in range(ph)]
    for v in range(ph):
        for u in range(pw):
            f = faces[v][u]
            if f:
                a, b = coords[v][u]
                roles[v][u] = _face_role(style, f, a, b, w, d, h)
    # Contornos: silueta en K; borde de la tapa en W; arista entre caras laterales en D.
    out = [["."] * pw for _ in range(ph)]
    for v in range(ph):
        for u in range(pw):
            r = roles[v][u]
            if r == ".":
                continue
            f = faces[v][u]
            silhouette = False
            seam = False
            for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nu, nv = u + du, v + dv
                if not (0 <= nu < pw and 0 <= nv < ph) or roles[nv][nu] == ".":
                    silhouette = True
                elif faces[nv][nu] != f:
                    seam = True
            if silhouette:
                out[v][u] = "K"
            elif seam and f == 1:
                out[v][u] = "W"
            elif seam:
                out[v][u] = "D" if style not in ("bars",) else r
            else:
                out[v][u] = r
    return ["".join(row) for row in out]


def diamond_grid(w: float, d: float, painter) -> list[str]:
    """Rejilla plana (rombo) de w x d casillas. ``painter(x, y)`` devuelve el rol."""
    pw, ph = round((w + d) * 16), max(1, round((w + d) * 8))
    rows = []
    for v in range(ph):
        row = []
        for u in range(pw):
            p = (u + 0.5 - d * 16) / 16
            q = (v + 0.5) / 8
            x, y = (p + q) / 2, (q - p) / 2
            row.append(painter(x, y) if 0 <= x <= w and 0 <= y <= d else ".")
        rows.append("".join(row))
    return rows


def plate_grid(pressed: bool) -> list[str]:
    """Placa de presión: anillo con piloto central (A apagado, B pulsado)."""

    def paint(x: float, y: float) -> str:
        e = min(x, 0.8 - x, y, 0.8 - y)
        if e < 0.06:
            return "K"
        if e < 0.16:
            return "D" if pressed else "L"
        r = math.hypot(x - 0.4, y - 0.4)
        if r < 0.16:
            return "B" if pressed else "A"
        return "M" if pressed else "W"

    return diamond_grid(0.8, 0.8, paint)


def zapper_grid(state: str) -> list[str]:
    """Baldosa eléctrica: ``off``, ``warn`` o ``on`` (con rayos en zigzag)."""

    def paint(x: float, y: float) -> str:
        e = min(x, 1 - x, y, 1 - y)
        if e < 0.05:
            return "K"
        if state == "off":
            return "D" if _frac(x * 4) < 0.1 or _frac(y * 4) < 0.1 else "."
        if state == "warn":
            return "M" if _frac(x * 4) < 0.15 or _frac(y * 4) < 0.15 else "."
        zig = abs(_frac(x * 3) - 0.5) * 0.5
        if abs(_frac(y * 3) - zig - 0.25) < 0.08:
            return "W"
        return "L" if _frac((x + y) * 5) < 0.5 else "A"

    return diamond_grid(1.0, 1.0, paint)


def spikes_grid() -> list[str]:
    """Cuatro pinchos en una casilla (se dibujan sobre la baldosa del suelo)."""
    w, h = 32, 22
    grid = [["."] * w for _ in range(h)]
    # Centros de los pinchos en coordenadas de la casilla (2x2).
    for sx, sy in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
        cu = round(16 + (sx - sy) * 16)
        cv = round((sx + sy) * 8) + 6
        for k in range(7):
            half = k // 2
            for du in range(-half, half + 1):
                u, v = cu + du, cv - 6 + k
                if 0 <= u < w and 0 <= v < h:
                    edge = abs(du) == half
                    grid[v][u] = "K" if edge and k > 0 else ("W" if du < 0 else "L")
    return ["".join(r) for r in grid]


def shadow_grid(width_px: int) -> list[str]:
    """Elipse de sombra del ancho indicado (mitad de alto)."""
    w = max(4, width_px)
    h = max(2, w // 2)
    rows = []
    for v in range(h):
        row = []
        for u in range(w):
            nx = (u + 0.5 - w / 2) / (w / 2)
            ny = (v + 0.5 - h / 2) / (h / 2)
            row.append("K" if nx * nx + ny * ny <= 1.0 else ".")
        rows.append("".join(row))
    return rows
