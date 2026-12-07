---
tipo: changelog
estado: activo
---
# CHANGELOG — ruray

## [Unreleased]

### Arreglado

- **El almacén no se reescribe si nada cambió** (2026-11-30). `almacen_fusionar` comparaba, fusionaba y escribía
  siempre. Con un almacén de 64 MB (las fotos viajan incrustadas en la pieza) y una pestaña mandando lo mismo cada
  5 segundos, eso era un `json.dump` + `fsync` + 64 MB al disco cada 5 s, y además, al cambiar el `mtime`, la caché
  de `almacen_version` se invalidaba y la siguiente consulta tenía que analizar los 64 MB otra vez. La API se comía
  un núcleo entero con el editor en reposo y el escritorio de Edison se arrastraba. Ahora, si la fusión deja el
  archivo exactamente como está (datos, lápidas y lápidas de capas), no se escribe y el resumen trae
  `sin_cambios: true`. Comprobado sobre una copia del almacén real: mandar lo mismo no toca el archivo (0,34 s);
  un cambio de verdad sí se escribe y se conserva (0,54 s).

### Añadido

- **«Recientes» de Prensa** (2026-11-21). `GET api/recientes` en los tres editores: las ediciones del editor de piezas
  sin sus objetos (id, nombre, fecha, páginas, tamaño y miniatura), de la más reciente a la más vieja y sin las
  archivadas, y los proyectos de fotos, de formatos y marcos y de video (prefijo `video-`), sin bajar los 12 MB del
  almacén. `POST api/miniatura-edicion` guarda la miniatura JPEG (≤ 400 KB) de una edición en
  `<almacén>/miniaturas/<id>.jpg`, servida en `edicion-mini/`. Pruebas en `tests/test_recientes.py`.

- **`shorts.py`: `preparar_render`** (2026-11-14). Lo que hace falta para componer un corte (salida, ASS, orden de ffmpeg,
  palabras), sin escribir nada: lo comparten `render` y los reels de la radio del editor de videos (Kuyuy,
  `kuyuy/reels.py`), que así no copian la composición.

### Corregido

- **Sin la barrita de escribir en el cromo de los editores** (2026-11-24). Con la navegación con cursor del navegador (F7)
  salía en cualquier texto; `estudio-tema.css` la oculta fuera de los campos y de lo editable.

- **El almacén fusiona las listas por id** (2026-11-21). Una pestaña del editor de piezas abierta desde antes autoguardó
  su copia de «Mis ediciones» y borró diez ediciones que otra persona había agregado (09:36). `POST /api/almacen` acepta
  ahora `fusion: {clave: {por, borradas}}`: esa lista se une con la que está en disco (lo que la pestaña no conocía se
  queda; de cada elemento gana el que cambió después, por `mod` o `fecha`) y lo borrado queda como lápida en el archivo
  (180 días), para que otra pestaña vieja no lo resucite. La respuesta trae la lista unida en `fusionadas`. Sin `fusion`
  se reemplaza como siempre. Un solo camino, suelto y montado: `almacen_post` del servidor del estudio.

- **`shorts.py`: las rutas del lote expanden el entorno** (2026-11-14). Los lotes de la radio citan el almacén de vídeo
  como `$VIDEOS_DIR/…` desde el 2026-10-25 y el motor no lo expandía (la ruta quedaba pegada a la carpeta del lote). Una
  variable que no está en el entorno detiene el lote y lo dice.

- **`shorts.py`: `imagen: perfil`** (2026-11-14; P345, pendiente del 2026-10-21 de `qillqa/docs/decisiones.md`). Un lote de
  cortes (o un corte) puede pedir el retrato del titular del perfil de marca en vez de citar su ruta a mano: sale de
  `recorte-titular.png`, en la carpeta de retratos junto al `perfil.json` de `IDENTIDAD_PERFIL`, la convención de
  `unancha/perfil.ejemplo/`. Sin la variable se detiene y lo dice; `shorts.py plan` muestra la imagen resuelta y si
  existe. Las rutas de siempre siguen valiendo (`estudio/tests/test_shorts_perfil.py`).

### Cambiado

- 2026-11-14 · Diseño medido en el tema común de los editores (`estudio-tema.css`): `--est-peso-medio` pasa de 500 a 400 (la escala de Qillqa solo tiene 400, 600 y 700), la insignia y la regla de tiempo dejan los 10 px por 11, `<small>` va a 11 px (el «smaller» del navegador daba 10,83), y el control segmentado y los filtros suben de 22 a 24 px de alto (WCAG 2.5.8).
- **El cromo de los editores, con el tema del anfitrión** (2026-10-27, Edison: Prensa como una pantalla de Qillqa,
  «editores siempre oscuros»). `estudio/editor/estudio-anfitrion.js`, cargado tras `estudio-tema.css`, lee
  `window.tiqsiTema` del marco de arriba y reescribe las `--est-*` con la paleta oscura del anfitrión, su tinta como
  acento, el azul en el foco y su letra (las mezclas, en colores concretos: el lienzo de los histogramas las lee); marca
  `html[data-anfitrion]`, con lo que la cabecera pierde su título y la caja de avisos propia, y `toast()` pasa al aviso
  breve del anfitrión. Sin anfitrión no hace nada. Lo que se dibuja y se exporta sigue con los tokens de la marca.

### Añadido

- **Las páginas del editor de piezas, en Awana** (2026-10-21, al nacer Awana): `editor.html` y sus scripts,
  `preprensa.py` y `embeber-foto.py` salen a su repositorio, con sus pruebas. Aquí quedan el servidor del estudio, lo
  común de las páginas y los motores (`estudio/editor/README.md`, reescrito).
- **La página del editor de videos, en Kuyuy** (2026-10-21, al nacer Kuyuy): `video.html` y ffmpeg.wasm
  (`estudio/editor/vendor/ffmpeg/`) salen a su repositorio. `montaje.py` y `video/shorts/` se quedan: el servidor del
  estudio los importa al cargarse.
- **Las páginas propias de cada editor, en su repositorio** (2026-10-21, al nacer Tullpu): `Editor.carpeta` (lo de
  `paginas` se busca primero allí; lo común del estudio, aquí) y `ruray.pruebas`, el entorno de prueba común de los
  editores (el servidor del estudio con un perfil temporal y la Mediateca falsa, que venían de las pruebas del editor de
  fotos en Qillqa). Las páginas del editor de fotos (`foto.html`, `foto-lienzo.html`, `media.html` y miniPaint) y sus
  pruebas salen a Tullpu. La demo ya no cambia los textos neutros del estudio: deben ser iguales en el servidor, las
  páginas de cada editor y el kit común.
- **Ruray nace** (2026-10-21, fase 10.3 de Qillqa): la base común de los editores sale de Qillqa (commit `8a0d91a`) con
  su puente a FastAPI (`ruray/comun.py`), el de la Mediateca (`ruray/mediateca.py`), el estudio entero (`estudio/`) y
  sus pruebas; su prueba de fronteras exige que no importe nada de Qillqa. Los textos neutros del estudio vuelven a ser
  iguales a los de las plantillas de Unancha («correo@institucion.gob»), como pide su prueba.
