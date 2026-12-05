#!/usr/bin/env python3
"""align_words.py — Alineación guion↔voz para un episodio (motor del kit).

LIMITACIONES del servicio ASR (ver docs/LECCIONES.md): máx. 30 s por llamada
(por eso se trocea), deriva de idioma por trozo (reintentar con lead-in de
español de 3 s y quitarlo del texto) y limita ráfagas (pausa de 2 s entre
llamadas; si vuelve vacío, esperar).

El servicio de ASR solo acepta audio de 0-30 s: trocea el WAV seco de la
narración en ventanas de 25 s (solapadas 1 s), transcribe cada ventana y
reparte los tiempos de las palabras DENTRO de su ventana de forma
proporcional a los caracteres. Es la primera pasada para un episodio
nuevo; la fidelidad fina de los triggers se hereda del QA de desfase
palabra/audio (≤100 ms por cue).

Uso:
  python3 align_words.py <narracion.wav> <salida_asr.json>
Salida: JSON con {chunks: [{t0, t1, text}], words: [{word, start, end}]}
"""
import json
import os
import re
import subprocess
import sys
import time

WAV, OUT = sys.argv[1], sys.argv[2]
TMP = "/tmp/vid/align_chunks"
SEC = 25.0          # ventana de troceo (el ASR admite 0-30 s)
OVER = 1.0          # solape para no cortar palabras

os.makedirs(TMP, exist_ok=True)
dur = float(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", WAV],
    capture_output=True, text=True).stdout.strip())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", WAV, "-ac", "1", "-ar", "16000",
                "-f", "segment", "-segment_time", str(SEC + OVER),
                "-reset_timestamps", "1", f"{TMP}/ch_%03d.wav"], check=True)

chunks = []
for name in sorted(os.listdir(TMP)):
    if not re.match(r"ch_\d{3}\.wav$", name):  # solo trozos, no auxiliares
        continue
    i = int(name.split("_")[1].split(".")[0])
    t0 = i * (SEC + OVER)
    cdur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
         f"{TMP}/{name}"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["z-ai", "asr", "--file", f"{TMP}/{name}",
                        "-o", f"{TMP}/{name}.json"], capture_output=True, text=True)
    time.sleep(2)  # pausa: el servicio limita ráfagas de llamadas
    text = ""
    try:
        d = json.load(open(f"{TMP}/{name}.json"))
        text = d.get("text", "") if isinstance(d, dict) else str(d)
    except Exception:
        print(f"  aviso: trozo {i} sin JSON ({r.returncode})", file=sys.stderr)
    chunks.append({"t0": round(t0, 2), "t1": round(t0 + cdur, 2), "text": text.strip()})
    print(f"trozo {i:02d} [{t0:6.1f}-{t0+cdur:6.1f}s]: {len(text.split()):3d} palabras")

# primera pasada de tiempos: proporcional a caracteres dentro de la ventana
words = []
for c in chunks:
    # mismos tokens que match_script.py (sin puntuación dentro del token)
    toks = re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ$%]+", c["text"].lower())
    if not toks:
        continue
    weights = [len(t) + 1 for t in toks]
    total = sum(weights)
    span = max(0.1, c["t1"] - c["t0"] - OVER)
    t = c["t0"]
    for tok, w in zip(toks, weights):
        d = span * w / total
        words.append({"word": tok, "start": round(t, 2), "end": round(t + d, 2)})
        t += d

json.dump({"durationSec": round(dur, 2), "chunks": chunks, "words": words},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print(f"\n{len(chunks)} trozos · {len(words)} palabras ASR → {OUT}")
