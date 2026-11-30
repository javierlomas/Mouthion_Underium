"""Carga de datos del juego (habitaciones y configuración de partida) desde JSON.

Añadir una habitación nueva consiste en crear ``game/data/rooms/<id>.json`` y
enlazarla con una salida desde otra habitación. No hay que tocar código.
"""

from __future__ import annotations

import json
from functools import cache, lru_cache
from pathlib import Path

from game.core.room import Room

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROOMS_DIR = DATA_DIR / "rooms"


@cache
def _room_json(room_id: str) -> str:
    path = ROOMS_DIR / f"{room_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"No existe la habitación {room_id!r} ({path})")
    return path.read_text(encoding="utf-8")


def room_data(room_id: str) -> dict:
    """Devuelve una copia nueva del diccionario JSON de la habitación."""
    return json.loads(_room_json(room_id))


def build_room(room_id: str, skip_uids: frozenset[str] | set[str] = frozenset()) -> Room:
    """Crea una habitación "recién estrenada" omitiendo las entidades de ``skip_uids``."""
    return Room(room_data(room_id), skip_uids)


def all_room_ids() -> list[str]:
    """Identificadores de todas las habitaciones disponibles, ordenados."""
    return sorted(p.stem for p in ROOMS_DIR.glob("*.json"))


@lru_cache(maxsize=1)
def _game_json() -> str:
    return (DATA_DIR / "game.json").read_text(encoding="utf-8")


def game_data() -> dict:
    """Configuración de la partida: posiciones iniciales, vidas, fragmentos..."""
    return json.loads(_game_json())
