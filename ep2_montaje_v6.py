#!/usr/bin/env python3
"""Montaje v6 (filter_complex, no demuxer): SOLO concatena segmentos cuya
procedencia esté verificada en download/render_manifest.json (hash del árbol
src/ y del timeline idénticos a los actuales). Después: capítulos reembebidos
+ mux de assets_ep2/mezcla_final.wav (aac 192k) + faststart.
Salida: download/ep2_remotion_v6.mp4 (346,67 s, 30 fps)."""
import json
import os
import subprocess
import sys

R = "/home/z/my-project/remotion-ep"
OUT = f"{R}/out"
DL = "/home/z/my-project/download"
TL = json.load(open(f"{R}/src/data/timeline.json"))
WAV = "/home/z/my-project/assets_ep2/mezcla_final.wav"

# 1) procedencia: el manifest debe dar OK para los 15 segmentos
chk = subprocess.run(["python3", "/home/z/my-project/scripts/ep2_manifest.py", "check"])
if chk.returncode != 0:
    sys.exit("MONTAJE ABORTADO: manifest rechazó los segmentos")

# 2) capítulos ffmetadata desde el timeline usado (idéntico al manifest)
NAMES = {
    "hook": "Hook: Tu vida digital en alquiler",
    "regla": "La regla: tu propio servidor",
    "tool_stirling": "TOP 10: Stirling-PDF",
    "tool_ghost": "TOP 9: Ghost",
    "tool_firefly": "TOP 8: Firefly III",
    "tool_shelf": "TOP 7: Audiobookshelf",
    "tool_navidrome": "TOP 6: Navidrome",
    "tool_vault": "TOP 5: Vaultwarden",
    "tool_paperless": "TOP 4: Paperless-ngx",
    "tool_hass": "TOP 3: Home Assistant",
    "tool_jellyfin": "TOP 2: Jellyfin",
    "tool_nextcloud": "TOP 1: Nextcloud",
    "verdad": "La verdad: dinero vs tiempo",
    "menciones": "Menciones honoríficas",
    "closing": "Cierre y suscripción",
}


def mmss(t):
    m, s = divmod(int(round(t)), 60)
    return f"{m:02d}:{s:02d}"


lines = [";FFMETADATA1", "title=10 Repos que Reemplazan Tu Vida Digital en Alquiler"]
for i, sc in enumerate(TL["scenes"]):
    start = int(round(sc["startSec"] * 1000))
    end = int(round((TL["scenes"][i + 1]["startSec"] if i + 1 < len(TL["scenes"]) else 346.67) * 1000))
    lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={start}", f"END={end}",
              f"title={mmss(sc['startSec'])} {NAMES[sc['id']]}"]
open(f"{OUT}/ep2_chapters.txt", "w").write("\n".join(lines) + "\n")

# 3) concat por filter_complex (los 15 segmentos, re-encode transparente)
N = 15
inputs = []
for i in range(1, N + 1):
    inputs += ["-i", f"{OUT}/seg_{i:02d}.mp4"]
fc = "".join(f"[{i}:v]" for i in range(N)) + f"concat=n={N}:v=1:a=0[v]"
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc,
     "-map", "[v]", "-c:v", "libx264", "-crf", "13", "-preset", "fast",
     "-pix_fmt", "yuv420p", f"{OUT}/video_solo.mp4"], check=True)

# 4) mux audio + capítulos + faststart
FINAL = f"{DL}/ep2_remotion_v6.mp4"
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", f"{OUT}/video_solo.mp4", "-i", WAV,
     "-i", f"{OUT}/ep2_chapters.txt", "-map_metadata", "2", "-map_chapters", "2",
     "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-t", "346.67", "-movflags", "+faststart", FINAL], check=True)

# 5) verificación: duración 346,67 ± 0,5 y 30 fps
d = float(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", FINAL],
    capture_output=True, text=True).stdout.strip())
fps = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
     "stream=avg_frame_rate", "-of", "csv=p=0", FINAL],
    capture_output=True, text=True).stdout.strip()
assert abs(d - 346.67) <= 0.5, f"duración {d}s fuera de tolerancia"
assert fps == "30/1", f"fps {fps} != 30/1"
sz = os.path.getsize(FINAL)
print(f"MONTAJE OK: {FINAL} · {d:.2f}s · {fps} fps · {sz/1e6:.1f} MB")
