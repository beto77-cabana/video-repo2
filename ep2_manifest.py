#!/usr/bin/env python3
"""Manifest de procedencia de los segmentos (download/render_manifest.json).
  add N ID A B DUR SIZE T0 T1 SRC TL  → registra un segmento recién renderizado
  check → verifica los 15 segmentos contra el src/timeline ACTUALES
El montaje exige check OK antes de concatenar."""
import json
import os
import subprocess
import sys

M = "/home/z/my-project/download/render_manifest.json"
HS = "/home/z/my-project/scripts/ep2_hash_src.py"
OUT = "/home/z/my-project/remotion-ep/out"


def load():
    if os.path.exists(M):
        with open(M) as f:
            return json.load(f)
    return {"scenes": {}}


def save(d):
    with open(M, "w") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)


def _hash(what):
    r = subprocess.run(["python3", HS, what], capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL: no pude hashear", what, r.stderr)
        sys.exit(1)
    return r.stdout.strip()


if sys.argv[1] == "add":
    n, sid, a, b, dur, size, t0, t1, src, tl, assets = sys.argv[2:13]
    d = load()
    d["scenes"][f"seg_{int(n):02d}"] = {
        "sceneId": sid,
        "frames": f"{a}-{b}",
        "durationSec": round(float(dur), 3),
        "sizeBytes": int(size),
        "renderStart": int(t0),
        "renderEnd": int(t1),
        "srcHash": src,
        "timelineHash": tl,
        "assetsHash": assets,
    }
    save(d)
elif sys.argv[1] == "check":
    cur, ctl, ca = _hash("tree"), _hash("timeline"), _hash("assets")
    d = load()
    bad = []
    for i in range(1, 16):
        k = f"seg_{i:02d}"
        e = d["scenes"].get(k)
        if not e:
            bad.append(f"{k}: sin entrada en el manifest (no se renderizó en esta corrida)")
            continue
        if e["srcHash"] != cur:
            bad.append(f"{k}: srcHash {e['srcHash'][:12]}… != actual {cur[:12]}… (src cambió después de renderizarlo)")
        if e["timelineHash"] != ctl:
            bad.append(f"{k}: timelineHash != actual")
        if e.get("assetsHash", ca) != ca:
            bad.append(f"{k}: assetsHash != actual (assets cambió después de renderizar)")
        if not os.path.exists(os.path.join(OUT, f"{k}.mp4")):
            bad.append(f"{k}: archivo no existe")
    if bad:
        print("MONTAJE RECHAZADO — segmentos sin procedencia verificable:")
        for b in bad:
            print(" -", b)
        sys.exit(1)
    print("manifest OK: 15/15 segmentos renderizados con el src, el timeline y los assets actuales")
