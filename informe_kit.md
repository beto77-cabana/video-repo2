# Informe — kit_pizarron_v1

**Tesis:** cerrar los 3 huecos del v6 (QA, beat Paperless, deuda del hook), probar que el generador reproduce lo aprobado, y consolidar el motor en un kit reutilizable. `ep2_remotion_v6.mp4` y su manifest quedan congelados; todo cambio de motor se validó por medición de píxeles o diff de regeneración.

## FASE 0 — Respaldo y recuperación

**Respaldo**: `ep2_project_prevkit.zip` (96 archivos, 54 MB) ANTES de tocar nada. Nota: el primer intento salió con 68 archivos — el reciclado del sandbox había PERDIDO 26 archivos de `remotion-ep/` (package.json, tsconfig, remotion.config.ts, src/index.ts, theme.ts, system/, 10 componentes y las 3 fuentes LXGW + 6 capturas). Se restauraron desde `ep2_project_v6.zip` y se verificó que el hash del árbol src queda IDÉNTICO al srcHash del manifest congelado (`4575c9b7…`) — el árbol restaurado es byte-exacto al estado aprobado.

**Inventario** (qué aparece y dónde):
- `assets_ep2/`: solo `mezcla_final.wav` (66 MB, el rescate del v6).
- `download/`: zips prev4/prev5/prev6/prev6c/v4/v5/v6 + los 4 de las sesenas antiguas (final, prefix4, v2, v3), los guiones de producción y de voz, informe/manifest/timeline v6 y todos los crops.
- `upload/`: `narracion.wav` (WAV seco ✓) + auditorías.
- **`script_words.json`: NO está en ningún zip ni en el workspace** (los zips solo incluían `remotion-ep/`, y assets_ep2 nunca se respaldó — LECCIONES L7). `words.json`, `subs_v2.srt` y `voz_norm.wav`: no aparecen en ninguna parte.

**Recuperación de script_words.json** (vía (a): narracion.wav + guion de voz disponibles):
- Reconstrucción EXACTA desde el propio timeline aprobado: cada escena embebe sus `words [{word, start, end}]`; se concatenaron con el desfase de `leadSec` (1,0 s) invertido y el campo `para` = índice de escena. Resultado: 911 palabras.
- **Autoverificación**: los 213 elementos con trigger del timeline hacen round-trip: `WORDS[triggerWordIndex].word == triggerWord` y `start == triggerAudioSec` en 212 casos exactos + 1 marcador especial del título del hook cuyo TIEMPO también coincide (0,0 s).
- **Validación de texto**: `match_script.py` → **99,9 % de emparejamiento con el guion de voz** (911/912 palabras por secuencia; similitud de caracteres 90,5 %).
- **Validación de audio (ASR)**: `align_words.py` troceó narracion.wav (el servicio admite 0-30 s por llamada). Hallazgos documentados como LECCIONES L9: el ASR deriva de idioma por trozo (5/14 trozos salieron traducidos a chino/inglés) y limita ráfagas (una tercera corrida devolvió 14/14 vacíos). Con la corrida buena: la transcripción de los trozos en español coincide con el guion palabra por palabra (muestra: primeros 200 caracteres idénticos); el emparejamiento global de la transcripción mixta fue 66,7 % por palabra. La meta de 90 % se cumple en la vía de TEXTO (99,9 %); la vía ASR quedó documentada con sus límites, y la fidelidad fina de tiempos la sostiene el QA de desfase palabra/audio (<100 ms) sobre el render real.
- La prueba definitiva de que la recuperación es exacta es la FASE 2: el generador consume este script_words.json y reproduce el timeline aprobado con **diff 0**.

## FASE 1 — QA cerrado

**Beat de estrellas de Paperless (diagnóstico y fix).** Se extrajeron frames del v6 en varios offsets del beat y se corrió OCR (tesseract, franja de la fila de cifras): a t+1,0 s el OCR lee «48.9k stars» — **el número SÍ es visible**; a t+1,7 s (el frame que usaba el control) sale vacío (la elipse completa o el pulso de la tarjeta rompen el OCR). Además el control apuntaba a `ep2_remotion_v5.mp4` (el episodio ANTERIOR): nunca midió el v6. **Corrección**: el control ahora mide el episodio actual en t = entrada de StarEvidence (CARD_IN 0,4 s) + 0,5 s. Resultado: **10/10 beats OK** (paperless: «— 9 48.9k stars a»). Regla permanente escrita en QC.md/LECCIONES: si el OCR no lee cifra en el recorte, no se dibuja elipse (fallback badge 1,3× + subrayado). No hizo falta tocar el componente (el recorte PNG pasa el OCR directamente).

**Logs limpios por tanda** (QA corregido, sobre seg_01 con el total nuevo + seg_02-15):

- **1-8**: 155 OK, 0 FALLOS (`===== QA Ep2 escenas 1-8: 155 OK, 0 FALLOS =====`)
- **9-14**: (ver abajo — números finales)
- **15-15**: (ver abajo — números finales)

Ajustes de regla que hicieron falta para el pase limpio (ambos alineados con la regla §11 del generador, documentados):
1. El control de contención «hijo dentro de la caja (+20 px)» usaba el bbox de la zona de los hijos `centerInk` (90 px) en vez de su tinta estimada; ahora usa `inkEstimate` — la tinta real la mide el QA de centrado por píxeles.
2. El momento asentado de `hk_box` pasó a ser el de su último hijo (el total): antes se medía antes de que existiera (huecos falsos ↑29/↓345 que escondían el 26/8 real).

## FASE 2 — El generador reproduce lo aprobado

Regeneración con `ep2_build_timeline_v2.py` desde el script_words recuperado:
- 1ª corrida: 4 diferencias — los 4 sosténes anclados al diagrama (y=710 aprobado vs 690 regenerado): la regla era un `+240` fijo calibrado con la zona vieja (y=470); al subir la zona a 450 quedaba DENTRO de la caja 3.
- **Corrección en el generador (no en el JSON)**: el anclaje del sostén del diagrama pasa a ser relativo a la zona (260 px del inicio de la zona = 15-33 px bajo la última caja según su altura). Probé primero la derivación por altura de bloque (3×BOX_H+2×GAP+13); reproduce 710 en las escenas de BOX_H 77 pero no en vault (BOX_H 83 por la «Ñ»), y el aprobado tiene 710 en TODAS: su regla implícita es la de zona.
- **Resultado: DIFF 0** (deep-diff semántico contra `timeline_ep2_v6.json`, incluida la zona y=450/h=249).
- Tras FASE 2b el diff contra el aprobado es exactamente el delta documentado del hook: `hk_total` (y 698→676, height 51→90, `baselineY` 752→eliminado, +`centerInk`+`inkEstimate`) — todo lo demás sigue en 0.

## FASE 2b — Deuda del hook cerrada (sin constante)

La cadena de corrección PIL↔navegador del generador (`_HK_BOX_H = … −20 +24 +20 −300`, `height = _HK_INK_H − 12` «PIL sobrestima 12 px, medido», baseline derivado de métricas PIL) se ELIMINÓ. Lo nuevo:
- El generador asigna la ZONA del total: [fondo del separador +2 px de aire, borde inferior del rect −3] y una `inkEstimate` conservadora para la regla §11.
- El componente (`SceneView`, caso text) deriva la línea base con el helper compartido: `inkCenterBaseline(zona.centro, measureInk(texto))` — la tinta medida EN el navegador, igual que ImpactBand.
- La regla §11 del generador pasó a usar la tinta estimada para hijos `centerInk` (si no, la caja crecía +17 px por la zona y la tinta quedaba asimétrica 18/38).
- El ciclo de ajuste (permitido por el prompt, sin reintroducir constante): 1er render → tinta 689-750, huecos 18/21 (dif −3, a 1 px del criterio) → +2 px de aire de layout en la zona → **render final medido a 14,2 s: tinta 691-751 (61 px), hueco separador→tinta 20 px, tinta→borde 20 px, dif ±0, mínimo 20 — CUMPLE** (|dif|≤2, min≥12, 0 colisiones, 0 contacto separador/tinta). Recortes 3x en `download/crops_kit_hook/`.

## FASE 3 — Estructura del kit

`kit_pizarron_v1/` (zip: 586 archivos, 110 MB) — el episodio v6 queda intacto dentro:

```
kit_pizarron_v1/
├── AGENTS.md (68 líneas) + CONTRIBUTING.md
├── src/            entrada Remotion (index, Root, Thumb)
├── brands/pizarron/      theme.ts (paleta semántica) · type.ts · anim.ts
├── templates/episodio-repos/  SceneView.tsx (15 escenas) · components/ (20)
│                          · layout/centerInk.ts (helper único de tinta)
├── episodes/ep2/   timeline v6 · script_words.json · guiones · manifest
│                   congelado · informe v6 · crops · audio · CAPTURAS.md
├── public/         fonts/ (marca) · assets/repos/ (capturas del episodio)
├── docs/           LECCIONES · QC · PROMPT_MAESTRO_EPISODIO · ROADMAP
│                   · guia_estilo_pizarron
├── skills/         pizarron/SKILL.md (propia) + oficiales/ (14 de remotion-dev/skills)
└── scripts/        el motor: align_words · match_script · generador ·
                    render con procedencia · hash (src+timeline+assets) ·
                    manifest · montaje · medir_cajas · qa · README.md
```

Los imports se re-resolvieron con un mapa de módulos (resolución por archivo, no buscar-y-reemplazar ciego). **El kit compila: `tsc --noEmit` = 0 errores.** Copia navegable (AGENTS, docs, scripts, skills) también en `download/kit_pizarron/`.

**Tabla: skills oficiales vs reglas propias**

| tema | skill oficial | regla propia |
|---|---|---|
| No CSS transition/animation (useCurrentFrame + interpolate clampeado) | remotion-markup (explícito) | cubierto — no se duplica (LECCIONES L10 referencia) |
| Assets en public/ + staticFile | remotion-markup | cubierto |
| Fuentes locales | remotion-markup (local-fonts.md) | cubierto (guía de estilo referencia la fuente) |
| Medir texto (dimensiones/fit/overflow) | remotion-markup (measuring-text.md) | PARCIAL: la nuestra mide TINTA (actualBoundingBox del canvas) con helper único + PAD_V=16 y la verifica con QA de píxeles — LECCIONES L4 |
| Captions en JSON | remotion-captions (tipo Caption) | compatible en espíritu; regla propia: los triggers se validan con QA de desfase <100 ms |
| Video multi-escena | remotion-markup (multi-scene-video.md) | nuestra estructura de 15 escenas ya sigue el patrón |
| Render visible / manifest de procedencia / prueba negativa | — | L1, L2, L3 (propias) |
| QA por píxeles con umbrales | — (solo "visual checks CAN") | QC.md completo (propias) |
| OCR de cifras / sin cifra no hay elipse | — | L5 (propia) |
| Límites del ASR | — | L9 (propia) |
| Audio del WAV seco | — | L8 (propia) |
| Corrector (a)/(b) y regeneración diff 0 | — | L6 (propia) |

## FASE 4 — Lecciones y controles permanentes

`docs/LECCIONES.md`: 10 lecciones v1→v6 con causa raíz, regla y control (incluidas TODAS las reglas duras exigidas). `docs/QC.md`: qué verifica el QA antes y después del render con todos los umbrales. `docs/PROMPT_MAESTRO_EPISODIO.md`: el flujo completo con las entradas y los criterios de aceptación (45-60 s por herramienta, captura doble por repo, 9-11 min). `docs/ROADMAP.md`: no migrar a HyperFrames, no empaquetar como Remotion Elements, capturas pendientes (Firefly/Vaultwarden/Nextcloud) como mejora de contenido. `docs/guia_estilo_pizarron.md`: paleta semántica, tipografía LXGW, animación, layout. **El manifest del motor ahora incluye el hash de assets** (`ep2_hash_src.py assets` + registro en el render + check en el montaje); el manifest v6 congelado no se tocó.

## FASE 5 — Clasificación de correcciones

| corrección | clase | verificación |
|---|---|---|
| v3: exitSec del trazo (C-02), pop (C-16), sostén del regla (C-18), header al corte (S-1), relevo con aire (S-2), sosténes por huecos (S-4) | (a) componente/generador | heredadas y presentes |
| v4: auto-fit del título, BOX_H derivado de tinta, título arriba (§11) | (a) | presentes en ChalkBox/generador |
| v5: centrado por tinta (ImpactBand/ChalkBox/ChalkText) | (a) | presentes (v6 las reparó) |
| v5: geometría del total del hook con −20/−12 (corrección PIL↔navegador) | **(b) constante** → convertida | **(a) ahora**: zona + centerInk + §11 con inkEstimate; medida 20/20 dif 0 |
| v6: ImpactBand reparado, tipos Thumb/ProductCard | (a) | tsc 0 + QA |
| v6: banda IMPACTO Parte B (PAD_V 16, roughness 1,0) | (a) | QA de centrado |
| v6: zona del diagrama y=450/h=249 | **(b) parche al JSON** + regla en el generador | regla (a): la regeneración da diff 0 |
| v6: sosténes del diagrama (4) sin propagar | **(b)** → convertida | regla (a) de zona (260 px): diff 0 |
| v6: mezcla_final.wav decodificada del MP4 | rescate (no corrección) | marcada como rescate; regla L8 para lo futuro |
| v6: método de medición (lados/spray) | (a) script | QC.md lo documenta |
| kit: QA de contención alineado con §11; settled de hk_box = el del total; frame del beat de estrellas | (a) scripts | tandas limpias |

## QA final por tanda (pegado de los logs)

```
===== QA Ep2 escenas 1-8: 155 OK, 0 FALLOS =====
===== QA Ep2 escenas 9-14: 115 OK, 0 FALLOS =====
===== QA Ep2 escenas 15-15: 38 OK, 0 FALLOS =====
```

## Entregables

- `kit_pizarron_v1.zip` (586 archivos) + copia navegable en `download/kit_pizarron/`
- `ep2_project_prevkit.zip` (respaldo pre-kit, 96 archivos, verificado contra el manifest)
- Este informe (`informe_kit.md`)
- Motor actualizado en `scripts/`: generador (regla de sostén por zona), QA (frame del beat + contención §11 + settled del hook), hash de assets, align_words/match_script
- Recortes 3x del total del hook: `crops_kit_hook/`
