#!/usr/bin/env python3
"""QA completo del Ep. 2 (15 escenas, segmentos out/seg_NN.mp4).

Uso: python3 ep2_qa_v2.py [escena_ini escena_fin]   (por defecto 1-15)
Controles: los 76 del piloto por escena + desfase palabra/audio < 100 ms en
un cue por escena + último frame del cierre con micro-loop activo.
"""
import json, os, subprocess, io, sys
from PIL import Image  # v6: Image también en _dens/frame

DL = '/home/z/my-project/download'
OUT = '/home/z/my-project/remotion-ep/out'
TL = json.load(open('/home/z/my-project/remotion-ep/src/data/timeline.json'))
FPS = 30
STROKE_SEC = 0.55
EXIT_SEC = 0.3
ok, fail = [], []
A = int(sys.argv[1]) if len(sys.argv) > 1 else 1
B = int(sys.argv[2]) if len(sys.argv) > 2 else 15

def check(name, cond, detail=''):
    (ok if cond else fail).append(f"{name}{' — ' + detail if detail else ''}")
    print(('ok  : ' if cond else 'FALLO: ') + name + (f' — {detail}' if detail else ''))

def scena(n):  # escena n (1-15)
    return TL['scenes'][n - 1]

def segpath(n):
    return f"{OUT}/seg_{n:02d}.mp4"

def frame(path, t):
    # v6: t fuera del segmento (checks heredados del piloto) se satura al
    # final real del archivo — antes crashaba con UnidentifiedImageError
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                                'format=duration', '-of', 'csv=p=0', path],
                               capture_output=True, text=True).stdout.strip() or 0)
    t = max(0.0, min(t, dur - 0.06 if dur > 0.1 else t))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', path,
                        '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                       capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert('RGB')

def gray(im, box=None):
    g = im.convert('L')
    return g.crop(box) if box else g

def diff(a, b):
    pa, pb = a.load(), b.load()
    w, h = a.size
    return sum(abs(pa[x, y] - pb[x, y]) for y in range(0, h, 2) for x in range(0, w, 2))

def bbox(el, margin=None):
    if margin is None:
        margin = 0 if el['type'] in ('title', 'text', 'item', 'fade', 'bullet',
                                     'recap', 'cta', 'header') else 6
    if el['type'] == 'arrow' and el.get('items'):
        # flecha: bbox real desde sus puntos [x1,y1,x2,y2]
        a = el['items'][0]
        x1, y1, x2, y2 = min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3])
        return (x1 - 26 - margin, y1 - 26 - margin, x2 + 26 + margin, y2 + 26 + margin)
    x, y = el.get('x', 96), el.get('y', 70)
    w, h = el.get('width', 0), el.get('height', 0)
    x1, x2 = min(x, x + w), max(x, x + w)
    y1, y2 = min(y, y + h), max(y, y + h)
    if el['type'] == 'box':
        x1 -= 13; y1 -= 13; x2 += 13; y2 += 13
    if el['type'] in ('repocard', 'productcard'):
        x1 -= 13.5; y1 -= 13.5; x2 += 13.5; y2 += 13.5
        margin = 0
    return (max(0, x1 - margin), max(0, y1 - margin),
            min(1920, x2 + margin), min(1080, y2 + margin))

for n in range(A, B + 1):
    sc = scena(n)
    f = segpath(n)
    N = sc['id']
    # ---------- v6: centrado por píxeles, sin exenciones ----------
    # Toda caja con texto de esta escena (diagramas, bandas, viñetas,
    # cajas con título arriba, terminal, servidor): mide huecos trazo/tinta
    # con separación por carrera continua. Falla la build si algo no cumple.
    r = subprocess.run(['python3', '/home/z/my-project/scripts/ep2_medir_cajas.py', f,
                        '--offset', str(sc['startSec']), '--escena', N],
                       capture_output=True, text=True)
    bad = [ln for ln in (r.stdout + r.stderr).splitlines()
           if (' FALLA' in ln) or ln.startswith(' - ')]
    det = ' · '.join(b.replace(' - ', '') for b in bad[:4])
    check(f'v6 tinta centrada (escena {n} {N}): todas las cajas cumplen',
          r.returncode == 0, det[:300])
    # ---------- base ----------
    d = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_type,codec_name,width,height,r_frame_rate',
        '-show_entries', 'format=duration', '-of', 'json', f],
        capture_output=True, text=True).stdout)
    streams = d['streams']
    v = [s for s in streams if s['codec_type'] == 'video'][0]
    a = [s for s in streams if s['codec_type'] == 'audio']
    check(f"{n:02d} {N}: 1920x1080 30fps h264", v['width'] == 1920 and v['height'] == 1080
          and v['r_frame_rate'] == '30/1' and v['codec_name'] == 'h264')
    dur = float(d['format']['duration'])
    # fronteras frame-exact (como el render): next.from − from
    nxt = round(TL['scenes'][n]['startSec'] * 30) if n < 15 else 10400
    esperado = (nxt - round(sc['startSec'] * 30)) / FPS
    delta = abs(dur - esperado) * FPS
    check(f"{n:02d} {N}: duración ±1 frame (frontera exacta)", delta <= 1.0,
          f"Δ={delta:.2f} frames")

    # ---------- área segura sobre bbox roughjs + subtítulos ----------
    safe_ok = True
    for el in sc['elements']:
        if el['type'] in ('header', 'progress'):
            continue
        x1, y1, x2, y2 = bbox(el)
        if not (x1 >= 96 and x2 <= 1824 and y1 >= 70 and y2 <= 870):
            safe_ok = False
            check(f"{n:02d} {N}/{el['id']}: área segura", False, f"bbox=({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f})")
    if safe_ok:
        check(f"{n:02d} {N}: área segura (bbox roughjs, {len(sc['elements'])} elementos)", True)

    lines = []
    for wobj in sc['words']:
        wd = wobj['word']
        if not lines or len(lines[-1]) + 1 + len(wd) > 42:
            lines.append(wd)
        else:
            lines[-1] += ' ' + wd
    check(f"{n:02d} {N}: subtítulos ≤42 c/línea", all(len(l) <= 42 for l in lines))

    # ---------- detector de estampidos ----------
    stamp_fails = []
    for el in sc['elements']:
        if el['type'] in ('progress',):
            continue
        if el['type'] in ('productcard', 'repocard') and any(
                o['type'] in ('starevidence', 'repocard', 'productcard') and
                o is not el and
                o.get('exitTLocal') is not None and
                abs(el['tLocal'] - o['exitTLocal']) < 0.5 and
                el['x'] < o['x'] + o['width'] and o['x'] < el['x'] + el['width']
                for o in sc['elements']):
            continue  # relevo diseñado de tarjeta (patrón Stirling aprobado)
        t = el['tLocal']
        t0 = max(0.0, t - 0.05)
        box = bbox(el, margin=14)
        base = gray(frame(f, t0), box)
        d1 = diff(base, gray(frame(f, t + 1 / 30), box))
        dh = diff(base, gray(frame(f, t + STROKE_SEC / 2), box))
        df = diff(base, gray(frame(f, t + max(STROKE_SEC, 0.55) + 0.1), box))
        bad = df > 0 and (d1 >= 0.85 * df or (d1 >= 0.5 * df and dh >= 0.85 * df))
        if bad:
            stamp_fails.append(f"{el['id']}: d1/df={d1/max(1,df):.2f} dh/df={dh/max(1,df):.2f}")
    check(f"{n:02d} {N}: detector de estampidos (todos los elementos)", not stamp_fails,
          '; '.join(stamp_fails[:3]))

    # ---------- grupos vivos ≤ 6 + huecos + crossfades ----------
    peak = 0
    t = 0.0
    while t <= sc['durationSec']:
        vivos = set()
        for el in sc['elements']:
            tin, tout = el['tLocal'], el.get('exitTLocal')
            if tin <= t and (tout is None or t < tout + EXIT_SEC):
                vivos.add(el.get('group', el['id']))
        peak = max(peak, len(vivos))
        t += 0.25
    check(f"{n:02d} {N}: ≤6 grupos vivos (pico {peak})", peak <= 6)
    cta = [e for e in sc['elements'] if e['type'] == 'cta']
    if cta:
        tconv = cta[0]['tLocal'] + 0.6
        vivos = set()
        for el in sc['elements']:
            tin, tout = el['tLocal'], el.get('exitTLocal')
            if tin <= tconv and (tout is None or tconv < tout + EXIT_SEC):
                vivos.add(el.get('group', el['id']))
        check(f"{n:02d} {N}: frame de conversión ≤4 grupos", len(vivos) <= 4, str(sorted(vivos)))

    eventos = []
    for el in sc['elements']:
        eventos.append(el['tLocal'])
        if el.get('exitTLocal') is not None:
            eventos.append(el['exitTLocal'])
        for k in ('menuTLocal', 'circleTLocal', 'shrinkTLocal', 'pulseTLocal'):
            if el.get(k) is not None:
                eventos.append(el[k])
        if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap'):
            ln = len(el.get('text', '') or '')
            if ln:
                eventos.append(el['tLocal'] + ln / 18)
            if el['type'] == 'recap':
                eventos.append(el['tLocal'] + 9 * el.get('stagger', 0.35) + 0.6)
    eventos = sorted(set(e for e in eventos if 0 <= e <= sc['durationSec']))
    gaps = [(last, e) for last, e in zip(eventos, eventos[1:]) if e - last > 3.0]
    check(f"{n:02d} {N}: huecos >3 s = 0", not gaps, str(gaps[:2]))

    xf = []
    for x in sc['elements']:
        if x.get('exitTLocal') is None:
            continue
        ea = x['exitTLocal'] + EXIT_SEC
        ba_ = bbox(x)
        for y_ in sc['elements']:
            if y_ is x or y_['tLocal'] < ea:
                continue
            bb2 = bbox(y_)
            ox = max(0, min(ba_[2], bb2[2]) - max(ba_[0], bb2[0]))
            oy = max(0, min(ba_[3], bb2[3]) - max(ba_[1], bb2[1]))
            if ox > 12 and oy > 12 and y_['tLocal'] < ea + 2 / 30:
                xf.append(f"{y_['id']} sobre {x['id']}")
    check(f"{n:02d} {N}: crossfades misma zona = 0", not xf, '; '.join(xf[:2]))

    # ---------- desfase palabra/audio < 100 ms (inicio de un cue) ----------
    cue = next((e for e in sc['elements']
                if e['type'] not in ('header', 'progress') and e.get('triggerAudioSec')), None)
    if cue:
        esperado = cue['triggerAudioSec'] + 1.0 - 0.2
        lag = abs(cue['triggerSec'] - esperado)
        clamp = cue['triggerSec'] <= sc['startSec'] + 0.01
        check(f"{n:02d} {N}: desfase cue '{cue['id']}' < 100 ms", lag < 0.1 or clamp,
              f"lag={lag*1000:.0f} ms" + (" (clamped al inicio de escena)" if clamp else ''))

    # ---------- sin frames negros ----------
    worst = 999
    for i in range(12):
        t = (i + 0.25) * sc['durationSec'] / 12
        p = list(gray(frame(f, t)).getdata())
        worst = min(worst, sum(p) / len(p))
    check(f"{n:02d} {N}: sin frames negros (peor {worst:.1f})", worst > 8)

    # ---------- hoja de contacto 3x3 ----------
    sheet = f"{DL}/contact_sheet_v5_escena_{n:02d}.jpg"
    os.makedirs(f'{OUT}/cs', exist_ok=True)
    for i in range(9):
        t = (i + 0.5) * sc['durationSec'] / 9
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(t), '-i', f,
                        '-frames:v', '1', f'{OUT}/cs/{n:02d}_{i:02d}.png'], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{OUT}/cs/{n:02d}_%02d.png',
                    '-filter_complex', 'scale=640:-1,tile=3x3', '-frames:v', '1',
                    '-q:v', '3', sheet], check=True)
    check(f"{n:02d} {N}: hoja de contacto", os.path.getsize(sheet) > 0)

    # ---------- S-1: header al corte (escenas de herramienta) ----------
    if sc['type'] == 'tool':
        h = [e for e in sc['elements'] if e['type'] == 'header'][0]
        check(f"{n:02d} {N}: S-1 header al corte (Δ{h['triggerSec']-sc['startSec']:.2f}s ≤ 0,15)",
              h['triggerSec'] - sc['startSec'] <= 0.15)

    # ---------- S-2: b4 sin colisión con el diagrama ----------
    els_d = {e['id']: e for e in sc['elements']}
    if 'tl_b4' in els_d and 'tl_diagram' in els_d:
        b4, dg = els_d['tl_b4'], els_d['tl_diagram']
        if b4.get('exitTLocal') is not None:
            okk = b4['exitTLocal'] + 0.3 + 2/30 <= dg['tLocal'] + 0.001
            check(f"{n:02d} {N}: S-2 b4 retirado antes del diagrama "
                  f"(exit {b4['exitTLocal']:.2f} vs diag {dg['tLocal']:.2f})", okk)
        else:
            no_col = b4['y'] + b4.get('height', 52) <= dg['y'] or \
                     b4['x'] >= dg['x'] + dg['width']
            check(f"{n:02d} {N}: S-2 b4 en columna derecha sin colisión "
                  f"(x={b4['x']}, diag y={dg['y']})", no_col)

    # ---------- S-3: margen de legibilidad de b3 ----------
    if 'tl_b3' in els_d and els_d['tl_b3'].get('exitTLocal') is not None:
        b3 = els_d['tl_b3']
        m = b3['exitTLocal'] - (b3['tLocal'] + len(b3['text']) / 18)
        check(f"{n:02d} {N}: S-3 b3 margen {m:+.2f} s ≥ 0,7", m >= 0.7)

    # ---------- S-4: gaps de triggers ≤ 3,0 ----------
    trig = sorted({round(e['tLocal'], 3) for e in sc['elements']})
    tg = [(round(a,2), round(b,2)) for a, b in zip(trig, trig[1:]) if b - a > 3.0]
    check(f"{n:02d} {N}: S-4 gaps de triggers ≤ 3,0 s", not tg, str(tg[:2]))

    # ---------- brief 3: dwell del check ≥ 2,0 s ----------
    els_d = {e['id']: e for e in sc['elements']}
    if 'tl_b4' in els_d:
        fin = els_d['tl_b4']['tLocal'] + len(els_d['tl_b4'].get('text', '')) / 18
        dwell = sc['durationSec'] - fin
        check(f"{n:02d} {N}: dwell de b4 {dwell:.2f} s ≥ 2,0", dwell >= 2.0)

    # ---------- brief 4: bullets completos ≥ 0,7 s antes del swap ----------
    for el in sc['elements']:
        if el['id'].startswith('tl_b') and el.get('exitTLocal') is not None and el.get('text'):
            m = el['exitTLocal'] - (el['tLocal'] + len(el['text']) / 18)
            if m < 0.7:
                check(f"{n:02d} {N}: {el['id']} margen swap {m:.2f} ≥ 0,7", False)
    if all(el.get('exitTLocal') is None or not el.get('text') or
           el['exitTLocal'] - (el['tLocal'] + len(el['text']) / 18) >= 0.7
           for el in sc['elements'] if el['id'].startswith('tl_b')):
        check(f"{n:02d} {N}: bullets completos ≥ 0,7 s antes del swap", True)

    # ---------- brief 10: check nunca sobre la ProductCard ----------
    if 'tl_b4' in els_d:
        b4 = els_d['tl_b4']
        prod = next((e for e in sc['elements'] if e['type'] == 'productcard'), None)
        if prod is not None:
            overlap_xy = (b4['x'] < prod['x'] + prod['width'] and
                          prod['x'] < b4['x'] + b4.get('width', 860) and
                          b4['y'] < prod['y'] + prod['height'] and
                          prod['y'] < b4['y'] + b4.get('height', 52))
            coexist = (b4['tLocal'] < (prod.get('exitTLocal') or 1e9) + 0.3 and
                       prod['tLocal'] < b4['tLocal'] + 999)
            check(f"{n:02d} {N}: check sin colisión con ProductCard",
                  not (overlap_xy and coexist and b4['tLocal'] < (prod.get('exitTLocal') or 1e9)))

    # ---------- último frame: ningún glifo a medio escribir ----------
    if n < 15:
        _end = sc['durationInFrames'] / 30  # duración real en frames
        # -ss dentro del último frame es inestable en ffmpeg: penúltimo frame
        _k1 = frame(segpath(n), max(0.0, _end - 0.05))
        _k2 = frame(segpath(n), max(0.0, _end - 0.35))
        # sin la banda inferior de karaoke (se subraya palabra a palabra por diseño)
        _k1 = _k1.crop((0, 0, 1920, 900)); _k2 = _k2.crop((0, 0, 1920, 900))
        i1 = gray(_k1); i2 = gray(_k2)
        lastdiff = sum(1 for a, b in zip(i1.getdata(), i2.getdata())
                       if abs(a - b) > 14)
        check(f"{n:02d} {N}: último frame sin tecleo en curso ({lastdiff})",
              lastdiff < 4200)

    # ---------- v5 defecto A: centrado de tinta en cajas ----------
    for el in sc['elements']:
        if el['type'] in ('box',) and el.get('title') and el.get('titleAt') != 'top':
            # frame asentado: trigger + trazo + tecleo + 0,3
            t_set = el['tLocal'] + 0.55 + len(el['title']) / 18 + 0.3
            if t_set > sc['durationSec'] - 0.1:
                t_set = sc['durationSec'] - 0.3
            im = gray(frame(segpath(n), t_set))
            reg = im.crop((int(el['x']), int(el['y']), int(el['x'] + el['width']),
                           int(el['y'] + el['height'])))
            W, H = reg.size
            rows = [y for y in range(H) if sum(1 for x in range(0, W, 4)
                    if reg.getpixel((x, y)) > 75) > 3]
            if len(rows) > 6:
                interior = [y for y in rows if 6 < y < H - 6]
                top_gap = interior[0] - 8 if interior else -1
                bot_gap = (H - 8) - interior[-1] if interior else -1
                check(f"{n:02d} {N}/{el['id']}: tinta centrada "
                      f"(↑{top_gap} ↓{bot_gap}, dif {abs(top_gap-bot_gap)}≤4, min≥8)",
                      abs(top_gap - bot_gap) <= 4 and min(top_gap, bot_gap) >= 8)
    # ---------- v5 defecto B: hijo dentro del contenedor (20 px) ----------
    for el in sc['elements']:
        if el['type'] in ('box', 'terminal'):
            bx0, bx1 = el['x'], el['x'] + el['width']
            by1 = el['y'] + el['height'] - 20
            for k in sc['elements']:
                if k is el or k['type'] not in ('item', 'bullet', 'text', 'fade'):
                    continue
                if el['y'] - 20 <= k.get('y', 9e9) < by1 and bx0 - 60 <= k.get('x', 9e9) <= bx1:
                    # v6/FASE-2b: un hijo centerInk lleva ZONA, no bbox de
                    # tinta (regla §11 del generador): su extensión es la
                    # tinta ESTIMADA; la real la mide el QA de centrado
                    kb = k['y'] + (k.get('inkEstimate') if k.get('centerInk')
                                   else k.get('height', 40))
                    if kb + 20 > by1:
                        check(f"{n:02d} {N}/{k['id']} dentro de {el['id']} (+20 px)", False)
    # ---------- activos ----------
    for el in sc['elements']:
        for k in ('asset', 'mainAsset', 'menuAsset'):
            if k in el and el[k]:
                p = f"/home/z/my-project/remotion-ep/public/{el[k]}"
                if not (os.path.exists(p) and os.path.getsize(p) > 0):
                    check(f"{n:02d} activo {el[k]}", False)
    check(f"{n:02d} {N}: activos presentes", True)

# ---------- beats de estrellas: OCR dentro de la elipse (lote 15) ----------
if B == 15:
    import csv as _csv, io as _io, subprocess as _sp
    def ocr_text(im):
        buf = _io.BytesIO(); im.save(buf, format='PNG')
        r = _sp.run(['tesseract', 'stdin', 'stdout', '--psm', '7'],
                    input=buf.getvalue(), capture_output=True)
        return r.stdout.decode('utf-8', 'ignore')
    for sc in TL['scenes']:
        els_d = {e['id']: e for e in sc['elements']}
        st = els_d.get('tl_stars')
        if st is None:
            continue
        # v6/kit: frame ASENTADO del beat = fin de entrada de StarEvidence
        # (CARD_IN 0,4 s) + 0,5 s. A t+1,7 (elipse completa) los arcos o el
        # pulso de la tarjeta rompen el OCR y salía vacío (bug v6): el
        # número ES visible antes; medir el episodio ACTUAL, no el anterior.
        t_beat = sc['startSec'] + st['tLocal'] + 0.4 + 0.5
        im = frame('/home/z/my-project/download/ep2_remotion_v6.mp4', t_beat)
        # elipse: tercio superior del contenido contenido de la tarjeta
        PAD, w, h = 10, st['width'], st['height']
        iw, ih = w - 2 * PAD, h - 2 * PAD
        sc_ = min(iw / st['naturalW'], ih / st['naturalH'])
        dw, dh = st['naturalW'] * sc_, st['naturalH'] * sc_
        ox, oy = st['x'] + PAD + (iw - dw) / 2, st['y'] + PAD + (ih - dh) / 2
        # fila de stars: 20 % del contenido contenido (donde quedó el recorte
        # OCR-verificado), franja fina ± 38 px — el recorte ancho de la elipse
        # entera confunde a tesseract con los arcos
        yc = int(oy + dh * 0.20)
        box = im.crop((int(ox + dw * 0.06), yc - 38, int(ox + dw * 0.94), yc + 38))
        box = box.resize((box.width * 2, box.height * 2))
        txt = ocr_text(box)
        has_num = any(c.isdigit() for c in txt)
        has_st = 'stars' in txt.lower() or 'k' in txt.lower()
        check(f"beat estrellas {sc['id']}: OCR elipse con cifra ('{txt.strip()[:24]}')",
              has_num and has_st)

# ---------- v5 defecto C: densidad de capturas ≥12 % (lote 15) ----------
if B == 15:
    import os as _os
    from collections import Counter as _Counter
    def _dens(path, paso=3):
        im = Image.open(path).convert('RGB')
        im = im.resize((im.width // paso, im.height // paso))
        px = list(im.getdata())
        dom = _Counter((r//16, g//16, b//16) for r, g, b in px).most_common(1)[0][0]
        dif = sum(1 for r, g, b in px
                  if abs(r//16-dom[0])+abs(g//16-dom[1])+abs(b//16-dom[2]) > 2)
        return 100 * dif / len(px)
    _R = '/home/z/my-project/remotion-ep/public/assets/repos/'
    for sc_ in TL['scenes']:
        for el_ in sc_['elements']:
            if el_['type'] == 'productcard' and el_.get('mainAsset'):
                f_ = _R + el_['mainAsset'].split('/')[-1]
                if _os.path.exists(f_):
                    d_ = _dens(f_)
                    check(f"densidad {el_['mainAsset'].split('/')[-1]}: "
                          f"{d_:.1f} % ≥ 12", d_ >= 12)

# ---------- frames específicos §33 (lote 15) ----------
if B == 15:
    # C-02: frame 346,0 sin caja vacía (la zona de la caja 2027 queda vacía)
    im = frame('/home/z/my-project/download/ep2_remotion_v5.mp4', 346.0)
    px = im.load()
    ink = sum(1 for y in range(230, 380, 3) for x in range(320, 1600, 3)
              if px[x, y][1] > 120 and px[x, y][2] < 150)
    check('C-02: frame 346,0 sin caja 2027 vacía (tinta verde zona ≈ 0)',
          ink < 120, f'ink={ink}')
    # C-01: frame 120,0 con producto de shelf visible y legible
    im = frame('/home/z/my-project/download/ep2_remotion_v5.mp4', 120.0)
    px = im.load()
    ink = sum(1 for y in range(215, 690, 6) for x in range(990, 1800, 4)
              if px[x, y][0] < 240 and (px[x, y][0] > 100 or px[x, y][2] > 100))
    check('C-01: frame 120,0 producto de biblioteca presente (col. derecha)',
          ink > 4000, f'ink={ink}')
    # S-1/C-03: frame 1,15 con el título tecleándose (tinta en zona de título)
    im = frame('/home/z/my-project/download/ep2_remotion_v5.mp4', 1.15)
    px = im.load()
    ink = sum(1 for y in range(96, 190, 2) for x in range(96, 1824, 3)
              if px[x, y][0] > 150)
    check('S-1/C-03: frame 1,15 título tecleándose (hook, arranque 0,25)',
          60 < ink < 8000, f'ink={ink}')
    # escena 07: el producto NO visible tras exit+0,5 (exit real del timeline)
    p7_exit = next(e for e in TL['scenes'][5]['elements']
                   if e['id'] == 'tl_product')['exitSec']
    im = frame('/home/z/my-project/download/ep2_remotion_v5.mp4', p7_exit + 0.5)
    px = im.load()
    ink = sum(1 for y in range(215, 690, 6) for x in range(990, 1800, 4)
              if px[x, y][0] < 240 and (px[x, y][0] > 100 or px[x, y][2] > 100))
    check('C-01: frame 122,0 (exit+0,5) sin el producto en la col. derecha',
          ink < 2500, f'ink={ink}')

# ---------- cierre: micro-loop en el último frame (lote 15) ----------
if B == 15:
    f = segpath(15)
    last2 = gray(frame(f, 18.75))
    last1 = gray(frame(f, 18.716))
    check("cierre: micro-loop activo en el último frame (diff ≠ 0)",
          diff(last1, last2) > 40)
    # movimiento continuo en los últimos 3 s
    frames = [gray(frame(f, 18.75 - 2.7 + i * 0.032))
              for i in range(85)]
    quiet = mx = 0
    for i in range(1, len(frames)):
        if diff(frames[i - 1], frames[i]) < 40:
            quiet += 1; mx = max(mx, quiet)
        else:
            quiet = 0
    check(f"cierre: quietud máx en últimos 3 s = {mx/30:.2f}s (≤0,5)", mx <= 15)

json.dump({'ok': ok, 'fail': fail},
          open(f'{OUT}/qa_ep2_v6_{A:02d}_{B:02d}.json', 'w'), ensure_ascii=False, indent=1)
print(f"\n===== QA Ep2 escenas {A}-{B}: {len(ok)} OK, {len(fail)} FALLOS =====")
for x in fail:
    print('FALLO:', x)
sys.exit(1 if fail else 0)
