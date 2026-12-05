#!/usr/bin/env python3
"""Hash de procedencia del proyecto Remotion.
  tree     → SHA-256 de todo el árbol remotion-ep/src (rutas+contenido)
  timeline → SHA-256 de src/data/timeline.json
El montaje compara estos hashes con los del manifest antes de concatenar."""
import hashlib
import os
import sys

ROOT = "/home/z/my-project/remotion-ep/src"


def tree_hash():
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames.sort()
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            h.update(os.path.relpath(p, ROOT).encode())
            h.update(hashlib.sha256(open(p, "rb").read()).digest())
    return h.hexdigest()


def timeline_hash():
    return hashlib.sha256(open(os.path.join(ROOT, "data/timeline.json"), "rb").read()).hexdigest()


def assets_hash():
    """v6/kit: hash del árbol public/ (fuentes + capturas del episodio)."""
    h = hashlib.sha256()
    pub = "/home/z/my-project/remotion-ep/public"
    for dirpath, dirnames, filenames in os.walk(pub):
        dirnames.sort()
        for fn in sorted(filenames):
            fp = os.path.join(dirpath, fn)
            h.update(os.path.relpath(fp, pub).encode())
            h.update(hashlib.sha256(open(fp, "rb").read()).digest())
    return h.hexdigest()


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "tree"
    if what not in ("tree", "timeline", "assets"):
        sys.exit("uso: ep2_hash_src.py tree|timeline|assets")
    print(tree_hash() if what == "tree" else timeline_hash())
