# PROMPT_MAESTRO_EPISODIO.md — Flujo completo para un episodio nuevo

Motor: Pizarrón (Remotion). Formato: 1920×1080 @30 fps, 9-11 min, 15 escenas.

## Entradas

1. `guion.txt` — el guion de producción. Requisitos:
   - 45-60 s por herramienta;
   - captura doble por repo (encabezado + interior con texto legible ≥24 px);
   - 9-11 min de narración.
2. `narracion.wav` — el WAV SECO de la voz (nunca un MP4 terminado).
3. Capturas de GitHub por repo: `[slug]-github-full.png`, `[slug]-github-header.png`,
   `[slug]-github-stars.png` (el recorte de la fila de estrellas, OCR-verificado:
   si tesseract no lee la cifra, no se dibuja elipse).
4. Capturas de producto por repo: `[slug]-product-main.png`, `[slug]-product-full.png`.

## Fase 0 — Respaldo y estructura

- Zip del proyecto (sin node_modules ni out/) ANTES de tocar nada.
- Crear `episodes/epN/` con guion, WAV seco y capturas; copiar las capturas a
  `public/assets/repos/`.
- Copiar las skills oficiales de `skills/oficiales/` si vienen nuevas.

## Fase 1 — Palabras y voz

- `python3 scripts/align_words.py narracion.wav asr.json`
  (límites del servicio: trozos ≤26 s, pausas entre llamadas, deriva de
  idioma → reintento con lead-in; ver LECCIONES L9).
- `python3 scripts/match_script.py asr.json guion_voz.txt` → meta ≥90 %.
- Normalizar a `script_words.json` (`[{word, start, end, para}]`).
- La voz y la música se mezclan desde el WAV seco y los stems → `mezcla_final.wav`.

## Fase 2 — Timeline

- Extender el generador (`ep2_build_timeline_v2.py` es la referencia) con los
  datos del episodio (tools, cifras, zonas). El generador solo asigna ZONAS:
  la geometría de texto la decide el componente con `centerInk`.
- Reglas de layout ya codificadas que se heredan gratis: relevo con aire,
  sosténes por huecos >3 s (anclaje geométrico: el sostén del diagrama va a
  260 px del inicio de la zona), zona del diagrama y=450, margen §11 con
  `inkEstimate` para hijos centerInk, título arriba en cajas con hijos.
- Auditoría interna del generador (densidad, huecos) debe dar 0 fallos.

## Fase 3 — Verificación sin render

- `npx tsc --noEmit` → 0 errores.
- Prueba de humo: 1 still por escena (frame central) → 15/15.
- Prueba negativa del script de render.

## Fase 4 — Render con procedencia

- `bash scripts/ep2_render_segs.sh 1 5 && … 6 10 && … 11 15` (tandas <8 min,
  CRF 20, h264, concurrency 2). Cada segmento: exit 0, log limpio, duración
  ±0,1 s, mtime posterior, y entrada en `render_manifest.json` con hash de
  src + timeline + assets.
- Montaje: `python3 scripts/ep2_montaje_v6.py` (filter_complex concat,
  mux de `mezcla_final.wav` aac 192k, capítulos, faststart). Duración
  esperada ±0,5 s y 30 fps exactos.

## Fase 5 — QA y cierre

- Las tres tandas del QA (1-8, 9-14, 15-15) con 0 fallos (ver QC.md).
- Medición de centrado por escena: `python3 scripts/ep2_medir_cajas.py final.mp4`
  → exit 0.
- Recortes 3x de evidencia por caja; informe del episodio; zip del proyecto.

## Qué se revisa a mano (nada se acepta "por visión")

- El QA mide; la vista solo genera SOSPECHAS que se convierten en medición.
- Si el QA falla dos veces con el mismo arreglo, parar y reportar (regla de
  parada); improvisar encima de un fallo repetido fabricó los peores defectos
  del Ep.2.

## Criterios de aceptación (resumen)

| criterio | umbral |
|---|---|
| tsc | 0 errores |
| stills de humo | 15/15 |
| regeneración | diff 0 |
| manifest | 15/15 hashes actuales |
| centrado | dif ≤2 px, min ≥12, 0 colisiones, 1 línea |
| beats de estrellas | OCR lee cifra, 10/10 |
| desfase palabra/audio | <100 ms |
| duración | ±0,5 s, 30 fps |
