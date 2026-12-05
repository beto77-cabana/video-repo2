# CONTRIBUTING.md

## La regla de oro del conocimiento

**Un fix sin su doc no está terminado.** Cuando el agente resuelva un
problema nuevo, el MÉTODO se escribe en `docs/` en el mismo cambio:

- bug de proceso (render/montaje/QA) → nueva entrada en `docs/LECCIONES.md`
  (causa raíz, regla, control) y, si cambia un umbral, en `docs/QC.md`;
- bug de estilo/visual → `docs/guia_estilo_pizarron.md`;
- cambio del flujo de episodio → `docs/PROMPT_MAESTRO_EPISODIO.md`;
- decisión de dirección → `docs/ROADMAP.md`.

Si no hay control de QA que detecte el bug arreglado, el fix se considera
incompleto: añade el control en `scripts/` y conéctalo a una tanda.

## Reglas de cambio

- El episodio aprobado está congelado (timeline + manifest + MP4): los
  cambios de motor se prueban en una escena y se validan por píxeles o diff,
  nunca "por visión".
- Toda corrección de layout vive en el generador (regla de zona) o en el
  componente (geometría de tinta); nunca en el JSON final.
- Sin constantes de offset vertical ni exenciones de QA.
- Commits pequeños con el "porqué" en el mensaje.
