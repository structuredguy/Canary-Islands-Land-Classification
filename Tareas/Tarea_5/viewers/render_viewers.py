# %% [1] Imports and configuration
import html
import json
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR


BASE_DIR = Path(__file__).resolve().parent.parent
VIEWERS_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "tarea5_results.json"

HTML_OUT = VIEWERS_DIR / "interactive_viewer.html"
BOARD_HTML_OUT = VIEWERS_DIR / "junta_propietarios.html"
CANVAS_OUT = VIEWERS_DIR / "tarea5_proof.canvas"
SVG_OUT = VIEWERS_DIR / "tarea5_pdf_figure.svg"
PDF_OUT = VIEWERS_DIR / "tarea5_pdf_figure.pdf"


# %% [2] Shared metadata helpers (pure presentation mapping from JSON IDs)
WORK_TITLES = {
    "reparacion_saneamiento": "1. Reparacion de saneamiento interior",
    "pintado_pasillos": "2a. Pintado de pasillos interiores",
    "pintado_fachada_trasera": "2b. Pintado de fachada trasera",
    "modificacion_rampa": "3. Modificacion de rampa de garaje",
    "kiosko_retranqueo": "4. Kiosko en zona de retranqueo trasera",
}

SHORT_TITLES = {
    "reparacion_saneamiento": "1. Saneamiento interior",
    "pintado_pasillos": "2a. Pintado pasillos",
    "pintado_fachada_trasera": "2b. Pintado fachada trasera",
    "modificacion_rampa": "3. Rampa de garaje",
    "kiosko_retranqueo": "4. Kiosko en retranqueo",
}

PERMIT_LABELS = {
    "exenta_sin_licencia_ni_comunicacion": "Exenta de titulo",
    "comunicacion_previa": "Comunicacion previa",
    "licencia_urbanistica": "Licencia urbanistica",
    "comunicacion_previa_o_licencia_si_afecta_rasante": "Com. previa / Licencia",
}

PERMIT_ART_LABELS = {
    "art_331_4_orden_ejecucion": "Art. 331.4 LSENPC",
    "art_333_1_c_acabados_interiores": "Art. 333.1.c LSENPC",
    "art_332_1_a_y_b": "Art. 332.1.a/b LSENPC",
    "art_332_1_a_o_330_1_f_k": "Art. 332.1.a / 330.1",
    "art_330_1_c_d_y_trlsru_11_4_lic": "Art. 330.1.c/d LSENPC",
}

CAL_LABELS = {
    "atipica_exenta": "EXENTA",
    "leve": "LEVE",
    "grave_especifica": "GRAVE ESPECIFICA",
    "grave_general": "GRAVE GENERAL",
}

FUND_LABELS = {
    "art_331_4_orden_ejecucion": "Art. 331.4 LSENPC",
    "art_333_1_c_acabados_interiores": "Art. 333.1.c LSENPC",
    "art_372_3_a_in_fine_y_373_a": "Arts. 372.3.a y 373.a",
    "art_372_3_a_y_373_b": "Arts. 372.3.a y 373.b",
    "art_381_b_lex_specialis": "Art. 381.b (374 y 394.2)",
}


def fmt_eur(n):
    return f"{int(n):,}".replace(",", ".")


def load_results():
    if not JSON_PATH.exists():
        raise FileNotFoundError(
            f"Missing JSON input: {JSON_PATH}. Run swipl -q -s tarea5_scasp.pl -g export_json -t halt first."
        )
    with JSON_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


# %% [3] Viewer 1: Interactive offline-first HTML viewer
def generate_interactive_html(data):
    embedded_json = json.dumps(data, ensure_ascii=True)
    html_text = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tarea 5 - Visor Interactivo s(CASP) / Canarias</title>
<style>
  :root {
    --bg: #f8fafc;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #475569;
    --border: #cbd5e1;
    --accent: #1d4ed8;
    --green-bg: #ecfdf5;
    --green-bd: #10b981;
    --green-tx: #065f46;
    --amber-bg: #fffbeb;
    --amber-bd: #f59e0b;
    --amber-tx: #92400e;
    --red-bg: #fef2f2;
    --red-bd: #ef4444;
    --red-tx: #991b1b;
    --purple-bg: #f5f3ff;
    --purple-bd: #8b5cf6;
    --purple-tx: #5b21b6;
    --blue-bg: #eff6ff;
    --blue-bd: #3b82f6;
    --blue-tx: #1e40af;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
  }
  .wrap { max-width: 1100px; margin: 0 auto; padding: 16px; }
  header {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 14px;
  }
  header h1 { margin: 0 0 6px 0; font-size: 1.25rem; }
  .sub { color: var(--muted); font-size: 0.9rem; margin: 0; }
  .toolbar {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    margin-top: 12px; padding-top: 12px; border-top: 1px solid #e2e8f0;
  }
  .btn {
    border: 1px solid var(--border);
    background: #fff;
    color: var(--text);
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 0.85rem;
    cursor: pointer;
    font-weight: 600;
  }
  .btn:hover { background: #f1f5f9; }
  .btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .file-label {
    display: inline-block;
    border: 1px dashed var(--accent);
    color: var(--accent);
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 0.85rem;
    font-weight: 600;
    cursor: pointer;
  }
  input[type="file"] { display: none; }
  .status-pill {
    margin-left: auto;
    font-size: 0.8rem;
    color: var(--muted);
    background: #f1f5f9;
    padding: 5px 10px;
    border-radius: 999px;
  }
  .grid-kpi {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 10px;
    margin-bottom: 14px;
  }
  .kpi {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
  }
  .kpi .k-label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
  .kpi .k-val { font-size: 1.2rem; font-weight: 700; margin-top: 3px; }
  .kpi .k-note { font-size: 0.8rem; color: var(--muted); margin-top: 2px; }
  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
    margin-bottom: 14px;
  }
  .panel h2 { margin: 0 0 10px 0; font-size: 1.02rem; }
  .controls-row {
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
  }
  .pill-group { display: flex; flex-wrap: wrap; gap: 6px; }
  .work-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-bottom: 12px;
    overflow: hidden;
  }
  .work-head {
    padding: 13px 16px;
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
    cursor: pointer;
  }
  .work-head:hover { background: #f8fafc; }
  .work-title { font-weight: 700; font-size: 1rem; }
  .work-meta { font-size: 0.84rem; color: var(--muted); margin-top: 2px; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .badge {
    font-size: 0.78rem; font-weight: 700;
    padding: 4px 9px; border-radius: 999px; border: 1px solid transparent;
  }
  .b-exenta { background: var(--green-bg); border-color: var(--green-bd); color: var(--green-tx); }
  .b-leve { background: var(--amber-bg); border-color: var(--amber-bd); color: var(--amber-tx); }
  .b-grave_especifica { background: var(--red-bg); border-color: var(--red-bd); color: var(--red-tx); }
  .b-grave_general { background: var(--purple-bg); border-color: var(--purple-bd); color: var(--purple-tx); }
  .work-body {
    display: none;
    padding: 12px 16px 16px 16px;
    border-top: 1px solid #e2e8f0;
    background: #fcfdff;
  }
  .work-card.open .work-body { display: block; }
  .detail-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }
  .detail-box {
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 0.86rem;
  }
  .detail-box strong { display: block; margin-bottom: 4px; font-size: 0.8rem; color: var(--muted); text-transform: uppercase; }
  .err-box {
    background: #fff7ed;
    border: 1px solid #fdba74;
    color: #9a3412;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 0.86rem;
    margin-bottom: 12px;
  }
  .tree-wrap {
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px 12px;
    overflow-x: auto;
  }
  .tree-ul { list-style: none; margin: 4px 0 4px 0; padding-left: 18px; border-left: 1px dashed #cbd5e1; }
  .tree-ul.root { border-left: none; padding-left: 0; }
  .tree-node { margin: 5px 0; }
  .node-chip {
    display: inline-block;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.8rem;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid var(--border);
  }
  .k-rule { background: var(--blue-bg); border-color: var(--blue-bd); color: var(--blue-tx); }
  .k-fact { background: var(--green-bg); border-color: var(--green-bd); color: var(--green-tx); }
  .k-negation { background: var(--amber-bg); border-color: var(--amber-bd); color: var(--amber-tx); }
  .k-assumption { background: var(--purple-bg); border-color: var(--purple-bd); color: var(--purple-tx); }
  .k-tag { font-weight: 700; text-transform: uppercase; font-size: 0.7rem; margin-right: 6px; opacity: 0.85; }
  .sim-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 12px;
    font-size: 0.88rem;
  }
  .sim-box { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 12px; }
  .sim-box label { display: block; margin: 5px 0; cursor: pointer; }
  details summary { cursor: pointer; font-weight: 700; font-size: 0.96rem; }
  .q1-list { margin: 8px 0 0 0; padding-left: 18px; font-size: 0.88rem; }
  .q1-list li { margin-bottom: 5px; }
  @media (max-width: 600px) {
    .wrap { padding: 10px; }
    .status-pill { margin-left: 0; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Tarea 5 - Visor Interactivo de Prueba Legal s(CASP)</h1>
    <p class="sub">Calculo juridico desacoplado en SWI-Prolog + s(CASP) &rarr; <code>tarea5_results.json</code> &rarr; visor HTML sin recalcular</p>
    <div class="toolbar">
      <label class="file-label" for="jsonFileInput">Cargar JSON actualizado</label>
      <input id="jsonFileInput" type="file" accept=".json,application/json">
      <button class="btn" id="expandAllBtn" type="button">Expandir todo</button>
      <button class="btn" id="collapseAllBtn" type="button">Contraer todo</button>
      <span class="status-pill" id="sourceStatus">Fuente: snapshot JSON embebido</span>
    </div>
  </header>

  <section class="grid-kpi" id="kpiSection"></section>

  <section class="panel">
    <div class="controls-row">
      <div>
        <strong style="font-size:0.86rem; color:#475569;">Filtro por calificacion:</strong>
        <div class="pill-group" id="filterGroup" style="margin-top:6px;">
          <button class="btn active" data-filter="all" type="button">Todas (5)</button>
          <button class="btn" data-filter="atipica_exenta" type="button">Exentas</button>
          <button class="btn" data-filter="leve" type="button">Leves</button>
          <button class="btn" data-filter="grave_especifica" type="button">Grave Especifica</button>
          <button class="btn" data-filter="grave_general" type="button">Grave General</button>
        </div>
      </div>
      <div>
        <strong style="font-size:0.86rem; color:#475569;">Mundo s(CASP) para la Rampa de Garaje:</strong>
        <div class="pill-group" id="rampWorldGroup" style="margin-top:6px;">
          <button class="btn active" data-ramp="leve" type="button">Mundo A: Obra Menor (Leve)</button>
          <button class="btn" data-ramp="grave_general" type="button">Mundo B: Obra Mayor (Grave)</button>
        </div>
      </div>
    </div>
  </section>

  <section class="panel">
    <h2>Simulador de Reducciones (Art. 400 LSENPC)</h2>
    <div class="sim-grid">
      <div class="sim-box">
        <strong>Restauracion / Legalizacion (Art. 400.1-3)</strong>
        <label><input type="radio" name="restoreStage" value="1.0" checked> Sin restauracion previa (100%)</label>
        <label><input type="radio" name="restoreStage" value="0.10"> Antes de incoar sancionador (queda al 10%)</label>
        <label><input type="radio" name="restoreStage" value="0.25"> Antes de firmeza administrativa (queda al 25%)</label>
      </div>
      <div class="sim-box">
        <strong>Reducciones acumulables (Art. 400.4-8)</strong>
        <label><input type="checkbox" id="redReconocimiento"> Reconocimiento responsabilidad (-20%)</label>
        <label><input type="checkbox" id="redPago"> Pago voluntario antes resolucion (-20%)</label>
        <label><input type="checkbox" id="redCompromiso"> Compromiso restablecer en 2 meses (-40%)</label>
      </div>
      <div class="sim-box" id="simSummaryBox"></div>
    </div>
  </section>

  <section id="worksContainer"></section>

  <section class="panel">
    <details>
      <summary>Pregunta 1: Orden de ejecucion del Alcalde, obligatoriedad y consecuencias</summary>
      <div id="q1Content"></div>
    </details>
  </section>
</div>

<script>
const EMBEDDED_DATA = __EMBEDDED_JSON__;

const WORK_TITLES = {
  reparacion_saneamiento: "1. Reparacion de saneamiento interior",
  pintado_pasillos: "2a. Pintado de pasillos interiores",
  pintado_fachada_trasera: "2b. Pintado de fachada trasera",
  modificacion_rampa: "3. Modificacion parcial de rampa de garaje",
  kiosko_retranqueo: "4. Kiosko en zona de retranqueo trasera"
};

const CAL_LABELS = {
  atipica_exenta: "EXENTA / ATIPICA",
  leve: "LEVE",
  grave_especifica: "GRAVE ESPECIFICA (Art. 381.b)",
  grave_general: "GRAVE GENERAL (Art. 373.b)"
};

let currentData = EMBEDDED_DATA;
let activeFilter = "all";
let rampWorld = "leve";
let openCards = new Set(["kiosko_retranqueo", "modificacion_rampa"]);

function eur(n) {
  return Number(n).toLocaleString("es-ES") + " EUR";
}

function getSelectedWorld(work) {
  if (work.id === "modificacion_rampa") {
    return work.worlds.find(w => w.calificacion === rampWorld) || work.worlds[0];
  }
  return work.worlds[0];
}

function getReductionMultiplier() {
  const stageEl = document.querySelector('input[name="restoreStage"]:checked');
  const stageFactor = stageEl ? parseFloat(stageEl.value) : 1.0;
  let pctOff = 0;
  if (document.getElementById("redReconocimiento").checked) pctOff += 0.20;
  if (document.getElementById("redPago").checked) pctOff += 0.20;
  if (document.getElementById("redCompromiso").checked) pctOff += 0.40;
  return { stageFactor, pctOff, totalFactor: stageFactor * (1 - pctOff) };
}

function renderTreeNode(node) {
  const li = document.createElement("li");
  li.className = "tree-node";
  const span = document.createElement("span");
  span.className = "node-chip k-" + (node.kind || "rule");
  const tag = document.createElement("span");
  tag.className = "k-tag";
  tag.textContent = node.kind || "node";
  span.appendChild(tag);
  span.appendChild(document.createTextNode(node.label));
  li.appendChild(span);

  if (node.children && node.children.length > 0) {
    const ul = document.createElement("ul");
    ul.className = "tree-ul";
    node.children.forEach(ch => ul.appendChild(renderTreeNode(ch)));
    li.appendChild(ul);
  }
  return li;
}

function render() {
  const red = getReductionMultiplier();
  let sumMin = 0, sumMax = 0, sumHalfMin = 0, sumHalfMax = 0;
  let muniMin = 4 * 6001, muniMax = 4 * 150000;
  let sancionables = 0;

  currentData.works.forEach(work => {
    const w = getSelectedWorld(work);
    sumMin += w.escala_min_eur;
    sumMax += w.escala_max_eur;
    sumHalfMin += w.mitad_inf_min_eur;
    sumHalfMax += w.mitad_inf_max_eur;
    if (w.escala_max_eur > 0) sancionables += 1;
  });

  const redMin = Math.round(sumMin * red.totalFactor);
  const redMax = Math.round(sumMax * red.totalFactor);
  const redHalfMin = Math.round(sumHalfMin * red.totalFactor);
  const redHalfMax = Math.round(sumHalfMax * red.totalFactor);

  document.getElementById("kpiSection").innerHTML = `
    <div class="kpi">
      <div class="k-label">Imputacion Ayuntamiento (4 graves)</div>
      <div class="k-val" style="color:#991b1b;">${eur(muniMin)} - ${eur(muniMax)}</div>
      <div class="k-note">Error: 4 x Art. 373.b (6.001-150.000)</div>
    </div>
    <div class="kpi">
      <div class="k-label">Escala Legal Correcta (${sancionables} obras)</div>
      <div class="k-val" style="color:#1e40af;">${eur(sumMin)} - ${eur(sumMax)}</div>
      <div class="k-note">Rampa activa: ${rampWorld === "leve" ? "Obra menor (Leve)" : "Obra mayor (Grave)"}</div>
    </div>
    <div class="kpi">
      <div class="k-label">Mitad Inferior (Art. 398.2)</div>
      <div class="k-val">${eur(sumHalfMin)} - ${eur(sumHalfMax)}</div>
      <div class="k-note">Sin agravantes ni atenuantes</div>
    </div>
    <div class="kpi">
      <div class="k-label">Con Reducciones Art. 400</div>
      <div class="k-val" style="color:#065f46;">${eur(redHalfMin)} - ${eur(redHalfMax)}</div>
      <div class="k-note">Factor aplicado: ${(red.totalFactor * 100).toFixed(1)}%</div>
    </div>
  `;

  document.getElementById("simSummaryBox").innerHTML = `
    <strong>Exposicion simulada (Art. 400.8 acumulable)</strong>
    <div style="margin-top:6px;">Factor neto: <strong>${(red.totalFactor * 100).toFixed(1)}%</strong> (${Math.round(red.stageFactor*100)}% x ${Math.round((1-red.pctOff)*100)}%)</div>
    <div>Escala completa reducida: <strong>${eur(redMin)} - ${eur(redMax)}</strong></div>
    <div>Mitad inferior reducida: <strong>${eur(redHalfMin)} - ${eur(redHalfMax)}</strong></div>
  `;

  const container = document.getElementById("worksContainer");
  container.innerHTML = "";
  currentData.works.forEach(work => {
    const w = getSelectedWorld(work);
    if (activeFilter !== "all" && w.calificacion !== activeFilter) return;

    const card = document.createElement("div");
    card.className = "work-card" + (openCards.has(work.id) ? " open" : "");
    const title = WORK_TITLES[work.id] || work.id;
    const redLow = Math.round(w.mitad_inf_min_eur * red.totalFactor);
    const redHigh = Math.round(w.mitad_inf_max_eur * red.totalFactor);

    const head = document.createElement("div");
    head.className = "work-head";
    head.innerHTML = `
      <div>
        <div class="work-title">${title}</div>
        <div class="work-meta">Titulo: <code>${work.titulo_habilitante.tipo}</code> (${work.titulo_habilitante.articulo})</div>
      </div>
      <div class="badges">
        <span class="badge b-${w.calificacion}">${CAL_LABELS[w.calificacion] || w.calificacion}</span>
        <span class="badge" style="background:#f1f5f9; border-color:#cbd5e1;">${eur(w.escala_min_eur)} - ${eur(w.escala_max_eur)}</span>
      </div>
    `;
    head.addEventListener("click", () => {
      if (openCards.has(work.id)) openCards.delete(work.id);
      else openCards.add(work.id);
      card.classList.toggle("open");
    });

    const body = document.createElement("div");
    body.className = "work-body";
    body.innerHTML = `
      <div class="detail-grid">
        <div class="detail-box">
          <strong>Acuerdo Junta de Propietarios</strong>
          <div><code>${work.junta.requerimiento}</code></div>
          <div style="color:#475569; margin-top:4px;">${work.junta.articulo}</div>
        </div>
        <div class="detail-box">
          <strong>Escala y Graduacion (Art. 398.2 / Art. 400)</strong>
          <div>Escala legal: <strong>${eur(w.escala_min_eur)} - ${eur(w.escala_max_eur)}</strong></div>
          <div>Mitad inferior: <strong>${eur(w.mitad_inf_min_eur)} - ${eur(w.mitad_inf_max_eur)}</strong></div>
          <div>Con simulador Art. 400: <strong>${eur(redLow)} - ${eur(redHigh)}</strong></div>
        </div>
      </div>
      <div class="err-box"><strong>Revision del expediente municipal:</strong> ${work.error_ayuntamiento}</div>
    `;

    const treeWrap = document.createElement("div");
    treeWrap.className = "tree-wrap";
    const treeTitle = document.createElement("strong");
    treeTitle.style.cssText = "display:block; margin-bottom:6px; font-size:0.8rem; color:#475569; text-transform:uppercase;";
    treeTitle.textContent = "Arbol de justificacion s(CASP) (" + w.fundamento + ")";
    treeWrap.appendChild(treeTitle);

    const ulRoot = document.createElement("ul");
    ulRoot.className = "tree-ul root";
    ulRoot.appendChild(renderTreeNode(w.proof_tree));
    treeWrap.appendChild(ulRoot);
    body.appendChild(treeWrap);

    card.appendChild(head);
    card.appendChild(body);
    container.appendChild(card);
  });

  const q1 = currentData.q1_orden_ejecucion;
  document.getElementById("q1Content").innerHTML = `
    <p style="font-size:0.88rem; margin:8px 0;"><strong>Obligatoriedad:</strong> ${q1.obligatoriedad}</p>
    <strong style="font-size:0.84rem; color:#475569;">Competencia y matices:</strong>
    <ul class="q1-list">
      ${q1.competencia.map(c => `<li><code>${c.aspecto}</code>: ${c.base}</li>`).join("")}
    </ul>
    <strong style="font-size:0.84rem; color:#475569; display:block; margin-top:8px;">Consecuencias del incumplimiento:</strong>
    <ul class="q1-list">
      ${q1.consecuencias_incumplimiento.map(c => `<li><code>${c.tipo}</code>: ${c.descripcion} <em>(${c.articulo})</em></li>`).join("")}
    </ul>
  `;
}

document.getElementById("filterGroup").addEventListener("click", ev => {
  const btn = ev.target.closest("button[data-filter]");
  if (!btn) return;
  activeFilter = btn.dataset.filter;
  document.querySelectorAll("#filterGroup .btn").forEach(b => b.classList.toggle("active", b === btn));
  render();
});

document.getElementById("rampWorldGroup").addEventListener("click", ev => {
  const btn = ev.target.closest("button[data-ramp]");
  if (!btn) return;
  rampWorld = btn.dataset.ramp;
  document.querySelectorAll("#rampWorldGroup .btn").forEach(b => b.classList.toggle("active", b === btn));
  render();
});

document.getElementById("expandAllBtn").addEventListener("click", () => {
  currentData.works.forEach(w => openCards.add(w.id));
  render();
});

document.getElementById("collapseAllBtn").addEventListener("click", () => {
  openCards.clear();
  render();
});

document.querySelectorAll('input[name="restoreStage"], #redReconocimiento, #redPago, #redCompromiso')
  .forEach(el => el.addEventListener("change", render));

document.getElementById("jsonFileInput").addEventListener("change", ev => {
  const file = ev.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = e => {
    try {
      currentData = JSON.parse(e.target.result);
      document.getElementById("sourceStatus").textContent = "Fuente: " + file.name + " (cargado)";
      render();
    } catch (err) {
      alert("JSON invalido: " + err.message);
    }
  };
  reader.readAsText(file, "utf-8");
});

if (location.protocol.startsWith("http")) {
  fetch("../tarea5_results.json")
    .then(r => (r.ok ? r.json() : null))
    .then(j => {
      if (j && j.works) {
        currentData = j;
        document.getElementById("sourceStatus").textContent = "Fuente: ../tarea5_results.json (HTTP vivo)";
        render();
      }
    })
    .catch(() => {});
}

render();
</script>
</body>
</html>
"""
    html_text = html_text.replace("__EMBEDDED_JSON__", embedded_json)
    HTML_OUT.write_text(html_text, encoding="utf-8")


# %% [3b] Viewer 1b: Non-technical Junta de Propietarios budget & options calculator
def generate_board_presentation_html(data):
    embedded_json = json.dumps(data, ensure_ascii=True)
    board_html = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Junta de Propietarios - Opciones y Presupuesto de Sanciones (Tarea 5)</title>
<style>
  :root {
    --bg: #f8fafc;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #475569;
    --border: #cbd5e1;
    --accent: #1d4ed8;
    --green-bg: #ecfdf5;
    --green-bd: #10b981;
    --green-tx: #065f46;
    --amber-bg: #fffbeb;
    --amber-bd: #f59e0b;
    --amber-tx: #92400e;
    --red-bg: #fef2f2;
    --red-bd: #ef4444;
    --red-tx: #991b1b;
    --purple-bg: #f5f3ff;
    --purple-bd: #8b5cf6;
    --purple-tx: #5b21b6;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }
  .wrap { max-width: 1060px; margin: 0 auto; padding: 16px; }
  header {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff;
    border-radius: 14px;
    padding: 20px 22px;
    margin-bottom: 14px;
  }
  header h1 { margin: 0 0 6px 0; font-size: 1.32rem; }
  header p { margin: 0; color: #dbeafe; font-size: 0.92rem; }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
    margin-bottom: 14px;
  }
  .kpi {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 13px 15px;
  }
  .kpi-label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; font-weight: 700; }
  .kpi-val { font-size: 1.24rem; font-weight: 800; margin-top: 4px; }
  .kpi-note { font-size: 0.8rem; color: var(--muted); margin-top: 3px; }
  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 14px;
  }
  .panel h2 { margin: 0 0 10px 0; font-size: 1.05rem; }
  .controls-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 12px;
  }
  .ctrl-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 12px 14px;
    font-size: 0.88rem;
  }
  .ctrl-box label.title-lbl {
    display: block;
    font-weight: 700;
    color: #334155;
    margin-bottom: 8px;
    font-size: 0.84rem;
    text-transform: uppercase;
  }
  .pill-row { display: flex; flex-wrap: wrap; gap: 7px; }
  .btn {
    border: 1px solid var(--border);
    background: #fff;
    color: var(--text);
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
  }
  .btn:hover { background: #f1f5f9; }
  .btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .num-input {
    width: 96px;
    padding: 6px 10px;
    border: 1px solid var(--border);
    border-radius: 8px;
    font-size: 0.95rem;
    font-weight: 700;
  }
  .chk-lbl { display: block; margin: 5px 0; cursor: pointer; }
  .preset-bar {
    display: flex; flex-wrap: wrap; gap: 8px;
    margin-bottom: 12px;
  }
  .work-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 15px 17px;
    margin-bottom: 12px;
  }
  .work-top {
    display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-start; justify-content: space-between;
    margin-bottom: 10px;
  }
  .work-name { font-size: 1.03rem; font-weight: 700; }
  .work-sub { font-size: 0.85rem; color: var(--muted); margin-top: 2px; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; }
  .badge {
    font-size: 0.78rem; font-weight: 700;
    padding: 4px 10px; border-radius: 999px; border: 1px solid transparent;
  }
  .b-atipica_exenta { background: var(--green-bg); border-color: var(--green-bd); color: var(--green-tx); }
  .b-leve { background: var(--amber-bg); border-color: var(--amber-bd); color: var(--amber-tx); }
  .b-grave_especifica { background: var(--red-bg); border-color: var(--red-bd); color: var(--red-tx); }
  .b-grave_general { background: var(--purple-bg); border-color: var(--purple-bd); color: var(--purple-tx); }
  .cols-3 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
    font-size: 0.86rem;
  }
  .info-cell {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 9px 11px;
  }
  .info-cell strong { display: block; font-size: 0.76rem; color: var(--muted); text-transform: uppercase; margin-bottom: 3px; }
  .action-box {
    margin-top: 10px;
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    color: #1e3a8a;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 0.86rem;
  }
  .err-note {
    margin-top: 8px;
    background: #fff7ed;
    border: 1px solid #fdba74;
    color: #9a3412;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 0.85rem;
  }
  .roadmap { margin: 0; padding-left: 20px; font-size: 0.9rem; }
  .roadmap li { margin-bottom: 8px; }
  details summary { cursor: pointer; font-weight: 700; font-size: 0.96rem; }
  .q1-list { margin: 8px 0 0 0; padding-left: 18px; font-size: 0.88rem; }
  .q1-list li { margin-bottom: 5px; }
  footer {
    text-align: center;
    color: var(--muted);
    font-size: 0.8rem;
    padding: 10px 6px 24px 6px;
  }
  @media (max-width: 600px) {
    .wrap { padding: 10px; }
    header { padding: 15px 16px; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Informe para la Junta de Propietarios: Opciones Legales y Presupuesto</h1>
    <p>Estimaci&oacute;n pr&aacute;ctica de sanciones urban&iacute;sticas, estrategia de defensa y derrama por vivienda (Ley 4/2017 LSENPC y Ley 49/1960 LPH)</p>
  </header>

  <section class="kpi-grid" id="kpiGrid"></section>

  <section class="panel">
    <h2>1. Simulador de Escenarios y Presupuesto para la Junta</h2>
    <div class="preset-bar">
      <button class="btn active" type="button" data-preset="recommended">Estrategia recomendada (Retirar kiosko + pronto pago)</button>
      <button class="btn" type="button" data-preset="defend_only">Solo alegaciones (sin retirada previa)</button>
      <button class="btn" type="button" data-preset="commit_2m">Compromiso de retirada en 2 meses + pronto pago</button>
    </div>
    <div class="controls-grid">
      <div class="ctrl-box">
        <label class="title-lbl" for="unitsInput">Comunidad y Peritaje de Rampa</label>
        <div style="margin-bottom:10px;">
          N.&ordm; de viviendas / cuotas:
          <input class="num-input" id="unitsInput" type="number" min="1" max="500" value="12">
        </div>
        <div style="font-weight:600; margin-bottom:6px;">Dictamen t&eacute;cnico sobre la rampa del garaje:</div>
        <div class="pill-row" id="rampToggle">
          <button class="btn active" type="button" data-ramp="leve">Obra menor (Leve)</button>
          <button class="btn" type="button" data-ramp="grave_general">Obra mayor (Grave)</button>
        </div>
      </div>

      <div class="ctrl-box">
        <label class="title-lbl">Restauraci&oacute;n del retranqueo (Art. 400.1-3)</label>
        <label class="chk-lbl"><input type="radio" name="bStage" value="1.0"> Sin restauraci&oacute;n previa (100%)</label>
        <label class="chk-lbl"><input type="radio" name="bStage" value="0.10"> Retirado antes de incoar expediente (queda al 10%)</label>
        <label class="chk-lbl"><input type="radio" name="bStage" value="0.25" checked> Retirado antes de resoluci&oacute;n firme (queda al 25%)</label>
      </div>

      <div class="ctrl-box">
        <label class="title-lbl">Bonificaciones acumulables (Art. 400.4-8)</label>
        <label class="chk-lbl"><input type="checkbox" id="bRecon" checked> Reconocer hechos (-20%)</label>
        <label class="chk-lbl"><input type="checkbox" id="bPago" checked> Pago voluntario antes de resoluci&oacute;n (-20%)</label>
        <label class="chk-lbl"><input type="checkbox" id="bComp"> Compromiso ejecuci&oacute;n en 2 meses (-40%)</label>
        <div id="factorSummary" style="margin-top:8px; color:#065f46; font-weight:700;"></div>
      </div>
    </div>
  </section>

  <section id="worksList"></section>

  <section class="panel">
    <h2>2. Hoja de Ruta Recomendada para el Orden del D&iacute;a de la Junta</h2>
    <ol class="roadmap">
      <li><strong>Saneamiento y tanquilla (obra obligatoria):</strong> No precisa votaci&oacute;n para ejecutarse (<em>Art. 10.1.a LPH</em>), pero la Junta debe aprobar la derrama de reparto (<em>Art. 10.2.a LPH</em>) y solicitar ampliaci&oacute;n de los 5 d&iacute;as al Ayuntamiento (<em>Art. 32 LPACAP</em>).</li>
      <li><strong>Retirada inmediata del kiosko de madera:</strong> Al ocupar zona de retranqueo trasera no es legalizable. Acordar su desmontaje antes de que la sanci&oacute;n sea firme reduce la multa al <strong>25%</strong> (<em>Art. 400.2 LSENPC</em>).</li>
      <li><strong>Escrito de alegaciones t&eacute;cnico-jur&iacute;dicas:</strong> Solicitar el archivo del saneamiento (<em>Art. 331.4</em>) y pasillos (<em>Art. 333.1.c</em>), rebajar la fachada a leve (<em>Art. 373.a</em>), aportar informe de obra menor en la rampa y aplicar el tipo espec&iacute;fico <em>Art. 381.b</em> al kiosko (m&aacute;ximo 80.000 EUR en lugar de 150.000 EUR).</li>
      <li><strong>Provisi&oacute;n de fondos y derrama:</strong> Aprobar la provisi&oacute;n calculada arriba (con reducciones acumuladas del <em>Art. 400.8 LSENPC</em>) para evitar recargos y apremio.</li>
    </ol>
  </section>

  <section class="panel">
    <details>
      <summary>3. Recordatorio sobre la Orden de Ejecuci&oacute;n del Alcalde (Pregunta 1)</summary>
      <div id="q1Board"></div>
    </details>
  </section>

  <footer>
    Calculadora generada a partir de <code>tarea5_results.json</code> | Normativa: Ley 4/2017 LSENPC, Decreto 182/2018 RIPLUC, RDL 7/2015, Ley 49/1960 LPH.<br>
    Asistencia computacional y redacci&oacute;n t&eacute;cnica: <strong>Google DeepMind (Antigravity / Gemini)</strong>.
  </footer>
</div>

<script>
const EMBEDDED_DATA = __EMBEDDED_JSON__;

const BOARD_COPY = {
  reparacion_saneamiento: {
    title: "1. Reparacion de saneamiento y tanquilla interior",
    permit: "Exenta de licencia y comunicacion (amparada por la orden del Alcalde, Art. 331.4 LSENPC)",
    junta: "Obra obligatoria sin acuerdo previo (Art. 10.1.a LPH). La Junta solo aprueba la derrama (Art. 10.2.a LPH).",
    action: "Solicitar el ARCHIVO de esta imputacion por estar ordenada por el propio Ayuntamiento y pedir ampliacion de plazo si los 5 dias son insuficientes."
  },
  pintado_pasillos: {
    title: "2a. Pintado de pasillos interiores",
    permit: "Exenta como sustitucion de acabados interiores en edificio no protegido (Art. 333.1.c LSENPC)",
    junta: "Requerira ratificacion en Junta por no ser obra urgente ni ordenada (Art. 17 LPH).",
    action: "Solicitar el ARCHIVO (acabado interior exento); subsidiariamente, seria falta leve minima (nunca grave)."
  },
  pintado_fachada_trasera: {
    title: "2b. Pintado de fachada trasera",
    permit: "Requeriria comunicacion previa por ser obra exterior menor sin alterar fachada general (Art. 332.1.b LSENPC)",
    junta: "Requerira ratificacion de la Junta (Art. 17 LPH).",
    action: "Alegar recalificacion a INFRACCION LEVE (Art. 372.3.a in fine / 373.a: 60 a 6.000 EUR) y solicitar comunicacion previa o legalizacion."
  },
  modificacion_rampa: {
    title: "3. Modificacion parcial de rampa de acceso al garaje",
    permit: "Comunicacion previa (Art. 332.1.a) o licencia si afecta a rasante/via publica o estructura (Art. 330.1)",
    junta: "Requerira acuerdo de Junta (Art. 17 LPH).",
    action: "Encargar informe tecnico: si solo fue reperfilado superficial sin tocar estructura ni seguridad CTE, exigir calificacion LEVE; si afecta estructura/CTE, sera GRAVE."
  },
  kiosko_retranqueo: {
    title: "4. Nuevo kiosko de madera en zona de retranqueo trasera",
    permit: "Requeriria licencia urbanistica (Art. 330.1.c/d LSENPC), pero es ILEGALIZABLE por invadir retranqueo",
    junta: "Requerira acuerdo de Junta (Art. 17 LPH), inviable urbanisticamente.",
    action: "Desmontar y retirar el kiosko ANTES de la firmeza de la sancion (baja la multa al 25% por Art. 400.2) y exigir aplicacion del tipo especifico Art. 381.b (3.000-80.000 EUR)."
  }
};

const CAL_BADGE = {
  atipica_exenta: "Sin multa (Exenta)",
  leve: "Infraccion LEVE",
  grave_especifica: "Infraccion GRAVE especifica (Art. 381.b)",
  grave_general: "Infraccion GRAVE general (Art. 373.b)"
};

let currentData = EMBEDDED_DATA;
let rampWorld = "leve";

function eur(n) {
  return Number(n).toLocaleString("es-ES") + " EUR";
}

function getWorld(work) {
  if (work.id === "modificacion_rampa") {
    return work.worlds.find(w => w.calificacion === rampWorld) || work.worlds[0];
  }
  return work.worlds[0];
}

function getReduction() {
  const stageEl = document.querySelector('input[name="bStage"]:checked');
  const stage = stageEl ? parseFloat(stageEl.value) : 1.0;
  let pct = 0;
  if (document.getElementById("bRecon").checked) pct += 0.20;
  if (document.getElementById("bPago").checked) pct += 0.20;
  if (document.getElementById("bComp").checked) pct += 0.40;
  return { stage, pct, factor: stage * (1 - pct) };
}

function renderBoard() {
  const red = getReduction();
  const units = Math.max(1, parseInt(document.getElementById("unitsInput").value || "12", 10));

  let sumMin = 0, sumMax = 0, halfMin = 0, halfMax = 0;
  currentData.works.forEach(work => {
    const w = getWorld(work);
    sumMin += w.escala_min_eur;
    sumMax += w.escala_max_eur;
    halfMin += w.mitad_inf_min_eur;
    halfMax += w.mitad_inf_max_eur;
  });

  const muniMin = 4 * 6001;
  const muniMax = 4 * 150000;
  const provMin = Math.round(halfMin * red.factor);
  const provMax = Math.round(halfMax * red.factor);
  const provMid = Math.round((provMin + provMax) / 2);
  const perUnitMin = Math.round(provMin / units);
  const perUnitMax = Math.round(provMax / units);
  const perUnitMid = Math.round(provMid / units);

  document.getElementById("factorSummary").textContent =
    "Factor neto aplicable: " + (red.factor * 100).toFixed(1) + "% (" +
    Math.round(red.stage * 100) + "% x " + Math.round((1 - red.pct) * 100) + "%)";

  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">Reclamacion municipal inicial</div>
      <div class="kpi-val" style="color:#991b1b;">${eur(muniMin)} - ${eur(muniMax)}</div>
      <div class="kpi-note">4 faltas graves por el tipo general (Art. 373.b)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Escala legal depurada</div>
      <div class="kpi-val" style="color:#1e40af;">${eur(sumMin)} - ${eur(sumMax)}</div>
      <div class="kpi-note">Rampa: ${rampWorld === "leve" ? "Obra menor (Leve)" : "Obra mayor (Grave)"}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Prevision habitual (Art. 398.2)</div>
      <div class="kpi-val">${eur(halfMin)} - ${eur(halfMax)}</div>
      <div class="kpi-note">Mitad inferior (sin agravantes ni atenuantes)</div>
    </div>
    <div class="kpi" style="border-color:#10b981; background:#f0fdf4;">
      <div class="kpi-label" style="color:#065f46;">Provision con Art. 400 / Derrama (${units} viv.)</div>
      <div class="kpi-val" style="color:#065f46;">${eur(provMin)} - ${eur(provMax)}</div>
      <div class="kpi-note" style="color:#065f46;"><strong>Derrama aprox.: ${eur(perUnitMin)} - ${eur(perUnitMax)} / viv.</strong> (media ${eur(perUnitMid)})</div>
    </div>
  `;

  const list = document.getElementById("worksList");
  list.innerHTML = "";
  currentData.works.forEach(work => {
    const w = getWorld(work);
    const copy = BOARD_COPY[work.id] || { title: work.id, permit: "", junta: "", action: "" };
    const rLow = Math.round(w.mitad_inf_min_eur * red.factor);
    const rHigh = Math.round(w.mitad_inf_max_eur * red.factor);

    const card = document.createElement("div");
    card.className = "work-card";
    card.innerHTML = `
      <div class="work-top">
        <div>
          <div class="work-name">${copy.title}</div>
          <div class="work-sub">${copy.permit}</div>
        </div>
        <div class="badges">
          <span class="badge b-${w.calificacion}">${CAL_BADGE[w.calificacion] || w.calificacion}</span>
        </div>
      </div>
      <div class="cols-3">
        <div class="info-cell">
          <strong>Acuerdo de Junta (LPH)</strong>
          <div>${copy.junta}</div>
        </div>
        <div class="info-cell">
          <strong>Escala legal y mitad inferior</strong>
          <div>Escala: <strong>${eur(w.escala_min_eur)} - ${eur(w.escala_max_eur)}</strong></div>
          <div>Mitad inf. (Art. 398.2): <strong>${eur(w.mitad_inf_min_eur)} - ${eur(w.mitad_inf_max_eur)}</strong></div>
        </div>
        <div class="info-cell">
          <strong>Provision estimada (Art. 400)</strong>
          <div style="font-size:0.98rem; font-weight:800; color:#065f46;">${eur(rLow)} - ${eur(rHigh)}</div>
          <div>Por vivienda (${units}): ${eur(Math.round(rLow/units))} - ${eur(Math.round(rHigh/units))}</div>
        </div>
      </div>
      <div class="err-note"><strong>Por que yerra el Ayuntamiento:</strong> ${work.error_ayuntamiento}</div>
      <div class="action-box"><strong>Decision recomendada para la Junta:</strong> ${copy.action}</div>
    `;
    list.appendChild(card);
  });

  const q1 = currentData.q1_orden_ejecucion;
  document.getElementById("q1Board").innerHTML = `
    <p style="font-size:0.88rem; margin:8px 0;"><strong>Obligatoriedad:</strong> ${q1.obligatoriedad}</p>
    <ul class="q1-list">
      ${q1.consecuencias_incumplimiento.map(c => `<li><strong>${c.tipo}:</strong> ${c.descripcion} <em>(${c.articulo})</em></li>`).join("")}
    </ul>
  `;
}

document.getElementById("rampToggle").addEventListener("click", ev => {
  const btn = ev.target.closest("button[data-ramp]");
  if (!btn) return;
  rampWorld = btn.dataset.ramp;
  document.querySelectorAll("#rampToggle .btn").forEach(b => b.classList.toggle("active", b === btn));
  renderBoard();
});

document.querySelectorAll(".preset-bar .btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".preset-bar .btn").forEach(b => b.classList.toggle("active", b === btn));
    const p = btn.dataset.preset;
    if (p === "recommended") {
      document.querySelector('input[name="bStage"][value="0.25"]').checked = true;
      document.getElementById("bRecon").checked = true;
      document.getElementById("bPago").checked = true;
      document.getElementById("bComp").checked = false;
    } else if (p === "defend_only") {
      document.querySelector('input[name="bStage"][value="1.0"]').checked = true;
      document.getElementById("bRecon").checked = false;
      document.getElementById("bPago").checked = false;
      document.getElementById("bComp").checked = false;
    } else if (p === "commit_2m") {
      document.querySelector('input[name="bStage"][value="1.0"]').checked = true;
      document.getElementById("bRecon").checked = true;
      document.getElementById("bPago").checked = true;
      document.getElementById("bComp").checked = true;
    }
    renderBoard();
  });
});

document.getElementById("unitsInput").addEventListener("input", renderBoard);
document.querySelectorAll('input[name="bStage"], #bRecon, #bPago, #bComp')
  .forEach(el => el.addEventListener("change", renderBoard));

if (location.protocol.startsWith("http")) {
  fetch("../tarea5_results.json")
    .then(r => (r.ok ? r.json() : null))
    .then(j => {
      if (j && j.works) {
        currentData = j;
        renderBoard();
      }
    })
    .catch(() => {});
}

renderBoard();
</script>
</body>
</html>
"""
    board_html = board_html.replace("__EMBEDDED_JSON__", embedded_json)
    BOARD_HTML_OUT.write_text(board_html, encoding="utf-8")


# %% [4] Viewer 2: Obsidian Canvas proof graph (.canvas)
def generate_obsidian_canvas(data):
    nodes = []
    edges = []

    def add_node(nid, x, y, w, h, text, color=None):
        n = {"id": nid, "type": "text", "x": x, "y": y, "width": w, "height": h, "text": text}
        if color:
            n["color"] = color
        nodes.append(n)

    def add_edge(eid, from_id, to_id, label="", from_side="right", to_side="left"):
        e = {
            "id": eid,
            "fromNode": from_id,
            "fromSide": from_side,
            "toNode": to_id,
            "toSide": to_side,
        }
        if label:
            e["label"] = label
        edges.append(e)

    add_node(
        "case_root",
        x=0,
        y=340,
        w=300,
        h=170,
        color="5",
        text=(
            "## Tarea 5 - s(CASP) Canarias\n"
            "Origen: `tarea5_results.json`\n\n"
            "- Ley 4/2017 LSENPC\n"
            "- Decreto 182/2018 RIPLUC\n"
            "- Ley 49/1960 LPH"
        ),
    )

    cal_color = {
        "atipica_exenta": "4",
        "leve": "3",
        "grave_especifica": "1",
        "grave_general": "6",
    }

    y_cursor = 0
    edge_idx = 1
    for work in data["works"]:
        wid = work["id"]
        work_node_id = f"work_{wid}"
        w_title = WORK_TITLES.get(wid, wid)
        permit_t = PERMIT_LABELS.get(work["titulo_habilitante"]["tipo"], work["titulo_habilitante"]["tipo"])
        permit_a = PERMIT_ART_LABELS.get(work["titulo_habilitante"]["articulo"], work["titulo_habilitante"]["articulo"])

        n_worlds = len(work["worlds"])
        work_h = 150
        block_h = max(210, n_worlds * 230)
        work_y = y_cursor + (block_h - work_h) // 2

        w_color = "6" if n_worlds > 1 else cal_color.get(work["worlds"][0]["calificacion"], "5")
        add_node(
            work_node_id,
            x=380,
            y=work_y,
            w=320,
            h=work_h,
            color=w_color,
            text=(
                f"### {w_title}\n"
                f"- **Titulo:** {permit_t} ({permit_a})\n"
                f"- **Junta:** `{work['junta']['requerimiento']}`"
            ),
        )
        add_edge(f"e_{edge_idx}", "case_root", work_node_id, label="actuacion")
        edge_idx += 1

        wy = y_cursor
        for world in work["worlds"]:
            wnid = f"world_{wid}_{world['world_index']}"
            cal = world["calificacion"]
            c_lab = CAL_LABELS.get(cal, cal)
            f_lab = FUND_LABELS.get(world["fundamento"], world["fundamento"])
            add_node(
                wnid,
                x=780,
                y=wy,
                w=320,
                h=160,
                color=cal_color.get(cal, "5"),
                text=(
                    f"### {c_lab}\n"
                    f"- **Escala:** {fmt_eur(world['escala_min_eur'])} - {fmt_eur(world['escala_max_eur'])} EUR\n"
                    f"- **Mitad inf. (398.2):** {fmt_eur(world['mitad_inf_min_eur'])} - {fmt_eur(world['mitad_inf_max_eur'])} EUR\n"
                    f"- **Base:** {f_lab}"
                ),
            )
            e_lbl = "mundo A/B" if n_worlds > 1 else "resultado"
            add_edge(f"e_{edge_idx}", work_node_id, wnid, label=e_lbl)
            edge_idx += 1

            # Emit top-level proof premises from proof_tree
            pt_children = world["proof_tree"].get("children", [])
            py = wy
            for idx, ch in enumerate(pt_children):
                pnid = f"prem_{wid}_{world['world_index']}_{idx}"
                kind = ch.get("kind", "node")
                p_color = {"fact": "4", "rule": "5", "negation": "3", "assumption": "6"}.get(kind, "5")
                sub_labels = [sub.get("label", "") for sub in ch.get("children", [])]
                sub_txt = "\n".join(f"  - `{s}`" for s in sub_labels)
                body = f"**[{kind}]** `{ch.get('label', '')}`"
                if sub_txt:
                    body += "\n" + sub_txt
                add_node(pnid, x=1180, y=py, w=380, h=85 if not sub_txt else 115, color=p_color, text=body)
                add_edge(f"e_{edge_idx}", wnid, pnid, label="porque")
                edge_idx += 1
                py += 105 if not sub_txt else 135

            wy += max(210, (len(pt_children) * 115))

        y_cursor = max(y_cursor + block_h, wy) + 50

    canvas_obj = {"nodes": nodes, "edges": edges}
    with CANVAS_OUT.open("w", encoding="utf-8") as fh:
        json.dump(canvas_obj, fh, indent=2, ensure_ascii=True)


# %% [5] Viewer 3: PDF-apt vector SVG + vector PDF + in-memory RapidOCR check
def compact_proof_label(label):
    if label.startswith("calificacion_y_multa("):
        parts = label.split(",")
        if len(parts) >= 7:
            return f"calif({parts[1]}, {parts[2]}-{parts[3]} EUR)"
    replacements = [
        ("exenta_titulo_urbanistico(reparacion_saneamiento,art_331_4_orden_ejecucion)", "exenta_titulo(saneamiento, Art. 331.4)"),
        ("bajo_orden_ejecucion(reparacion_saneamiento)", "bajo_orden_ejecucion(saneamiento)"),
        ("tipo_especifico_art_381_b(kiosko_retranqueo)", "tipo_especifico Art. 381.b (kiosko)"),
        ("incumple_retranqueo(kiosko_retranqueo)", "incumple_retranqueo(kiosko)"),
        ("no_legalizable(kiosko_retranqueo)", "no_legalizable(kiosko)"),
        ("not exenta_titulo_urbanistico(kiosko_retranqueo,_)", "not exenta_titulo(kiosko)"),
        ("obra_mayor(modificacion_rampa)", "obra_mayor(rampa)"),
        ("obra_menor(modificacion_rampa)", "obra_menor(rampa)"),
        ("not obra_menor(modificacion_rampa)", "not obra_menor(rampa)"),
        ("not obra_mayor(modificacion_rampa)", "not obra_mayor(rampa)"),
        ("assume obra_mayor(modificacion_rampa)", "chs: assume obra_mayor(rampa)"),
        ("assume obra_menor(modificacion_rampa)", "chs: assume obra_menor(rampa)"),
        ("not tipo_especifico_art_381_b(modificacion_rampa)", "not tipo_especifico_381.b(rampa)"),
        ("not incumple_retranqueo(modificacion_rampa)", "not incumple_retranqueo(rampa)"),
        ("not exenta_titulo_urbanistico(modificacion_rampa,_)", "not exenta_titulo(rampa)"),
    ]
    out = label
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def flatten_tree_lines(node, depth=0):
    items = [(depth, node.get("kind", "node"), compact_proof_label(node.get("label", "")))]
    for ch in node.get("children", []):
        items.extend(flatten_tree_lines(ch, depth + 1))
    return items


def render_tree_panel_svg(lines, x0, y0, panel_w, row_step=30, box_h=24):
    svg = []
    kind_styles = {
        "rule": ("#EFF6FF", "#2563EB", "#1E3A8A", "REGLA"),
        "fact": ("#ECFDF5", "#059669", "#065F46", "HECHO"),
        "negation": ("#FFFBEB", "#D97706", "#92400E", "NOT"),
        "assumption": ("#F5F3FF", "#7C3AED", "#5B21B6", "CHS"),
        "node": ("#F8FAFC", "#64748B", "#334155", "NODO"),
    }
    for idx, (depth, kind, text) in enumerate(lines):
        fc, ec, tc, tag = kind_styles.get(kind, kind_styles["node"])
        indent = depth * 18
        bx = x0 + indent
        bw = panel_w - indent
        by = y0 + idx * row_step
        if depth > 0:
            px = x0 + (depth - 1) * 18 + 8
            cy = by + box_h / 2
            svg.append(
                f'<path d="M {px} {by - (row_step - box_h)} L {px} {cy} L {bx} {cy}" '
                f'fill="none" stroke="#94A3B8" stroke-width="1.2"/>'
            )
        svg.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{box_h}" rx="5" '
            f'fill="{fc}" stroke="{ec}" stroke-width="1.2"/>'
        )
        svg.append(
            f'<text x="{bx + 7}" y="{by + 16}" font-size="9.4" font-weight="700" fill="{ec}">[{tag}]</text>'
        )
        svg.append(
            f'<text x="{bx + 59}" y="{by + 16}" font-size="9.8" fill="{tc}">{html.escape(text)}</text>'
        )
    return "\n".join(svg)


def generate_pdf_svg_and_pdf(data):
    W = 900
    rows = []
    for work in data["works"]:
        for world in work["worlds"]:
            rows.append((work, world))

    cal_styles = {
        "atipica_exenta": ("#ECFDF5", "#059669", "#065F46", "#10B981"),
        "leve": ("#FFFBEB", "#D97706", "#92400E", "#F59E0B"),
        "grave_especifica": ("#FEF2F2", "#DC2626", "#991B1B", "#EF4444"),
        "grave_general": ("#F5F3FF", "#7C3AED", "#5B21B6", "#8B5CF6"),
    }

    bar_x0 = 516
    bar_w = 196
    scale_max = 150000.0
    row_y0 = 158
    row_step = 70
    sec_a_end_y = row_y0 + len(rows) * row_step

    # Pre-flatten trees for Section B dynamic height calculation
    kiosko_work = next(w for w in data["works"] if w["id"] == "kiosko_retranqueo")
    sane_work = next(w for w in data["works"] if w["id"] == "reparacion_saneamiento")
    rampa_work = next(w for w in data["works"] if w["id"] == "modificacion_rampa")
    r_w_mayor = next(w for w in rampa_work["worlds"] if w["calificacion"] == "grave_general")
    r_w_menor = next(w for w in rampa_work["worlds"] if w["calificacion"] == "leve")

    k_lines = flatten_tree_lines(kiosko_work["worlds"][0]["proof_tree"])
    s_lines = flatten_tree_lines(sane_work["worlds"][0]["proof_tree"])
    r_mayor_lines = flatten_tree_lines(r_w_mayor["proof_tree"])
    r_menor_lines = flatten_tree_lines(r_w_menor["proof_tree"])

    tree_step = 30
    sec_b_title_y = sec_a_end_y + 24
    sec_b_y = sec_b_title_y + 12

    y_left_1 = sec_b_y + 42
    y_left_2_title = y_left_1 + len(k_lines) * tree_step + 22
    y_left_2 = y_left_2_title + 12
    left_end_y = y_left_2 + len(s_lines) * tree_step + 14

    y_right_1_title = sec_b_y + 42
    y_right_1 = y_right_1_title + 12
    y_right_2_title = y_right_1 + len(r_mayor_lines) * tree_step + 22
    y_right_2 = y_right_2_title + 12
    right_end_y = y_right_2 + len(r_menor_lines) * tree_step + 14

    panel_h = max(left_end_y, right_end_y) - sec_b_y
    footer_y = sec_b_y + panel_h + 14
    H = footer_y + 48 + 18

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'style="max-width:100%; height:auto; background:#FFFFFF; font-family: Arial, Helvetica, sans-serif;">',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>',
        # Header
        '<rect x="28" y="18" width="844" height="62" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>',
        '<text x="44" y="43" font-size="17" font-weight="700" fill="#0F172A">'
        'Tarea 5: Calificacion Urbanistica y Regimen Sancionador (Canarias)</text>',
        '<text x="44" y="65" font-size="11.2" fill="#475569">'
        'Ley 4/2017 LSENPC | Decreto 182/2018 RIPLUC | RDL 7/2015 | Ley 49/1960 LPH  [Fuente: s(CASP) JSON]</text>',
        # Section A Title + compact bar legend
        '<text x="32" y="102" font-size="13" font-weight="700" fill="#0F172A">'
        'A. Diagnostico por Actuacion y Comparativa de Multas (Ayuntamiento vs. LSENPC)</text>',
        '<text x="32" y="118" font-size="9.8" fill="#64748B">'
        'Barras alineadas en 0 EUR: rojo discontinuo = Ayuntamiento (hasta 150k EUR) | relleno oscuro = mitad inf. (Art. 398.2) | relleno claro = tope LSENPC</text>',
        # Table Header
        '<rect x="28" y="126" width="844" height="26" rx="4" fill="#E2E8F0"/>',
        '<text x="40" y="143" font-size="10.8" font-weight="700" fill="#1E293B">Actuacion y Titulo Habilitante</text>',
        '<text x="292" y="143" font-size="10.8" font-weight="700" fill="#1E293B">Calificacion y Precepto</text>',
    ]

    # Axis ticks along the bar header (0, 50k, 100k, 150k)
    for tick_val, tick_lbl in [(0, "0"), (50000, "50k"), (100000, "100k"), (150000, "150k")]:
        tx = bar_x0 + (tick_val / scale_max) * bar_w
        anchor = "start" if tick_val == 0 else ("end" if tick_val == 150000 else "middle")
        parts.append(f'<text x="{tx:.1f}" y="143" text-anchor="{anchor}" font-size="9.8" font-weight="700" fill="#1E293B">{tick_lbl}</text>')
    parts.append('<text x="724" y="143" font-size="10.8" font-weight="700" fill="#1E293B">Escala (EUR)</text>')

    for idx, (work, world) in enumerate(rows):
        ry = row_y0 + idx * row_step
        row_bg = "#FFFFFF" if idx % 2 == 0 else "#F8FAFC"
        parts.append(
            f'<rect x="28" y="{ry}" width="844" height="64" rx="5" fill="{row_bg}" stroke="#E2E8F0" stroke-width="1"/>'
        )

        # Vertical gridlines for shared 0..150k axis
        for tick_val in (0, 50000, 100000, 150000):
            gx = bar_x0 + (tick_val / scale_max) * bar_w
            parts.append(f'<line x1="{gx:.1f}" y1="{ry + 6}" x2="{gx:.1f}" y2="{ry + 58}" stroke="#E2E8F0" stroke-width="0.9"/>')

        wid = work["id"]
        w_title = SHORT_TITLES.get(wid, wid)
        if wid == "modificacion_rampa":
            tag = " (Mundo A: menor)" if world["calificacion"] == "leve" else " (Mundo B: mayor)"
            w_title = w_title + tag

        p_lab = PERMIT_LABELS.get(work["titulo_habilitante"]["tipo"], work["titulo_habilitante"]["tipo"])
        p_art = PERMIT_ART_LABELS.get(work["titulo_habilitante"]["articulo"], work["titulo_habilitante"]["articulo"])

        parts.append(f'<text x="40" y="{ry + 24}" font-size="11.5" font-weight="700" fill="#0F172A">{html.escape(w_title)}</text>')
        parts.append(f'<text x="40" y="{ry + 44}" font-size="10" fill="#475569">{html.escape(p_lab)} ({html.escape(p_art)})</text>')

        cal = world["calificacion"]
        fc, ec, tc, bar_fill = cal_styles.get(cal, cal_styles["leve"])
        c_lab = CAL_LABELS.get(cal, cal)
        f_lab = FUND_LABELS.get(world["fundamento"], world["fundamento"])

        parts.append(f'<rect x="292" y="{ry + 10}" width="150" height="21" rx="4" fill="{fc}" stroke="{ec}" stroke-width="1.2"/>')
        parts.append(f'<text x="300" y="{ry + 24}" font-size="10" font-weight="700" fill="{tc}">{html.escape(c_lab)}</text>')
        parts.append(f'<text x="292" y="{ry + 47}" font-size="10" fill="#334155">{html.escape(f_lab)}</text>')

        # Erroneous Town Hall bar: flush left at bar_x0 (0 -> 150k)
        parts.append(f'<rect x="{bar_x0}" y="{ry + 12}" width="{bar_w}" height="14" rx="2" fill="#F1F5F9"/>')
        parts.append(
            f'<rect x="{bar_x0}" y="{ry + 12}" width="{bar_w}" height="14" rx="2" '
            f'fill="none" stroke="#DC2626" stroke-width="1.2" stroke-dasharray="4,2"/>'
        )

        # Correct LSENPC bar + Art. 398.2 lower-half solid bar: ALSO flush left at bar_x0
        smin = world["escala_min_eur"]
        smax = world["escala_max_eur"]
        hmax = world["mitad_inf_max_eur"]
        parts.append(f'<rect x="{bar_x0}" y="{ry + 34}" width="{bar_w}" height="14" rx="2" fill="#F1F5F9"/>')
        if smax > 0:
            cw = max(5.0, (smax / scale_max) * bar_w)
            hw = max(3.0, (hmax / scale_max) * bar_w)
            parts.append(f'<rect x="{bar_x0}" y="{ry + 34}" width="{cw:.1f}" height="14" rx="2" fill="{fc}" stroke="{ec}" stroke-width="1"/>')
            parts.append(f'<rect x="{bar_x0}" y="{ry + 34}" width="{hw:.1f}" height="14" rx="2" fill="{bar_fill}"/>')
        else:
            parts.append(f'<rect x="{bar_x0}" y="{ry + 34}" width="4" height="14" rx="2" fill="#10B981"/>')

        if smax == 0:
            rng_txt = "Correcta: 0 EUR"
            inf_txt = "Exenta de sancion"
        else:
            rng_txt = f"Escala: {fmt_eur(smin)} - {fmt_eur(smax)} EUR"
            inf_txt = f"Mitad inf: {fmt_eur(smin)} - {fmt_eur(hmax)}"
        parts.append(f'<text x="724" y="{ry + 24}" font-size="10.2" font-weight="700" fill="#0F172A">{rng_txt}</text>')
        parts.append(f'<text x="724" y="{ry + 45}" font-size="9.8" fill="#475569">{inf_txt}</text>')

    # Section B: Proof Trees
    parts.append(
        f'<text x="32" y="{sec_b_title_y}" font-size="13" font-weight="700" fill="#0F172A">'
        f'B. Arboles de Justificacion s(CASP) (Derivados Directamente del JSON)</text>'
    )

    # Left panel: Kiosko + Saneamiento
    parts.append(f'<rect x="28" y="{sec_b_y}" width="414" height="{panel_h}" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>')
    parts.append(f'<text x="44" y="{sec_b_y + 24}" font-size="12" font-weight="700" fill="#991B1B">1. Kiosko en Retranqueo (Lex Specialis Art. 381.b)</text>')
    parts.append(render_tree_panel_svg(k_lines, 42, y_left_1, 386, row_step=tree_step))
    parts.append(f'<text x="44" y="{y_left_2_title}" font-size="11.5" font-weight="700" fill="#065F46">2. Saneamiento Interior (Exencion Art. 331.4)</text>')
    parts.append(render_tree_panel_svg(s_lines, 42, y_left_2, 386, row_step=tree_step))

    # Right panel: Rampa Dual Worlds
    parts.append(f'<rect x="458" y="{sec_b_y}" width="414" height="{panel_h}" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>')
    parts.append(f'<text x="474" y="{sec_b_y + 24}" font-size="12" font-weight="700" fill="#5B21B6">3. Rampa de Garaje (Bifurcacion Dual s(CASP))</text>')
    parts.append(f'<text x="474" y="{y_right_1_title}" font-size="10.5" font-weight="700" fill="#5B21B6">Mundo B: Obra Mayor (Art. 373.b)</text>')
    parts.append(render_tree_panel_svg(r_mayor_lines, 472, y_right_1, 386, row_step=tree_step))
    parts.append(f'<text x="474" y="{y_right_2_title}" font-size="10.5" font-weight="700" fill="#92400E">Mundo A: Obra Menor (Art. 373.a)</text>')
    parts.append(render_tree_panel_svg(r_menor_lines, 472, y_right_2, 386, row_step=tree_step))

    # Footer / Legend
    parts.append(f'<rect x="28" y="{footer_y}" width="844" height="48" rx="6" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>')
    legend_chips = [
        (44, "REGLA", "#EFF6FF", "#2563EB", "#1E3A8A", "Regla legal"),
        (185, "HECHO", "#ECFDF5", "#059669", "#065F46", "Hecho probado"),
        (345, "NOT", "#FFFBEB", "#D97706", "#92400E", "Negacion (not)"),
        (505, "CHS", "#F5F3FF", "#7C3AED", "#5B21B6", "Supuesto dual (chs)"),
    ]
    for lx, tag, fc, ec, tc, desc in legend_chips:
        parts.append(f'<rect x="{lx}" y="{footer_y + 12}" width="46" height="22" rx="4" fill="{fc}" stroke="{ec}" stroke-width="1.1"/>')
        parts.append(f'<text x="{lx + 7}" y="{footer_y + 27}" font-size="9.5" font-weight="700" fill="{ec}">{tag}</text>')
        parts.append(f'<text x="{lx + 54}" y="{footer_y + 27}" font-size="10.2" fill="#334155">{desc}</text>')
    parts.append(f'<text x="688" y="{footer_y + 27}" font-size="9.5" fill="#64748B">Generado desde tarea5_results.json</text>')
    parts.append("</svg>")

    svg_text = "\n".join(parts)
    SVG_OUT.write_text(svg_text, encoding="utf-8")

    # Direct vector PDF conversion (no PNG intermediate on disk)
    svg_doc = pymupdf.open(stream=svg_text.encode("utf-8"), filetype="svg")
    pdf_bytes = svg_doc.convert_to_pdf()
    PDF_OUT.write_bytes(pdf_bytes)
    return svg_text


# %% [6] Mandatory in-memory RapidOCR text-collision verification (zero PNGs written)
def box_iou(b1, b2):
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    area1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
    area2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
    return inter / max(1e-6, area1 + area2 - inter)


def verify_svg_with_rapidocr(svg_text):
    svg_doc = pymupdf.open(stream=svg_text.encode("utf-8"), filetype="svg")
    pix = svg_doc[0].get_pixmap(dpi=180, alpha=False)
    img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)

    ocr = RapidOCR()
    res, _ = ocr(img_np)
    if not res:
        raise RuntimeError("RapidOCR returned no text detections.")

    boxes = []
    texts = []
    for item in res:
        quad, txt, conf = item
        xs = [p[0] for p in quad]
        ys = [p[1] for p in quad]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
        texts.append((txt, float(conf)))

    full_text = " ".join(t for t, _ in texts)
    required = ["LSENPC", "331.4", "333.1.c", "381.b", "373.a", "373.b", "3.000", "80.000", "6.000", "150.000", "41.500", "3.030", "Mundo A", "Mundo B"]
    missing = [tok for tok in required if tok not in full_text]
    if missing:
        raise RuntimeError(f"RapidOCR missed expected labels: {missing}")

    merged_collisions = [t for t, _ in texts if ("Mundo A" in t and "exenta_titulo" in t)]
    if merged_collisions:
        raise RuntimeError(f"RapidOCR detected merged colliding text line: {merged_collisions}")

    overlaps = []
    max_iou = 0.0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            iou = box_iou(boxes[i], boxes[j])
            if iou > max_iou:
                max_iou = iou
            if iou > 0.05:
                overlaps.append((texts[i][0], texts[j][0], round(iou, 3)))

    avg_conf = sum(c for _, c in texts) / len(texts)
    print(f"[RapidOCR] Detections: {len(texts)} | Avg conf: {avg_conf:.3f} | Max IoU: {max_iou:.4f}")
    if overlaps:
        raise RuntimeError(f"RapidOCR detected overlapping text boxes: {overlaps}")


# %% [7] Entry point
def main():
    data = load_results()
    generate_interactive_html(data)
    generate_board_presentation_html(data)
    generate_obsidian_canvas(data)
    svg_text = generate_pdf_svg_and_pdf(data)
    verify_svg_with_rapidocr(svg_text)
    print(f"[OK] Interactive HTML : {HTML_OUT}")
    print(f"[OK] Board HTML       : {BOARD_HTML_OUT}")
    print(f"[OK] Obsidian Canvas  : {CANVAS_OUT}")
    print(f"[OK] Vector SVG (PDF) : {SVG_OUT}")
    print(f"[OK] Vector PDF       : {PDF_OUT}")


if __name__ == "__main__":
    main()
