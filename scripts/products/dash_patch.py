"""Portal improvements requested by reviewers: (1) fixed methodological warning, (2) data table + CSV, (3) shareable state in URL, (4) non-overlapping legend ranges."""
CSS = """
<style id="portal-extra-css">
#aviso-fijo { background:#fff; border-bottom:1px solid #C5DFEF; padding:10px 24px; font-size:13.5px; line-height:1.5; color:#000; }
#aviso-fijo .af-in { max-width:1200px; }
#aviso-fijo strong { color:#002E6E; }
#aviso-fijo span.s { display:block; }
#datos { background:#fff; border-top:4px solid #009EDB; margin:18px 24px 24px; border:1px solid #D0D7DE; border-radius:4px; padding:16px 18px; }
#datos h2 { margin:0 0 4px; font-size:17px; color:#002E6E; }
#datos .datos-sub { font-size:12.5px; color:#4D5560; margin-bottom:10px; }
#datos .datos-actions { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:10px 0; }
#datos input[type=search] { border:1px solid #7F93A6; border-radius:4px; padding:7px 10px; font:inherit; font-size:13px; min-width:230px; }
#datos button.btn { background:#009EDB; color:#000; border:0; border-radius:4px; padding:8px 14px; font:inherit; font-size:12.5px; font-weight:700; cursor:pointer; }
#datos button.btn:hover { background:#64BDEA; }
#datos button.btn:focus-visible, #datos th button:focus-visible, #datos input:focus-visible { outline:3px solid #002E6E; outline-offset:2px; }
#datos .datos-scroll { max-height:460px; overflow:auto; border:1px solid #D0D7DE; }
#datos table { border-collapse:collapse; width:100%; font-size:12.5px; }
#datos thead th { position:sticky; top:0; background:#002E6E; color:#fff; text-align:left; padding:0; }
#datos thead th button { all:unset; display:block; width:100%; box-sizing:border-box; padding:8px 10px; font-weight:700; cursor:pointer; }
#datos tbody td { padding:6px 10px; border-bottom:1px solid #E3EDF6; }
#datos tbody tr:nth-child(even) { background:#F4F6F8; }
#datos tbody tr { cursor:pointer; }
#datos tbody tr:hover, #datos tbody tr.sel { background:#C5DFEF; }
#datos td.num { text-align:right; font-variant-numeric:tabular-nums; }
#datos .dict { font-size:11.5px; color:#4D5560; margin-top:8px; }
.sr-only { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; }
</style>
"""
FIXED = """<div id="aviso-fijo" role="note"><div class="af-in"><strong>Cómo leer este portal.</strong>
<span class="s">• El índice no atribuye cada evento a El Niño: una parte importante responde a la estacionalidad y a factores locales.</span>
<span class="s">• La asociación con El Niño es clara en la Costa (alrededor de 3.5 veces más eventos en meses de El Niño).</span>
<span class="s">• En la Sierra y el Oriente la asociación no es detectable.</span></div></div>
"""
TABLE = """
<section id="datos" aria-labelledby="datos-t">
  <h2 id="datos-t">Datos por cantón</h2>
  <div class="datos-sub" id="datos-sub"></div>
  <div class="datos-actions">
    <input id="datos-q" type="search" placeholder="Buscar cantón o provincia" aria-label="Buscar cantón o provincia">
    <button class="btn" id="btnCsvVista" type="button">Descargar CSV de esta vista</button>
    <button class="btn" id="btnCsvTodo" type="button">Descargar CSV completo</button>
    <button class="btn" id="btnLink" type="button">Copiar enlace de esta vista</button>
    <span id="datos-msg" role="status" aria-live="polite" style="font-size:12.5px;color:#4D5560"></span>
  </div>
  <div class="datos-scroll" role="region" aria-label="Tabla de valores por cantón" tabindex="0">
    <table id="tbl"><caption class="sr-only">Valores del indicador seleccionado para los 221 cantones; seleccione un encabezado para ordenar.</caption>
      <thead><tr>
        <th scope="col" aria-sort="ascending"><button type="button" data-k="rank">Posición</button></th>
        <th scope="col"><button type="button" data-k="name">Cantón</button></th>
        <th scope="col"><button type="button" data-k="prov">Provincia</button></th>
        <th scope="col"><button type="button" data-k="v">Valor</button></th>
        <th scope="col"><button type="button" data-k="c">Clase</button></th>
      </tr></thead><tbody id="tbody"></tbody></table>
  </div>
  <p class="dict">El CSV de esta vista contiene el indicador y la amenaza seleccionados. El CSV completo contiene los 221 cantones con todas las amenazas e indicadores: columnas <i>amenaza_indicador_valor</i> y <i>amenaza_indicador_clase</i> (amenazas: TODOS, flood, debris_flow, landslide, scour). Valores en la unidad de cada indicador; clases por rupturas naturales (Jenks).</p>
</section>
"""
CLASS_RANGE = """function classRange(meta, i, plain) {
  const b = meta.breaks;
  const f = (v) => plain ? (meta.fmt === "0,0" ? String(Math.round(v)) : Number(v).toFixed(3)) : fmtValue(v, meta.fmt);
  if (meta.fmt === "0,0") {
    const lo = i === 0 ? 0 : Math.round(b[i - 1]) + 1;
    return f(lo) + "–" + f(b[i]);
  }
  return (i === 0 ? "0.000" : ">" + f(b[i - 1])) + "–" + f(b[i]);
}
"""
JS = r"""
<script id="portal-extra-js">
(function () {
  const IND_ALL = INDICADORES_INDICE.concat(INDICADORES_IMPACTO).map(x => x.key);
  const nameOf = cc => DATA.canton_names[cc] || cc;
  const provOf = cc => DATA.province_names[cc] || "";
  const sort = { k: "rank", dir: 1 };
  let q = "";
  function classLabel(ind, hz, c, plain) {
    const meta = DATA.indicadores_meta[ind][hz];
    if (c === null || c === undefined) return "Sin dato";
    if (meta.categorical) return meta.labels[c] || "";
    return classRange(meta, Math.min(c, meta.breaks.length - 1), plain);
  }
  function rows() {
    const layer = DATA.hazards[state.hazard][state.indicador];
    const hot = state.indicador === "hotspots";
    let r = Object.keys(layer).map(cc => ({ cc, name: nameOf(cc), prov: provOf(cc), v: layer[cc].v, c: layer[cc].c }));
    r.sort((a, b) => hot ? (a.c - b.c) : (b.v - a.v));
    r.forEach((x, i) => x.rank = i + 1);
    return r;
  }
  function renderTable() {
    const meta = DATA.indicadores_meta[state.indicador][state.hazard];
    const hot = state.indicador === "hotspots";
    document.getElementById("datos-sub").textContent = displayTitulo(state.indicador) + " · " + HAZARDS.find(h => h.key === state.hazard).label + " · 221 cantones · 2015–2025";
    let r = rows();
    if (q) { const s = q.toLowerCase(); r = r.filter(x => (x.name + " " + x.prov).toLowerCase().includes(s)); }
    const k = sort.k;
    r.sort((a, b) => { const x = a[k], y = b[k]; return (typeof x === "string" ? x.localeCompare(y, "es") : (x - y)) * sort.dir; });
    document.getElementById("tbody").innerHTML = r.map(x =>
      '<tr tabindex="0" data-cc="' + x.cc + '"' + (x.cc === selectedCantonCode ? ' class="sel"' : '') + '><td class="num">' + x.rank + '</td><td>' + x.name + '</td><td>' + x.prov +
      '</td><td class="num">' + (hot ? "—" : fmtValue(x.v, meta.fmt)) + '</td><td>' + classLabel(state.indicador, state.hazard, x.c) + '</td></tr>').join("");
    document.querySelectorAll("#tbl thead th").forEach(th => {
      const b = th.querySelector("button"); th.setAttribute("aria-sort", b.dataset.k === sort.k ? (sort.dir === 1 ? "ascending" : "descending") : "none");
    });
  }
  function csvCell(s) { s = String(s === null || s === undefined ? "" : s); return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
  function download(name, lines) {
    const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  function csvView() {
    const meta = DATA.indicadores_meta[state.indicador][state.hazard]; const hot = state.indicador === "hotspots";
    const L = [["posicion", "canton_codigo", "canton", "provincia", "amenaza", "indicador", "valor", "clase"].join(",")];
    rows().forEach(x => L.push([x.rank, x.cc, x.name, x.prov, state.hazard, state.indicador, hot ? "" : x.v, classLabel(state.indicador, state.hazard, x.c, true)].map(csvCell).join(",")));
    download("HCI_Ecuador_cantones_" + state.hazard + "_" + state.indicador + ".csv", L);
  }
  function csvAll() {
    const head = ["canton_codigo", "canton", "provincia"]; const cols = [];
    HAZARDS.forEach(h => IND_ALL.forEach(i => { cols.push([h.key, i]); if (i !== "hotspots") head.push(h.key + "_" + i + "_valor"); head.push(h.key + "_" + i + "_clase"); }));
    const L = [head.join(",")];
    Object.keys(DATA.canton_names).sort().forEach(cc => {
      const row = [cc, nameOf(cc), provOf(cc)];
      cols.forEach(([h, i]) => { const cell = DATA.hazards[h][i][cc]; if (i !== "hotspots") row.push(cell ? cell.v : ""); row.push(cell ? classLabel(i, h, cell.c, true) : ""); });
      L.push(row.map(csvCell).join(","));
    });
    download("HCI_Ecuador_cantones_completo.csv", L);
  }
  // ---- state in URL (#amenaza=flood&indicador=efci&canton=0101)
  function readHash() {
    const p = new URLSearchParams(location.hash.replace(/^#/, "")); const o = {};
    const h = p.get("amenaza"), i = p.get("indicador"), c = p.get("canton");
    if (h && HAZARDS.some(x => x.key === h)) o.hazard = h;
    if (i && IND_ALL.includes(i)) o.indicador = i;
    if (c && DATA.canton_names[c]) o.canton = c;
    return o;
  }
  function writeHash() {
    const p = new URLSearchParams({ amenaza: state.hazard, indicador: state.indicador });
    if (selectedCantonCode) p.set("canton", selectedCantonCode);
    history.replaceState(null, "", "#" + p.toString());
  }
  function featureOf(cc) { return CANTONES.features.find(f => f.properties.canton_code === cc); }
  const _refresh = refresh, _select = selectCanton;
  refresh = function () { _refresh(); renderTable(); writeHash(); };
  selectCanton = function (f) { _select(f); renderTable(); writeHash(); };
  function applyHash() {
    const o = readHash();
    if (o.hazard) state.hazard = o.hazard;
    if (o.indicador) state.indicador = o.indicador;
    if (o.canton) { const f = featureOf(o.canton); if (f) { selectedCantonCode = o.canton; showCantonInfo(f); } }
    refresh();
  }
  document.getElementById("datos-q").addEventListener("input", e => { q = e.target.value; renderTable(); });
  document.querySelectorAll("#tbl thead th button").forEach(b => b.addEventListener("click", () => {
    const k = b.dataset.k; if (sort.k === k) sort.dir = -sort.dir; else { sort.k = k; sort.dir = 1; } renderTable();
  }));
  document.getElementById("tbody").addEventListener("click", e => { const tr = e.target.closest("tr"); if (tr) { const f = featureOf(tr.dataset.cc); if (f) selectCanton(f); } });
  document.getElementById("tbody").addEventListener("keydown", e => { if (e.key === "Enter") { const tr = e.target.closest("tr"); if (tr) { const f = featureOf(tr.dataset.cc); if (f) selectCanton(f); } } });
  document.getElementById("btnCsvVista").onclick = csvView;
  document.getElementById("btnCsvTodo").onclick = csvAll;
  document.getElementById("btnLink").onclick = () => {
    writeHash(); const msg = document.getElementById("datos-msg");
    (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(() => { msg.textContent = "Enlace copiado."; }, () => { msg.textContent = "Copie la dirección del navegador: ya contiene esta vista."; });
  };
  window.addEventListener("hashchange", applyHash);
  applyHash();
})();
</script>
"""
def patch(t):
    # fixed warning under the header; the detail stays collapsible
    t = t.replace('<details id="aviso-metodologico"><summary>Alcance, supuestos y limitaciones de este análisis (haga clic para leer)</summary>',
                  FIXED + '<details id="aviso-metodologico"><summary>Ver detalle estadístico, supuestos y limitaciones</summary>')
    t = t.replace('</head>', CSS + '</head>', 1)
    # non-overlapping legend ranges
    t = t.replace('function updateLegend() {', CLASS_RANGE + '\nfunction updateLegend() {', 1)
    t = t.replace('const label = fmtValue(lo, meta.fmt) + " – " + fmtValue(hi, meta.fmt);', 'const label = classRange(meta, i);')
    t = t.replace('''  document.getElementById("legend-note").textContent =''', '''  body.innerHTML += '<div class="legend-row"><span class="legend-swatch" style="background:#F2F2F2;border:1px solid #7F93A6"></span><span>Sin dato</span></div>';
  document.getElementById("legend-note").textContent =''', 1)
    # table section after <main>…</main>
    i = t.index('</main>') + len('</main>')
    t = t[:i] + TABLE + t[i:]
    j = t.rindex('</body>')
    t = t[:j] + JS + t[j:]
    return t
