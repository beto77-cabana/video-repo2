#!/usr/bin/env python3
"""match_script.py — Empareja la transcripción ASR con el guion/palabras del
episodio y mide la fidelidad de una alineación (motor del kit).

Uso:
  python3 match_script.py <asr.json> <referencia>

<referencia> puede ser:
  - un JSON con lista de {word} (script_words.json reconstruido)
  - un .txt de guion
Reporta: % de emparejamiento por secuencia (difflib) y, si la referencia
tiene tiempos, el desfase máximo/media de las palabras emparejadas.
"""
import difflib
import json
import re
import sys


def tokens(txt):
    return re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ$%]+", txt.lower())


asr = json.load(open(sys.argv[1]))
ref_path = sys.argv[2]
if ref_path.endswith(".json"):
    ref_words = json.load(open(ref_path))
    ref = [tokens(w["word"])[0] if tokens(w["word"]) else w["word"].lower()
           for w in ref_words]
    ref_times = [w.get("start") for w in ref_words]
else:
    ref = tokens(open(ref_path).read())
    ref_times = None

asr_words = asr.get("words") or [{"word": t} for t in tokens(" ".join(
    c["text"] for c in asr.get("chunks", [])))]
a = [w["word"].lower() for w in asr_words]
a_times = [w.get("start") for w in asr_words]

# alineación MONÓTONA con huecos: el ASR omite palabras cortas (artículos,
# preposiciones) y eso rompe los bloques contiguos de SequenceMatcher;
# contamos cada palabra de referencia emparejada en orden (recall monótono)
i = 0
emp = 0
pairs = []
VENT = 40  # ventana de búsqueda hacia adelante
for j, rw in enumerate(ref):
    for k in range(i, min(i + VENT, len(a))):
        if a[k] == rw:
            i = k + 1
            emp += 1
            pairs.append((k, j))
            break

pct = 100 * emp / max(1, len(ref))
print(f"ASR: {len(a)} palabras · referencia: {len(ref)} · emparejadas: {emp} "
      f"({pct:.1f} %)")

if ref_times and pairs and a_times and ref_times:
    desv = [abs((a_times[i] or 0) - (ref_times[j] or 0)) for i, j in pairs
            if a_times[i] is not None and ref_times[j] is not None]
    if desv:
        desv.sort()
        p95 = desv[int(0.95 * len(desv)) - 1]
        print(f"desfase por palabra (muestreo proporcional por trozo): "
              f"media {sum(desv)/len(desv):.2f}s · p95 {p95:.2f}s · máx {desv[-1]:.2f}s")
        ok95 = sum(1 for d in desv if d <= 0.15)
        print(f"palabras con desfase <= 0,15 s: {ok95}/{len(desv)} "
              f"({100*ok95/len(desv):.1f} %)")
sys.exit(0 if pct >= 90 else 1)
