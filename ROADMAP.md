# ROADMAP.md

## No migrar (decisiones tomadas)

- **HyperFrames: no.** El motor está verificado con Remotion 4.0.548 y
  renderizado por escenas con procedencia; una migración reabriría el
  calvario de caches y renders silenciosos (LECCIONES L1) sin ganancia medible.
- **Remotion Elements: todavía no.** El empaquetado como Elements no aporta
  nada al pipeline actual (el QA por píxeles y el manifest son nuestros);
  reevaluar solo si hay un caso de edición en Studio.

## Mejoras de CONTENIDO pendientes (no de motor)

- Capturas de producto pendientes: **Firefly III**, **Vaultwarden** y
  **Nextcloud** (las actuales cumplen densidad ≥12 % pero hay versiones
  mejores de sus UI). Sustituir el PNG, re-renderizar ESA escena con el
  script de procedencia y re-medir; el hash de assets del manifest cambia y
  el QA lo exige (regeneración del segmento, no del episodio).

## Motor (deseables, sin urgencia)

- Parametrizar las rutas absolutas de los scripts del motor (hoy ancladas al
  workspace) para que el kit corra desde cualquier raíz.
- `align_words.py`: alineación fina por energía dentro del trozo para bajar
  el error de la primera pasada de ±1-3 s a <0,5 s.
- OCR de los beats con verificación de número esperado (hoy solo "hay cifra").
