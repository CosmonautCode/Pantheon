// Small SVG charts for the Desk: lines over time and horizontal bars, with hover tooltips,
// a legend for 2+ series, end labels, and a table view behind each chart.
(() => {
"use strict";
const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const INK = "#16324a", DIM = "#5f7d95", GRID = "#e3ecf4";
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (v) => (v == null ? "-" : Math.abs(v) >= 100 || Number.isInteger(v) ? Math.round(v).toLocaleString() : v.toFixed(2));

function nice(max) {
  if (max <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(max)), f = max / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
}

function tableView(head, rows) {
  return `<details><summary>table view</summary><table><thead><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></details>`;
}

// series: [{name, values: [number|null]}], xs: labels for each point.
function line(el, { title, series, xs, yMax }) {
  const W = 640, H = 230, L = 44, R = 70, T = 12, B = 26;
  const all = series.flatMap((s) => s.values).filter((v) => v != null);
  const top = yMax ?? nice(Math.max(1, ...all));
  const n = Math.max(1, xs.length - 1);
  const X = (i) => L + ((W - L - R) * i) / n, Y = (v) => T + (H - T - B) * (1 - v / top);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * top);
  let svg = ticks.map((t) => `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="${GRID}"/><text x="${L - 6}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="${DIM}">${fmt(t)}</text>`).join("");
  [0, Math.floor(n / 2), n].forEach((i) => xs[i] != null && (svg += `<text x="${X(i)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="${DIM}">${esc(xs[i])}</text>`));
  series.forEach((s, k) => {
    const colour = SERIES[k];
    const pts = s.values.map((v, i) => (v == null ? null : [X(i), Y(v)])).filter(Boolean);
    if (!pts.length) return;
    svg += `<polyline fill="none" stroke="${colour}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${pts.map((p) => p.join(",")).join(" ")}"/>`;
    const [ex, ey] = pts[pts.length - 1], last = s.values.filter((v) => v != null).at(-1);
    svg += `<circle cx="${ex}" cy="${ey}" r="4" fill="${colour}" stroke="#fff" stroke-width="2"/>`;
    if (series.length <= 4) svg += `<text x="${ex + 8}" y="${ey + 4}" font-size="11" fill="${INK}">${fmt(last)}${series.length > 1 ? " " + esc(s.name) : ""}</text>`;
  });
  svg += `<line class="cross" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="${DIM}" stroke-width="1" visibility="hidden"/>`;
  svg += `<rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/>`;
  const legend = series.length > 1 ? `<div class="legend">${series.map((s, k) => `<span><i style="background:${SERIES[k]}"></i>${esc(s.name)}</span>`).join("")}</div>` : "";
  el.innerHTML = `<h3>${esc(title)}</h3>${legend}<div class="chart"><svg viewBox="0 0 ${W} ${H}">${svg}</svg><div class="tt" hidden></div></div>` +
    tableView(["hour", ...series.map((s) => s.name)], xs.map((x, i) => [x, ...series.map((s) => fmt(s.values[i]))]));
  const chart = el.querySelector(".chart"), svgEl = chart.querySelector("svg"), tt = chart.querySelector(".tt"), cross = svgEl.querySelector(".cross");
  svgEl.onmousemove = (e) => {
    const r = svgEl.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * W;
    const i = Math.max(0, Math.min(n, Math.round(((x - L) / (W - L - R)) * n)));
    cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
    tt.innerHTML = `<b>${esc(xs[i])}</b><br>` + series.map((s, k) => `<span style="color:${SERIES[k]}">&#9632;</span> ${esc(s.name)}: ${fmt(s.values[i])}`).join("<br>");
    tt.hidden = false;
    tt.style.left = `${Math.min(r.width - 160, (X(i) / W) * r.width + 12)}px`;
    tt.style.top = "8px";
  };
  svgEl.onmouseleave = () => { tt.hidden = true; cross.setAttribute("visibility", "hidden"); };
}

// items: [{label, value}] -> horizontal bars, one colour, largest first.
function bars(el, { title, items, colour = SERIES[0] }) {
  const rows = [...items].sort((a, b) => b.value - a.value).slice(0, 14);
  const W = 640, L = 130, R = 50, rowH = 24, H = Math.max(1, rows.length) * rowH + 8;
  const top = nice(Math.max(1, ...rows.map((r) => r.value)));
  const Xv = (v) => ((W - L - R) * v) / top;
  const svg = rows.map((r, i) => {
    const y = 4 + i * rowH, w = Math.max(r.value > 0 ? 3 : 0, Xv(r.value)), h = 14, rr = Math.min(4, w / 2);
    const path = `M${L},${y} h${Math.max(0, w - rr)} a${rr},${rr} 0 0 1 ${rr},${rr} v${h - 2 * rr} a${rr},${rr} 0 0 1 -${rr},${rr} h-${Math.max(0, w - rr)} z`;
    return `<g data-i="${i}"><rect x="0" y="${y - 4}" width="${W}" height="${rowH}" fill="transparent"/>
      <text x="${L - 8}" y="${y + 11}" text-anchor="end" font-size="12" fill="${INK}">${esc(r.label)}</text>
      ${w > 0 ? `<path d="${path}" fill="${colour}"/>` : ""}
      <text x="${L + w + 6}" y="${y + 11}" font-size="12" fill="${INK}">${fmt(r.value)}</text></g>`;
  }).join("");
  el.innerHTML = `<h3>${esc(title)}</h3><div class="chart"><svg viewBox="0 0 ${W} ${H}">${rows.length ? svg : `<text x="8" y="18" fill="${DIM}" font-size="12">Nothing yet.</text>`}</svg><div class="tt" hidden></div></div>` +
    tableView(["", "value"], rows.map((r) => [r.label, fmt(r.value)]));
  const chart = el.querySelector(".chart"), tt = chart.querySelector(".tt");
  chart.querySelectorAll("g[data-i]").forEach((g) => {
    g.onmouseenter = () => {
      const r = rows[Number(g.dataset.i)];
      tt.innerHTML = `<b>${esc(r.label)}</b>: ${fmt(r.value)}`;
      tt.hidden = false;
      tt.style.left = "140px";
      tt.style.top = `${Number(g.dataset.i) * 24 * (chart.clientWidth / 640) - 6}px`;
    };
    g.onmouseleave = () => (tt.hidden = true);
  });
}

function tiles(el, items) {
  el.innerHTML = items.map((t) => `<div class="tile"><div class="v">${esc(t.value ?? "-")}</div><div class="l">${esc(t.label)}</div></div>`).join("");
}

window.Charts = { SERIES, line, bars, tiles, fmt };
})();
