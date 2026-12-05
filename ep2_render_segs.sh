#!/bin/bash
# Render del episodio por escenas (v6): falla cuando debe fallar.
# - set -euo pipefail: nada de pipes que oculten el código de salida.
# - Borra out/seg_XX.mp4 ANTES de renderizar: nunca se recicla un segmento
#   salvo --reuse "n ..." explícito.
# - Tras cada render: exit 0, sin "An error occurred"/"Error:" en el log,
#   archivo existente, duración ffprobe == esperada ±0,1 s y mtime posterior
#   al inicio de la corrida. Si algo falla, termina nombrando la escena.
# - Cada escena se registra en download/render_manifest.json con el hash del
#   árbol src/ y del timeline en el momento del render.
# - Se limpia la cache de webpack al empezar: el bundle es del código ACTUAL.
# Uso: bash ep2_render_segs.sh <ini> <fin> [--reuse "n ..."]
set -euo pipefail

INI=${1:?uso: ep2_render_segs.sh ini fin [--reuse "n ..."]}
FIN=${2:?falta el fin}
shift 2 || true
REUSE=" "
if [ "${1:-}" = "--reuse" ]; then REUSE=" $2 "; fi

cd /home/z/my-project/remotion-ep
mkdir -p out /tmp/vid

RUN_START=$(date +%s)
SRC_HASH=$(python3 /home/z/my-project/scripts/ep2_hash_src.py tree)
TL_HASH=$(python3 /home/z/my-project/scripts/ep2_hash_src.py timeline)
ASSETS_HASH=$(python3 /home/z/my-project/scripts/ep2_hash_src.py assets)
rm -rf node_modules/.cache

python3 - <<'EOF' > /tmp/seg_ranges.txt
import json
tl = json.load(open('src/data/timeline.json'))
sc = tl['scenes']
for i, s in enumerate(sc):
    a = round(s['startSec'] * 30)
    b = (round(sc[i+1]['startSec'] * 30) - 1) if i+1 < len(sc) else 10399
    print(f"{i+1} {a} {b} {s['id']}")
EOF

while read -r N A B ID; do
  [ "$N" -ge "$INI" ] || continue
  [ "$N" -le "$FIN" ] || continue
  if [[ "$REUSE" == *" $N "* ]]; then
    echo "seg_$N ($ID): --reuse explícito, se conserva el existente"
    continue
  fi
  SEG="out/seg_$(printf '%02d' "$N").mp4"
  ESP=$(python3 -c "print(f'{($B - $A + 1) / 30:.3f}')")
  rm -f "$SEG"          # nunca se reutiliza lo no renderizado en esta corrida
  T0=$(date +%s)
  LOG="/tmp/vid/render_seg_$N.log"
  if ! npx remotion render Ep2 "$SEG" --frames="$A-$B" \
      --codec=h264 --crf=20 --concurrency=2 >"$LOG" 2>&1; then
    echo "FAIL: escena $N ($ID): remotion terminó con error — $LOG"
    tail -8 "$LOG" || true
    exit 1
  fi
  if grep -qE "An error occurred|Error:" "$LOG"; then
    echo "FAIL: escena $N ($ID): el log del render contiene error"
    grep -E "An error occurred|Error:" "$LOG" | head -3
    exit 1
  fi
  if [ ! -s "$SEG" ]; then
    echo "FAIL: escena $N ($ID): $SEG no existe o está vacío"
    exit 1
  fi
  DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SEG")
  if ! python3 -c "import sys; d=float('$DUR'); e=float('$ESP'); sys.exit(0 if abs(d-e)<=0.1 else 1)"; then
    echo "FAIL: escena $N ($ID): duración ${DUR}s != esperada ${ESP}s (±0,1 s)"
    exit 1
  fi
  MTIME=$(stat -c %Y "$SEG")
  if [ "$MTIME" -le "$RUN_START" ]; then
    echo "FAIL: escena $N ($ID): mtime no es posterior al inicio de la corrida (segmento reciclado)"
    exit 1
  fi
  T1=$(date +%s)
  python3 /home/z/my-project/scripts/ep2_manifest.py add \
    "$N" "$ID" "$A" "$B" "$DUR" "$(stat -c%s "$SEG")" "$T0" "$T1" \
    "$SRC_HASH" "$TL_HASH" "$ASSETS_HASH"
  echo "seg_$N ($ID, frames $A-$B): OK ${DUR}s en $((T1 - T0))s de render"
done < /tmp/seg_ranges.txt
echo "SEGMENTOS LISTOS ($INI-$FIN)"
