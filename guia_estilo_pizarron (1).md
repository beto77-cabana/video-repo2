# Guía de estilo — Pizarrón

Marca: un pizarrón de tiza que explica repos libres. Todo lo visual sale de
estas reglas; los valores viven en `brands/pizarron/` (theme.ts, type.ts,
anim.ts).

## Paleta semántica (theme.ts)

| token | uso |
|---|---|
| `bg` | tablero oscuro (#07090D con viñeta radial) |
| `chalk` | tiza principal (#F4F1E8): títulos de caja, ítems, total |
| `gray` | tiza apagada (#9AA0A6): subtítulo «la factura anual…» |
| `green` | positivo: banda IMPACTO, checks |
| `red` | negativo: la caja del estado de cuenta, el total, el precio |
| `yellow` | énfasis: subrayados del título, sosténes, NINGUNO |
| `violet` | la caja de la verdad (dinero vs tiempo) |

La paleta es SEMÁNTICA: no se elige un color porque sí, se usa el token del
significado (negativo=red, positivo=green, énfasis=yellow).

## Tipografía (type.ts)

Fuente única: **LXGW WenKai** (caligráfica), tres papeles:

- `titulo` — MAYÚSCULAS peso 500 (rótulos condensados): 34-76 px.
- `lista` — minúsculas peso 400 (contenido manuscrito): 40-52 px.
- `codigo` — LXGW WenKai Mono para el terminal (`> docker compose up -d`).
- `karaoke` — peso 500 a 42 px para las palabras en movimiento.

Jerarquía del hook (referencia): título 76 → total 69 → ítems 46 → subtítulo
40. Los títulos de caja autoajustan (mínimo 34 px, luego parten en 2 líneas).
Cualquier texto en pantalla ≥34 px.

## Animación (anim.ts)

- Todo desde `useCurrentFrame()` + `interpolate()` clampeado (nunca CSS
  transition/animation — no renderiza igual).
- Entradas: trazos dibujados a mano (roughjs) en STROKE_SEC=0,55; el texto
  se TECLEA a 18 cps (CPS_TITULO=CPS_LISTA=18) desde el 60 % del trazo.
- Salidas: fade en EXIT_SEC=0,3 (el trazo del marco sale con el contenido).
- El spring SOLO para la entrada de íconos y el pop del total (remate del
  hook): damping 200, stiffness 200.
- Ritmo: cada elemento entra en SU palabra del audio (trigger), nunca libre.
  Nada se renderiza antes de su trigger (ni en gris tenue).

## El pizarrón

- Fondo con viñeta radial + grano sutil (feTurbulence, opacidad 0,05).
- Todo contorno es trazo a mano: roughness 1,0 (las cajas de texto), 1,6 el
  marco general; la banda IMPACTO usa semilla fija (33) para parpadear igual.
- El rect de una caja SIEMPRE se deriva de la tinta medida en el navegador
  (helper centerInk, PAD_V=16): ver LECCIONES L4.

## Layout de escena herramienta (1080p, márgenes 96 px)

- Header del repo + su subrayado amarillo (y≈86-200).
- Tarjeta de captura grande 110-1810 × 210-690 (sale antes del diagrama).
- Viñetas a la izquierda (x=96, ancho 860) con sostén pegado por diseño;
  el check b4 reposa y se retira con aire antes del diagrama.
- Diagrama: zona x=104 y=450 (ancho 852, alto 249): 3 cajas de tinta
  centrada + flecha de numeración; la banda IMPACTO abajo (y=712).
- Progreso vertical en x=1796; capturas de producto en la columna derecha.

## Voz y música

- Voz: narración en off (WAV seco) alineada por palabra (script_words).
- Karaoke de palabras: 42 px, y=880, resaltado por palabra hablada.
- Mezcla: voz + cama musical desde stems; nunca decodificar un MP4 como fuente.
