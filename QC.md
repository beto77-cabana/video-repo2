# QC.md — Qué verifica el QA y con qué umbrales

El QA corre en tandas (`python3 scripts/ep2_qa_ep2.py A B`, escenas A-B de 15)
y **falla la build** con exit ≠ 0. Antes de entregar un episodio: las tres
tandas (1-8, 9-14, 15-15) deben dar >0 controles y 0 fallos.

## Antes del render (controles de entrada)

- `npx tsc --noEmit` → 0 errores (referencias y tipos).
- Prueba de humo: 1 still por escena (frame central según timeline) → 15/15 OK.
- Prueba negativa del script de render: un `throw` deliberado debe tumbar el
  render y el montaje debe rechazar.
- Regeneración del timeline con el generador → diff 0 contra el aprobado.

## Después del render (por escena)

- **Duración**: ffprobe == (endSec−startSec) ±0,1 s; 30 fps; h264.
- **Procedencia**: manifest con SHA-256 de `src/`, timeline y assets; el
  montaje rechaza cualquier hash distinto.
- **Centrado por píxeles** (todas las cajas, sin exenciones, en el momento
  asentado = fin de tecleo del último hijo + 0,5 s):
  - caja centrada (ítem de diagrama, banda IMPACTO): |↑−↓| ≤ 2 px, min(↑,↓) ≥ 12 px, cero colisiones, una sola línea;
  - caja con título arriba: título ≥ 12 px del trazo superior y última tinta ≥ 12 px del inferior;
  - terminal / servidor: tinta ≥ 12 px de sus trazos;
  - viñetas: hueco texto→sostén ≥ 6 px y cero contacto (el sostén va pegado por diseño).
- **Beat de estrellas**: OCR dentro de la elipse en t = entrada de
  StarEvidence + 0,5 s: debe leer cifra y «stars». Si el recorte no pasa el
  OCR, no se dibuja elipse (fallback badge 1,3× + subrayado).
- **Capturas de producto**: texto ≥24 px y densidad ≥12 % en el frame de
  reposo del paneo.
- **Sin 404** de assets; ≤6 elementos vivos por escena.
- **Header**: arranca ≤ start+0,15 s.
- **Margen de legibilidad** ≥0,7 s por texto (antes de que salga lo siguiente).
- **Dwell del check b4** ≥2 s antes del retiro con el diagrama.
- **Huecos de evento** >3 s = 0 (los sosténes cubren las pausas).
- **Sin trazos huérfanos** (todo trazo se retira o acompaña contenido).
- **Desfase palabra/audio** <100 ms en un cue por escena.
- **Cierre**: micro-loop activo en el último frame; quietud máxima ≤0,5 s
  en los últimos 3 s.
- **Densidad de capturas** ≥12 %.

## Método de medición (resumen)

Luminancia >75 = tinta. Fila de TRAZO = carrera continua >55 % del ancho de la
caja; el borde es el grupo contiguo de filas de trazo. El spray de roughjs
(segunda pasada, ±10 px del borde, tinta rala) se excluye del contenido; un
cluster denso (≥4 filas consecutivas ≥25 % del ancho) dentro de la zona de
spray = colisión real. Los lados verticales del rectángulo quedan fuera del
área de medición por inset horizontal. Todo el pipeline en
`scripts/ep2_medir_cajas.py`.
