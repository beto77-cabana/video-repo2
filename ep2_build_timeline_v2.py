#!/usr/bin/env python3
"""Generador v2 del timeline del piloto (timeline_piloto_v2.json).

Convención de tiempos: TODOS los tiempos del JSON están en tiempo de VIDEO
(auditables contra la mezcla); los campos *Local (tLocal, exitTLocal,
menuTLocal, circleTLocal, shrinkTLocal) se derivan restando el inicio de
escena y son los que consumen los componentes.

Reglas del sistema (docs/guia_estilo_pizarron.md):
- triggerSec = palabra.audio + VIDEO_LEAD_SEC - 0.2 (LEAD aplicado UNA vez),
  clampeado al inicio de escena; excepciones documentadas (arranque del hook,
  reglas de zona).
- exitSec por elemento: salida en EXIT_SEC (0,3 s).
- Regla de zona: si un elemento entra en la bbox de otro que sale, la salida
  completa + gap de 2 frames antes de la entrada (sin crossfades).
- Regla de densidad: <= 6 grupos vivos por instante (fondo y subtítulos no
  cuentan); el generador lo audita por muestreo y falla si se viola.
- Huecos: ningún tramo > 3 s sin evento dentro de una escena.
"""
import json
import math as _math, re, sys

WORDS = json.load(open('/home/z/my-project/assets_ep2/script_words.json'))

from PIL import ImageFont

_FONT_T = '/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-Medium.ttf'
_ink_cache = {}

def ink_metrics_full(text, size):
    """Tinta real (como actualBoundingBox del canvas): ascent/descent
    relativos a la línea base, con la FUENTE del render. Memoizado."""
    key = (text, size)
    if key not in _ink_cache:
        f = ImageFont.truetype(_FONT_T, size)
        x0, y0, x1, y1 = f.getbbox(text)
        fa, fd = f.getmetrics()
        _ink_cache[key] = {'ascent': fa - y0, 'descent': y1 - fa,
                           'width': x1 - x0, 'fontAscent': fa, 'fontDescent': fd}
    return _ink_cache[key]

CPS_L = 18      # CPS_LISTA
# v4 (arreglo 1): qué slugs tienen recorte de stars verificado por OCR
import os as _os
_STARS_JSON = '/home/z/my-project/remotion-ep/public/assets/repos/stars_crops.json'
STARS_CROPS = json.load(open(_STARS_JSON)) if _os.path.exists(_STARS_JSON) else {}
RULES_LOG = []  # registro de los movimientos automáticos (informe v4)
LEAD = 1.0
MARGIN = 0.2
EXIT_SEC = 0.3
GAP = 2 / 30

def norm(s):
    return re.sub(r'[.,;:¡!¿?()"\'…·—-]+', '', s.strip().lower())

def find_word(para, word_text, nth=1):
    seen = 0
    for i, w in enumerate(WORDS):
        if w['para'] != para:
            continue
        if norm(w['word']) == norm(word_text):
            seen += 1
            if seen == nth:
                return i, w
    raise SystemExit(f'PALABRA NO ENCONTRADA: para={para} {word_text!r}')

def W(para, word, nth=1):
    """Devuelve (triggerSec VIDEO, índice, palabra)."""
    idx, w = find_word(para, word, nth)
    return w['start'] + LEAD - MARGIN, idx, w['word']

def E(**kw):
    return kw

# ============================ HOOK (para 0, video 0-21) =================
# v5 (defecto B): geometría del total del hook DERIVADA con la tinta medida
# (PIL, misma fuente que el canvas del render): separador a ≥14 px del último
# ítem, tinta del total a 18 px bajo el separador, borde inferior ≥ tinta+24.
# Si algo no cabe, crece hk_box — nunca constantes inventadas.
# v6/FASE-2b (deuda del hook): la geometría del total se asigna como ZONA
# (regla B2), igual que en ImpactBand: el generador ya NO mide texto con PIL
# ni aplica correcciones PIL↔navegador (−20/−12/+24/−300 eliminadas). El
# componente centra la TINTA medida en el navegador dentro de la zona
# [separator abajo, borde inferior del rect − 3].
_HK_ITEM5_BOTTOM = 602 + 56                     # bbox del último ítem
_HK_SEP_TOP = _HK_ITEM5_BOTTOM + 14             # hueco ítem→separador ≥ 14
_HK_BOX_H = 489                                 # zona de la caja (layout)
# tinta ESTIMADA del total para márgenes de layout (§11): PIL sobreestima
# ~5 px frente al navegador (medido v6) — conservador, nunca por debajo
_HK_INK_EST = (ink_metrics_full('$80 USD/MES', 69)['ascent']
               + ink_metrics_full('$80 USD/MES', 69)['descent'])
# fondo del separador dibujado +2 px de aire de layout (medido v6:
_HK_ZONE_TOP = _HK_SEP_TOP - 4 + 8 + 2       # la tinta caía 1,5 px alta)
_HK_ZONE_BOT = 300 + _HK_BOX_H - 20 - 3        # borde inferior del rect − trazo
# v5: la caja crece por el defecto B → el grupo de la nota baja lo justo
# (derivado del borde dibujado, no una constante inventada)
_HK_SHIFT = (300 + _HK_BOX_H - 20) + 20 - 752

HOOK = [
    E(id='hk_title', type='title', group='titulo', kind='titulo',
      text='TU VIDA DIGITAL EN ALQUILER', color='#F4F1E8',
      x=96, y=96, width=1728, height=90, align='center', fontSize=76,
      # ARRANQUE (defecto 3): el título se teclea ANTES de que entre la voz
      # (1,0 s); v1 esperaba a "Haz" (0,8) y dejaba ~0,9 s de tablero vacío.
      cps=18, triggerSec=0.25, exitSec=20.0, animation='type+exit',
      triggerWord='(arranque: antes de "Haz", voz a 1,0 s)', triggerWordIndex=0,
      triggerAudioSec=0.0),
    E(id='hk_underline', type='underline', group='titulo', color='#FFD54A',
      x=460, y=200, width=1000, height=16, animation='draw',
      trigger='digital', exitSec=20.0),
    E(id='hk_gray', type='fade', group='subtitulo',
      text='La factura anual que nunca sumaste', color='#9AA0A6',
      x=96, y=222, width=1728, height=48, align='center', fontSize=40,
      animation='fade+exit', trigger='pagas', exitWord='Ninguno'),
    E(id='hk_box', type='box', group='caja', color='#FF6464',
      x=380, y=300, width=1160, height=_HK_BOX_H, title='ESTADO DE CUENTA MENSUAL',
      titleColor='#FF6464', animation='draw', trigger='cuenta'),
    E(id='hk_item1', type='item', group='caja', text='Netflix — $19.99/mes',
      color='#F4F1E8', x=470, y=378, width=1000, height=56, fontSize=46,
      animation='type', trigger='Netflix'),
    E(id='hk_item2', type='item', group='caja', text='Spotify Familiar — $19.99/mes',
      color='#F4F1E8', x=470, y=434, width=1000, height=56, fontSize=46,
      animation='type', trigger='Spotify'),
    E(id='hk_item3', type='item', group='caja', text='Audible — $14.95/mes',
      color='#F4F1E8', x=470, y=490, width=1000, height=56, fontSize=46,
      animation='type', trigger='Audible'),
    E(id='hk_item4', type='item', group='caja', text='Dropbox — $9.99/mes',
      color='#F4F1E8', x=470, y=546, width=1000, height=56, fontSize=46,
      animation='type', trigger='Dropbox'),
    E(id='hk_item5', type='item', group='caja', text='Gestor de contraseñas — $2.99/mes',
      color='#F4F1E8', x=470, y=602, width=1000, height=56, fontSize=46,
      animation='type', trigger='contraseñas'),
    # Fila propia del total (defecto 4): línea de tiza encima + total debajo
    # (geometría derivada en _HK_* antes de la lista: defecto B)
    E(id='hk_separator', type='separator', group='caja', color='#F4F1E8',
      x=940, y=_HK_SEP_TOP - 4, width=520, height=8,
      animation='draw', trigger='Pero'),
    # C-16: el total a 1,5x (69 px) + pop corto (spring): es el remate del
    # hook y antes competía en jerarquía con los ítems (46 px)
    E(id='hk_total', type='text', group='caja', kind='titulo', text='$80 USD/MES',
      color='#FF6464', x=940, y=_HK_ZONE_TOP, width=520,
      height=_HK_ZONE_BOT - _HK_ZONE_TOP, align='right',
      # v6/FASE-2b: baseline derivado por el COMPONENTE con centerInk
      # (la tinta medida EN el navegador) — el generador solo asigna la zona
      fontSize=69, pop=True, centerInk=True, inkEstimate=_HK_INK_EST,
      animation='type+pop (tinta centrada en zona, centerInk)', trigger='ochenta'),
    # brief 9 / V3-11: el soporte (subrayado de tiza) entra PRIMERO y el
    # tecleo de NINGUNO empieza 0,3 s después — nunca un glifo suelto sin base
    E(id='hk_ninguno_support', type='separator', group='nota', color='#FFD54A',
      triggerDelay=-0.25,
      x=410, y=812 + _HK_SHIFT, width=540, height=6, animation='draw-soporte (brief 9)',
      trigger='Ninguno'),
    E(id='hk_ninguno', type='text', group='nota', kind='titulo',
      text='NINGUNO PARECE GRAVE…', color='#F4F1E8',
      triggerDelay=0.3,
      x=400, y=756 + _HK_SHIFT, width=560, height=48, fontSize=40, animation='type+exit',
      trigger='Ninguno', exitWord='ochocientos'),
    # Elipse (defecto 2): un solo trazo progresivo (v1: 2 subpaths => estampido)
    E(id='hk_ellipse', type='ellipse', group='elipse', color='#FF6464',
      x=1052, y=752 + _HK_SHIFT, width=752, height=66, animation='draw',
      trigger='ochocientos'),
    E(id='hk_ovaltext', type='text', group='elipse', kind='titulo',
      text='MÁS DE $800 USD/AÑO', color='#48D6E8',
      x=1052, y=760 + _HK_SHIFT, width=752, height=52, align='center', fontSize=46,
      animation='type-desde-60%-del-trazo', trigger='ochocientos',
      triggerDelay=0.33),
]

# 5 tachones escalonados (defecto 2): uno por servicio, 17,5→19,0 s.
# La narración NO repite los nombres de los servicios en ese tramo, así que
# el escalonado es fijo de 0,25 s (regla del prompt, punto 6).
STRIKE_X2 = [930, 1110, 920, 910, 1120]
ITEM_Y = [378, 434, 490, 546, 602]
for si in range(5):
    HOOK.append(E(
        id=f'hk_strike{si+1}', type='strike', group='caja', color='#FF6464',
        x=440, y=ITEM_Y[si] + 22, width=STRIKE_X2[si] - 440, height=-10,
        animation='draw-LR-STRIKE_SEC',
        triggerSec=17.5 + si * 0.25,
        triggerWord='(escalón fijo: la narración no repite los servicios)',
        triggerWordIndex=None, triggerAudioSec=None))

HOOK.append(E(id='hk_server', type='server', group='servidor', color='#F4F1E8',
    x=1572, y=420, width=240, height=160, label='SERVIDOR\nAJENO',
    arrowFrom=[1560, 500], arrowTo=[1568, 500], animation='draw',
    trigger='guardan'))
HOOK.append(E(id='hk_teaser', type='fade', group='teaser', kind='titulo',
    text='¿Y SI FUERA TUYO?', color='#FFD54A',
    x=96, y=218, width=1728, height=56, align='center', fontSize=48,
    # PULIDO v3: se dispara en "guardan" (antes de "servidor ajeno") para
    # ganar 0,4 s de aire antes del corte — excepción documentada
    animation='fade', trigger='guardan'))

# ======================= HERRAMIENTA (para 2, video 36,5-63,6) ==========
TOOL = [
    E(id='tl_header', type='header', group='marco', text='TOP 10 · STIRLING-PDF',
      x=96, y=86, width=1728, height=104, animation='type+draw',
      right1='98.0k ⭐', right2='vs ADOBE ACROBAT PRO · ~$22/MES',
      underlineW=700, triggerAtStart=0.1),
    E(id='tl_progress', type='progress', group='marco', position=1,
      x=1796, y=232, width=28, height=500, animation='fade',
      trigger='diez'),
    # Toma de identidad (defecto 1): cabecera a escala legible (nombre ~38px)
    E(id='tl_repo_big', type='repocard', group='repo', enter='rise',
      x=110, y=210, width=1700, height=480,
      asset='assets/repos/stirling-github-header.png',
      animation='frame+fade+scale-CARD_IN', trigger='Stirling',
      exitWord='estrellas'),
    # Toma de estrellas (arreglo 1 / S1): recorte OCR-verificado con la fila
    # «98.0k stars» al 20 % + elipse fija sobre el tercio superior.
    E(id='tl_stars', type='starevidence', group='stars',
      x=110, y=210, width=1700, height=480,
      asset='assets/repos/stirling-github-stars.png',
      naturalW=640, naturalH=200,
      animation='CARD_IN+elipse-fija (fila stars al 20 %, OCR)',
      trigger='estrellas', triggerDelay=EXIT_SEC + GAP,
      exitWord='navegador'),
    # La toma de identidad vuelve como ancla de la composición de trabajo
    E(id='tl_repo_mini', type='repocard', group='repo', enter='rise',
      x=986, y=210, width=790, height=230,
      asset='assets/repos/stirling-github-header.png',
      animation='frame+fade+scale-CARD_IN', trigger='navegador',
      triggerDelay=EXIT_SEC + GAP, exitWord='Docker',
      exitDelay=-(EXIT_SEC + GAP)),
    E(id='tl_b1', type='bullet', group='bullets',
      text='Divide, fusiona, comprime y convierte PDFs', color='#F4F1E8', icon='·',
      x=96, y=220, width=860, height=50, fontSize=40, animation='spring+type',
      trigger='Divides', exitWord='Docker'),
    # Sostén (regla de huecos): subrayado de la palabra clave mientras la voz
    # recita "fusionas, comprimes, conviertes" antes del bullet 2.
    E(id='tl_b1_support', type='separator', group='bullets', color='#FFD54A',
      x=150, y=282, width=380, height=6, animation='draw-sostén',
      trigger='fusionas', exitWord='Docker'),
    # Sostén 2: subrayado de "OCR" mientras la voz termina la frase larga
    # ("...a cualquier documento") antes de entrar el producto.
    E(id='tl_b2_support', type='separator', group='bullets', color='#FFD54A',
      x=150, y=362, width=180, height=6, animation='draw-sostén',
      trigger='documento', exitWord='Docker'),
    E(id='tl_b2', type='bullet', group='bullets',
      text='OCR en tu navegador, sin subir nada', color='#F4F1E8', icon='·',
      x=96, y=300, width=860, height=50, fontSize=40, animation='spring+type',
      trigger='reconocimiento', exitWord='Docker', exitDelay=0.06),
    E(id='tl_b3', type='bullet', group='bullets',
      text='Nada sale de tu computadora', color='#62D98B', icon='✓',
      x=96, y=380, width=860, height=50, fontSize=40, animation='spring+type',
      trigger='archivo', exitWord='Docker', exitDelay=0.12),
    # v5 (defecto C): la captura del producto de Stirling NO pasa el control
    # de densidad (11,0 % en la tarjeta y 5,8 % en la mejor banda: página
    # blanca con un menú diminuto) → sin tarjeta: mini de repo + diagrama.
    # Las cajas 1-2-3 retiran los bullets ya leídos (regla de densidad)
    E(id='tl_diagram', type='diagram', group='diagrama', color='#F4F1E8',
      # v6/B4: el bloque del diagrama creció con BOX_H derivado de tinta
      # (77-83 px por escena) y desbordaba la zona: invadía la banda
      # IMPACTO (~705). La zona sube a y=450 y su alto máximo a 249:
      # el borde inferior dibujado queda ≤ ~700, con 11+ px de aire
      # hasta la banda. CAJA RECOLOCADA (regla B4, registrada).
      x=104, y=450, width=852, height=249, animation='draw-sequential',
      items=['1 · SUBES PDF LOCAL', '2 · STIRLING EN TU SERVIDOR',
             '3 · DESCARGAS SIN NUBE'], trigger='Docker'),
    E(id='tl_b4', type='bullet', group='bullets',
      text='50+ herramientas en un solo contenedor', color='#48D6E8', icon='·',
      x=96, y=220, width=860, height=50, fontSize=40, animation='spring+type',
      trigger='cincuenta'),
    E(id='tl_band', type='impactband', group='impacto', label='IMPACTO',
      amount='$264 USD/AÑO', amountColor='#62D98B', boxColor='#62D98B',
      x=104, y=712, width=1712, height=78, animation='draw+type-60%',
      trigger='doscientos'),
]

# ========================== CIERRE (para 14, video 327,6-346,67) =======
CLOSING = [
    # PULIDO v3: la caja 2027 sale (EXIT_SEC) 0,5 s antes de que entre el
    # CTA — el frame de conversión queda con ≤ 4 grupos vivos.
    E(id='cl_box', type='box', group='caja2027', color='#62D98B',
      x=300, y=220, width=1320, height=170, animation='draw+exit',
      # C-03: al corte de escena +0,1 s (= "En"; antes 328,54 y 2,5 s de vacío)
      trigger='En', exitWord='suscríbete', exitDelay=-0.5),
    # Sostén (regla de huecos): subrayado de la palabra clave "EN 2027"
    # mientras la voz dice "la tecnología más avanzada del mundo".
    E(id='cl_2027_support', type='separator', group='caja2027', color='#FFD54A',
      x=540, y=404, width=840, height=6, animation='draw-sostén (bajo la caja)',
      trigger='tecnología', exitWord='suscríbete', exitDelay=-0.5),
    E(id='cl_boxtext', type='text', group='caja2027', kind='titulo',
      text='EN 2027 YA NO ALQUILAS\nTU VIDA DIGITAL POR PARTES', color='#62D98B',
      x=300, y=252, width=1320, height=130, align='center', fontSize=52,
      animation='type-desde-60%-del-trazo', trigger='En',
      triggerDelay=0.33, exitWord='suscríbete', exitDelay=-0.5),
    E(id='cl_recap', type='recap', group='recap', color='#F4F1E8',
      x=96, y=430, width=1728, height=148, stagger=0.35,
      animation='check-spring+type (sin pre-revelado gris)',
      items=['Stirling-PDF', 'Ghost', 'Firefly III', 'Audiobookshelf', 'Navidrome',
             'Vaultwarden', 'Paperless-ngx', 'Home Assistant', 'Jellyfin', 'Nextcloud'],
      trigger='avanzada', exitWord='ahorró'),
    # Trigger corregido (defecto de sincronía): "máquina" (inicio del
    # concepto), no "diez": entra cuando la voz empieza la frase.
    E(id='cl_amount', type='fade', group='monto',
      text='CORRE EN UNA MÁQUINA DE $10/MES · TÚ CONTROLAS', color='#48D6E8',
      x=96, y=620, width=1728, height=48, align='center', fontSize=42,
      animation='fade', trigger='máquina', exitWord='suscríbete'),
    E(id='cl_terminal', type='terminal', group='terminal',
      text='> docker compose up -d', color='#48D6E8',
      x=560, y=672, width=800, height=92, animation='draw+type-CPS_CODIGO',
      trigger='controlas', shrinkWord='suscríbete'),
    # Regla de zona: la lista sale COMPLETA + gap antes de la pregunta
    E(id='cl_reflect', type='fade', group='pregunta',
      text='¿TU VIDA DIGITAL: ALQUILADA… O TUYA?', color='#A986FF',
      x=96, y=420, width=1728, height=52, align='center', fontSize=44,
      animation='fade', trigger='ahorró', triggerDelay=EXIT_SEC + GAP),
    # CTA (defecto 5): subrayado sobre el ancho FINAL del texto + micro-loop
    # (re-trazo 1,5 s, pulso PIZARRÓN, cursor del terminal parpadeando)
    E(id='cl_cta', type='cta', group='cta',
      text='SUSCRÍBETE · MÁS HERRAMIENTAS LIBRES EN PIZARRÓN',
      pulseWord='PIZARRÓN', x=96, y=505, width=1728, height=64,
      animation='type+underline-synced+microloop', trigger='suscríbete'),
    E(id='cl_progress', type='progress', group='marco', position=10,
      x=1796, y=232, width=28, height=500, animation='fade',
      trigger='veintisiete'),
]

SCENES = [
    dict(id='hook', para=0, type='hook',
         title='Hook — Tu vida digital en alquiler',
         tool=None, elements=HOOK),
    dict(id='regla', para=1, type='regla', title='La regla — tu propio servidor',
         tool=None, elements=[
        E(id='s2_title', type='header', group='marco', text='LA REGLA ES SIMPLE',
          x=96, y=86, width=1728, height=104, animation='type+draw',
          underlineW=640, trigger='Hoy'),
        E(id='s2_box', type='box', group='caja', color='#62D98B',
          x=480, y=300, width=960, height=380, title='TU PROPIO SERVIDOR',
          titleColor='#62D98B', animation='draw', trigger='simple'),
        # C-18: sostén en el hueco real (26,6-29,2) — subrayado amarillo
        # bajo el título de la caja, ligado a "servicio" (27,7)
        E(id='s2_sosten_caja', type='separator', group='caja', color='#FFD54A',
          x=660, y=376, width=600, height=6,
          animation='draw-sostén (C-18: hueco 26,6-29,2)', trigger='servicio'),
        E(id='s2_check1', type='bullet', group='caja',
          text='Si es software en un servidor, el servidor es tuyo',
          color='#62D98B', icon='✓', x=560, y=392, width=820, height=52,
          fontSize=40, animation='spring+type', trigger='servidor'),
        E(id='s2_check2', type='bullet', group='caja',
          text='Un servidor privado: menos de $10 USD/MES',
          color='#62D98B', icon='✓', x=560, y=470, width=820, height=52,
          fontSize=40, animation='spring+type', trigger='privado'),
        # doodle enchufe→candado (regla del guion, Ep. 1)
        E(id='s2_lock_body', type='box', group='candado', color='#F4F1E8',
          x=1520, y=560, width=200, height=140, animation='draw', trigger='tuyo'),
        E(id='s2_lock_arc', type='ellipse', group='candado', color='#F4F1E8',
          x=1560, y=500, width=120, height=70, animation='draw', trigger='tuyo'),
        E(id='s2_lock_text', type='text', group='candado', kind='titulo',
          text='SOBERANÍA', color='#FFD54A', x=1470, y=726, width=300, height=44,
          align='center', fontSize=38, animation='type', trigger='tuyo'),
        E(id='s2_arrow', type='arrow', group='anuncio', color='#FFD54A',
          items=[[1180, 745, 1440, 740]], animation='draw', trigger='Empecemos'),
        E(id='s2_arrow_text', type='text', group='anuncio', kind='titulo',
          text='EMPECEMOS POR EL TOP 10', color='#FFD54A',
          x=960, y=690, width=560, height=44, align='right', fontSize=40,
          animation='type', trigger='Empecemos'),
    ]),
    dict(id='tool_stirling', para=2, type='tool', tool='Stirling-PDF',
         title='TOP 10 · Stirling-PDF vs Adobe Acrobat Pro', elements=TOOL),
    dict(id='tool_ghost', para=3, type='tool', tool='Ghost',
         title='TOP 9 · Ghost vs Substack', elements=None),
    dict(id='tool_firefly', para=4, type='tool', tool='Firefly III',
         title='TOP 8 · Firefly III vs YNAB', elements=None),
    dict(id='tool_shelf', para=5, type='tool', tool='Audiobookshelf',
         title='TOP 7 · Audiobookshelf vs Audible', elements=None),
    dict(id='tool_navidrome', para=6, type='tool', tool='Navidrome',
         title='TOP 6 · Navidrome vs Spotify', elements=None),
    dict(id='tool_vault', para=7, type='tool', tool='Vaultwarden',
         title='TOP 5 · Vaultwarden vs 1Password', elements=None),
    dict(id='tool_paperless', para=8, type='tool', tool='Paperless-ngx',
         title='TOP 4 · Paperless-ngx vs Evernote', elements=None),
    dict(id='tool_hass', para=9, type='tool', tool='Home Assistant',
         title='TOP 3 · Home Assistant vs ecosistemas cerrados', elements=None),
    dict(id='tool_jellyfin', para=10, type='tool', tool='Jellyfin',
         title='TOP 2 · Jellyfin vs Netflix', elements=None),
    dict(id='tool_nextcloud', para=11, type='tool', tool='Nextcloud',
         title='TOP 1 · Nextcloud vs Dropbox+M365', elements=None),
    dict(id='verdad', para=12, type='verdad', title='La verdad — dinero vs tiempo',
         tool=None, elements=[
        E(id='s13_title', type='header', group='marco',
          text='LA VERDAD DEL SELF-HOSTING', x=96, y=86, width=1728, height=104,
          animation='type+draw', underlineW=760, trigger='verdad'),
        E(id='s13_box', type='box', group='caja', color='#F4F1E8',
          x=300, y=240, width=840, height=470, title='PAGAS CON TIEMPO',
          titleColor='#FF6464', animation='draw', trigger='tiempo'),
        E(id='s13_b1', type='bullet', group='caja', text='Tú configuras',
          color='#F4F1E8', icon='·', x=370, y=330, width=700, height=50,
          fontSize=40, animation='spring+type', trigger='configuras'),
        E(id='s13_b2', type='bullet', group='caja', text='Tú actualizas',
          color='#F4F1E8', icon='·', x=370, y=400, width=700, height=50,
          fontSize=40, animation='spring+type', trigger='actualizas'),
        E(id='s13_b3', type='bullet', group='caja', text='Tú respaldas',
          color='#F4F1E8', icon='·', x=370, y=470, width=700, height=50,
          fontSize=40, animation='spring+type', trigger='respaldas'),
        E(id='s13_check', type='bullet', group='caja', text='Soberanía total',
          color='#62D98B', icon='✓', x=370, y=560, width=700, height=50,
          fontSize=42, animation='spring+type', trigger='equipo'),
        E(id='s13_violet', type='box', group='violeta', color='#A986FF',
          x=1210, y=240, width=570, height=250, title='¿CUÁNDO LA NUBE OFRECE MÁS?',
          titleColor='#A986FF', titleSize=33, animation='draw', trigger='apaga'),
        E(id='s13_v1', type='bullet', group='violeta',
          text='Ellos actualizan y respaldan', color='#A986FF', icon='·',
          x=1252, y=352, width=500, height=48, fontSize=33,
          animation='spring+type', trigger='Eso'),
        E(id='s13_v2', type='bullet', group='violeta',
          text='Tú sin equipo técnico', color='#A986FF', icon='·',
          x=1252, y=414, width=500, height=48, fontSize=33,
          animation='spring+type', trigger='Docker'),
        E(id='s13_terminal', type='terminal', group='terminal',
          text='> docker compose up -d', color='#48D6E8',
          x=1210, y=540, width=570, height=90, animation='draw+type-CPS_CODIGO',
          trigger='comando'),
        E(id='s13_oneliner', type='text', group='terminal', kind='titulo',
          text='1 SOLO COMANDO', color='#FFD54A',
          x=1210, y=660, width=570, height=44, align='center', fontSize=42,
          animation='type', trigger='solo'),
        # sostén: línea cian durante la frase larga de Docker
        E(id='s13_support', type='separator', group='terminal', color='#48D6E8',
          x=1240, y=520, width=200, height=6, animation='draw-sostén',
          trigger='Docker'),
    ]),
    dict(id='menciones', para=13, type='menciones', title='Menciones honoríficas',
         tool=None, elements=[
        E(id='s14_title', type='header', group='marco', text='MENCIONES HONORÍFICAS',
          x=96, y=86, width=1728, height=104, animation='type+draw',
          underlineW=700, trigger='Menciones'),
        E(id='s14_box', type='box', group='menciones', color='#48D6E8',
          x=130, y=270, width=1660, height=330, animation='draw',
          trigger='Activepieces'),
        E(id='s14_n1', type='text', group='menciones', kind='titulo',
          text='ACTIVEPIECES', color='#48D6E8', x=190, y=330, width=500,
          height=52, fontSize=46, animation='type', trigger='Activepieces'),
        E(id='s14_b1', type='fade', group='menciones', text='25.8k ⭐',
          color='#FFD54A', x=190, y=400, width=500, height=44, fontSize=42,
          animation='fade', trigger='veinticinco'),
        E(id='s14_v1', type='fade', group='menciones',
          text='vs ZAPIER · sin cobro por tarea', color='#C2C7CC',
          x=190, y=458, width=500, height=38, fontSize=34, animation='fade',
          trigger='automatizar'),
        E(id='s14_n2', type='text', group='menciones', kind='titulo',
          text='UMAMI', color='#48D6E8', x=760, y=330, width=500, height=52,
          fontSize=46, animation='type', trigger='Umami'),
        E(id='s14_b2', type='fade', group='menciones', text='40.5k ⭐',
          color='#FFD54A', x=760, y=400, width=500, height=44, fontSize=42,
          animation='fade', trigger='cuarenta'),
        E(id='s14_v2', type='fade', group='menciones',
          text='vs GOOGLE ANALYTICS · sin cookies', color='#C2C7CC',
          x=760, y=458, width=500, height=38, fontSize=34, animation='fade',
          trigger='analítica'),
        E(id='s14_n3', type='text', group='menciones', kind='titulo',
          text='METABASE', color='#48D6E8', x=1330, y=330, width=400,
          height=52, fontSize=46,
          # C-09: adelantada a "cuarenta" (318,5, paralela a Umami) para
          # dar dwell ≥ 8 s; badge en "Y", vs en "Metabase"
          animation='type', trigger='cuarenta'),
        E(id='s14_b3', type='fade', group='menciones', text='50.8k ⭐',
          color='#FFD54A', x=1330, y=400, width=400, height=44, fontSize=42,
          animation='fade', trigger='Y'),
        E(id='s14_v3', type='fade', group='menciones',
          text='vs TABLEAU · BI en tu BD', color='#C2C7CC',
          x=1330, y=458, width=400, height=38, fontSize=34, animation='fade',
          trigger='Metabase'),
    ]),
    dict(id='closing', para=14, type='closing', title='Cierre — recapitulación y CTA',
         tool=None, elements=CLOSING),
]

# ---------- builder paramétrico de las 8 escenas de herramienta ----------
# Estructura Stirling adaptada: toma de identidad → beat de estrellas (la voz
# las nombra) → tarjeta de producto (imagen real del README) o ancla de
# cabecera (sin imagen útil: regla 8) → bullets → cajas de pasos → banda de
# impacto. Solo los beats que el guion justifica.
TOOL_SCENES = [
    dict(id='tool_ghost', pos=9, name='GHOST', badge='56.0k', word='Ghost',
         right2='vs SUBSTACK · 10% DE TUS INGRESOS', right2_word='Substack',
         product=('ghost-product-main.png', 'plataforma'),
         bullets=[('Blog + newsletter + membresías pagas', 'blog', '#F4F1E8', '·'),
                  ('Publicas en tu propio dominio', 'dominio', '#F4F1E8', '·'),
                  ('Diseño profesional sin código', 'Editor', '#48D6E8', '·'),
                  ('Cero comisión: tus ingresos son tuyos', 'comisión', '#62D98B', '✓')],
         diagram=(['1 · ESCRIBES', '2 · TU DOMINIO / TU MARCA',
                   '3 · MEMBRESÍAS SIN COMISIÓN'], 'suscriptores'),
         band=('EL 10% DE TODO LO QUE GANES', 'negocio')),
    dict(id='tool_firefly', pos=8, name='FIREFLY III', badge='25.4k', word='Firefly',
         right2='vs YNAB · $110/AÑO', right2_word='YNAB',
         product=None, mini_word='presupuesto',
         bullets=[('Presupuestos con reglas automáticas', 'Importas', '#F4F1E8', '·'),
                  ('Importación de extractos bancarios', 'extractos', '#F4F1E8', '·'),
                  ('Reportes y gráficos en tu servidor', 'dinero', '#48D6E8', '·'),
                  ('Finanzas claras sin suscripción anual', 'suscripción', '#62D98B', '✓')],
         diagram=(['1 · EXTRACTO BANCARIO', '2 · REGLAS AUTOMÁTICAS',
                   '3 · PRESUPUESTO CLARO'], 'tablero'),
         band=('$110 USD/AÑO', 'claro')),
    dict(id='tool_shelf', pos=7, name='AUDIOBOOKSHELF', badge='15.2k', word='Audiobookshelf',
         right2='vs AUDIBLE · $14.95/MES', right2_word='Audible',
         # C-01: repo real advplyr/audiobookshelf (advaith1 → 404); producto
         # = DemoLibrary.png del README oficial; foco de portadas al beat 'Detecta'
         product=('shelf-product-main.png', 'audiolibrería'),
         menu_asset='product-focus.png', menu_word='Detecta',
         product_exit='tuyos', product_exit_delay=-0.3,
         bullets=[('Audiolibros y podcasts en tu servidor', 'audiolibrería', '#F4F1E8', '·'),
                  ('App móvil con progreso sincronizado', 'móvil', '#F4F1E8', '·'),
                  ('Respaldo automático desde el teléfono', 'Detecta', '#48D6E8', '·'),
                  ('Tus audiolibros son tuyos, para siempre', 'siempre', '#62D98B', '✓')],
         diagram=(['1 · AUDIOLIBROS PROPIOS', '2 · SERVIDOR EN CASA',
                   '3 · TODOS TUS DISPOSITIVOS'], 'tuyos'),
         band=('$179 USD/AÑO', 'ciento')),
    dict(id='tool_navidrome', pos=6, name='NAVIDROME', badge='25.2k', word='Navidrome',
         right2='vs SPOTIFY FAMILIAR · $19.99/MES', right2_word='Spotify',
         product=('navidrome-product-main.png', 'biblioteca'),
         bullets=[('Tu música FLAC sin recompresión', 'FLAC', '#F4F1E8', '·'),
                  ('Streaming desde tu propia nube', 'nube', '#F4F1E8', '·'),
                  ('Compatible con casi cualquier reproductor', 'reproductor', '#48D6E8', '·'),
                  ('Sin anuncios ni catálogos que desaparecen', 'anuncios', '#62D98B', '✓')],
         diagram=(['1 · BIBLIOTECA FLAC', '2 · NAVIDROME',
                   '3 · CUALQUIER ALTAVOZ'], 'mes'),
         band=('$240 USD/AÑO', 'Doscientos')),
    dict(id='tool_vault', pos=5, name='VAULTWARDEN', badge='72.1k', word='Vaultwarden',
         right2='vs 1PASSWORD · ~$3/MES', right2_word='gestor',
         product=None, mini_word='Bitwarden',
         bullets=[('Servidor Bitwarden escrito en Rust', 'Rust', '#F4F1E8', '·'),
                  ('Corre hasta en una Raspberry Pi', 'liviano', '#F4F1E8', '·'),
                  ('Apps oficiales Bitwarden, cifrado E2E', 'apps', '#48D6E8', '·'),
                  ('Ninguna filtración masiva te afecta', 'filtración', '#62D98B', '✓')],
         diagram=(['1 · CONTRASEÑAS CIFRADAS', '2 · TU MINI-SERVIDOR',
                   '3 · TODOS TUS DISPOSITIVOS'], 'respalda'),
         band=('$36 USD/AÑO + CERO FILTRACIONES', 'tres')),
    dict(id='tool_paperless', pos=4, name='PAPERLESS-NGX', badge='48.9k', word='Paperless',
         right2='vs EVERNOTE · desde ~$10/MES', right2_word='Evernote',
         product=('paperless-product-main.png', 'facturas'),
         bullets=[('Escanea, indexa y archiva documentos', 'escaneados', '#F4F1E8', '·'),
                  ('OCR: todo queda buscable', 'buscable', '#F4F1E8', '·'),
                  ('Etiquetas y correspondientes automáticos', 'correspondientes', '#48D6E8', '·'),
                  ('Tus documentos no entrenan la nube', 'entrenan', '#62D98B', '✓')],
         diagram=(['1 · ESCANEAS', '2 · OCR LOCAL',
                   '3 · ARCHIVO BUSCABLE'], 'carpeta'),
         band=('$120 USD/AÑO', 'veinte')),
    dict(id='tool_hass', pos=3, name='HOME ASSISTANT', badge='92.7k', word='Assistant',
         right2='vs ECOSISTEMAS CERRADOS', right2_word='ecosistemas',
         # v4 (arreglo 7 / S4): dashboard REAL del demo oficial
         # (demo.home-assistant.io, capturado el 4/12/2026)
         product=('hass-product-main.png', 'luces'),
         bullets=[('3,000+ integraciones de todo fabricante', 'integraciones', '#F4F1E8', '·'),
                  ('Escenas, rutinas y automatizaciones', 'Escenas', '#F4F1E8', '·'),
                  ('Funciona SIN internet, en tu casa', 'internet', '#48D6E8', '·'),
                  ('Tu casa no le reporta a nadie', 'reporta', '#62D98B', '✓')],
         diagram=(['1 · TUS DISPOSITIVOS', '2 · AUTOMATIZACIÓN LOCAL',
                   '3 · PRIVACIDAD REAL'], 'gratis'),
         band=('NO ES PLATA, ES CONTROL', 'control')),
    dict(id='tool_jellyfin', pos=2, name='JELLYFIN', badge='60.0k', word='Jellyfin',
         right2='vs NETFLIX ESTÁNDAR · $19.99/MES', right2_word='Netflix',
         # v4 (arreglo 7 / S4): home del docs oficial (jellyfin-docs/images,
         # custom-css-full-header-mod.png) sin el menú lateral salmón
         product=('jellyfin-product-main.png', 'Netflix'),
         bullets=[('Tus películas y series en cualquier pantalla', 'películas', '#F4F1E8', '·'),
                  ('Sin telemetría, sin licencias', 'telemetría', '#F4F1E8', '·'),
                  ('Transcodifica con tu GPU', 'transcodifica', '#48D6E8', '·'),
                  ('Tu biblioteca no desaparece', 'desaparece', '#62D98B', '✓')],
         diagram=(['1 · TU COLECCIÓN', '2 · SERVIDOR JELLYFIN',
                   '3 · TODAS TUS PANTALLAS'], 'subió'),
         band=('$240 USD/AÑO', 'Doscientos')),
    dict(id='tool_nextcloud', pos=1, name='NEXTCLOUD', badge='37.7k', word='Nextcloud',
         right2='vs DROPBOX+M365 · ~$190/AÑO', right2_word='Dropbox',
         product=None, mini_word='Dropbox',
         bullets=[('Archivos, calendario y contactos', 'calendario', '#F4F1E8', '·'),
                  ('Suite de oficina y fotos en tu servidor', 'oficina', '#F4F1E8', '·'),
                  ('Apps móviles oficiales', 'apps', '#48D6E8', '·'),
                  ('Reemplaza varias suscripciones a la vez', 'suscripciones', '#62D98B', '✓')],
         diagram=(['1 · TUS ARCHIVOS', '2 · TU NUBE',
                   '3 · TODOS TUS DISPOSITIVOS'], 'dispositivos'),
         band=('$190 USD/AÑO + SOBERANÍA', 'doscientos')),
]

def build_tool_scene(cfg):
    para = next(sc['para'] for sc in SCENES if sc['id'] == cfg['id'])
    sc_id = cfg['id']
    late_check = W(para, cfg['bullets'][3][1])[0] > W(para, cfg['diagram'][1])[0]
    """Estructura Stirling adaptada a cada escena de herramienta."""
    slug = cfg['id'].replace('tool_', '')
    els = [
        E(id='tl_header', type='header', group='marco',
          text=f"TOP {cfg['pos']} · {cfg['name']}", x=96, y=86, width=1728,
          height=104, animation='type+draw', right1=f"{cfg['badge']} ⭐",
          right2=cfg['right2'], underlineW=700, triggerAtStart=0.1),
        E(id='tl_progress', type='progress', group='marco', position=cfg['pos'],
          x=1796, y=232, width=28, height=500, animation='fade',
          trigger=cfg['word']),
        # toma de identidad del repo; sale al nombrarse "estrellas" (regla de zona)
        E(id='tl_repo_big', type='repocard', group='repo', enter='rise',
          x=110, y=210, width=1700, height=480,
          asset=f'assets/repos/{slug}-github-header.png',
          animation='frame+fade+scale-CARD_IN', trigger=cfg['word'],
          exitWord='estrellas'),
    ]
    # beat de estrellas (arreglo 1 / S1): recorte OCR-verificado con la fila
    # «Nk stars» al 20 % + elipse en coordenadas fijas (sin zoom ni círculo
    # calculado). Si el recorte no pasara OCR, el header hace badgePop.
    stars_ok = slug in STARS_CROPS and STARS_CROPS[slug].get('ok')
    anchor_word = cfg['product'][1] if cfg['product'] else cfg['mini_word']
    if stars_ok:
        # dwell del beat: el ancla (producto/mini) no puede entrar antes de
        # trigger + CARD_IN + 0,25 + STROKE + 1,2 s → retrasar la palabra
        t_est = W(para, 'estrellas')[0] + EXIT_SEC + GAP
        t_anchor = W(para, anchor_word)[0]
        if t_anchor < t_est + 2.6:
            _STOP = {'de', 'la', 'el', 'y', 'a', 'en', 'que', 'con', 'tu',
                      'tus', 'un', 'una', 'es', 'por', 'para', 'más', 'del',
                      'al', 'lo', 'se', 'su', 'sus', 'o', 'u', 'e', 'mi'}
            cand = next((w for w in WORDS if w['para'] == para and
                         len(w['word'].rstrip('.,:;!?')) >= 4 and
                         w['word'].rstrip('.,:;!?').lower() not in _STOP and
                         w['start'] + LEAD - MARGIN >= t_est + 2.6), None)
            if cand is not None:
                anchor_word = cand['word'].rstrip('.,:;!?')
                RULES_LOG.append(f"{sc_id}: anchor '{cfg['product'][1] if cfg['product'] else cfg['mini_word']}' "
                                 f"→ '{anchor_word}' (dwell del beat de estrellas)")
        # la salida del beat (ancla) no puede pisar la entrada del primer
        # bullet (misma zona): si choca, b1 se retrasa a la palabra siguiente
        t_anchor2 = W(para, anchor_word)[0]
        b1w = cfg['bullets'][0][1]
        if W(para, b1w)[0] < t_anchor2 + EXIT_SEC + GAP:
            pw = [(w['word'].rstrip('.,:;!?'), w['start'] + LEAD - MARGIN)
                  for w in WORDS if w['para'] == para]
            cand_b1 = next((w for w in pw if
                            len(w[0]) >= 3 and w[1] >= t_anchor2 + 0.45), None)
            if cand_b1 is not None:
                RULES_LOG.append(f"{sc_id}: b1 '{b1w}' → '{cand_b1[0]}' "
                                 f"(sale el beat de estrellas antes)")
                cfg = dict(cfg)
                cfg['bullets'] = list(cfg['bullets'])
                cfg['bullets'][0] = (cfg['bullets'][0][0], cand_b1[0],
                                     cfg['bullets'][0][2], cfg['bullets'][0][3])
        els.append(E(id='tl_stars', type='starevidence', group='stars',
            x=110, y=210, width=1700, height=480,
            asset=f'assets/repos/{slug}-github-stars.png',
            naturalW=640, naturalH=200,
            animation='CARD_IN+elipse-fija (fila stars al 20 %, OCR)',
            trigger='estrellas', triggerDelay=EXIT_SEC + GAP,
            exitWord=anchor_word))
    else:
        els[0]['badgePopWord'] = 'estrellas'
        RULES_LOG.append(f"{sc_id}: sin recorte de stars verificado → badgePop")
    if cfg['product']:
        # tarjeta del producto: imagen REAL del README, ancla de la derecha
        pe = E(id='tl_product', type='productcard', group='producto',
            x=984, y=210, width=824, height=486,
            mainAsset=f'assets/repos/{slug}-product-main.png',
            animation='frame+fade+scale; producto real del README',
            trigger=cfg['product'][1])
        if cfg.get('menu_asset'):
            # shelf (C-01): biblioteca → foco de portadas en el beat del menú
            pe['menuAsset'] = f'assets/repos/{slug}-{cfg["menu_asset"]}'
            pe['menuWord'] = cfg['menu_word']
        if cfg.get('product_exit'):
            # C-01: sale 0,3 s antes de que entre el diagrama
            pe['exitWord'] = cfg['product_exit']
            pe['exitDelay'] = cfg.get('product_exit_delay', -0.3)
        elif late_check:
            # brief 10 / V3-08: con check tardío en la columna derecha, el
            # producto cede el espacio saliendo con el diagrama (el check
            # entra en la zona ya libre; nunca se dibuja sobre la tarjeta)
            pe['exitWord'] = cfg['diagram'][1]
            pe['exitDelay'] = -0.3
            RULES_LOG.append(f"{sc_id}: producto sale con el diagrama "
                             f"(check tardío en col. derecha)")
        els.append(pe)
    else:
        # sin imagen útil de producto en el README (regla 8): ancla de cabecera
        # S-6/C-11: el badge ya muestra las estrellas — el mini no persiste:
        # sale justo cuando entra el diagrama (columnas distintas, sin solape)
        els.append(E(id='tl_repo_mini', type='repocard', group='repo', enter='rise',
            x=984, y=210, width=790, height=230,
            asset=f'assets/repos/{slug}-github-header.png',
            animation='frame+fade+scale-CARD_IN',
            trigger=cfg['mini_word'], triggerDelay=EXIT_SEC + GAP,
            exitWord=cfg['diagram'][1], exitDelay=0.0))
    # bullets (2 blancos + 1 cian + check verde). El check (b4) colisionaba
    # con el diagrama (y 445-497 vs 470, S-2). Si su palabra llega ANTES del
    # diagrama: sale con el relevo de b1-b3 (−0,4 s: fade completo + gap).
    # Si llega DESPUÉS: vive en la columna derecha (libre justo al salir el
    # mini/producto), sin colisión y hasta el final como conclusión.
    for bi, (txt, word, color, icon) in enumerate(cfg['bullets']):
        is_check = icon == '✓'
        if is_check and late_check:
            els.append(E(id='tl_b4', type='bullet', group='bullets',
                text=txt, color=color, icon=icon, x=1010, y=500,
                width=776, height=54, fontSize=40, animation='spring+type',
                trigger=word))
            continue
        el = E(id=f'tl_b{bi+1}', type='bullet', group='bullets',
            text=txt, color=color, icon=icon, x=96, y=220 + bi * 75,
            width=860, height=52, fontSize=38, animation='spring+type',
            trigger=word)
        if not is_check:
            # C-13: relevo con aire — 0,2 s antes del diagrama (antes: exit =
            # trigger del diagrama → intercambio duro)
            el['exitWord'] = cfg['diagram'][1]
            el['exitDelay'] = -0.2 + bi * 0.06
        else:
            el['exitWord'] = cfg['diagram'][1]
            el['exitDelay'] = -0.4
        els.append(el)
    # v6/B4: zona subida (ver comentario en el template): el bloque derivado
    # de tinta (BOX_H 77-83) no debe invadir la banda IMPACTO (~705).
    els.append(E(id='tl_diagram', type='diagram', group='diagrama',
        color='#F4F1E8', x=104, y=450, width=852, height=249,
        animation='draw-sequential', items=cfg['diagram'][0],
        trigger=cfg['diagram'][1]))
    els.append(E(id='tl_band', type='impactband', group='impacto', label='IMPACTO',
        amount=cfg['band'][0], amountColor='#62D98B', boxColor='#62D98B',
        x=104, y=712, width=1712, height=78, animation='draw+type-60%',
        trigger=cfg['band'][1]))
    return els

for sc in SCENES:
    if sc['elements'] is None:
        cfg = next(c for c in TOOL_SCENES if c['id'] == sc['id'])
        sc['elements'] = build_tool_scene(cfg)

# fronteras de escena = inicio/fin reales de párrafo (nunca corta palabras):
# cada escena arranca 0,3 s antes de la primera palabra de su párrafo
def _scene_starts():
    first = {}
    for w in WORDS:
        p = w['para']
        if p not in first or w['start'] < first[p]:
            first[p] = w['start']
    return {sc['id']: (0.0 if sc['id'] == 'hook'
                      else round(first[sc['para']] + LEAD - 0.3, 3))
            for sc in SCENES}

_STARTS = _scene_starts()
for sc in SCENES:
    sc['startSec'] = _STARTS[sc['id']]
for i, sc in enumerate(SCENES):
    sc['endSec'] = SCENES[i + 1]['startSec'] if i + 1 < len(SCENES) else 346.67

def resolve(sc):
    """Resuelve triggers/exits (tiempo VIDEO) y añade campos *Local."""
    out = []
    for el in sc['elements']:
        el = dict(el)
        # trigger
        if el.pop('triggerAtStart', None) is not None:
            # S-1: el header arranca en el corte de escena (+0,1 s = 3 frames),
            # ligado (como registro) a la primera palabra del párrafo
            first_i = next(i for i, w in enumerate(WORDS) if w['para'] == sc['para'])
            el['triggerWord'] = WORDS[first_i]['word']
            el['triggerWordIndex'] = first_i
            el['triggerAudioSec'] = round(WORDS[first_i]['start'], 3)
            el['triggerSec'] = round(sc['startSec'] + 0.1, 3)
        elif 'trigger' in el:
            t, idx, wd = W(sc['para'], el['trigger'])
            # v4: el delay se CONSERVA (enforce_rules lo reusa al mover palabra)
            t += el.get('triggerDelay', 0.0)
            el['triggerWord'] = wd
            el['triggerWordIndex'] = idx
            el['triggerAudioSec'] = round(WORDS[idx]['start'], 3)
            el['triggerSec'] = round(t, 3)
        if 'triggerSec' not in el:
            raise SystemExit(f"elemento sin trigger: {el.get('id')}")
        if el['triggerSec'] < sc['startSec']:
            el['triggerSec'] = sc['startSec']
        el['tLocal'] = round(el['triggerSec'] - sc['startSec'], 3)
        # exit
        if el.get('exitWord'):
            t2, _, wd2 = W(sc['para'], el['exitWord'])
            t2 += el.get('exitDelay', 0.0)
            el['exitWord_'] = wd2
            el['exitSec'] = round(t2, 3)
        # beats internos
        if el.get('circleTrigger'):
            t3, _, _ = W(sc['para'], el['circleTrigger'])
            el['circleSec'] = round(t3 + el.pop('circleDelay', 0.0), 3)
        if el.get('menuWord'):
            t4, idx4, wd4 = W(sc['para'], el['menuWord'])
            el['menuTriggerWord'] = wd4
            el['menuTriggerWordIndex'] = idx4
            el['menuSec'] = round(t4, 3)
        if el.get('shrinkWord'):
            t5, _, _ = W(sc['para'], el['shrinkWord'])
            el['shrinkSec'] = round(t5, 3)
        if el.get('pulseWord'):
            t6, idx6, wd6 = W(sc['para'], el['pulseWord'])
            el['pulseTriggerWord'] = wd6
            el['pulseTriggerWordIndex'] = idx6
            el['pulseSec'] = round(t6, 3)
        if el.get('badgePopWord'):
            # fallback sin recorte de stars: el badge del header late
            t7, idx7, wd7 = W(sc['para'], el['badgePopWord'])
            el['badgePopTriggerWord'] = wd7
            el['badgePopTriggerWordIndex'] = idx7
            el['badgePopSec'] = round(t7, 3)
        # derivar campos *Local
        for src, dst in (('exitSec', 'exitTLocal'), ('circleSec', 'circleTLocal'),
                         ('menuSec', 'menuTLocal'), ('shrinkSec', 'shrinkTLocal'),
                         ('pulseSec', 'pulseTLocal'),
                         ('badgePopSec', 'badgePopTLocal')):
            if el.get(src) is not None:
                el[dst] = round(el[src] - sc['startSec'], 3)
        out.append(el)
    return out



CPS_T = 18      # CPS_TITULO
CPS_C = 22      # CPS_CODIGO
STROKE = 0.55   # STROKE_SEC


def typing_end_local(el):
    """Fin de tecleo en tiempo local de escena (brief 2)."""
    t = el['tLocal']
    if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap', 'fade'):
        n = len(el.get('text') or '')
        return t + n / CPS_L if n else t
    if el['type'] == 'terminal':
        return t + len(el.get('text') or '') / CPS_C
    if el['type'] == 'impactband':
        full = len(el.get('label', '')) + 2 + len(el.get('amount', ''))
        return t + STROKE * 0.6 + full / CPS_T
    if el['type'] == 'box':
        n = len(el.get('title') or '')
        return t + STROKE * 0.6 + (n / CPS_T if n else 0)
    if el['type'] == 'header':
        return t + len(el.get('text') or '') / CPS_T
    if el['type'] == 'diagram':
        return t + 1.5 + STROKE * 0.6 + len(el['items'][-1]) / CPS_T
    return t


def _para_words(sc):
    return [(i, w) for i, w in enumerate(WORDS) if w['para'] == sc['para']]


def walk_back(sc, el, fits, min_t=0.1):
    """Brief 2: adelanta el trigger a la palabra anterior disponible hasta
    que fits(el) es cierto. Devuelve True si movió la palabra."""
    if el.get('triggerWordIndex') is None:
        return False
    pw = _para_words(sc)
    idx = el['triggerWordIndex']
    moved = False
    while not fits(el):
        pos = next((k for k, (i, _) in enumerate(pw) if i == idx), None)
        if pos is None or pos == 0:
            break
        idx = pw[pos - 1][0]
        w = WORDS[idx]
        el['triggerWord'] = w['word']
        el['triggerWordIndex'] = idx
        el['triggerAudioSec'] = round(w['start'], 3)
        el['triggerSec'] = round(max(w['start'] + LEAD - MARGIN +
                                      el.get('triggerDelay', 0.0),
                                      sc['startSec'] + min_t), 3)
        el['tLocal'] = round(el['triggerSec'] - sc['startSec'], 3)
        moved = True
    return moved


def enforce_rules(sc):
    """Reglas del brief (Fase 2): fin de tecleo, dwell de b4, swap
    bullets→diagrama y contenedores vacíos. Todo automático y registrado."""
    end = sc['endSec'] - sc['startSec']
    els = sc['elements']
    # ---- brief 2: fin de tecleo ≤ end − 0,5 (walk-back; luego recorte) ----
    for el in els:
        if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap',
                          'fade', 'terminal', 'impactband', 'box', 'header',
                          'diagram'):
            lim = end - 0.5
            if typing_end_local(el) > lim:
                antes = el['triggerWord']
                if not walk_back(sc, el, lambda e: typing_end_local(e) <= lim):
                    # primera palabra posible y aún no cabe → recortar texto
                    cps = CPS_C if el['type'] == 'terminal' else CPS_L
                    # el título de caja es tipografía de título
                    if el['type'] in ('box', 'header', 'diagram'):
                        cps = CPS_T
                    maxn = int((lim - el['tLocal']) * cps)
                    if maxn < 8:
                        maxn = 8
                    if el.get('text') and len(el['text']) > maxn:
                        recorte = el['text'][:maxn - 1].rstrip() + '…'
                        RULES_LOG.append(
                            f"{sc['id']}/{el['id']}: texto recortado "
                            f"«{el['text']}» → «{recorte}» (brief 2)")
                        el['text'] = recorte
                else:
                    RULES_LOG.append(
                        f"{sc['id']}/{el['id']}: trigger '{antes}' → "
                        f"'{el['triggerWord']}' (fin de tecleo ≤ end−0,5)")
                if el['id'] == 'tl_diagram' and antes != el['triggerWord']:
                    # el diagrama se movió: los exits de los bullets siguen a
                    # la palabra NUEVA del diagrama (regla 4: D ≥ max exits)
                    for e in els:
                        if e['id'].startswith('tl_b') and \
                           e.get('exitWord') is not None and \
                           e.get('exitDelay') is not None:
                            t2, _, _ = W(sc['para'], el['triggerWord'])
                            e['exitSec'] = round(t2 + e['exitDelay'], 3)
                            e['exitTLocal'] = round(e['exitSec'] -
                                                    sc['startSec'], 3)
    # ---- brief 3: dwell del check b4 ≥ 2,0 s ----
    b4 = next((e for e in els if e['id'] == 'tl_b4'), None)
    if b4 is not None:
        lim = end - 2.0
        if typing_end_local(b4) > lim:
            antes = b4['triggerWord']
            if walk_back(sc, b4, lambda e: typing_end_local(e) <= lim):
                RULES_LOG.append(
                    f"{sc['id']}/tl_b4: trigger '{antes}' → "
                    f"'{b4['triggerWord']}' (dwell ≥ 2,0 s)")
            elif b4.get('text'):
                maxn = int((lim - b4['tLocal']) * CPS_L)
                if maxn < 8:
                    maxn = 8
                if len(b4['text']) > maxn:
                    recorte = b4['text'][:maxn - 1].rstrip() + '…'
                    RULES_LOG.append(
                        f"{sc['id']}/tl_b4: texto recortado «{b4['text']}» → "
                        f"«{recorte}» (dwell ≥ 2,0 s)")
                    b4['text'] = recorte
    # ---- brief 4: exit de cada bullet ≥ fin de tecleo + 0,7 s ----
    dg = next((e for e in els if e['id'] == 'tl_diagram'), None)
    if dg is not None:
        with_exit = [e for e in els if e['id'].startswith('tl_b') and
                     e.get('exitTLocal') is not None]
        viol = [e for e in with_exit
                if e['exitTLocal'] < typing_end_local(e) + 0.7]
        def _walk_violating(sc, viol_els):
            # 2) el diagrama no cabe más tarde → adelantar los bullets
            for e in viol_els:
                ant = e['triggerWord']
                if walk_back(sc, e, lambda x, _e=e: _e['exitTLocal'] >=
                             typing_end_local(_e) + 0.7):
                    RULES_LOG.append(
                        f"{sc['id']}/{e['id']}: trigger '{ant}' → "
                        f"'{e['triggerWord']}' (swap con aire)")
        if viol:
            # 1) retrasar el diagrama: exit = D + delay → D ≥ fin + 0,7 − delay
            need = max(typing_end_local(e) + 0.7 - e.get('exitDelay', 0.0)
                       for e in with_exit)
            dg_lim = end - 0.5 - (1.5 + STROKE * 0.6 +
                                  len(dg['items'][-1]) / CPS_T)
            if need <= dg_lim:
                cand = next((i for i, w in _para_words(sc)
                             if sc['startSec'] + need + 0.1 <=
                             w['start'] + LEAD - MARGIN <=
                             sc['startSec'] + dg_lim), None)
                if cand is not None:
                    w = WORDS[cand]
                    antes = dg['triggerWord']
                    dg['triggerWord'] = w['word']
                    dg['triggerWordIndex'] = cand
                    dg['triggerAudioSec'] = round(w['start'], 3)
                    dg['triggerSec'] = round(w['start'] + LEAD - MARGIN, 3)
                    dg['tLocal'] = round(dg['triggerSec'] - sc['startSec'], 3)
                    RULES_LOG.append(
                        f"{sc['id']}/tl_diagram: '{antes}' → '{w['word']}' "
                        f"(bullets completos ≥ 0,7 s antes del swap)")
                    for e in with_exit:
                        e['exitSec'] = round(dg['triggerSec'] +
                                             e.get('exitDelay', 0.0), 3)
                        e['exitTLocal'] = round(e['exitSec'] -
                                                sc['startSec'], 3)
            else:
                _walk_violating(sc, viol)
            # re-chequeo: candidato inexistente o insuficiente → bullets
            viol2 = [e for e in with_exit
                     if e['exitTLocal'] < typing_end_local(e) + 0.7]
            if viol2:
                _walk_violating(sc, viol2)
    # ---- v5 §11: margen de 20 px de todo hijo al borde interior ----
    for box in [e for e in els if e['type'] in ('box', 'terminal')]:
        bx0, bx1 = box['x'], box['x'] + box['width']
        by1 = box['y'] + box['height'] - 20
        # hijo real: su TOP cae DENTRO del interior de la caja (elementos que
        # solo están debajo o al lado no cuentan: no son contenido)
        kids = [e for e in els if e is not box and
                e['type'] in ('item', 'bullet', 'text', 'separator', 'fade') and
                box['y'] - 20 <= e.get('y', 99999) < by1 and
                bx0 - 60 <= e.get('x', 99999) <= bx1]
        if kids:
            box['titleAt'] = 'top'  # v5: cajas con hijos → título arriba (medido)
        for k in kids:
            # v6/FASE-2b: un hijo centerInk lleva ZONA, no bbox de tinta: su
            # extensión para este margen es la tinta ESTIMADA (PIL, sobre-
            # estima ~5 px: conservadora), no la zona — si no, la caja
            # crece por la zona y la tinta queda asimétrica
            kbot = k['y'] + (k.get('inkEstimate') if k.get('centerInk')
                             else k.get('height', 40))
            if kbot + 20 > by1:
                grow = kbot + 20 - by1
                box['height'] += grow
                by1 += grow
                RULES_LOG.append(f"{sc['id']}/{box['id']}: altura +{grow}px "
                                 f"(hijo {k['id']} a <20 px del borde interior)")

    # ---- brief 11: contenedor dibujado con el contenido a > 2,5 s ----
    for box in [e for e in els if e['type'] in ('box', 'terminal')]:
        bx = box.get('x', 0), box.get('y', 0)
        bw, bh = box.get('width', 0), box.get('height', 0)
        kids = [e for e in els if e is not box and e['type'] in
                ('bullet', 'item', 'text') and
                e.get('tLocal', 0) > box['tLocal'] and
                bx[0] - 40 <= e.get('x', 9999) <= bx[0] + bw + 40 and
                bx[1] - 30 <= e.get('y', 9999) <= bx[1] + bh + 30]
        if not kids:
            continue
        kid = min(kids, key=lambda e: e['tLocal'])
        if kid['tLocal'] > box['tLocal'] + 2.5:
            antes = kid['triggerWord']
            if walk_back(sc, kid, lambda e, _b=box: e['tLocal'] <=
                         _b['tLocal'] + STROKE + 1.0):
                RULES_LOG.append(
                    f"{sc['id']}/{kid['id']}: trigger '{antes}' → "
                    f"'{kid['triggerWord']}' (caja sin vacío > 1,0 s)")


def insert_sostenes(sc):
    """Regla de huecos: > 3 s sin evento → sostén visual ligado a la palabra
    en curso (subrayado de tiza del elemento activo o pulso 1,00→1,03 de la
    tarjeta activa). Nunca inventa datos: solo subraya/pulsa lo que ya existe.
    """
    els = sc['elements']
    words_v = [(w['word'], w['start'] + LEAD - sc['startSec'],
                w['end'] + LEAD - sc['startSec'], i)
               for i, w in enumerate(WORDS) if w['para'] == sc['para']]

    def eventos():
        ev = []
        for el in els:
            ev.append(el['tLocal'])
            if el.get('exitTLocal') is not None:
                ev.append(el['exitTLocal'])
            for k in ('menuTLocal', 'circleTLocal', 'shrinkTLocal', 'pulseTLocal'):
                if el.get(k) is not None:
                    ev.append(el[k])
            if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap'):
                n = len(el.get('text', '') or '')
                if n:
                    ev.append(el['tLocal'] + n / 18)
                if el['type'] == 'recap':
                    ev.append(el['tLocal'] + 9 * el.get('stagger', 0.35) + 0.6)
        return sorted(set(round(e, 3) for e in ev if 0 <= e <= sc['endSec'] - sc['startSec']))

    added = 0
    _end = sc['endSec'] - sc['startSec']
    for _ in range(4):
        gaps = []
        ev = [e for e in eventos() if e <= _end - 0.7]
        last = ev[0]
        for e in ev[1:]:
            if e - last > 3.0:
                gaps.append((last, e))
            last = e
        if not gaps:
            break
        for (a, b) in gaps:
            mid = (a + b) / 2
            # ancla temprana: primera palabra que EMPIEZA >=1 s dentro del
            # hueco (así el hueco queda partido en dos tramos < 3 s) y que
            # no sea la palabra final del hueco
            tw = next((w for w in words_v if a + 1.0 <= w[1] <= b - 0.8), None)
            if tw is None:
                tw = next((w for w in words_v if w[1] <= mid < w[2]), None)
            if tw is None:
                continue
            act = None
            for el in els:
                if el['type'] in ('separator', 'progress'):
                    continue  # sosténes y chrome nunca son el elemento activo
                tin, tout = el['tLocal'], el.get('exitTLocal')
                if tin <= mid and (tout is None or mid < tout + EXIT_SEC):
                    act = el
            vt = round(tw[1], 3)
            if act and act['type'] in ('repocard', 'productcard') and \
               act.get('pulseTLocal') is None:
                # pulso de escala del elemento activo (1,00→1,03)
                act['pulseTLocal'] = vt
                act['pulseSec'] = round(vt + sc['startSec'], 3)
                act['pulseTriggerWord'] = tw[0]
                act['pulseTriggerWordIndex'] = tw[3]
                added += 1
                continue
            # subrayado de tiza bajo el bullet activo; si no hay bullet:
            # pulso de tarjeta viva (repocard/productcard, que lo soportan),
            # o subrayado bajo la tarjeta/texto activo. Nunca la línea suelta
            # bajo el header (huérfanos N-09/N-11).
            if act and act['type'] == 'bullet':
                x, y, w = act['x'] + 54, act['y'] + act.get('height', 52) - 8, 240
                grp = act.get('group', 'sosten')
            elif act and act['type'] in ('repocard', 'productcard') and \
                 act.get('pulseTLocal') is None:
                act['pulseTLocal'] = vt
                act['pulseSec'] = round(vt + sc['startSec'], 3)
                act['pulseTriggerWord'] = tw[0]
                act['pulseTriggerWordIndex'] = tw[3]
                added += 1
                continue
            elif act and act['type'] in ('repocard', 'productcard',
                                         'starevidence'):
                x, y, w = act['x'] + 60, act['y'] + act['height'] - 6, 300
                grp = act.get('group', 'sosten')
            elif act and act['type'] == 'diagram':
                # sostén bajo la última caja del diagrama (nunca junto al
                # numeral: fuera de las cajas, CRE-02a)
                # v6/B4: posición relativa a la ZONA del diagrama (regla del layout,
                # no offset de corrección): a 260 px del inicio de la zona
                # queda 15-33 px por debajo del borde inferior de la última
                # caja según su altura (BOX_H 77-83). El +240 fijo antiguo
                # se calibró con la zona y=470 y tras subirla a y=450 caía
                # dentro de la caja 3.
                x, y, w = act['x'] + 80, act['y'] + 260, 300
                grp = 'diagrama'
            elif act and act['type'] == 'header':
                # solo puede ocurrir en los primeros compases (es el último
                # vivo): subrayado de énfasis bajo el título
                x, y, w = 110, 170, 400
                grp = 'marco'
            elif act and act['type'] == 'box':
                # bajo el título DENTRO de la caja (patrón C-18), nunca en el
                # borde ni en la zona del numeral
                x, y, w = (act['x'] + 60,
                           act['y'] + act.get('titleY', 12) +
                           act.get('titleSize', 44) + 14, 300)
                grp = act.get('group', 'sosten')
            elif act and act['type'] in ('text', 'title', 'item', 'fade'):
                x, y, w = act['x'] + 40, act['y'] + act.get('height', 40) - 4, 260
                grp = act.get('group', 'sosten')
            else:
                continue
            sost_ev = E(
                id=f"{sc['id']}_sosten_{added}", type='separator', group=grp,
                color='#FFD54A', x=x, y=y, width=w, height=6,
                animation='draw-sostén (regla de huecos)',
                triggerWord=tw[0], triggerWordIndex=tw[3],
                triggerAudioSec=round(tw[1] + sc['startSec'] - LEAD, 3),
                triggerSec=round(vt + sc['startSec'], 3), tLocal=vt)
            # brief 8 / V3-12: el sostén sale JUNTO con su bullet o su caja —
            # el exit se copia ya resuelto (exitWord nunca se resuelve post-pase)
            if act and act.get('exitSec') is not None:
                sost_ev['exitSec'] = act['exitSec']
                sost_ev['exitTLocal'] = act['exitTLocal']
            els.append(sost_ev)
            added += 1
    return added

def insert_trigger_gap_sostenes(sc):
    """S-4/C-19: gaps entre TRIGGERS consecutivos > 3,0 s (la métrica de
    eventos no los ve: el tecleo en curso no genera evento visual nuevo).
    Sostén ligado a la palabra en curso en el CENTRO del intervalo."""
    els = sc['elements']
    words_v = [(w['word'], w['start'] + LEAD - sc['startSec'],
                w['end'] + LEAD - sc['startSec'], i)
               for i, w in enumerate(WORDS) if w['para'] == sc['para']]
    added = 0
    _end = sc['endSec'] - sc['startSec']
    for _ in range(5):
        trig = sorted({round(el['tLocal'], 3) for el in els
                       if el['tLocal'] <= _end - 0.7})
        gaps = [(a, b) for a, b in zip(trig, trig[1:]) if b - a > 3.0]
        if not gaps:
            break
        for (a, b) in gaps:
            c = (a + b) / 2  # centro del intervalo
            tw = next((w for w in words_v if w[1] <= c < w[2]), None)
            if tw is None:
                # el centro cae en una pausa: liga a la primera palabra que sigue
                tw = next((w for w in words_v if w[1] >= c), None)
            if tw is None:
                continue
            act = None
            for el in els:
                if el['type'] in ('separator', 'progress'):
                    continue  # sosténes y chrome nunca son el elemento activo
                tin, tout = el['tLocal'], el.get('exitTLocal')
                if tin <= c and (tout is None or c < tout + EXIT_SEC):
                    act = el
            vt = round(tw[1], 3)
            if act and act['type'] in ('repocard', 'productcard') and \
               act.get('pulseTLocal') is None:
                act['pulseTLocal'] = vt
                act['pulseSec'] = round(vt + sc['startSec'], 3)
                act['pulseTriggerWord'] = tw[0]
                act['pulseTriggerWordIndex'] = tw[3]
                added += 1
                continue
            if act and act['type'] == 'bullet':
                x, y, w = act['x'] + 54, act['y'] + act.get('height', 52) - 8, 240
                grp = act.get('group', 'sosten')
            elif act and act['type'] in ('repocard', 'productcard') and \
                 act.get('pulseTLocal') is None:
                act['pulseTLocal'] = vt
                act['pulseSec'] = round(vt + sc['startSec'], 3)
                act['pulseTriggerWord'] = tw[0]
                act['pulseTriggerWordIndex'] = tw[3]
                added += 1
                continue
            elif act and act['type'] in ('repocard', 'productcard',
                                         'starevidence'):
                x, y, w = act['x'] + 60, act['y'] + act['height'] - 6, 300
                grp = act.get('group', 'sosten')
            elif act and act['type'] == 'diagram':
                # sostén bajo la última caja del diagrama (nunca junto al
                # numeral: fuera de las cajas, CRE-02a)
                # v6/B4: posición relativa a la ZONA del diagrama (regla del layout,
                # no offset de corrección): a 260 px del inicio de la zona
                # queda 15-33 px por debajo del borde inferior de la última
                # caja según su altura (BOX_H 77-83). El +240 fijo antiguo
                # se calibró con la zona y=470 y tras subirla a y=450 caía
                # dentro de la caja 3.
                x, y, w = act['x'] + 80, act['y'] + 260, 300
                grp = 'diagrama'
            elif act and act['type'] == 'header':
                # solo puede ocurrir en los primeros compases (es el último
                # vivo): subrayado de énfasis bajo el título
                x, y, w = 110, 170, 400
                grp = 'marco'
            elif act and act['type'] == 'box':
                # bajo el título DENTRO de la caja (patrón C-18), nunca en el
                # borde ni en la zona del numeral
                x, y, w = (act['x'] + 60,
                           act['y'] + act.get('titleY', 12) +
                           act.get('titleSize', 44) + 14, 300)
                grp = act.get('group', 'sosten')
            elif act and act['type'] in ('text', 'title', 'item', 'fade'):
                x, y, w = act['x'] + 40, act['y'] + act.get('height', 40) - 4, 260
                grp = act.get('group', 'sosten')
            else:
                continue
            sost = E(
                id=f"{sc['id']}_tgap_{added}", type='separator', group=grp,
                color='#FFD54A', x=x, y=y, width=w, height=6,
                animation='draw-sostén (S-4: gap de triggers)',
                triggerWord=tw[0], triggerWordIndex=tw[3],
                triggerAudioSec=round(tw[1] + sc['startSec'] - LEAD, 3),
                triggerSec=round(vt + sc['startSec'], 3), tLocal=vt)
            # brief 8: el exit se copia ya resuelto (nunca exitWord post-pase)
            if act and act.get('exitSec') is not None:
                sost['exitSec'] = act['exitSec']
                sost['exitTLocal'] = act['exitTLocal']
            els.append(sost)
            added += 1
    return added


def build():
    out = {'leadSec': LEAD, 'fps': 30, 'version': 4, 'scenes': [], 'rulesLog': RULES_LOG}
    for sc in SCENES:
        elements = resolve(sc)
        sc['elements'] = elements
        enforce_rules(sc)
        insert_sostenes(sc)
        insert_trigger_gap_sostenes(sc)
        words = [
            {'word': w['word'], 'start': round(w['start'] + LEAD, 3),
             'end': round(w['end'] + LEAD, 3)}
            for w in WORDS if w['para'] == sc['para']
        ]
        for w in WORDS:
            if w['para'] == sc['para']:
                continue
            s, e = w['start'] + LEAD, w['end'] + LEAD
            if s >= sc['startSec'] and s < sc['endSec']:
                words.append({'word': w['word'], 'start': round(s, 3), 'end': round(e, 3)})
        words.sort(key=lambda x: x['start'])
        dur = sc['endSec'] - sc['startSec']
        out['scenes'].append({
            'id': sc['id'], 'startSec': sc['startSec'], 'endSec': sc['endSec'],
            'durationSec': round(dur, 3), 'durationInFrames': round(dur * 30),
            'type': sc['type'], 'title': sc['title'], 'tool': sc.get('tool'),
            'words': words, 'elements': elements,
        })
    return out

def audit(tl):
    """Reglas de densidad (<= 6 grupos vivos), huecos (<= 3 s) y vida mínima."""
    fallos = []
    for sc in tl['scenes']:
        for el in sc['elements']:
            if el.get('exitTLocal') is not None and el['exitTLocal'] < el['tLocal'] + 0.3:
                fallos.append(f"{sc['id']}/{el['id']}: exit ({el['exitTLocal']:.2f}) "
                              f"antes o casi junto al trigger ({el['tLocal']:.2f})")
            # ---- brief 2: fin de tecleo ≤ endSec − 0,5 ----
        for el in sc['elements']:
            if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap',
                              'fade', 'terminal', 'impactband', 'box', 'header',
                              'diagram'):
                fin = typing_end_local(el)
                if fin > sc['endSec'] - sc['startSec'] - 0.5:
                    fallos.append(f"{sc['id']}/{el['id']}: fin de tecleo "
                                  f"{fin:.2f} > end−0,5")
        # ---- brief 3: dwell del check ≥ 2,0 s ----
        b4a = next((e for e in sc['elements'] if e['id'] == 'tl_b4'), None)
        if b4a is not None:
            dwell = sc['endSec'] - sc['startSec'] - typing_end_local(b4a)
            if dwell < 2.0:
                fallos.append(f"{sc['id']}/tl_b4: dwell {dwell:.2f} < 2,0 s")
        # ---- brief 4: bullets completos ≥ 0,7 s antes de su exit ----
        for el in sc['elements']:
            if el['id'].startswith('tl_b') and el.get('exitTLocal') is not None:
                m = el['exitTLocal'] - typing_end_local(el)
                if m < 0.7:
                    fallos.append(f"{sc['id']}/{el['id']}: margen swap "
                                  f"{m:.2f} < 0,7 s")
        # ---- brief 1: dwell del beat de estrellas ≥ 1,2 s tras la elipse ----
        st_a = next((e for e in sc['elements'] if e['id'] == 'tl_stars'), None)
        if st_a is not None:
            ellipse_end = st_a['tLocal'] + 0.5 + 0.25 + STROKE
            if st_a.get('exitTLocal') is not None and \
               st_a['exitTLocal'] < ellipse_end + 1.2:
                fallos.append(f"{sc['id']}/tl_stars: dwell de elipse "
                              f"{st_a['exitTLocal'] - ellipse_end:.2f} < 1,2 s")
        # ---- brief 10: check tardío SIEMPRE después del diagrama ----
        dg_a = next((e for e in sc['elements'] if e['id'] == 'tl_diagram'), None)
        if b4a is not None and dg_a is not None and \
           b4a.get('exitTLocal') is None:
            if b4a['tLocal'] < dg_a['tLocal'] - 0.01:
                fallos.append(f"{sc['id']}/tl_b4: check tardío entra "
                              f"{b4a['tLocal']:.2f} < diagrama "
                              f"{dg_a['tLocal']:.2f}")
        # S-4: gaps entre TRIGGERS consecutivos (la métrica del informe)
        trig = sorted({round(el['tLocal'], 3) for el in sc['elements']})
        for a, b in zip(trig, trig[1:]):
            if b - a > 3.0:
                fallos.append(f"{sc['id']}: gap de triggers {b-a:.2f} s "
                              f"({a:.2f}→{b:.2f})")
        # S-3: el texto debe quedar COMPLETO ≥ 0,7 s antes de salir
            if el.get('exitTLocal') is not None and el.get('text') and \
               el['type'] in ('bullet', 'item', 'text'):
                margen = el['exitTLocal'] - (el['tLocal'] + len(el['text']) / 18)
                if margen < 0.7:
                    fallos.append(f"{sc['id']}/{el['id']}: margen de legibilidad "
                                  f"{margen:+.2f} s (< 0,7 s)")
        els = sc['elements']
        peak = (0, 0, [])
        t = 0.0
        while t <= sc['durationSec']:
            vivos = set()
            for el in els:
                tin = el['tLocal']
                tout = el.get('exitTLocal')
                if tin <= t and (tout is None or t < tout + EXIT_SEC):
                    vivos.add(el.get('group', el['id']))
            if len(vivos) > peak[1]:
                peak = (t, len(vivos), sorted(vivos))
            if len(vivos) > 6:
                fallos.append(f"{sc['id']}: {len(vivos)} grupos vivos en t={t:.2f}s ({sorted(vivos)})")
            t += 0.25
        print(f"{sc['id']}: pico de grupos vivos = {peak[1]} en t={peak[0]:.2f}s {peak[2]}")
        # regla del frame de conversión: con el CTA asentado, ≤ 4 grupos vivos
        cta = [e for e in els if e['type'] == 'cta']
        if cta:
            tconv = cta[0]['tLocal'] + 0.6
            vivos = set()
            for el in els:
                tin, tout = el['tLocal'], el.get('exitTLocal')
                if tin <= tconv and (tout is None or tconv < tout + EXIT_SEC):
                    vivos.add(el.get('group', el['id']))
            if len(vivos) > 4:
                fallos.append(f"{sc['id']}: frame de conversión con {len(vivos)} grupos (>4): {sorted(vivos)}")
            else:
                print(f"{sc['id']}: frame de conversión (CTA+0,6s) = {len(vivos)} grupos {sorted(vivos)}")
        # huecos entre eventos; el tipeo de un texto ES un evento continuo:
        # su fin (tLocal + len/cps) cuenta como beat.
        eventos = []
        for el in els:
            eventos.append(el['tLocal'])
            if el.get('exitTLocal') is not None:
                eventos.append(el['exitTLocal'])
            for k in ('menuTLocal', 'circleTLocal', 'shrinkTLocal', 'pulseTLocal'):
                if el.get(k) is not None:
                    eventos.append(el[k])
            if el['type'] in ('text', 'title', 'item', 'bullet', 'cta', 'recap'):
                n = len(el.get('text', '') or '')
                cps = 18
                if n:
                    eventos.append(el['tLocal'] + n / cps)
                if el['type'] == 'recap':
                    # 10 chips escalonados + tipeo del último nombre
                    eventos.append(el['tLocal'] + 9 * el.get('stagger', 0.35) + 0.6)
                if el['type'] == 'bullet':
                    eventos.append(el['tLocal'] + 0.3)  # spring del ícono
        eventos = sorted(set(round(e, 3) for e in eventos if e is not None and 0 <= e <= sc['endSec'] - sc['startSec']))
        last = eventos[0]
        for e in eventos[1:]:
            if e - last > 3.0:
                fallos.append(f"{sc['id']}: hueco de {e-last:.2f}s entre t={last:.2f} y t={e:.2f}")
            last = e
    return fallos

if __name__ == '__main__':
    tl = build()
    fallos = audit(tl)
    for p in ['/home/z/my-project/remotion-ep/src/data/timeline.json',
              '/home/z/my-project/download/timeline_ep2_v5.json']:
        with open(p, 'w') as f:
            json.dump(tl, f, ensure_ascii=False, indent=1)
    for sc in tl['scenes']:
        print(f"\n=== {sc['id'].upper()} video {sc['startSec']}-{sc['endSec']} "
              f"({sc['durationInFrames']} frames, {len(sc['words'])} palabras, "
              f"{len(sc['elements'])} elementos) ===")
        for el in sc['elements']:
            extra = f" exit@{el['exitTLocal']}" if el.get('exitTLocal') is not None else ''
            for k in ('menuTLocal', 'circleTLocal', 'shrinkTLocal'):
                if el.get(k) is not None:
                    extra += f" {k.replace('TLocal','')}@{el[k]}"
            print(f"  {el['id']:<16} t={el['triggerSec']:7.2f} (loc {el['tLocal']:6.2f}) "
                  f"{el.get('triggerWord','')}@{el.get('triggerWordIndex')}{extra}")
    if fallos:
        print('\nFALLOS DE AUDITORÍA:')
        for f_ in fallos:
            print(' ✗', f_)
        sys.exit(1)
    print('\nOK: auditoría de densidad y huecos sin fallos; timeline v2 escrito')
