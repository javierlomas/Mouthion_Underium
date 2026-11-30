# Entender el código de MOUTHION UNDERIUM

Guía pensada para alguien que empieza: qué hace cada parte, en qué orden
leerla y cómo encaja todo. No hace falta saber nada de motores isométricos.

---

## 1. La idea general en una frase

Cada 1/60 de segundo el juego **lee el teclado**, **mueve el mundo** (física y
reglas) y **lo dibuja** en una imagen pequeña de 360x256 píxeles que después
se amplía a la ventana sin suavizar.

```
teclado ──> InputState ──> World.step() ──> eventos (sonidos, mensajes, guardado)
                                │
                                └──> RoomRenderer.draw() ──> superficie 360x256 ──> ventana
```

La regla más importante de la arquitectura: **la lógica (`game/core`) no sabe
dibujar** y **el dibujo (`game/rendering`) no cambia la lógica**. Por eso los
tests pueden jugar partidas enteras sin abrir ventanas, y por eso los dos modos
gráficos son solo dos formas de pintar el mismo mundo.

---

## 2. Ruta de lectura recomendada

Lee los archivos en este orden. Cada paso usa lo aprendido en el anterior.

| Paso | Archivo | Qué aprenderás |
|---|---|---|
| 1 | `game/config.py` | Todas las constantes: resolución, gravedad, velocidades. |
| 2 | `game/core/geometry.py` | La clase `Box`: una caja 3D. Todo objeto del juego es una caja. |
| 3 | `game/core/entities.py` | Los tipos de objeto (caja, puerta, placa, enemigo...). |
| 4 | `game/core/characters.py` | Orbit, Tread y sus habilidades (`Stats`). |
| 5 | `game/data/rooms/r01.json` | Cómo se describe una habitación. |
| 6 | `game/core/room.py` | Cómo se carga una sala y cómo se simulan sus mecanismos. |
| 7 | `game/core/physics.py` | Cómo se mueve algo sin atravesar paredes. |
| 8 | `game/core/world.py` | Las reglas del juego: control, combinar, puertas, muertes, guardado. |
| 9 | `tests/helpers.py` y `tests/test_mechanics.py` | Cómo se prueba la lógica "jugando" por código. |
| 10 | `game/rendering/iso.py` | La fórmula isométrica. |
| 11 | `game/rendering/palette.py` y `sprites.py` | Roles de color, tramas y sprites hechos con texto. |
| 12 | `game/rendering/renderer.py` | Cómo se decide qué se dibuja delante de qué. |
| 13 | `game/scenes/*.py` y `game/app.py` | Menús, pila de escenas y bucle principal. |
| 14 | `game/display.py`, `audio.py`, `save.py` | Ventana, sonido y archivos. |

---

## 3. Coordenadas del mundo

* Una **casilla** mide 1.0 x 1.0. La altura (`z`) usa la misma unidad.
* `x` crece hacia abajo-derecha en pantalla, `y` hacia abajo-izquierda y `z` hacia arriba.
* La esquina `(0, 0)` de la sala es la de arriba del todo. Las paredes que se ven
  son las de `x = 0` (oeste) y `y = 0` (norte). Las de delante no se dibujan para
  poder ver el interior; solo un reborde bajo.

Una `Box` guarda su **esquina mínima** `(x, y, z)` y su tamaño `(w, d, h)`.
`max_x = x + w`, `cx = x + w/2` (centro), etc.

---

## 4. Las habitaciones (JSON)

```json
{
  "id": "r02",
  "name": "HANGAR DE TREAD",
  "theme": "amber",
  "hint": "E: COGER/DEJAR CAJA",
  "map": ["........", "333333.3", "........"],
  "exits": [{"side": "E", "at": 6, "z": 0, "to": "r04"}],
  "entities": [{"type": "crate", "x": 5, "y": 1}]
}
```

* `map`: una cadena por fila `y`; un carácter por columna `x`.
  `.` suelo, `_` agujero, `^` pinchos, `1`-`9` columna de altura n x 0.5.
* `exits`: huecos en los bordes. `side` es N, S, E u O (`W`), `at` la casilla a lo
  largo de esa pared y `z` la altura del suelo de la puerta. **Toda salida debe
  tener su salida de vuelta** en la otra sala (el test `test_rooms.py` lo comprueba).
* `entities`: objetos. Si no se da `z`, se colocan encima de la columna de su casilla.
* `blocks`: bloques fijos flotantes (por ejemplo, el techo de un conducto).

Tipos de entidad: `crate`, `plate`, `lever`, `receptor`, `gate`, `enemy`,
`platform`, `shard`, `battery`, `zapper`, `core`.

**Señales:** las placas, palancas y receptores tienen un `id` (por ejemplo `p1`).
Una `gate` lista en `requires` las señales que deben estar activas. Con
`"mode": "close"` la barrera *aparece* cuando se activan (así se hacen puentes).
Con `"latch": true` queda abierta para siempre. La condición especial
`"shards:4"` exige tener 4 fragmentos.

### Crear una sala nueva paso a paso

1. Copia un JSON parecido en `game/data/rooms/r14.json` y cambia el `id`.
2. Dibuja el `map` y coloca las entidades.
3. Añade una salida hacia `r14` en una sala existente y la de vuelta en `r14`.
4. Ejecuta `python -m pytest tests/test_rooms.py` para validar.
5. Ejecuta `python -m game.tools.snapshot` para ver cómo queda.

---

## 5. La física (`physics.py`)

### Geometría estática por casillas
Cada casilla de la sala guarda una lista de **intervalos sólidos en altura**
`(z0, z1)`. Una casilla de suelo normal tiene `(-1, 0)`; con una columna de
altura 1.5, `(-1, 1.5)`; un agujero no tiene ninguno. Fuera del mapa todo es
sólido, salvo los huecos de puerta. Así, comprobar choques con el escenario
solo exige mirar las 1 a 4 casillas que pisa un objeto.

### Movimiento eje a eje
`step_body()` mueve primero en `x`, luego en `y` y luego en `z`:

1. Se suma la velocidad a la posición.
2. Se buscan cajas que ahora se solapen (`hits_at`).
3. Si hay choque, se coloca el objeto pegado al obstáculo y se anula esa velocidad.

En vertical, chocar hacia abajo significa **aterrizar** (`on_ground = True`) y
se recuerda sobre qué se apoya (`ground`). Eso sirve para que las plataformas
arrastren a quien llevan encima y para coger la caja que se pisa.

Detalles que hacen el control agradable:

* **Escalón automático:** obstáculos de hasta 0.26 de alto se suben andando.
* **Coyote time:** se puede saltar hasta 0.07 s después de dejar el borde.
* **Buffer de salto:** si pulsas saltar justo antes de aterrizar, cuenta.
* **Ayuda de puertas:** si empujas contra la pared cerca de una puerta, el
  personaje se alinea solo con el hueco.

### Alturas de salto (decisivas para los puzles)

| Personaje | Velocidad | Salto | Puede subir a |
|---|---|---|---|
| Orbit | 3.2 | 1.7 | bloques de 1.5 |
| Tread | 5.0 | 0.7 | bloques de 0.5 (cajas) |
| Unidos | 3.6 | 1.7 | bloques de 1.5, y además cargan y disparan |

La velocidad de salto se calcula a partir de la altura deseada
(`Stats.jump_velocity`), con una pequeña corrección por usar pasos de 1/60 s.

---

## 6. Las reglas (`world.py`)

`World` contiene a los dos personajes, las salas ya visitadas, las vidas, los
fragmentos y el estado (`play`, `dying`, `gameover`, `victory`).

Cada `step(dt, input)`:

1. Procesa acciones de un solo pulso: TAB, C, R, E y F.
2. Mueve las plataformas de la sala activa.
3. Mueve al personaje controlado (con entrada) y a los demás (solo física).
4. Simula mecanismos: cajas que caen, enemigos, pulsos, placas y puertas.
5. Comprueba recogidas, peligros, el núcleo y si se cruza una puerta.

**Solo se simula la sala del personaje controlado.** Si el otro está en otra
sala, esa sala queda "congelada", igual que en los clásicos del género.

**Combinar:** Orbit deja de ser un cuerpo independiente (`attached = True`) y
Tread pasa a medir 1.45 de alto con las estadísticas combinadas. Separar coloca
a Orbit encima de Tread.

**Instantáneas:** al entrar en una sala, cada personaje guarda su punto de
entrada (`snapshot`). Reiniciar (R), morir y guardar usan esos puntos seguros.
Las salas se guardan "recién estrenadas": solo se recuerdan los objetos
recogidos, nunca el estado intermedio de un puzle.

**Eventos:** `World` no reproduce sonidos ni dibuja mensajes. Añade tuplas como
`("sound", "jump")` o `("room_enter", "r03", True)` a `world.events`, y la
escena de juego decide qué hacer con ellas.

---

## 7. El dibujo

### Proyección (`iso.py`)

```
pantalla_x = ox + (x - y) * 16
pantalla_y = oy + (x + y) * 8 - z * 16
```

### Sprites como texto (`sprites.py`)
Los personajes se dibujan con matrices de letras. Cada letra es un **rol**, no
un color: `K` contorno, `D` oscuro, `M` medio, `L` claro, `W` brillo, `A` y `B`
acentos, `.` transparente. Las cajas isométricas (bloques, puertas, cajas) se
generan por código proyectando cada píxel "al revés" sobre la caja para saber
si es la tapa, la cara izquierda o la derecha.

### Coloreado y modos (`palette.py`, `assets.py`)
`colorize()` convierte roles en píxeles:

* **ENHANCED COLOUR:** cada rol de cada material es un color de una paleta
  propia de 16 colores. Suelo, paredes y bloques cambian según el `theme` de la sala.
* **PCW MONO:** cada rol es una intensidad entre 0 y 1 que se convierte en un
  patrón de **tramado ordenado (matriz de Bayer 4x4)** con solo dos colores.
  Un test comprueba que la imagen final tiene exactamente 2 colores.

`Assets` guarda en caché cada sprite ya coloreado. Nada fuera de `rendering/`
llama a `pygame.draw`.

### ¿Qué se dibuja delante? (`renderer.py`)
Es el problema clásico de lo isométrico. Se resuelve así:

1. Un fondo precalculado con paredes y suelo.
2. Los objetos con volumen se ordenan con una **ordenación topológica**: para
   cada par de objetos que se pisan en pantalla, se busca un eje en el que
   estén separados; el que queda en el lado menor de ese eje está más lejos y
   se dibuja antes (`is_behind`). Después se aplica el algoritmo de Kahn.
3. Un primer plano con el reborde delantero.
4. Una "silueta de rayos X" tramada del personaje activo, por si algo lo tapa.

---

## 8. Escenas y bucle principal

`App` mantiene una **pila de escenas**: menú → historia → juego → pausa...
`push` añade una pantalla encima, `pop` vuelve a la anterior y `replace` la
sustituye. El bucle de `App.run()` lee eventos, actualiza la escena superior,
la dibuja en la superficie lógica y llama a `Display.present()`, que escala con
**vecino más próximo** (`pygame.transform.scale`) y añade scanlines opcionales.

`PlayScene` usa un **paso fijo** de 1/60 s con acumulador. Así la física es
idéntica en cualquier ordenador, y es la misma que ejecutan los tests.

---

## 9. Tests (`tests/`)

| Archivo | Qué comprueba |
|---|---|
| `test_physics.py` | Aterrizar, paredes, alturas de salto de cada personaje, huecos, escalones. |
| `test_mechanics.py` | Cajas, placas, palancas, pulso, enemigos, puentes, combinar, conductos, puertas. |
| `test_rooms.py` | Que todas las salas cargan, que las puertas tienen vuelta y que todo es alcanzable. |
| `test_save.py` | Opciones y partidas guardadas. |
| `test_render.py` | Sprites, fuente, orden de profundidad, 2 colores en mono y la app sin ventana. |
| `test_walkthrough.py` | **Una partida completa jugada por un piloto automático hasta la victoria.** |

El piloto (`tests/helpers.py`) solo usa acciones de jugador: `goto`, `hop`,
`press("interact")`... Si alguien cambia una sala y rompe un puzle, este test
dice en qué sala y posición se atasca.

---

## 10. Ejercicios para practicar

1. Cambia `ORBIT_STATS.jump_height` a 1.4 y ejecuta los tests: ¿qué puzle se rompe y por qué?
2. Añade un nuevo color de tema en `palette.THEMES` y úsalo en una sala.
3. Crea una sala `r14` opcional conectada a `r13` con un pequeño puzle de palanca.
4. Añade un nuevo sonido en `audio.SOUNDS` y emítelo desde `World` con `self.emit("sound", ...)`.
