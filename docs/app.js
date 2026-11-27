/* Dashboard: reads data.json (metrics) and summary.json (AI summary) and renders everything. */
const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const int = new Intl.NumberFormat("pt-BR");
const pct = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });

function short(v) {
  if (Math.abs(v) >= 1e6) return "R$ " + (v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " mi";
  if (Math.abs(v) >= 1e3) return "R$ " + (v / 1e3).toLocaleString("pt-BR", { maximumFractionDigits: 0 }) + " mil";
  return brl.format(v);
}
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const el = (tag, attrs = {}, text) => {
  const n = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => n.setAttribute(k, v));
  if (text !== undefined) n.textContent = text;
  return n;
};

async function loadJSON(path) {
  try {
    const r = await fetch(path, { cache: "no-store" });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

function renderKpis(k, refDate) {
  document.getElementById("lede-total").textContent = int.format(k.total_ativos);
  document.getElementById("lede-date").textContent = new Date(refDate + "T12:00:00").toLocaleDateString("pt-BR");
  const cards = [
    ["Ativos em uso", int.format(k.ativos_em_uso), `${int.format(k.em_manutencao)} em manutenção`],
    ["Valor de aquisição", short(k.valor_aquisicao_total), "ativos em uso"],
    ["Valor contábil", short(k.valor_contabil_total), "após depreciação"],
    ["Depreciado", pct.format(k.pct_depreciado), "do valor de aquisição"],
    ["100% depreciados", int.format(k.totalmente_depreciados_em_uso), "ainda em uso"],
    ["Baixas em " + refDate.slice(0, 4), int.format(k.baixas_ano_corrente), "ativos baixados no ano"],
  ];
  const box = document.getElementById("kpis");
  cards.forEach(([label, value, note]) => {
    const c = el("div", { class: "kpi" });
    c.append(el("div", { class: "label" }, label), el("div", { class: "value" }, value), el("div", { class: "note" }, note));
    box.append(c);
  });
}

let summary = null;
function renderSummary(lang) {
  const body = document.getElementById("ai-body");
  body.replaceChildren();
  if (!summary) {
    body.append(el("p", { class: "muted" }, "O resumo por IA ainda não foi gerado. Rode `python run.py` com GEMINI_API_KEY no .env."));
    return;
  }
  body.append(el("p", {}, lang === "en" ? summary.summary_en : summary.resumo_pt));
  if (lang === "pt") {
    [["Principais achados", summary.achados], ["Recomendações", summary.recomendacoes]].forEach(([title, items]) => {
      body.append(el("h3", {}, title));
      const ul = el("ul");
      items.forEach((t) => ul.append(el("li", {}, t)));
      body.append(ul);
    });
  }
  const meta = el("p", { class: "ai-badge" }, `Modelo: ${summary.model} · gerado em ${new Date(summary.generated_at).toLocaleDateString("pt-BR")}`);
  body.append(meta);
}

function baseOptions(extra = {}) {
  const text = css("--text-2"), grid = css("--grid");
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: {
      legend: { display: false, labels: { color: text, boxWidth: 12, boxHeight: 12, useBorderRadius: true, borderRadius: 3 } },
      tooltip: { backgroundColor: css("--surface"), titleColor: css("--text"), bodyColor: text, borderColor: css("--line"), borderWidth: 1, padding: 10 },
    },
    scales: {
      x: { grid: { display: false }, ticks: { color: text }, border: { color: css("--line") } },
      y: { grid: { color: grid }, ticks: { color: text }, border: { display: false } },
    },
    ...extra,
  };
}

function renderCharts(m) {
  Chart.defaults.font.family = '"IBM Plex Sans", system-ui, sans-serif';
  const surface = css("--surface");
  const bar = { borderRadius: 4, borderSkipped: "start", maxBarThickness: 28 };

  // 1. Book value by sector (horizontal, single series)
  const setor = m.por_setor;
  new Chart(document.getElementById("c-setor"), {
    type: "bar",
    data: { labels: setor.map((d) => d.setor), datasets: [{ label: "Valor contábil", data: setor.map((d) => d.valor_contabil), backgroundColor: css("--s1"), ...bar }] },
    options: baseOptions({
      indexAxis: "y",
      plugins: { ...baseOptions().plugins, tooltip: { ...baseOptions().plugins.tooltip, callbacks: {
        label: (c) => ` ${brl.format(c.raw)} · ${int.format(setor[c.dataIndex].qtd)} ativos`,
      } } },
      scales: {
        x: { grid: { color: css("--grid") }, ticks: { color: css("--text-2"), callback: (v) => short(v), maxTicksLimit: 5, maxRotation: 0 }, border: { display: false } },
        y: { grid: { display: false }, ticks: { color: css("--text-2") } },
      },
    }),
  });

  // 2. Write-offs per year, stacked by reason (5 series, fixed order, legend on)
  const reasons = ["Obsolescência", "Quebra irreparável", "Venda", "Doação", "Extravio"];
  const colors = ["--s1", "--s2", "--s3", "--s4", "--s5"].map(css);
  const years = m.baixas_por_ano;
  new Chart(document.getElementById("c-baixas"), {
    type: "bar",
    data: {
      labels: years.map((d) => d.ano),
      datasets: reasons.map((r, i) => ({
        label: r, data: years.map((d) => d.motivos[r] || 0), backgroundColor: colors[i],
        borderColor: surface, borderWidth: { top: 2 }, borderSkipped: "start", borderRadius: 0, maxBarThickness: 28,
      })),
    },
    options: baseOptions({
      plugins: { ...baseOptions().plugins, legend: { ...baseOptions().plugins.legend, display: true, position: "bottom" },
        tooltip: { ...baseOptions().plugins.tooltip, mode: "index", callbacks: {
          footer: (items) => `Total: ${int.format(items.reduce((s, i) => s + i.raw, 0))}`,
        } } },
      scales: { x: { stacked: true, grid: { display: false }, ticks: { color: css("--text-2") } },
        y: { stacked: true, grid: { color: css("--grid") }, ticks: { color: css("--text-2"), precision: 0 }, border: { display: false } } },
    }),
  });

  // 3. Acquisition vs book value by category (2 series, legend on)
  const cat = m.por_categoria;
  new Chart(document.getElementById("c-categoria"), {
    type: "bar",
    data: {
      labels: cat.map((d) => d.categoria.replace("Máquinas e Equipamentos", "Máquinas")),
      datasets: [
        { label: "Aquisição", data: cat.map((d) => d.valor_aquisicao), backgroundColor: css("--seq-2"), ...bar },
        { label: "Contábil", data: cat.map((d) => d.valor_contabil), backgroundColor: css("--s1"), ...bar },
      ],
    },
    options: baseOptions({
      plugins: { ...baseOptions().plugins, legend: { ...baseOptions().plugins.legend, display: true, position: "bottom" },
        tooltip: { ...baseOptions().plugins.tooltip, callbacks: { label: (c) => ` ${c.dataset.label}: ${brl.format(c.raw)}` } } },
      scales: { x: { grid: { display: false }, ticks: { color: css("--text-2") } },
        y: { grid: { color: css("--grid") }, ticks: { color: css("--text-2"), callback: (v) => short(v) }, border: { display: false } } },
    }),
  });

  // 4. Condition (ordinal -> sequential single hue)
  const cons = m.conservacao;
  const seq = ["--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5"].map(css);
  new Chart(document.getElementById("c-conservacao"), {
    type: "bar",
    data: { labels: cons.map((d) => d.estado), datasets: [{ label: "Ativos", data: cons.map((d) => d.qtd), backgroundColor: cons.map((_, i) => seq[i]), ...bar }] },
    options: baseOptions({
      plugins: { ...baseOptions().plugins, tooltip: { ...baseOptions().plugins.tooltip, callbacks: { label: (c) => ` ${int.format(c.raw)} ativos` } } },
      scales: { x: { grid: { display: false }, ticks: { color: css("--text-2") } },
        y: { grid: { color: css("--grid") }, ticks: { color: css("--text-2"), precision: 0 }, border: { display: false } } },
    }),
  });
}

function renderTable(rows, total = rows.length) {
  const body = document.getElementById("crit-body");
  const text = document.getElementById("f-text");
  const setor = document.getElementById("f-setor");
  [...new Set(rows.map((r) => r.setor))].sort().forEach((s) => setor.append(el("option", { value: s }, s)));

  const draw = () => {
    const q = text.value.trim().toLowerCase();
    const s = setor.value;
    const list = rows.filter((r) => (!s || r.setor === s) && (!q || r.plaqueta.includes(q) || r.descricao.toLowerCase().includes(q)));
    body.replaceChildren();
    const capped = total > rows.length ? ` (os ${int.format(rows.length)} de maior valor de ${int.format(total)} críticos)` : "";
    document.getElementById("crit-count").textContent = `Mostrando ${int.format(list.length)} de ${int.format(rows.length)}${capped}.`;
    if (!list.length) {
      const tr = el("tr"); tr.append(el("td", { colspan: 9, class: "empty" }, "Nenhum ativo encontrado")); body.append(tr);
      return;
    }
    list.forEach((r) => {
      const tr = el("tr");
      const estado = el("td");
      const cls = r.estado_conservacao === "Ruim" ? "ruim" : r.estado_conservacao === "Inservível" ? "inservivel" : "";
      estado.append(cls ? el("span", { class: "tag " + cls }, r.estado_conservacao) : document.createTextNode(r.estado_conservacao));
      tr.append(
        el("td", { class: "mono" }, r.plaqueta), el("td", {}, r.descricao), el("td", {}, r.setor), el("td", {}, r.unidade),
        el("td", { class: "num" }, r.idade_anos.toLocaleString("pt-BR") + " anos"),
        el("td", { class: "num" }, brl.format(r.valor_aquisicao)), el("td", { class: "num" }, brl.format(r.valor_contabil)),
        estado, el("td", {}, r.motivo),
      );
      body.append(tr);
    });
  };
  text.addEventListener("input", draw);
  setor.addEventListener("change", draw);
  draw();
}

(async function main() {
  const [metrics, sum] = await Promise.all([loadJSON("data.json"), loadJSON("summary.json")]);
  if (!metrics) {
    document.getElementById("kpis").textContent = "Não foi possível carregar data.json. Rode `python run.py` e sirva a pasta docs/.";
    return;
  }
  summary = sum;
  renderKpis(metrics.kpis, metrics.ref_date);
  renderSummary("pt");
  document.querySelectorAll(".toggle button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll(".toggle button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    renderSummary(b.dataset.lang);
  }));
  if (window.Chart) renderCharts(metrics);
  renderTable(metrics.criticos, metrics.kpis.total_criticos);
})();
