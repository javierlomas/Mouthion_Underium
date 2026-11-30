# Encargo revisado: MOUTHION UNDERIUM

Versión mejorada del encargo original. Concreta lo que estaba abierto, ordena las
fases y añade criterios de aceptación comprobables. Es la especificación que se
ha seguido en este repositorio.

## 1. Rol y misión

Actúa como un pequeño equipo sénior (game designer de puzles isométricos,
desarrollador Python, especialista en pygame-ce, diseñador de motores 2.5D,
pixel artist de estética años 80, diseñador de niveles y QA). Implementa, no
expliques: crea archivos, ejecútalos, prueba, corrige y vuelve a probar.

## 2. Concepto (original)

Aventura isométrica **original** del género arcade-adventure isométrico de los
80. Se toman solo **conceptos de género**: habitaciones conectadas, bloques,
plataformas, interruptores, enemigos, objetos transportables y dos personajes
complementarios que se pueden combinar y separar.

**No** se reproduce ningún juego concreto: ni nombres, personajes, mapas,
gráficos, música ni textos de terceros. Todo el arte, el sonido y los niveles se
crean desde cero en el proyecto.

* Título: **MOUTHION UNDERIUM** — subtítulo *La Ciudadela Gemela*.
* Protagonistas originales:
  * **Orbit**: droide esférico. Lento, salto alto (1.7), pulso que congela
    enemigos y activa receptores. No carga.
  * **Tread**: droide de orugas. Rápido, salto bajo (0.7), carga cajas. Sin pulso.
  * **Unidos**: suman capacidades, pero miden 1.45 y no caben por conductos de 1.0.

## 3. Stack y comandos obligatorios

Python 3.12+, pygame-ce, pytest, Ruff, JSON para niveles. Sin motores externos.
Dependencias en `pyproject.toml` (y `requirements.txt`). Deben funcionar:

```
python -m game
python -m pytest
ruff check .
ruff format --check .
```

Código comentado en español. Documentos: `README.md`, `UnderstandingCode.md`
(nivel junior, con ruta de lectura) y `MANUAL_USUARIO.md`.

## 4. Pantalla

* Superficie lógica de **360x256** (la mitad horizontal de 720x256), con 224 px
  de juego y 32 px de HUD.
* Escalado **nearest-neighbour** a la ventana, entero cuando sea posible;
  fullscreen con F11 y bandas negras. Sin filtrado bilineal ni antialiasing.
* Scanlines opcionales aplicadas después de escalar.

## 5. Arquitectura exigida

* `game/core`: lógica pura, sin dibujo (testeable sin ventana).
* `game/rendering`: proyección, paletas, sprites procedurales, fuente bitmap propia.
* `game/scenes`: menús y pantallas; `game/app.py`: pila de escenas y bucle.
* Gráficos centralizados en un gestor de assets; la lógica nunca llama a `pygame.draw`.
* Habitaciones en `game/data/rooms/*.json`: añadir salas no requiere tocar código.
* Simulación a paso fijo de 1/60 s (la misma en juego y en tests).

## 6. Vertical slice (15-30 min, 10-15 salas)

| Sala | Contenido |
|---|---|
| 01 | Inicio de Orbit: mover, saltar un muro y un foso. |
| 02 | Inicio de Tread: cargar una caja hasta una placa; baldosas eléctricas. |
| 03 | Primera palanca; receptor de pulso que levanta un escalón (fragmento). |
| 04 | Puzle de altura: escalera de dos cajas (fragmento). |
| 05 | Primer enemigo: congelarlo y usarlo de escalón. |
| 06 | Convergencia: dos placas que exigen a los dos droides. |
| 07 | Combinación: bajar una caja de un saliente alto (fragmento). |
| 08 | Dos cajas, dos placas y un fragmento alto. |
| 09 | Separación: uno sujeta la placa, el otro cruza un conducto bajo. |
| 10 | Plataformas móviles sobre el abismo (fragmento opcional). |
| 11 | Palanca + puente temporizado por receptor + receptor tras un centinela. |
| 12 | Núcleo final: llegar unidos con 4 fragmentos. |
| 13 | Sala opcional con fragmento y vida extra. |

## 7. Controles

Cursores/WASD mover · ESPACIO saltar · TAB cambiar · E interactuar ·
F pulso · C combinar/separar · R reiniciar sala · ESC pausa · F11 pantalla completa.
Dos esquemas de dirección: ejes de sala (por defecto) o de pantalla.

## 8. Menú y modos gráficos

```
MOUTHION UNDERIUM
> NEW GAME / CONTINUE / DISPLAY MODE / OPTIONS / CONTROLS / QUIT
DISPLAY MODE: > PCW MONO / ENHANCED COLOUR
```

* El menú adopta la estética del modo elegido (con vista previa en directo).
* **PCW MONO**: estrictamente 2 colores (fósforo verde y negro) con tramado Bayer.
* **ENHANCED COLOUR**: paleta propia de 16 colores con tema por sala.
* Ambos son **solo capas visuales** sobre la misma simulación.

## 9. Prioridades

1 movimiento agradable (aceleración, coyote time, buffer de salto, ayuda en
puertas) · 2 colisiones precisas · 3 sensación retro · 4 diferenciación de
personajes · 5 combinar/separar · 6 calidad de puzles · 7 diseño de salas ·
8 PCW MONO · 9 ENHANCED COLOUR · 10 sonido y pulido.

## 10. Criterios de aceptación (verificables)

- [ ] Tests de física: alturas de salto de cada personaje frente a bloques de 0.5/1.0/1.5/2.0.
- [ ] Tests de mecánicas: cajas, placas, palancas, receptores, enemigos, combinar, conductos, puertas.
- [ ] Validación de salas: puertas con vuelta, entradas apoyadas, todo alcanzable, fragmentos suficientes.
- [ ] Un **recorrido automático** completa la partida de principio a fin sin morir.
- [ ] PCW MONO renderiza exactamente 2 colores (test).
- [ ] Persistencia de opciones y partida (test), CONTINUE funcional.
- [ ] El juego arranca con ventana real sin errores.
- [ ] `ruff check` y `ruff format --check` limpios; sin TODO críticos.
- [ ] Ningún asset externo.

## 11. Informe final

Qué se implementó, estructura, cómo ejecutar, controles, número de salas, puzles,
funcionamiento de cada modo gráfico, tests, limitaciones conocidas y tres mejoras
para la versión 2. No declarar terminado nada que no se haya comprobado.
