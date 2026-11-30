"""Constantes globales del juego.

Todas las magnitudes del mundo se expresan en "casillas" (tiles): una casilla
mide 1.0 de ancho (eje x), 1.0 de fondo (eje y) y la altura se mide en la misma
unidad (eje z). La física trabaja en casillas por segundo.
"""

TITLE = "MOUTHION UNDERIUM"
SUBTITLE = "LA CIUDADELA GEMELA"
APP_DIR_NAME = "MouthionUnderium"  # carpeta de guardado en el perfil del usuario
VERSION = "1.0.0"

# --- Pantalla lógica (todo se dibuja aquí y luego se escala sin filtrado) ---
LOGICAL_W = 360  # mitad horizontal de los 720x256 de un microordenador clásico
LOGICAL_H = 256
PLAY_H = 224  # zona de juego; los 32 píxeles inferiores son el HUD
FPS = 60
DT = 1.0 / FPS

# --- Proyección isométrica 2:1 ---
TILE_W = 32  # ancho en píxeles del rombo de una casilla
TILE_H = 16  # alto en píxeles del rombo de una casilla
Z_PX = 16  # píxeles verticales por unidad de altura

# --- Física ---
GRAVITY = 32.0
MAX_FALL = 18.0
STEP_HEIGHT = 0.26  # escalones que se suben sin saltar
COYOTE_TIME = 0.07  # margen para saltar justo después de dejar el suelo
JUMP_BUFFER = 0.12  # margen para pulsar salto justo antes de aterrizar
ACCEL = 30.0  # rapidez con la que la velocidad alcanza la deseada
DEATH_Z = -2.5  # caer por debajo de esta altura es mortal
DOOR_CLEARANCE = 1.6  # altura libre de los huecos de puerta
DOOR_ASSIST = 0.5  # distancia a la que la puerta "atrae" al personaje
WALL_HEIGHT = 2.5  # altura por defecto de las paredes del fondo

# --- Reglas ---
START_LIVES = 8
SHARDS_REQUIRED = 4
PULSE_SPEED = 8.0
PULSE_RANGE = 7.0
PULSE_COOLDOWN = 0.45
FREEZE_TIME = 7.0
INVULNERABLE_TIME = 1.2
DEATH_DELAY = 1.1
GATE_SPEED = 4.0
INTERACT_REACH = 1.05
