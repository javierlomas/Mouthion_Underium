# MOUTHION UNDERIUM — La Ciudadela Gemela

Aventura isométrica retro **original** escrita en Python 3.12+ con **pygame-ce**.
Dos droides complementarios, **Orbit** y **Tread**, empiezan separados en una
ciudadela llena de puzles. Tienen que reunirse, combinarse y separarse cuando
convenga, recuperar fragmentos del núcleo y reactivarlo juntos.

Todo (motor isométrico, física, gráficos, fuente y sonido) está hecho en este
repositorio: no se descarga ni se copia ningún recurso externo.

## Requisitos e instalación

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No hace falta activar el entorno: basta con usar su `python.exe`. Si prefieres
activarlo y Windows bloquea `Activate.ps1` (directiva de ejecución), permite
scripts solo en esa ventana con
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` y después
`.\.venv\Scripts\Activate.ps1`.

## Ejecutar

```powershell
.\.venv\Scripts\python.exe -m game
```

## Controles

| Tecla | Acción |
|---|---|
| Cursores / WASD | Mover |
| ESPACIO | Saltar |
| TAB | Cambiar de personaje |
| E | Interactuar / coger / dejar |
| F | Pulso (Orbit o el conjunto) |
| C | Combinar / separar |
| R | Reiniciar habitación |
| ESC | Pausa |
| F11 | Pantalla completa |

Por defecto, las flechas siguen los ejes de la sala (↑ = fondo derecha). En
OPTIONS se puede cambiar a "SCREEN" (cada flecha va en su dirección de pantalla).

## Contenido del vertical slice

* **13 habitaciones** (12 del camino principal + 1 opcional), unos 15-30 minutos.
* Dos caminos iniciales (uno por personaje) que convergen en la sala 06.
* Puzles: placa con caja, palanca, receptor de pulso, escalera de cajas,
  enemigo congelado como escalón, dos placas simultáneas, combinación para
  bajar una caja, dos cajas y dos placas, separación por conductos bajos,
  plataformas móviles, puente temporizado y receptores tras un centinela.
* 6 fragmentos del núcleo (hacen falta 4), una batería de vida extra,
  centinelas, ácaros perseguidores, pinchos y baldosas eléctricas.
* Modos gráficos **PCW MONO** (fósforo verde de 1 bit con tramas) y
  **ENHANCED COLOUR** (paleta de 16 colores con tema por sala). Ambos son
  solo capas visuales sobre la misma simulación.
* Guardado automático al entrar en cada sala, CONTINUE, opciones persistentes,
  pantalla de controles, pausa, game over y pantalla de victoria.

## Calidad

```powershell
python -m pytest
ruff check .
ruff format --check .
```

Los tests incluyen física, mecánicas, validación de las salas, guardado,
renderizado (incluida la comprobación de que PCW MONO usa solo 2 colores) y un
**recorrido automático que juega la partida completa hasta la victoria**.

Para generar capturas PNG de todas las salas en ambos modos:

```powershell
python -m game.tools.snapshot snapshots
```

## Estructura

```
game/
  __main__.py, app.py      arranque y bucle principal
  config.py                constantes (resolución, física, reglas)
  display.py               superficie lógica 360x256 + escalado nearest-neighbour
  audio.py                 efectos de sonido generados por código
  save.py                  opciones y partida guardada (JSON)
  core/                    lógica pura (sin dibujo): geometría, física, salas, mundo
  rendering/               proyección isométrica, paletas, sprites, fuente, HUD, UI
  scenes/                  menú, opciones, controles, juego, pausa, final
  data/game.json           configuración de partida
  data/rooms/*.json        una habitación por archivo
  tools/snapshot.py        capturas de las salas
tests/                     pytest
```

Para crear habitaciones nuevas basta con añadir un JSON en `game/data/rooms/`
y enlazarlo con una salida desde otra sala (ver `UnderstandingCode.md`).

## Documentación

* [`UnderstandingCode.md`](UnderstandingCode.md): explicación del código para perfiles junior.
* [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md): manual de usuario.
* [`PROMPT_MEJORADO.md`](PROMPT_MEJORADO.md): versión revisada del encargo original.
