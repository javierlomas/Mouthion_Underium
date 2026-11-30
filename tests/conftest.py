"""Configuración común de los tests: sin ventana, sin sonido y con carpeta de datos temporal."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Cada test guarda opciones/partidas en su propia carpeta temporal."""
    monkeypatch.setenv("MOUTHION_HOME", str(tmp_path / "home"))
    yield


@pytest.fixture(scope="session")
def pygame_display():
    """Inicializa pygame con una pantalla ficticia para los tests de dibujo."""
    import pygame

    pygame.init()
    pygame.display.set_mode((1, 1))
    yield pygame
    pygame.quit()
