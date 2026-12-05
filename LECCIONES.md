# LECCIONES.md — Errores del Ep.2 (v1→v6) y las reglas que los evitan

Cada lección: **causa raíz → regla → control de QA que la detecta**. Ninguna
regla se admite sin su control. Este documento es la fuente única; AGENTS.md
solo enlaza.

## L1 — El render que "sale bien" aunque falle (v5, la lección más cara)

**Causa raíz.** El script de render hacía `npx remotion render … | tail -1`:
el exit code del pipe era el de `tail`, no el de remotion. Remotion fallaba
(`ReferenceError: labelInk is not defined`) y el script seguía: el `out/seg_XX.mp4`
viejo seguía en su sitio y el montaje lo reutilizaba. El Ep.5 del v5 se montó
con escenas de herramienta del v4 (verificadas: 0,00 % de diff de píxeles).
Además la cache de webpack (`node_modules/.cache`) servía un bundle viejo con
el código parcheado encima, así que un render "nuevo" podía compilar código
antiguo.

**Regla.** `set -euo pipefail` en la primera línea tras el shebang; cero
pipes sobre el comando de render; borrar `out/seg_XX.mp4` ANTES de renderizar
(nunca se recicla un segmento, salvo `--reuse` explícito); limpiar
`node_modules/.cache` al inicio de cada corrida; después de cada render
verificar exit 0, que el log no contenga «An error occurred» ni «Error:», que
el archivo existe, que su duración ffprobe coincide con (endSec−startSec) ±0,1 s
y que su mtime es posterior al inicio de la corrida.

**Control.** `scripts/ep2_render_segs.sh` (falla nombrando la escena);
prueba negativa obligatoria en cada sesión de render (insertar un `throw`,
comprobar que falla y que no se monta, revertir).

## L2 — Ningún montaje sin procedencia (v5)

**Causa raíz.** Nada impedía montar segmentos de sesiones distintas.

**Regla.** Manifest por escena con SHA-256 del árbol `src/`, del `timeline`
y de `public/assets` (fuentes + capturas) en el momento del render; el montaje
se NIEGA a concatenar si algún segmento no tiene entrada con hash idéntico
al actual.

**Control.** `scripts/ep2_manifest.py check` + `scripts/ep2_montaje_v6.py`
(aborta si el check falla).

## L3 — Verificar un render ≠ verificar el código (v5/v6)

**Causa raíz.** El QA v5 corría sobre fotogramas de renders viejos y daba
por buenos arreglos que nunca se habían renderizado. La Parte A del diagnóstico
midió "huecos de 1 px" contaminados: los lados verticales del rectángulo
entraban en la zona de medición (los "huecos 1/1 simétricos" eran los bordes,
no la tinta).

**Regla.** QA sobre fotogramas viejos no prueba nada: exige manifest válido.
Todo defecto se mide con píxeles sobre un render de procedencia verificada,
con el método completo (trazo vs tinta separados por carrera continua, zonas
de spray excluidas, lados verticales fuera del área). Prueba negativa del
render en cada sesión.

**Control.** `scripts/ep2_medir_cajas.py` (medición) + el control
«v6 tinta centrada» dentro de `scripts/ep2_qa_ep2.py` por escena.

## L4 — El rectángulo se deriva de la tinta, no al revés (v4/v5/v6)

**Causa raíz.** Las alturas de caja venían de constantes calibradas a mano
(BOX_H 62 + titleY 12 + una corrección PIL↔navegador de −20/−12 px para el
total del hook). Cualquier cambio de texto rompía el centrado y las
correcciones empíricas se acumulaban.

**Regla.** El generador solo asigna ZONAS (x, y, ancho, alto máximo); la altura
final de toda caja con texto la decide el componente EN EL NAVEGADOR, con la
tinta medida por el helper único (`centerInk.ts`: `measureInk` + `inkCenterBaseline`,
memoizado, cadena completa). `PAD_V = 16` (12 de aire + 4 de reserva por el
jitter de roughjs), trazo con roughness 1,0. Python no mide texto para decidir
alturas de cajas (PIL sobrestima y cada fuente discrepa distinto); si el
generador necesita una cota conservadora para márgenes de layout (regla §11),
usa un `inkEstimate` documentado. Prohibida toda constante de offset vertical.

**Control.** QA de centrado por escena: |hueco_sup − hueco_inf| ≤ 2 px,
min ≥ 12 px, cero colisiones trazo/tinta, una sola línea de texto, medido en
el momento asentado (fin de tecleo + 0,5 s).

## L5 — QA sin exenciones y en momento asentado (v6)

**Causa raíz.** Cajas excluidas "por diseño" escondían defectos: la caja del
hook se medía antes de que existiera el total (huecos falsos ↑29/↓345 cuando
el real era 26/8), y el beat de estrellas de Paperless se leía en un frame
donde la elipse completa rompía el OCR.

**Regla.** Ninguna caja con texto queda exenta: las de título arriba se miden
contra su propio título, el terminal y el servidor contra su trazo, las
viñetas contra su sostén. El momento de medición de cada elemento es el
asentado de su ÚLTIMO hijo (fin de tecleo + 0,5 s), nunca a medio teclear.
Regla de las elipses de estrellas: si el OCR no lee cifra en el recorte, no
se dibuja elipse (fallback: badge 1,3× + subrayado).

**Control.** `ep2_medir_cajas.py` recorre TODAS las cajas por escena;
`ep2_qa_ep2.py` lote 15 hace OCR del beat de cada herramienta en
t = entrada de StarEvidence + 0,5 s sobre el episodio actual.

## L6 — Una corrección solo se hereda si vive en el generador o el componente (v6)

**Causa raíz.** En el v6 la zona del diagrama (y 470→450) se parcheó a mano
en el JSON: los sosténes dependientes quedaron sin propagar (y=710) y el
generador no tenía la regla. Si el Ep.3 hubiera usado el generador tal cual,
habría repetido el defecto.

**Regla.** Parche a mano sobre el JSON = deuda: el Ep.3 lo repite. Toda
corrección se sube al generador (regla de zona/layout) o al componente
(geometría derivada de tinta) y se verifica con la regeneración: el generador
debe reproducir el timeline aprobado con diff 0 desde `script_words.json`.

**Control.** `python3 scripts/ep2_build_timeline_v2.py` + deep-diff contra
el timeline aprobado (0 diferencias al cierre de la fase; los cambios
posteriores documentados campo por campo).

## L7 — assets_ep2 no es eterno (v5/v6/kit)

**Causa raíz.** El sandbox recicla el entorno: `assets_ep2/` perdió la mezcla,
`script_words.json` y los stems; también se han perdido 26 archivos de
`remotion-ep/` (fuentes incluidas) en un reciclado. Recuperar costó horas.

**Regla.** Respaldo por sesión: WAV seco, stems, `script_words.json`,
guiones y un zip del proyecto (sin node_modules ni out/) ANTES de tocar nada.
Verificar tras restaurar que el hash del árbol src coincide con el manifest.

**Control.** El zip previo a cada fase; `ep2_hash_src.py tree` vs manifest.

## L8 — El audio final se regenera del WAV seco (v6)

**Causa raíz.** La mezcla se recuperó decodificando la pista AAC de un MP4
terminado: una generación de pérdida aceptable SOLO como rescate, nunca como
fuente.

**Regla.** El audio final siempre se mezcla desde el WAV seco de la
narración y los stems; el MP4 no es fuente. El WAV recuperado del MP4 se
marca como rescate en el informe.

**Control.** QA de desfase palabra/audio (<100 ms por cue por escena) sobre
el render final.

## L9 — Límites del servicio de ASR (kit)

**Causa raíz.** El ASR admite 0-30 s por llamada, deriva de idioma por trozo
(5/14 trozos del Ep.2 salieron traducidos a chino/inglés) y limita ráfagas.

**Regla.** Trocear en ventanas ≤26 s con pausa entre llamadas; ante deriva
de idioma, reintentar el trozo con un lead-in de español claro; los tiempos
de la primera pasada son aproximados (±1-3 s): la fidelidad fina de los
triggers se valida con el QA de desfase. `script_words.json` se respalda.

**Control.** `scripts/align_words.py` documenta los límites;
`scripts/match_script.py` mide el emparejamiento (Ep.2: 99,9 % texto).

## L10 — Nada de CSS transition/animation (oficial + propia)

**Regla.** Toda animación sale de `useCurrentFrame()` + `interpolate()`
clampeado; CSS `transition`/`animation` no renderiza igual (cubierto por la
skill oficial remotion-markup — la regla propia no se duplica).

## Tabla rápida: fallo → control

| fallo | control |
|---|---|
| render silencioso fallido | ep2_render_segs.sh + prueba negativa |
| montaje sin procedencia | manifest check en el montaje |
| centrado roto | medir_cajas + QA «tinta centrada» por escena |
| corrección no heredada | regeneración diff 0 |
| beat sin cifra | OCR lote 15; sin cifra no hay elipse |
| assets perdidos | zip por fase + verificación de hash |
| desfase palabra/audio | QA de cues por escena (<100 ms) |
