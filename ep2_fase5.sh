#!/bin/bash
# FASE 5: montaje + medición completa + QA en tandas sobre ep2_remotion_v6.
# No muere en un fallo de QA: guarda TODO y reporta al final.
set -uo pipefail
cd /home/z/my-project
mkdir -p /tmp/vid

echo "===== MONTAJE ====="
python3 scripts/ep2_montaje_v6.py 2>&1 | tee /tmp/vid/montaje.txt
MONT=$?

echo "===== MEDICIÓN v6 (30 cajas + contenedores + viñetas) ====="
python3 scripts/ep2_medir_cajas.py download/ep2_remotion_v6.mp4 \
  --crops download/crops_v6_herramientas > /tmp/vid/v6_tabla.txt 2>&1
echo "medición exit=$? (tabla en /tmp/vid/v6_tabla.txt)"
tail -4 /tmp/vid/v6_tabla.txt

QAFAIL=0
for t in "1 8" "9 14" "15 15"; do
  set -- $t
  echo "===== QA $1-$2 ====="
  python3 scripts/ep2_qa_ep2.py "$1" "$2" > "/tmp/vid/qa_$1_$2.txt" 2>&1
  rc=$?
  [ $rc -ne 0 ] && QAFAIL=1
  echo "QA $1-$2 exit=$rc · $(grep -c '^ok' /tmp/vid/qa_$1_$2.txt) ok · $(grep -c 'FALLO' /tmp/vid/qa_$1_$2.txt) fallos"
  grep '^FALLO' "/tmp/vid/qa_$1_$2.txt" | head -6
done
echo "===== RESUMEN ====="
echo "montaje exit=$MONT · QAFAIL=$QAFAIL"
ls -la download/ep2_remotion_v6.mp4
echo "FASE 5 COMPLETA"
