"""Builds the UN-branded atlas PDF: real (selectable) text, vector maps, bookmarks, clickable index, page-number pills."""
import io, textwrap, collections
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.annotations import Link
from pypdf.generic import Fit, NameObject, TextStringObject, BooleanObject, DictionaryObject
from reportlab.pdfgen import canvas as rl
import atlas_core as A
R = A.R; W, H = 13.0, 7.6; PW, PH = W * 72, H * 72
WHITE = '#FFFFFF'
wem = A.UN.copy(); arr = np.array(wem); arr[..., :3] = 255; WEM = arr
SECT = [(hz, A.HAZ[hz][0]) for hz in ['TODOS', 'flood', 'debris_flow', 'landslide', 'scour']]
SEC_TITLE = {'TODOS': 'Amenazas combinadas (EHCI)', 'flood': 'Inundaciones (EFCI)', 'debris_flow': 'Aluviones (EACI)', 'landslide': 'Deslizamientos (ELCI)', 'scour': 'Socavamientos (ESCI)'}
TEXT_PAGES = ['Introducción', 'Guía de lectura', 'Metodología', 'Glosario', 'Limitaciones y créditos', 'Comparación entre amenazas']
P_TEXT0 = 3; P_SEC0 = P_TEXT0 + len(TEXT_PAGES)          # first section divider page
def sec_page(i): return P_SEC0 + 13 * i                  # divider page number (1-based)
def map_page(i, k): return sec_page(i) + 1 + k           # k-th map of section i
links = collections.defaultdict(list)                    # page_no -> [(x0,y0,x1,y1 in fig fraction, target page_no)]
def tw(fig, s, fs, weight='normal', style='normal'):
    r = fig.canvas.get_renderer(); t = fig.text(0, 0, s, fontsize=fs, fontweight=weight, fontstyle=style)
    w = t.get_window_extent(r).width; t.remove(); return w
def wrap(fig, s, fs, width_in, weight='normal'):
    maxw = width_in * fig.dpi; out = []; cur = ''
    for w_ in s.split():
        c = (cur + ' ' + w_).strip()
        if tw(fig, c, fs, weight) <= maxw: cur = c
        else: out.append(cur); cur = w_
    out.append(cur); return out
def para(fig, x, y, s, fs=11, width_in=5.6, color='#222222', weight='normal', lh=1.38, after=0.9):
    """Draw wrapped paragraph; x,y in inches from bottom-left; returns new y (inches)."""
    for l in wrap(fig, s, fs, width_in, weight):
        fig.text(x / W, y / H, l, fontsize=fs, color=color, fontweight=weight, va='top'); y -= fs * lh / 72
    return y - after * fs / 72
def new_fig(bg='white'):
    return plt.figure(figsize=(W, H), dpi=100, facecolor=bg)
def white_page(title, sub=None):
    f = new_fig()
    f.text(0.04, 0.925, title, fontsize=30, fontweight='bold', color=A.NAVY, va='top')
    if sub: f.text(0.04, 0.855, sub, fontsize=12.5, color=A.GREY, va='top')
    h = 0.11; w_ = h * A.UN.width / A.UN.height * H / W
    a = f.add_axes([0.96 - w_, 0.87, w_, h]); a.imshow(A.UN); a.axis('off')
    f.patches.append(Rectangle((0, 0.075), 1, 0.002, transform=f.transFigure, facecolor=A.BLUE, edgecolor='none'))
    f.text(0.04, 0.045, 'Atlas de cronicidad de amenazas · Ecuador, 2015–2025  ·  Elaborado por 3iS · © 2026', fontsize=8.5, color=A.GREY, va='center')
    return f
def blue_page():
    f = new_fig(A.BLUE); h = 0.17; w_ = h * A.UN.width / A.UN.height * H / W
    a = f.add_axes([0.05, 0.78, w_, h]); a.imshow(WEM); a.axis('off')
    return f
def eu_logo(f, bottom=0.04):
    h = 0.085; w_ = h * A.EU.width / A.EU.height * H / W
    a = f.add_axes([0.96 - w_, bottom, w_, h]); a.imshow(A.EU); a.axis('off')
def link(page, f_rect, target): links[page].append((f_rect, target))
# ---------------------------------------------------------------- data for summaries
def stats(hz):
    fr = A.layer_of(hz, 'frecuencia'); ev = int(sum(x['v'] for x in fr.values()))
    e = A.layer_of(hz, 'efci'); hi = sum(1 for x in e.values() if x['c'] >= 3)
    hs = A.hot_cantons(hz); top = A.top_cantons(hz, 'efci', 3)
    return dict(ev=ev, hi=hi, hot=len(hs), top=A.join_names([A.nm(c) for c, _ in top]))
ST = {hz: stats(hz) for hz, _ in SECT}
# ---------------------------------------------------------------- pages
def p_cover():
    f = new_fig(A.BLUE); h = 0.24; w_ = h * A.UN.width / A.UN.height * H / W
    a = f.add_axes([0.06, 0.70, w_, h]); a.imshow(WEM); a.axis('off')
    f.text(0.06, 0.60, 'Atlas de cronicidad\nde amenazas', fontsize=54, fontweight='bold', color=WHITE, va='top', linespacing=1.1)
    f.text(0.06, 0.33, 'Índice de Cronicidad de Amenazas (HCI) asociado a El Niño', fontsize=22, fontweight='bold', color=WHITE, va='top')
    f.text(0.06, 0.28, 'Ecuador, 2015–2025', fontsize=22, fontweight='bold', color=WHITE, va='top')
    f.text(0.06, 0.20, 'Inundaciones · aluviones · deslizamientos · socavamientos · amenazas combinadas', fontsize=15, fontweight='bold', color=WHITE, va='top')
    f.text(0.06, 0.09, 'Elaborado por 3iS · © 2026', fontsize=16, fontweight='bold', color=WHITE, va='top')
    f.text(0.06, 0.055, 'En apoyo a la Oficina de la Coordinadora Residente de las Naciones Unidas en Ecuador', fontsize=12, fontweight='bold', color=WHITE, va='top')
    eu_logo(f, 0.05); return f
def p_index():
    f = blue_page(); f.text(0.05, 0.70, 'Índice', fontsize=44, fontweight='bold', color=WHITE, va='top')
    y = 0.62; fs = 17
    entries = [(t, P_TEXT0 + i, None) for i, t in enumerate(TEXT_PAGES)] + [(f'Sección {i+1} · {SEC_TITLE[hz]}', sec_page(i), 'Cronicidad, hotspots y 10 indicadores') for i, (hz, _) in enumerate(SECT)]
    col_x = [0.05, 0.55]; per = 6; ys = []
    for k, (t, pg, sub) in enumerate(entries):
        cx = col_x[k // per]; yy = 0.62 - (k % per) * 0.088
        f.text(cx, yy, t, fontsize=fs, fontweight='bold', color=WHITE, va='top'); f.text(cx + 0.40, yy, str(pg), fontsize=fs, fontweight='bold', color=WHITE, va='top', ha='right')
        if sub: f.text(cx, yy - 0.036, sub, fontsize=11.5, fontweight='bold', color=WHITE, va='top')
        link(2, (cx - 0.005, yy - 0.075, cx + 0.41, yy + 0.005), pg)
    f.text(0.05, 0.05, 'Haga clic en un título para ir a la página. Los marcadores del PDF reproducen este índice.', fontsize=11.5, fontweight='bold', color=WHITE, va='center')
    return f
def cols(fig, left, right, y0, colw=5.55):
    pass
def p_intro():
    f = white_page('Introducción', 'Qué es el atlas y para qué sirve')
    x1, x2, y = 0.55, 6.85, 6.2; cw = 5.9
    ps = ['Este atlas presenta el Índice de Cronicidad de Amenazas (HCI) de Ecuador para el período 2015–2025. El índice identifica en qué cantones los eventos de inundación, aluvión, deslizamiento y socavamiento se repiten de forma crónica, qué tan graves son y cuánto se relacionan con los episodios de El Niño.',
          'Se construyó con los reportes de emergencia de SNGRE y ECU911: 69 718 reportes que, tras la depuración, dan 21 743 eventos distribuidos en 221 cantones y 24 provincias a lo largo de 132 meses.',
          'El atlas ofrece cinco vistas: amenazas combinadas (EHCI), inundaciones (EFCI), aluviones (EACI), deslizamientos (ELCI) y socavamientos (ESCI). Cada vista reúne 12 mapas: la cronicidad, los hotspots y diez indicadores de frecuencia, severidad e impacto en población, agricultura, vivienda, educación, salud, vías y puentes.',
          'Su propósito es apoyar la acción anticipatoria: señalar dónde conviene concentrar la preparación antes del próximo episodio de El Niño. El índice describe dónde los eventos son crónicos; no atribuye cada evento a El Niño ni pronostica lluvias o impactos futuros.']
    yy = y
    for s in ps[:2]: yy = para(f, x1, yy, s, 13.5, cw)
    yy2 = y
    for s in ps[2:]: yy2 = para(f, x2, yy2, s, 13.5, cw)
    # key messages box
    f.patches.append(Rectangle((x1 / W, 0.12), (x2 + cw - x1) / W, 0.27, transform=f.transFigure, facecolor='#E3EDF6', edgecolor='none'))
    f.text((x1 + 0.2) / W, 0.365, 'Mensajes clave', fontsize=16, fontweight='bold', color=A.NAVY, va='top')
    msgs = [f"{ST['TODOS']['hi']} de 221 cantones tienen cronicidad alta o muy alta al combinar las cuatro amenazas; Quito, Ambato y Chone encabezan el ranking.",
            'La asociación con El Niño es clara en la Costa (alrededor de 3.5 veces más eventos en meses de El Niño) y no es detectable en la Sierra ni en el Oriente.',
            'El 53 % de los cantones con cronicidad alta o muy alta ya figura en la lista oficial del COE Nacional.']
    yy = 0.31 * H
    for m in msgs: yy = para(f, x1 + 0.2, yy, '•  ' + m, 12, 12.2, after=0.35)
    return f
def p_guia():
    f = white_page('Guía de lectura', 'Cómo leer los mapas de este atlas')
    x1, x2 = 0.55, 6.85; cw = 5.9
    items = [('1. Organización', 'Cada sección (una por vista de amenaza) abre con el índice de cronicidad y los hotspots, y continúa con diez indicadores. Una página comparativa inicial permite contrastar las amenazas.'),
             ('2. Título y subtítulo', 'El título de cada mapa enuncia su hallazgo principal. El subtítulo indica el indicador, la unidad y el período (2015–2025), que no se repite en el resto de la página.'),
             ('3. Leyenda', 'Los rangos no se solapan: en conteos se lee 0–72 | 73–174; en índices decimales, >0.033–0.089 significa mayor que 0.033 y hasta 0.089 inclusive. Las clases son relativas a cada mapa (rupturas naturales) y no son comparables entre vistas.'),
             ('4. Colores', 'Cada color tiene un solo significado. Azul de claro a oscuro: menor a mayor valor (el azul más oscuro solo indica la clase más alta). Naranja y rojo: puntos calientes. Azul claro: puntos fríos. Gris: sin dato.'),
             ('5. Referencias en el mapa', 'Los puntos negros son las 10 ciudades más pobladas del país (INEC, Censo 2022). Los nombres en cursiva son los cantones con los valores más altos del mapa. Galápagos se muestra en un recuadro aparte, fuera de escala geográfica.')]
    yl = 6.2; yr = 6.2
    for i, (t, s) in enumerate(items):
        if i < 3:
            f.text(x1 / W, yl / H, t, fontsize=15, fontweight='bold', color=A.NAVY, va='top'); yl = para(f, x1, yl - 0.3, s, 12.5, cw)
        else:
            f.text(x2 / W, yr / H, t, fontsize=15, fontweight='bold', color=A.NAVY, va='top'); yr = para(f, x2, yr - 0.3, s, 12.5, cw)
    return f
def p_metod():
    f = white_page('Metodología', 'Cómo se calcula el índice')
    x1, x2 = 0.55, 6.85; cw = 5.9; yl = yr = 6.2
    L = [('Datos', 'Reportes de emergencia de SNGRE y ECU911 (2015–2025), depurados y asignados a su cantón con doble verificación (coinciden el cantón reportado y la ubicación geográfica en el 97.97 % de los casos).'),
         ('Cuatro componentes por cantón (0–1)', 'Recurrencia (35 %): en qué proporción de los 54 meses de El Niño del período el cantón registró al menos un evento. Severidad (30 %): qué tan grave es en el peor caso. Persistencia (20 %): cuánto tiempo se mantiene (meses consecutivos, duración y largo de la temporada). Magnitud ENSO (15 %): qué tan fuerte fue El Niño en los meses con evento, según el índice ICEN y el ONI.'),
         ('Fórmula', 'HCI = 0.35 × Recurrencia + 0.30 × Severidad + 0.20 × Persistencia + 0.15 × Magnitud ENSO. Se calcula por separado para cada amenaza (EFCI, EACI, ELCI, ESCI) y para el conjunto (EHCI).')]
    Rr = [('Severidad', 'Combina población afectada (30 %), vivienda (25 %), agricultura (20 %), ganadería (15 %) e infraestructura (10 %). Usa el máximo histórico de cada cantón y normalización mínimo–máximo (0 = mínimo nacional, 1 = máximo nacional).'),
          ('Clases', 'Cinco clases (muy baja a muy alta) definidas por rupturas naturales (Jenks), que agrupan valores similares y maximizan la diferencia entre clases.'),
          ('Hotspots', 'Estadístico Getis-Ord Gi*, con vecindad por contigüidad (Queen) y 999 permutaciones. Se clasifican puntos calientes y fríos con confianza de 90, 95 y 99 %.'),
          ('Robustez', 'Los pesos se pusieron a prueba con AHP, escenarios alternativos, simulación de Monte Carlo, índices de Sobol y comparación con análisis de componentes principales. El orden de los cantones es estable; la clase puede cambiar en los límites entre categorías.')]
    for t, s in L:
        f.text(x1 / W, yl / H, t, fontsize=14.5, fontweight='bold', color=A.NAVY, va='top'); yl = para(f, x1, yl - 0.3, s, 11.8, cw)
    for t, s in Rr:
        f.text(x2 / W, yr / H, t, fontsize=14.5, fontweight='bold', color=A.NAVY, va='top'); yr = para(f, x2, yr - 0.3, s, 11.8, cw)
    return f
GLOS = [('HCI', 'Índice de Cronicidad de Amenazas (Hazard Chronicity Index): valor de 0 a 1 por cantón.'),
        ('EHCI, EFCI, EACI, ELCI, ESCI', 'Versiones del índice para amenazas combinadas, inundación, aluvión, deslizamiento y socavamiento.'),
        ('Cronicidad', 'Repetición de eventos en un mismo territorio, junto con su gravedad y su persistencia.'),
        ('Máximo histórico', 'Mayor valor registrado en un solo evento del cantón durante 2015–2025. No es la suma de los eventos.'),
        ('ICEN y ONI', 'Índices de intensidad de El Niño: el Índice Costero El Niño (ENFEN) y el Oceanic Niño Index (NOAA).'),
        ('Rupturas naturales (Jenks)', 'Método que agrupa los valores en clases según sus saltos naturales.'),
        ('Getis-Ord Gi*', 'Estadístico que compara cada cantón y sus vecinos con el conjunto del país para detectar agrupaciones espaciales.'),
        ('Punto caliente / punto frío', 'Cantón rodeado de valores significativamente altos / bajos. El 90, 95 o 99 % indica la confianza estadística.'),
        ('No significativo', 'Cantón sin agrupación estadísticamente distinta del azar.'),
        ('Sin dato', 'Cantón sin información para ese indicador en esa vista.'),
        ('Aluvión', 'Flujo rápido de agua con lodo, piedras y troncos que baja por una quebrada.'),
        ('Deslizamiento', 'Movimiento de tierra o roca en una ladera.'),
        ('Socavamiento', 'Erosión que debilita el cauce, la ribera o la cimentación por la acción del agua.'),
        ('SNGRE y ECU911', 'Servicio Nacional de Gestión de Riesgos y Emergencias y Servicio Integrado de Seguridad ECU 911, fuente de los reportes.')]
def p_glos():
    f = white_page('Glosario', 'Siglas y términos usados en el atlas')
    x1, x2 = 0.55, 6.85; cw = 5.9; yl = yr = 6.2
    for i, (t, s) in enumerate(GLOS):
        if i < 7:
            f.text(x1 / W, yl / H, t, fontsize=12.5, fontweight='bold', color=A.NAVY, va='top'); yl = para(f, x1, yl - 0.22, s, 11.3, cw, after=0.55)
        else:
            f.text(x2 / W, yr / H, t, fontsize=12.5, fontweight='bold', color=A.NAVY, va='top'); yr = para(f, x2, yr - 0.22, s, 11.3, cw, after=0.55)
    return f
def p_limit():
    f = white_page('Limitaciones y créditos', 'Qué debe tenerse en cuenta al usar el atlas')
    x1, x2 = 0.55, 6.85; cw = 5.9; yl = 6.2
    lim = ['Los reportes reflejan también la mejora del registro de eventos con el tiempo: un aumento no equivale necesariamente a más eventos reales.',
           'El índice muestra asociación con El Niño, no causalidad: es clara en la Costa y no es detectable en la Sierra ni en el Oriente.',
           'El máximo histórico puede estar dominado por un solo evento extremo; la normalización mínimo–máximo es sensible a valores atípicos.',
           'Las clases son relativas a cada mapa y no se pueden comparar entre amenazas. Un valor cero significa que no hay reportes, no que no haya habido eventos.',
           'No es un pronóstico de lluvia ni de impactos futuros. Debe combinarse con información climática vigente y análisis local.',
           'Las denominaciones y los límites utilizados no implican reconocimiento ni aceptación oficial por parte de las Naciones Unidas.']
    f.text(x1 / W, yl / H, 'Limitaciones', fontsize=14, fontweight='bold', color=A.NAVY, va='top'); yl -= 0.32
    for s in lim: yl = para(f, x1, yl, '•  ' + s, 12, cw, after=0.5)
    yr = 6.2
    f.text(x2 / W, yr / H, 'Créditos', fontsize=14, fontweight='bold', color=A.NAVY, va='top'); yr -= 0.32
    for s in ['Elaborado por 3iS, en apoyo a la Oficina de la Coordinadora Residente de las Naciones Unidas en Ecuador.',
              'Financiado por la Unión Europea (Ayuda Humanitaria).',
              'Fuentes: reportes SNGRE y ECU911 (2015–2025); índices ICEN (ENFEN) y ONI (NOAA); límites administrativos oficiales; INEC (Censo 2022) para las ciudades de referencia.']:
        yr = para(f, x2, yr, s, 12, cw, after=0.5)
    h = 0.085; w_ = h * A.EU.width / A.EU.height * H / W
    a = f.add_axes([x2 / W, 0.14, w_, h]); a.imshow(A.EU); a.axis('off')
    return f
def p_comp():
    f = white_page('Comparación entre amenazas', 'Clases de cronicidad por cantón y cifras clave de cada vista')
    n = len(SECT); mw = 0.17; gap = (0.92 - n * mw) / (n - 1)
    for i, (hz, nm_) in enumerate(SECT):
        x0 = 0.04 + i * (mw + gap)
        ax = f.add_axes([x0, 0.56, mw, 0.27]); ax.set_aspect('equal'); ax.axis('off')
        lay = A.layer_of(hz, 'efci'); cols = A.RAMP
        A.main.plot(ax=ax, color=[cols[min(int(lay[c]['c']), 4)] for c in A.main.canton_code], edgecolor='#7F93A6', linewidth=0.15)
        A.pmain.boundary.plot(ax=ax, color='#1A1A1A', linewidth=0.35); ax.set_xlim(-81.3, -74.9); ax.set_ylim(-5.2, 1.6)
        f.text(x0 + mw / 2, 0.55, f"{nm_}\n({A.ACR[hz]})", fontsize=10.5, fontweight='bold', color='#000', ha='center', va='top', linespacing=1.15)
    # legend
    lx = 0.04; ly = 0.455
    f.text(lx, ly, 'Clase de cronicidad:', fontsize=9.5, fontweight='bold', va='center')
    for i, (c, l) in enumerate(zip(A.RAMP, A.CLS_LAB)):
        x = lx + 0.12 + i * 0.105
        f.patches.append(Rectangle((x, ly - 0.012), 0.012, 0.024, transform=f.transFigure, facecolor=c, edgecolor='#4D5560', linewidth=0.5)); f.text(x + 0.016, ly, l, fontsize=9.5, va='center')
    hdr = ['Vista', 'Eventos', 'Cantones con cronicidad alta o muy alta', 'Cantones puntos calientes', 'Lideran la cronicidad']
    xs = [0.04, 0.22, 0.31, 0.50, 0.65]; y = 0.385
    f.patches.append(Rectangle((0.04, y - 0.02), 0.92, 0.05, transform=f.transFigure, facecolor=A.NAVY, edgecolor='none'))
    for x, h_ in zip(xs, hdr): f.text(x + 0.005, y + 0.005, h_, fontsize=9, fontweight='bold', color=WHITE, va='center')
    for i, (hz, nm_) in enumerate(SECT):
        yy = y - 0.05 * (i + 1)
        if i % 2 == 0: f.patches.append(Rectangle((0.04, yy - 0.02), 0.92, 0.05, transform=f.transFigure, facecolor='#E3EDF6', edgecolor='none'))
        s = ST[hz]
        vals = [f"{nm_} ({A.ACR[hz]})", f"{s['ev']:,}".replace(',', ' '), str(s['hi']), str(s['hot']), s['top']]
        for x, v in zip(xs, vals): f.text(x + 0.005, yy + 0.005, v, fontsize=9.5, color='#000', va='center', fontweight='bold' if x == xs[0] else 'normal')
    return f
def p_div(i):
    hz, _ = SECT[i]
    f = blue_page()
    f.text(0.05, 0.62, f'Sección {i+1}', fontsize=22, fontweight='bold', color=WHITE, va='top')
    f.text(0.05, 0.56, SEC_TITLE[hz], fontsize=34, fontweight='bold', color=WHITE, va='top')
    y = 0.42
    for s in ['Cronicidad, hotspots y diez indicadores por cantón.', A.finding('efci', hz) + '.', A.finding('hotspots', hz) + '.']:
        for l in textwrap.wrap(s, 62):
            f.text(0.05, y, l, fontsize=15, fontweight='bold', color=WHITE, va='top'); y -= 0.043
        y -= 0.01
    # map list (clickable)
    f.text(0.66, 0.70, 'Mapas de la sección', fontsize=15, fontweight='bold', color=WHITE, va='top')
    for k, ind in enumerate(A.ORDER):
        yy = 0.655 - k * 0.0355; pg = map_page(i, k)
        nm_ = (f"Cronicidad ({A.ACR[hz]})" if ind == 'efci' else A.IND[ind][2])
        f.text(0.66, yy, nm_, fontsize=12.5, fontweight='bold', color=WHITE, va='top'); f.text(0.93, yy, str(pg), fontsize=12.5, fontweight='bold', color=WHITE, va='top', ha='right')
        link(sec_page(i), (0.655, yy - 0.033, 0.935, yy + 0.003), pg)
    eu_logo(f, 0.04); return f
def render(figfn):
    buf = io.BytesIO(); f = figfn(); f.savefig(buf, format='pdf', facecolor=f.get_facecolor()); plt.close(f); buf.seek(0); return PdfReader(buf).pages[0]
def pill(num, dark):
    buf = io.BytesIO(); c = rl.Canvas(buf, pagesize=(PW, PH)); cx = PW / 2; cy = 14
    c.setFillColorRGB(1, 1, 1) if dark else c.setFillColorRGB(0, 0.62, 0.859)
    c.roundRect(cx - 22, cy - 8, 44, 18, 9, stroke=0, fill=1)
    c.setFillColorRGB(0, 0.18, 0.43) if dark else c.setFillColorRGB(0, 0, 0)
    c.setFont('Helvetica-Bold', 10); c.drawCentredString(cx, cy - 3.5, str(num)); c.save(); buf.seek(0); return PdfReader(buf).pages[0]
def build(out):
    wr = PdfWriter(); pages = []; kinds = []
    pages += [render(p_cover), render(p_index)]; kinds += ['blue', 'blue']
    for fn in [p_intro, p_guia, p_metod, p_glos, p_limit, p_comp]: pages.append(render(fn)); kinds.append('white')
    for i, (hz, _) in enumerate(SECT):
        pages.append(render(lambda i=i: p_div(i))); kinds.append('blue')
        for ind in A.ORDER:
            fn = f"{R}ONU/mapas/{A.IND[ind][0]}_{A.IND[ind][1]}_{hz}.pdf"; pages.append(PdfReader(fn).pages[0]); kinds.append('white')
    for n, (pg, k) in enumerate(zip(pages, kinds), 1):
        wp = wr.add_page(pg)
        if n >= 3: wp.merge_page(pill(n, k == 'blue'))
        wp.compress_content_streams()
    # links
    for pno, lst in links.items():
        for (x0, y0, x1, y1), tgt in lst:
            wr.add_annotation(page_number=pno - 1, annotation=Link(rect=(x0 * PW, y0 * PH, x1 * PW, y1 * PH), target_page_index=tgt - 1, fit=Fit.fit()))
    # bookmarks
    wr.add_outline_item('Portada', 0); wr.add_outline_item('Índice', 1)
    for i, t in enumerate(TEXT_PAGES): wr.add_outline_item(t, P_TEXT0 - 1 + i)
    for i, (hz, _) in enumerate(SECT):
        par = wr.add_outline_item(f'Sección {i+1} · {SEC_TITLE[hz]}', sec_page(i) - 1)
        for k, ind in enumerate(A.ORDER):
            nm_ = (f"Cronicidad ({A.ACR[hz]})" if ind == 'efci' else A.IND[ind][2])
            wr.add_outline_item(f"{A.IND[ind][0]} · {nm_}", map_page(i, k) - 1, parent=par)
    wr.add_metadata({'/Title': 'Atlas de cronicidad de amenazas · Ecuador 2015–2025 (HCI)', '/Author': '3iS', '/Subject': 'Índice de Cronicidad de Amenazas asociado a El Niño', '/Keywords': 'HCI, cronicidad, El Niño, Ecuador, ONU'})
    wr._root_object[NameObject('/Lang')] = TextStringObject('es-EC')
    wr._root_object[NameObject('/ViewerPreferences')] = DictionaryObject({NameObject('/DisplayDocTitle'): BooleanObject(True)})
    wr.page_mode = '/UseOutlines'
    wr.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    with open(out, 'wb') as fh: wr.write(fh)
    print('pages', len(pages))
if __name__ == '__main__':
    build(R + 'ONU/documentos/Atlas_HCI_Ecuador_completo.pdf')
