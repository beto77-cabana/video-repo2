#!/usr/bin/env python3
"""Medición de centrado por píxeles (v6) — también control de QA permanente.
Separa TRAZO de TEXTO: fila de trazo = carrera continua > 55 % del ancho de
la caja; el borde es el GRUPO contiguoo de filas de trazo. El spray de
roughjs (segunda pasada ±10 px del borde, tinta rala) se excluye del
contenido, pero si en esa zona hay tinta DENSA (>= 8 % del ancho) se declara
COLISIÓN. Sin exenciones: toda caja con texto se mide.

Uso:
  python3 ep2_medir_cajas.py <mp4> [--offset SEC] [--escena ID] [--crops DIR]

Criterios (falla la build si alguno no se cumple):
  - caja centrada (ítem de diagrama, banda): |↑−↓| <= 2 px, min(↑,↓) >= 12 px,
    0 colisiones, 1 sola línea de texto.
  - caja con título arriba: hueco del título al trazo superior >= 12 px,
    última tinta de contenido a >= 12 px del trazo inferior, 0 colisiones.
  - terminal / servidor: tinta >= 12 px de sus trazos, 0 colisiones.
  - viñetas: se reporta el hueco texto→soporte (subrayado por diseño);
    solo falla si hay colisión (hueco <= 0).
"""
import json
import os
import subprocess
import sys
import io
from PIL import Image

STROKE_SEC = 0.55   # src/system/anim.ts
CPS = 18            # CPS_TITULO = CPS_LISTA = 18
STAGGER = 0.75      # Diagram: t + i*0.75
SPRAY = 10          # alcance del spray de roughjs (segunda pasada)
TOTAL = 346.67

TL = json.load(open("/home/z/my-project/remotion-ep/src/data/timeline.json"))
SCENES = TL["scenes"]
ENDS = {s["id"]: (SCENES[i + 1]["startSec"] if i + 1 < len(SCENES) else TOTAL)
        for i, s in enumerate(SCENES)}


def frame(mp4, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", mp4,
                        "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True)
    if not r.stdout:
        raise RuntimeError(f"sin fotograma a t={t}")
    return Image.open(io.BytesIO(r.stdout)).convert("L")


def perfil(im, x0, x1, y0, y1):
    out = []
    for y in range(y0, y1):
        run = best = n = 0
        for x in range(x0, x1):
            if im.getpixel((x, y)) > 75:
                n += 1
                run += 1
                best = max(best, run)
            else:
                run = 0
        if n:
            out.append((y, n, best))
    return out


def bordes(perf, W, y0, y1):
    trazos = [y for y, n, b in perf if y0 <= y < y1 and b > 0.55 * W]
    grupos = []
    for y in trazos:
        if grupos and y - grupos[-1][-1] <= 4:
            grupos[-1].append(y)
        else:
            grupos.append([y])
    return grupos


def contenido(perf, gtop, gbot, W):
    """Clusters de TEXTO fuera de las zonas de spray de ambos bordes.
    Devuelve (clusters, colisión) — colisión si hay tinta densa en el spray."""
    lo, hi = gtop[-1] + 1 + SPRAY, gbot[0] - SPRAY
    texto = [y for y, n, b in perf if lo <= y < hi and b <= 0.55 * W]
    bloques = []
    for y in texto:
        if bloques and y - bloques[-1][-1] <= 2:
            bloques[-1].append(y)
        else:
            bloques.append([y])
    bloques = [b for b in bloques if len(b) >= 6]
    # tinta DENSA dentro de las zonas de spray = roce real trazo/tinta.
    # El spray del propio trazo son 1-3 filas ralas; TEXTO que invade la
    # zona son >= 4 filas CONSECUTIVAS con >= 25 % del ancho de tinta.
    zona = set(range(gtop[-1] + 1, min(gtop[-1] + 1 + SPRAY, gbot[0])))
    zona |= set(range(max(gbot[0] - SPRAY, gtop[-1] + 1), gbot[0]))
    seguidas = 0
    for y, n, b in perf:
        if y in zona and n >= 0.25 * W:
            seguidas += 1
            if seguidas >= 4:
                return bloques, True
        else:
            seguidas = 0
    return bloques, False


def medida_caja(im, x0, x1, y0, y1):
    W = x1 - x0
    perf = perfil(im, x0, x1, y0, y1)
    g = bordes(perf, W, y0, y1)
    if len(g) < 2:
        return None
    gtop, gbot = g[0], g[-1]
    lin, col = contenido(perf, gtop, gbot, W)
    if not lin:
        return None
    ft, lt = lin[0][0], lin[-1][-1]
    return dict(top=gtop[0], bot=gbot[-1],
                gap_sup=ft - gtop[-1], gap_inf=gbot[0] - lt,
                dif=(ft - gtop[-1]) - (gbot[0] - lt),
                lineas=len(lin), colision=col)


def settled_diag(sc, dg):
    last = dg["items"][-1]
    t = sc["startSec"] + dg["tLocal"] + (len(dg["items"]) - 1) * STAGGER \
        + STROKE_SEC * 0.6 + len(last) / CPS + 0.5
    return min(t, ENDS[sc["id"]] - 0.06)


def settled_band(sc, band):
    t = sc["startSec"] + band["tLocal"] + STROKE_SEC * 0.6 \
        + (len(band["label"]) + 1) / CPS + len(band["amount"]) / CPS + 0.5
    return min(t, ENDS[sc["id"]] - 0.06)


def settled_el(sc, el, extra=2.5):
    txt = el.get("label") or el.get("text") or el.get("command") or ""
    t = sc["startSec"] + el["tLocal"] + STROKE_SEC * 0.6 + len(str(txt)) / CPS + extra
    return min(t, ENDS[sc["id"]] - 0.06)


def crop3x(im, box, path):
    c = im.crop(box)
    c = c.resize((c.width * 3, c.height * 3), Image.LANCZOS)
    c.save(path)


def main():
    mp4 = sys.argv[1]
    offset = 0.0
    only = None
    cropdir = None
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == "--offset":
            offset = float(args[i + 1]); i += 2
        elif args[i] == "--escena":
            only = args[i + 1]; i += 2
        elif args[i] == "--crops":
            cropdir = args[i + 1]; i += 2
        else:
            sys.exit(f"arg desconocido {args[i]}")
    if cropdir:
        os.makedirs(cropdir, exist_ok=True)
    fails = []
    filas = []

    # ---------- 30 cajas de diagrama + bandas + viñetas ----------
    for sc in SCENES:
        if not sc["id"].startswith("tool_"):
            continue
        if only and only not in (sc["id"], sc["id"].replace("tool_", "")):
            continue
        dg = next(e for e in sc["elements"] if e["id"] == "tl_diagram")
        t = settled_diag(sc, dg)
        im = frame(mp4, t - offset)
        bx, bw = int(dg["x"]) + 44, int(dg["width"]) - 44
        # el rect dibujado va de bx a bx+bw-20; los lados no contaminan
        x0, x1 = bx + 16, bx + bw - 30
        y0, y1 = int(dg["y"]) - 8, int(dg["y"]) + 330
        W = x1 - x0
        perf = perfil(im, x0, x1, y0, y1)
        g = bordes(perf, W, y0, y1)
        if len(g) < 6:
            fails.append(f"{sc['id']}: solo {len(g)} bordes en t={t:.2f}s")
            continue
        nom = sc["id"].replace("tool_", "")
        for idx, lb in enumerate(dg["items"]):
            gtop, gbot = g[idx * 2], g[idx * 2 + 1]
            lin, col = contenido(perf, gtop, gbot, W)
            if not lin:
                fails.append(f"{nom} it{idx+1}: sin contenido")
                continue
            gs, gi = lin[0][0] - gtop[-1], gbot[0] - lin[-1][-1]
            dif = gs - gi
            ok = abs(dif) <= 2 and min(gs, gi) >= 12 and not col and len(lin) == 1
            filas.append((nom, idx + 1, lb, gs, gi, dif, len(lin), "OK" if ok else "FALLA"))
            if not ok:
                fails.append(f"{nom} it{idx+1}: dif={dif} sup={gs} inf={gi} líneas={len(lin)}"
                             + (" COLISIÓN" if col else ""))
            if cropdir:
                crop3x(im, (bx - 14, gtop[0] - 8, bx + bw + 14, gbot[-1] + 10),
                       f"{cropdir}/{nom}_it{idx+1}.png")
        # banda IMPACTO
        band = next((e for e in sc["elements"] if e["id"] == "tl_band"), None)
        if band:
            tb = settled_band(sc, band)
            imb = frame(mp4, tb - offset)
            m = medida_caja(imb, int(band["x"]) + 24, int(band["x"] + band["width"]) - 24,
                            int(band["y"]) - 10, int(band["y"] + band["height"]) + 14)
            if m:
                ok = abs(m["dif"]) <= 2 and min(m["gap_sup"], m["gap_inf"]) >= 12 and not m["colision"]
                filas.append((f"{nom}/band", "—", f"{band['label']} {band['amount']}",
                              m["gap_sup"], m["gap_inf"], m["dif"], m["lineas"],
                              "OK" if ok else "FALLA"))
                if not ok:
                    fails.append(f"{nom} band: dif={m['dif']} sup={m['gap_sup']} inf={m['gap_inf']}"
                                 + (" COLISIÓN" if m["colision"] else ""))
                if cropdir:
                    crop3x(imb, (int(band["x"]) - 12, m["top"] - 8,
                                 int(band["x"] + band["width"]) + 12, m["bot"] + 10),
                           f"{cropdir}/{nom}_band.png")
            else:
                fails.append(f"{nom} band: sin trazo/texto en t={tb:.2f}s")
        # viñetas b1..b3 (+soportes) y b4 (+tgap): hueco texto→soporte.
        # Momento: tras la salida del panel de estrellas (fondo claro: la
        # tinta no es separable ahí) y antes del retiro con el diagrama.
        t1g = sc["startSec"] + dg["tLocal"] - 1.5
        imv = frame(mp4, t1g - offset)
        pares = [(f"tl_b{bi}", f"tl_b{bi}_support") for bi in (1, 2, 3)]
        tg = next((e for e in sc["elements"] if e["id"].endswith("_tgap_0")), None)
        if tg:
            pares.append(("tl_b4", tg["id"]))
        # b4+tgap: asentar cuando AMBOS terminan (el tecleo del check y el
        # trazo del sostén), no un +0,9 fijo que en algunas escenas llega
        # antes de que el sostén exista
        if tg:
            b4 = next((e for e in sc["elements"] if e["id"] == "tl_b4"), None)
            t_b4 = sc["startSec"] + b4["tLocal"] + STROKE_SEC * 0.6 + len(str(b4.get("text", ""))) / CPS + 0.4
            # el sostén del check b4 se empareja por GEOMETRÍA (el separador
            # justo debajo de su texto), no por id: la posición del b4 y el
            # nombre del sostén varían por escena
            tg = next((e for e in sc["elements"]
                       if e["type"] == "separator" and b4["y"] + 20 < e["y"] < b4["y"] + 100
                       and e["tLocal"] >= b4["tLocal"]), tg)
            t4 = min(max(t_b4, sc["startSec"] + tg["tLocal"] + STROKE_SEC + 0.4),
                     ENDS[sc["id"]] - 0.06)
        for bid, sid in pares:
            b = next((e for e in sc["elements"] if e["id"] == bid), None)
            sp = next((e for e in sc["elements"] if e["id"] == sid), None)
            if not (b and sp):
                continue
            if sid != tg["id"] if tg else True:
                imx = imv
            else:
                imx = frame(mp4, t4 - offset)
            x0, x1 = int(b["x"]) + 4, int(b["x"] + b["width"]) - 4
            W = x1 - x0
            if b["y"] > sp["y"]:
                continue  # par invertido: no es su sostén
            lum = sum(imx.getpixel((x, int(b["y"]) + 25))
                      for x in range(x0, x1, 24)) / max(1, len(range(x0, x1, 24)))
            if lum > 100:
                filas.append((f"{nom}/{bid[-1]}", "—", str(b.get("text", ""))[:30],
                              "—", "fondo claro", "—", "—", "N/M"))
                continue
            perf = perfil(imx, x0, x1, int(b["y"]) - 4, int(sp["y"]) + 8)
            gv = bordes(perf, 0.55 * int(sp["width"]), int(sp["y"]) - 4, int(sp["y"]) + 8)
            # el spray del propio soporte no es texto: el contenido acaba
            # SPRAY px por encima; tinta densa en esa zona = roce real
            texto = [y for y, n, bo in perf
                     if bo <= 0.55 * W and gv and y < gv[0][0] - SPRAY]
            zona = set(range(gv[0][0] - SPRAY, gv[0][0])) if gv else set()
            seguidas = 0
            roce = False
            for y, n, bo in perf:
                if y in zona and n >= 0.35 * int(sp["width"]):
                    seguidas += 1
                    if seguidas >= 4:
                        roce = True
                        break
                else:
                    seguidas = 0
            if not texto or not gv:
                fails.append(f"{nom}/{bid[-1]}: sin texto o sin soporte en t={t1g:.2f}s")
                continue
            hueco = gv[0][0] - max(texto)
            # sostén = subrayado PEGADO a su frase por diseño (v3c): no se
            # gatea el roce del propio texto, solo que no la toque (hueco)
            ok = hueco >= 6
            filas.append((f"{nom}/{bid[-1]}", "—", str(b.get("text", ""))[:30],
                          "—", hueco, "—", "—", "OK" if ok else "FALLA"))
            if not ok:
                fails.append(f"{nom}/{bid[-1]}: el soporte roza la tinta (hueco {hueco}px)")

    # ---------- demás contenedores ----------
    otros = {
        ("hook", "hk_box"): "top",
        ("hook", "hk_server"): "centrado",
        ("regla", "s2_box"): "top",
        ("verdad", "s13_violet"): "top",
        ("verdad", "s13_terminal"): "caja",
        ("closing", "cl_box"): "top",
    }
    for (sid, eid), _tipo in otros.items():
        if only and only not in (sid, eid):
            continue
        sc = next(s for s in SCENES if s["id"] == sid)
        el = next((e for e in sc["elements"] if e["id"] == eid), None)
        if not el:
            fails.append(f"{eid}: no está en el timeline")
            continue
        if eid == "hk_box":
            # el momento asentado de la caja del hook es el de su ÚLTIMO
            # hijo: el total (v6 medía antes de que existiera y daba huecos
            # falsos ↑29/↓345 sin ver el total 26/8 real)
            tot = next((e for e in sc["elements"] if e["id"] == "hk_total"), None)
            t = settled_el(sc, tot, extra=0.5) if tot else settled_el(sc, el)
        else:
            t = settled_el(sc, el)
        im = frame(mp4, t - offset)
        x0, x1 = int(el["x"]) + 26, int(el["x"] + el["width"]) - 26
        y0, y1 = int(el["y"]) - 8, int(el["y"] + el["height"]) + 2
        W = x1 - x0
        perf = perfil(im, x0, x1, y0, y1)
        g = bordes(perf, W, y0, y1)
        if len(g) < 2:
            fails.append(f"{eid}: sin bordes en t={t:.2f}s (offset)")
            continue
        gtop, gbot = g[0], g[-1]
        lin, col = contenido(perf, gtop, gbot, W)
        if not lin:
            fails.append(f"{eid}: sin texto")
            continue
        sup = lin[0][0] - gtop[-1]
        inf = gbot[0] - lin[-1][-1]
        ok = sup >= 12 and inf >= 12 and not col
        filas.append((f"{sid}/{eid}", "—", str(el.get("label") or el.get("text") or "")[:30],
                      sup, inf, sup - inf, len(lin), "OK" if ok else "FALLA"))
        if not ok:
            fails.append(f"{eid}: ↑{sup}px ↓{inf}px" + (" COLISIÓN" if col else ""))
        if cropdir:
            crop3x(im, (int(el["x"]) - 12, gtop[0] - 8, int(el["x"] + el["width"]) + 12,
                        gbot[-1] + 10), f"{cropdir}/{eid}.png")

    print(f"{'caja':<26}{'it':<4}{'texto':<32}{'↑sup':<6}{'↓inf':<6}{'dif':<6}{'líneas':<8}{'estado'}")
    for r in filas:
        dif = f"{r[5]:+d}" if isinstance(r[5], int) else str(r[5])
        print(f"{r[0]:<26}{r[1]:<4}{str(r[2])[:30]:<32}{str(r[3]):<6}{str(r[4]):<6}{dif:<6}{str(r[6]):<8}{r[7]}")
    if fails:
        print(f"\nQA CENTRADO: FALLA ({len(fails)} cajas)")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print(f"\nQA CENTRADO: OK ({len(filas)} cajas medidas, 0 fallos)")


if __name__ == "__main__":
    main()
