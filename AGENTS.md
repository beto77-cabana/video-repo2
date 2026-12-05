# AGENTS.md — kit_pizarron_v1

Motor para los episodios de Pizarrón (canal: repos libres explicados en un
pizarrón de tiza). Episodio de referencia aprobado: **ep2** (congelado).

## Qué es y dónde está cada cosa

- `brands/pizarron/` — la marca: paleta (`theme.ts`), tipografía (`type.ts`),
  constantes de animación (`anim.ts`), voz y música.
- `templates/episodio-repos/` — la plantilla de episodio: estructura de 15
  escenas (`SceneView.tsx`), componentes de tiza (`components/`), el helper
  único de medición de tinta (`layout/centerInk.ts`).
- `episodes/ep2/` — el episodio aprobado: timeline v6, `script_words.json`,
  guiones, manifest congelado, informe, crops de evidencia y audio. Un
  episodio nuevo crea su `episodes/epN/`.
- `public/assets/repos/` — capturas por repo (servidas por Remotion; propiedad
  del episodio). `public/fonts/` — LXGW WenKai (marca).
- `scripts/` — el motor: `scripts/README.md` mapea cada script.
- `docs/` — el conocimiento: **LECCIONES.md** (errores v1→v6 con regla y
  control), **QC.md** (umbrales), **PROMPT_MAESTRO_EPISODIO.md** (flujo),
  **ROADMAP.md**, **guia_estilo_pizarron.md**.
- `skills/pizarron/` — skill propia; `skills/oficiales/` — skills oficiales
  de Remotion (instaladas desde remotion-dev/skills).

## Reglas no negociables (detalle en docs/LECCIONES.md)

1. **El render falla visiblemente o no cuenta** — set -euo pipefail, sin
   pipes sobre remotion, borrar el segmento antes, limpiar la cache, y
   validar exit/log/duración/mtime. Prueba negativa cada sesión. (L1)
2. **Ningún montaje sin procedencia** — manifest por escena con SHA-256 de
   src + timeline + assets; el montaje rechaza hash distinto. (L2)
3. **Verificar un render ≠ verificar el código** — el QA corre sobre
   fotogramas de procedencia verificada, nunca sobre renders viejos. (L3)
4. **El rectángulo se deriva de la tinta** medida en el navegador (helper
   único centerInk, PAD_V=16, roughness 1,0). Python no mide texto para
   alturas; prohibidas las constantes de offset vertical. (L4)
5. **QA sin exenciones**, medido en el momento asentado (fin de tecleo del
   último hijo + 0,5 s). Si el OCR no lee cifra, no hay elipse. (L5)
6. **Una corrección solo se hereda si vive en el generador o el componente**;
   parche a mano sobre el JSON = deuda que el siguiente episodio repite.
   Regeneración diff 0 contra el aprobado. (L6)
7. **assets no es eterno** — respaldo por sesión (zip + WAV seco +
   script_words + guiones) antes de tocar nada. (L7)
8. **El audio final se mezcla del WAV seco**; nunca decodificar un MP4
   terminado como fuente. (L8)
9. **Nada de CSS transition/animation** — useCurrentFrame + interpolate
   clampeado (también cubierto por la skill oficial remotion-markup).
10. **Un fix sin su doc no está terminado** (CONTRIBUTING.md).

## Orden de fases de un episodio

`docs/PROMPT_MAESTRO_EPISODIO.md` es el flujo completo. Síntesis:
respaldo → alinear voz/guion → generar timeline (zonas) → tsc + stills +
prueba negativa → render por tandas con manifest → montaje → QA + medición +
informe.

## QA que debe pasar antes de entregar

```
npx tsc --noEmit                                   # 0 errores
python3 scripts/ep2_qa_ep2.py 1 8                  # >0 controles, 0 fallos
python3 scripts/ep2_qa_ep2.py 9 14                 # >0 controles, 0 fallos
python3 scripts/ep2_qa_ep2.py 15 15                # >0 controles, 0 fallos
python3 scripts/ep2_medir_cajas.py <episodio>.mp4  # exit 0
```

Umbrales exactos: docs/QC.md. Si una fase falla dos veces seguidas, parar y
reportar — no improvisar encima.
