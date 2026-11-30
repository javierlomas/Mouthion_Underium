"""Persistencia: opciones del jugador y partida guardada (JSON).

Los archivos se guardan en la carpeta del usuario (``~/.MouthionUnderium``)
o en la indicada por la variable de entorno ``MOUTHION_HOME`` (útil en tests).
"""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from game.config import APP_DIR_NAME


def data_dir() -> Path:
    """Carpeta donde se guardan opciones y partida."""
    custom = os.environ.get("MOUTHION_HOME")
    path = Path(custom) if custom else Path.home() / f".{APP_DIR_NAME}"
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class Settings:
    """Opciones configurables desde el menú."""

    display_mode: str = "color"  # "mono" (PCW MONO) o "color" (ENHANCED COLOUR)
    sound: bool = True
    volume: int = 7  # 0..10
    scale: int = 0  # 0 = automático; 2..5 = escala de ventana fija
    fullscreen: bool = False
    scanlines: bool = True
    control_mode: str = "room"  # "room" (ejes de la sala) o "screen" (ejes de pantalla)

    @classmethod
    def load(cls) -> Settings:
        path = data_dir() / "settings.json"
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        known = {f.name for f in fields(cls)}
        values = {k: v for k, v in raw.items() if k in known}
        try:
            return cls(**values)
        except TypeError:
            return cls()

    def save(self) -> None:
        path = data_dir() / "settings.json"
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")


def save_path() -> Path:
    return data_dir() / "savegame.json"


def has_save() -> bool:
    return save_path().exists()


def write_save(data: dict) -> None:
    """Escribe la partida de forma atómica (primero a un temporal y luego renombra)."""
    path = save_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def read_save() -> dict | None:
    try:
        return json.loads(save_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def delete_save() -> None:
    with contextlib.suppress(OSError):
        save_path().unlink()
