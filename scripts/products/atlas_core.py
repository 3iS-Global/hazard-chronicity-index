"""Shared core for the UN-branded atlas: data, legends, findings (map titles), map renderer (vector)."""
import re, json, textwrap, collections
import geopandas as gpd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
R = '/sessions/brave-dreamy-fermat/mnt/ENSO_Flood_Chronicity_ECU/'
for f in fm.findSystemFonts(fontpaths=['/sessions/brave-dreamy-fermat/.fonts']): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Roboto', 'pdf.fonttype': 42, 'ps.fonttype': 42})
t = open(R + 'outputs/dashboard/index.html', encoding='utf-8-sig').read()
def jv(n):
    i = t.index('const ' + n + ' = ') + len('const ' + n + ' = ')
    return json.JSONDecoder().raw_decode(t[i:])[0]
D = jv('DATA')
cant = gpd.GeoDataFrame.from_features(jv('CANTONES')['features'], crs=4326)
prov = gpd.GeoDataFrame.from_features(jv('PROVINCIAS')['features'], crs=4326)
CN = D['canton_names']; PN = D['province_names']
GAL = {"San Cristóbal", "Isabela", "Santa Cruz"}
cant['geometry'] = cant.geometry.simplify(0.004, preserve_topology=True); prov['geometry'] = prov.geometry.simplify(0.004, preserve_topology=True)
isg = cant.canton_name_official.isin(GAL); main = cant[~isg]; gal = cant[isg]
pg = prov.province_name_official == 'Galápagos'; pmain = prov[~pg]
NAVY = '#002E6E'; BLUE = '#009EDB'; GREY = '#4D5560'
RAMP = ['#E3EDF6', '#99CCEA', '#009EDB', '#0067A3', '#002E6E']
# hotspots: own palette (warm = hot, light blue = cold); navy is reserved for "Muy alta"
HOT = ['#9E1B32', '#E8402E', '#F9A55E', '#EDEFF2', '#CFE8F6', '#8CC5EA', '#4C9BD6']
HOT_LAB = ['Punto caliente (99 %)', 'Punto caliente (95 %)', 'Punto caliente (90 %)', 'No significativo', 'Punto frío (90 %)', 'Punto frío (95 %)', 'Punto frío (99 %)']
CLS_LAB = ['Muy baja', 'Baja', 'Moderada', 'Alta', 'Muy alta']
NODATA = '#BDBDBD'
ACR = {'TODOS': 'EHCI', 'flood': 'EFCI', 'debris_flow': 'EACI', 'landslide': 'ELCI', 'scour': 'ESCI'}
HAZ = {'TODOS': ('Amenazas combinadas', 'amenazas combinadas', 'de las amenazas combinadas'),
       'flood': ('Inundaciones', 'inundaciones', 'de las inundaciones'),
       'debris_flow': ('Aluviones', 'aluviones', 'de los aluviones'),
       'landslide': ('Deslizamientos', 'deslizamientos', 'de los deslizamientos'),
       'scour': ('Socavamientos', 'socavamientos', 'del socavamiento')}
# key: (num, slug, short title, unit, phrase for "highest" findings)
IND = {
 'efci': ('07', 'hci_cronicidad', 'Cronicidad', 'clase del índice de cronicidad', ''),
 'hotspots': ('08', 'hotspots_gi_star', 'Hotspots de cronicidad (Getis-Ord Gi*)', 'significancia del clúster espacial', ''),
 'frecuencia': ('01', 'frecuencia_eventos', 'Frecuencia de eventos', 'número de eventos', 'Mayor frecuencia de {name}'),
 'severidad': ('02', 'severidad', 'Índice de severidad', 'índice normalizado 0–1', 'Mayor severidad de {name}'),
 'frecuencia_enso': ('03', 'frecuencia_enso', 'Frecuencia en meses El Niño', 'meses con al menos un evento durante El Niño', 'Más meses con {name} durante El Niño'),
 'poblacion': ('04', 'poblacion_afectada', 'Población afectada', 'personas, máximo histórico', 'Mayor población afectada por {name}'),
 'agricultura': ('05', 'perdidas_agricolas', 'Pérdidas agrícolas', 'hectáreas, máximo histórico', 'Mayores pérdidas agrícolas por {name}'),
 'vivienda': ('06', 'perdidas_vivienda', 'Pérdidas de vivienda', 'viviendas, máximo histórico', 'Mayores pérdidas de vivienda por {name}'),
 'educacion': ('09', 'educacion_afectada', 'Establecimientos educativos afectados', 'establecimientos, máximo histórico', 'Más establecimientos educativos afectados por {name}'),
 'salud': ('10', 'salud_afectada', 'Centros de salud afectados', 'centros de salud, máximo histórico', 'Más centros de salud afectados por {name}'),
 'vias': ('11', 'vias_afectadas', 'Vías afectadas', 'metros lineales, máximo histórico', 'Más vías afectadas por {name}'),
 'puentes': ('12', 'puentes_afectados', 'Puentes afectados', 'puentes, máximo histórico', 'Más puentes afectados por {name}')}
ORDER = list(IND.keys())   # efci, hotspots first, then the 10 indicators
# 10 most populated cities (INEC Census 2022); coordinates from public geographic sources (Duran approximate)
CITIES = [('Guayaquil', -2.19616, -79.88621), ('Quito', -0.22985, -78.52495), ('Cuenca', -2.8953, -78.9963),
          ('Ambato', -1.24908, -78.61675), ('Santo Domingo', -0.238904, -79.177427), ('Portoviejo', -1.05764, -80.45145),
          ('Machala', -3.25886, -79.95876), ('Riobamba', -1.66506, -78.65887), ('Manta', -0.94937, -80.73137), ('Durán', -2.17, -79.83)]
def nm(code): return CN.get(code, code)
def strip(n): return re.sub(r'^Distrito Metropolitano de ', '', n)
def fmtn(v, fmt):
    return f"{v:,.0f}".replace(',', ' ') if fmt == '0,0' else (f"{v:.3f}" if fmt == '.3f' else (f"{v:.2f}" if fmt == '.2f' else f"{v:,.0f}".replace(',', ' ')))
def legend_labels(meta, ind):
    """Non-overlapping class ranges. Integers: 0–72 | 73–174. Decimals: 0.000–0.033 | >0.033–0.089."""
    if ind == 'hotspots': return HOT_LAB
    if meta.get('categorical'): return CLS_LAB
    br = meta['breaks']; fmt = meta['fmt']; out = []
    for i, b in enumerate(br):
        if fmt == '0,0':
            lo = 0 if i == 0 else int(round(br[i - 1])) + 1
            out.append(f"{fmtn(lo,fmt)}–{fmtn(b,fmt)}")
        else:
            lo = f"{0:.3f}" if i == 0 else '>' + fmtn(br[i - 1], fmt)
            out.append(f"{lo}–{fmtn(b,fmt)}")
    out[-1] = out[-1] + ' (máx.)' if False else out[-1]
    return out
def join_names(ns):
    ns = [strip(n) for n in ns]
    return ns[0] if len(ns) == 1 else ', '.join(ns[:-1]) + ' y ' + ns[-1]
def layer_of(hz, ind): return D['hazards'][hz][ind]
def top_cantons(hz, ind, n=3):
    l = layer_of(hz, ind); items = [(c, x['v']) for c, x in l.items() if x and x.get('v') is not None and x['v'] > 0]
    items.sort(key=lambda z: -z[1]); return items[:n]
def hot_cantons(hz):
    l = layer_of(hz, 'hotspots'); e = layer_of(hz, 'efci')
    hs = [(c, x['c'], (e.get(c) or {}).get('v') or 0) for c, x in l.items() if x and x['c'] <= 2]
    hs.sort(key=lambda z: (z[1], -z[2])); return hs
def prov_of(code): return PN.get(code, '')
def finding(ind, hz):
    """Map title = main finding (data-driven)."""
    name = HAZ[hz][1]
    if ind == 'efci':
        l = layer_of(hz, 'efci'); n = sum(1 for x in l.values() if x and x['c'] >= 3); tc = top_cantons(hz, 'efci', 3)
        return f"{n} cantones con cronicidad alta o muy alta en {name}; lideran {join_names([nm(c) for c,_ in tc])}"
    if ind == 'hotspots':
        hs = hot_cantons(hz); l = layer_of(hz, 'hotspots'); cold = sum(1 for x in l.values() if x and x['c'] >= 4)
        if not hs: return f"Sin puntos calientes significativos de {name}"
        cnt = collections.Counter(prov_of(c) for c, _, _ in hs).most_common(2)
        ps = ' y '.join(p for p, _ in cnt)
        return f"{len(hs)} cantones son puntos calientes de {name}, concentrados en {ps}"
    tc = top_cantons(hz, ind, 3)
    if not tc: return f"Sin registros de {IND[ind][2].lower()} para {name}"
    return IND[ind][4].format(name=name) + ': ' + join_names([nm(c) for c, _ in tc])
def label_cantons(hz, ind, n=5):
    if ind == 'hotspots': return [c for c, _, _ in hot_cantons(hz)[:n]]
    return [c for c, _ in top_cantons(hz, 'efci' if ind == 'efci' else ind, n)]
UN = Image.open(R + 'ONU/assets/un_emblem_blue.png').convert('RGBA'); EU = Image.open(R + 'ONU/assets/eu_funded_ha_es_1200.png').convert('RGBA')
HALO = [pe.withStroke(linewidth=2.2, foreground='white')]
def place_labels(fig, ax, items):
    """Greedy label placement avoiding overlaps. items: (x, y, text, kw, priority). Returns nothing; draws."""
    rend = fig.canvas.get_renderer(); placed = []
    offs = [(6, 6), (6, -10), (-6, 6), (-6, -10), (10, 0), (-10, 0), (0, 10), (0, -12), (14, 12), (-14, 12), (14, -14), (-14, -14)]
    axb = ax.get_window_extent(rend)
    for x, y, txt, kw in items:
        for dx, dy in offs:
            ha = 'left' if dx >= 0 else 'right'
            a = ax.annotate(txt, (x, y), xytext=(dx, dy), textcoords='offset points', ha=ha, va='bottom' if dy >= 0 else 'top', path_effects=HALO, zorder=9, **kw)
            bb = a.get_window_extent(rend).expanded(1.05, 1.15)
            ok = (bb.x0 > axb.x0 and bb.x1 < axb.x1 and bb.y0 > axb.y0 and bb.y1 < axb.y1) and not any(bb.overlaps(p) for p in placed)
            if ok: placed.append(bb); break
            a.remove()
        else:
            a = ax.annotate(txt, (x, y), xytext=(6, 6), textcoords='offset points', path_effects=HALO, zorder=9, **kw)
def draw_map(ind, hz):
    num, slug, title, unit, _ = IND[ind]; meta = D['indicadores_meta'][ind][hz]; layer = layer_of(hz, ind)
    cols = HOT if ind == 'hotspots' else RAMP[:len(meta['colors'])]
    labels = legend_labels(meta, ind)
    W, H = 13.0, 7.6
    fig = plt.figure(figsize=(W, H), dpi=100, facecolor='white')
    ttl = finding(ind, hz); lines = textwrap.wrap(ttl, 78)
    fig.text(0.03, 0.965, '\n'.join(lines), fontsize=17, fontweight='bold', color='#000', ha='left', va='top', linespacing=1.15)
    ysub = 0.965 - 0.055 * len(lines) - 0.012
    tname = f"{title} ({ACR[hz]})" if ind == 'efci' else title
    fig.text(0.03, ysub, f"{tname}  ·  Unidad: {unit}  ·  Período: 2015–2025", fontsize=11, color=GREY, ha='left', va='top')
    ax = fig.add_axes([0.30, 0.12, 0.52, 0.70]); ax.set_aspect('equal'); ax.axis('off')
    def colr(code):
        x = layer.get(code)
        return NODATA if (not x or x.get('c') is None) else cols[min(int(x['c']), len(cols) - 1)]
    main.plot(ax=ax, color=[colr(c) for c in main.canton_code], edgecolor='#7F93A6', linewidth=0.25)
    pmain.boundary.plot(ax=ax, color='#1A1A1A', linewidth=0.6)
    ax.set_xlim(-81.3, -74.9); ax.set_ylim(-5.2, 1.6)
    # Galapagos inset
    ia = fig.add_axes([0.03, 0.52, 0.20, 0.30]); ia.set_aspect('equal'); ia.set_xticks([]); ia.set_yticks([]); ia.set_facecolor('white')
    [sp.set_edgecolor('#999999') for sp in ia.spines.values()]
    ia.set_title('Galápagos', fontsize=10, fontweight='bold', loc='left', pad=4)
    gal.plot(ax=ia, color=[colr(c) for c in gal.canton_code], edgecolor='#1A1A1A', linewidth=0.5)
    # labels: top cantons (italic) + reference cities (bold with marker)
    items = []; rp = main.set_index('canton_code').geometry.representative_point()
    cities_txt = [c[0] for c in CITIES]
    for c in label_cantons(hz, ind):
        if c in rp.index:
            n = strip(nm(c))
            if any(n.startswith(ct) or ct in n for ct in cities_txt): continue   # city label covers it
            items.append((rp[c].x, rp[c].y, n, dict(fontsize=7.5, fontstyle='italic', color='#222222')))
    for n, la, lo in CITIES:
        ax.plot(lo, la, 'o', ms=4.2, mfc='#000', mec='white', mew=0.9, zorder=10)
    cit = [(lo, la, n, dict(fontsize=8, fontweight='bold', color='#000')) for n, la, lo in CITIES]
    place_labels(fig, ax, cit + items)
    # legend
    lx, ly, st = 0.03, 0.465, 0.032
    fig.text(lx, ly + 0.012, 'Clases' if ind != 'hotspots' else 'Significancia', fontsize=10, fontweight='bold', ha='left', va='bottom')
    for i, (c, l) in enumerate(zip(cols, labels)):
        y = ly - st * i
        fig.patches.append(Rectangle((lx, y - 0.024), 0.016, 0.026, transform=fig.transFigure, facecolor=c, edgecolor='#4D5560', linewidth=0.6))
        fig.text(lx + 0.022, y - 0.011, l, fontsize=9.5, ha='left', va='center')
    nsd = sum(1 for x in layer.values() if not x or x.get('c') is None)
    y = ly - st * len(cols) - 0.004
    fig.patches.append(Rectangle((lx, y - 0.024), 0.016, 0.026, transform=fig.transFigure, facecolor=NODATA, edgecolor='#4D5560', linewidth=0.6))
    fig.text(lx + 0.022, y - 0.011, f'Sin dato ({nsd} cantones)', fontsize=9.5, ha='left', va='center')
    y -= st + 0.012
    fig.add_artist(plt.Line2D([lx + 0.008], [y - 0.011], marker='o', ms=5, mfc='#000', mec='white', mew=0.9, ls='', transform=fig.transFigure))
    fig.text(lx + 0.022, y - 0.011, 'Ciudades de referencia (10 más pobladas)', fontsize=8.5, ha='left', va='center')
    y -= st - 0.004
    fig.text(lx + 0.022, y - 0.011, 'Cursiva: cantones con los valores más altos', fontsize=8.5, fontstyle='italic', ha='left', va='center')
    fig.patches.append(Rectangle((0, 0.105), 1, 0.002, transform=fig.transFigure, facecolor=BLUE, edgecolor='none'))
    note = '' if meta.get('categorical') else 'Clases por rupturas naturales (Jenks). '
    fig.text(0.03, 0.092, 'Fuente: reportes SNGRE/ECU911; límites administrativos oficiales; ciudades de referencia según INEC (Censo 2022). ' + note + 'Elaborado por 3iS · © 2026', fontsize=8, color=GREY, ha='left', va='top')
    fig.text(0.03, 0.068, 'Las denominaciones y los límites no implican reconocimiento ni aceptación oficial por parte de las Naciones Unidas.', fontsize=7.5, color=GREY, ha='left', va='top')
    h = 0.115; w_ = h * UN.width / UN.height * H / W
    a_ = fig.add_axes([0.97 - w_, 0.86, w_, h]); a_.imshow(UN); a_.axis('off')
    h = 0.06; w_ = h * EU.width / EU.height * H / W
    a = fig.add_axes([0.97 - w_, 0.012, w_, h]); a.imshow(EU); a.axis('off')
    return fig
def save_map(ind, hz, png=True):
    fig = draw_map(ind, hz); base = R + f"ONU/mapas/{IND[ind][0]}_{IND[ind][1]}_{hz}"
    fig.savefig(base + '.pdf')
    if png: fig.savefig(base + '.png', dpi=300)
    plt.close(fig)
