"""Efectos de sonido retro generados por programa (onda cuadrada y ruido).

No se usan archivos de audio. Si no hay dispositivo de sonido, el juego sigue
funcionando en silencio.
"""

from __future__ import annotations

import contextlib
import math
import random
from array import array

import pygame

RATE = 22050

# Cada sonido es una lista de tramos: (frecuencia inicial, frecuencia final, duración, tipo).
# tipo: "sq" = onda cuadrada, "noise" = ruido.
SOUNDS: dict[str, list[tuple[float, float, float, str]]] = {
    "jump": [(260, 620, 0.11, "sq")],
    "pick": [(500, 500, 0.04, "sq"), (750, 750, 0.06, "sq")],
    "drop": [(500, 300, 0.08, "sq")],
    "switch": [(900, 900, 0.03, "sq"), (600, 600, 0.04, "sq")],
    "switch_off": [(600, 300, 0.08, "sq")],
    "gate": [(110, 90, 0.18, "sq")],
    "pulse": [(1400, 300, 0.14, "sq")],
    "freeze": [(1800, 1200, 0.05, "sq"), (1200, 1800, 0.05, "sq"), (1800, 900, 0.08, "sq")],
    "unfreeze": [(300, 500, 0.08, "sq")],
    "fizz": [(0, 0, 0.06, "noise")],
    "shard": [(660, 660, 0.06, "sq"), (880, 880, 0.06, "sq"), (1320, 1320, 0.12, "sq")],
    "life": [
        (523, 523, 0.07, "sq"),
        (659, 659, 0.07, "sq"),
        (784, 784, 0.07, "sq"),
        (1046, 1046, 0.14, "sq"),
    ],
    "death": [(0, 0, 0.12, "noise"), (500, 80, 0.5, "sq")],
    "combine": [(330, 330, 0.05, "sq"), (440, 440, 0.05, "sq"), (660, 660, 0.1, "sq")],
    "separate": [(660, 660, 0.05, "sq"), (440, 440, 0.05, "sq"), (330, 330, 0.1, "sq")],
    "switch_char": [(700, 900, 0.06, "sq")],
    "error": [(150, 150, 0.12, "sq")],
    "reset": [(800, 200, 0.2, "sq")],
    "reunion": [
        (392, 392, 0.1, "sq"),
        (523, 523, 0.1, "sq"),
        (659, 659, 0.1, "sq"),
        (784, 784, 0.25, "sq"),
    ],
    "menu_move": [(880, 880, 0.025, "sq")],
    "menu_select": [(660, 990, 0.07, "sq")],
    "room": [(440, 520, 0.05, "sq")],
    "save": [(990, 990, 0.04, "sq"), (1320, 1320, 0.05, "sq")],
    "victory": [
        (523, 523, 0.12, "sq"),
        (659, 659, 0.12, "sq"),
        (784, 784, 0.12, "sq"),
        (1046, 1046, 0.12, "sq"),
        (784, 784, 0.12, "sq"),
        (1046, 1046, 0.4, "sq"),
    ],
}


def synth(parts: list[tuple[float, float, float, str]], volume: float = 0.25) -> array:
    """Genera las muestras (16 bits, mono) de una secuencia de tramos."""
    rng = random.Random(7)
    out = array("h")
    amp = int(32767 * volume)
    phase = 0.0
    last = 1.0
    for f0, f1, dur, kind in parts:
        n = int(RATE * dur)
        for i in range(n):
            k = i / max(1, n - 1)
            env = min(1.0, (1 - k) * 4) * min(1.0, i / 40 + 0.05)  # ataque y caída rápidos
            if kind == "noise":
                if i % 3 == 0:
                    last = rng.choice((-1.0, 1.0))
                v = last
            else:
                f = f0 + (f1 - f0) * k
                phase += f / RATE
                v = 1.0 if (phase % 1.0) < 0.5 else -1.0
            out.append(int(max(-1.0, min(1.0, v)) * amp * env))
    return out


class Audio:
    """Reproduce los efectos. Todos los métodos son seguros aunque no haya sonido."""

    def __init__(self, enabled: bool = True, volume: int = 7) -> None:
        self.enabled = enabled
        self.volume = volume
        self.ok = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
            self.ok = pygame.mixer.get_init() is not None
        except pygame.error:
            self.ok = False
        if self.ok:
            for name, parts in SOUNDS.items():
                with contextlib.suppress(pygame.error):
                    self.sounds[name] = pygame.mixer.Sound(buffer=synth(parts).tobytes())
            self.set_volume(volume)

    def set_volume(self, volume: int) -> None:
        self.volume = max(0, min(10, volume))
        for s in self.sounds.values():
            s.set_volume(self.volume / 10)

    def play(self, name: str) -> None:
        if not (self.ok and self.enabled):
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()


def tone_length(name: str) -> float:
    """Duración total de un efecto (para tests y depuración)."""
    return math.fsum(p[2] for p in SOUNDS[name])
