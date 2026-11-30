# MOUTHION UNDERIUM — Manual de usuario

## La historia

La Ciudadela Gemela funcionaba gracias a un núcleo de cristal. Una noche se
partió en fragmentos y las compuertas se cerraron. **Orbit**, un droide que
flota y salta, y **Tread**, un droide de orugas que carga con todo, quedaron
atrapados en alas distintas. Tu misión: reunirlos, recuperar al menos
**4 fragmentos del núcleo** y llevarlos **juntos** al Núcleo Gemelo.

## Instalar y arrancar

1. Instala Python 3.12 o posterior.
2. En la carpeta del juego:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Arranca con:
   ```powershell
   .\.venv\Scripts\python.exe -m game
   ```

No hace falta activar el entorno virtual. Si Windows muestra "la ejecución de
scripts está deshabilitada" al usar `Activate.ps1`, simplemente usa los
comandos de arriba, que llaman directamente al `python.exe` del entorno.

## Menú principal

* **NEW GAME**: empieza desde el principio (borra la partida guardada).
* **CONTINUE**: sigue desde la última sala en la que entraste.
* **DISPLAY MODE**: elige el aspecto. Al mover el cursor el menú cambia en
  directo para que veas cómo queda.
  * **PCW MONO**: monitor de fósforo verde de 1 bit, con sombras hechas con tramas.
  * **ENHANCED COLOUR**: 16 colores; cada sala tiene su propio tono.
* **OPTIONS**: sonido, volumen, escala de ventana, pantalla completa,
  scanlines y esquema de controles.
* **CONTROLS**: resumen de teclas.
* **QUIT**: salir.

## Controles

| Tecla | Acción |
|---|---|
| Cursores / WASD | Mover |
| ESPACIO | Saltar |
| TAB | Cambiar de personaje (aunque esté en otra sala) |
| E | Interactuar: coger o dejar caja, accionar palanca |
| F | Disparar el pulso |
| C | Combinar / separar a los droides |
| R | Reiniciar la habitación actual (no cuesta vidas) |
| ESC | Pausa |
| F11 | Pantalla completa |

**Esquema de dirección.** Con *ROOM AXES* (por defecto) las flechas siguen las
paredes de la sala: ↑ se aleja hacia arriba-derecha, → se acerca hacia
abajo-derecha, ↓ va abajo-izquierda y ← va arriba-izquierda. Es lo más preciso
para alinearse con puertas y huecos. Con *SCREEN* cada flecha mueve en su
dirección de la pantalla.

## Los personajes

| | Orbit | Tread | Unidos |
|---|---|---|---|
| Velocidad | lenta | muy rápida | media |
| Salto | muy alto (bloques de 1.5) | bajo (cajas de 0.5) | muy alto |
| Cargar cajas | no | sí | sí |
| Pulso | sí | no | sí |
| Tamaño | cabe por conductos bajos | cabe por conductos bajos | **no cabe** por conductos bajos |

* **Combinar (C):** con los dos en la misma sala y uno junto al otro (o Orbit
  encima de Tread), se unen. Unidos combináis las habilidades.
* **Separar (C):** Orbit queda encima de Tread y pasas a controlar a Orbit.
* **TAB:** cambia de droide. Si el otro está en otra sala, esa sala estaba en
  pausa y continúa justo donde la dejaste.

## Objetos y mecanismos

* **Caja:** Tread (o el conjunto) la coge con E. Al dejarla, la caja queda
  bajo sus pies y el droide queda encima: así se construyen escaleras.
* **Placa de presión:** se activa mientras haya peso encima (un droide, una
  caja o un enemigo). El piloto rojo se vuelve verde.
* **Palanca:** se acciona con E y alterna entre activada y desactivada.
* **Receptor:** bloque con una lente. Se activa con el pulso. Algunos solo duran
  unos segundos.
* **Compuertas y puentes:** se abren o aparecen según las placas, palancas y
  receptores de la sala.
* **Plataformas móviles:** te llevan sobre el abismo.
* **Fragmento del núcleo** (cristal): necesitas 4 de los 6 que hay.
* **Batería:** vida extra.

## Peligros

* **Centinelas:** patrullan una ruta. El pulso los congela unos segundos y,
  congelados, son inofensivos y sirven de escalón.
* **Ácaros:** persiguen al droide más cercano.
* **Pinchos**, **baldosas eléctricas** (parpadean antes de encenderse) y
  **abismos**.

Tocar un peligro cuesta una vida y reinicia la sala. Con 0 vidas aparece GAME
OVER: puedes continuar desde la última sala guardada.

## Guardado

La partida se guarda sola cada vez que un droide entra en una sala (verás
"GUARDADO" arriba a la derecha). También puedes usar **SAVE & QUIT TO MENU**
en la pausa. Los archivos están en la carpeta `.MouthionUnderium` de tu
usuario.

## Consejos (sin destripar los puzles)

* Si un puzle parece imposible, piensa qué personaje (o combinación) tiene la
  habilidad que falta.
* Hay más de un camino y una sala opcional con premio.
* Si te quedas atascado, pulsa **R**: la sala vuelve a su estado inicial sin
  perder vidas.
* El marcador inferior indica en qué sala está cada droide.
