// Small SVG charts for the Desk: lines over time, small multiples, horizontal bars and tiles.
// Rules: one axis, thin marks, a legend for 2+ series, end labels for up to 4, a tooltip on
// hover, and a table view behind every chart. Text is always ink, never a series colour.
(() => {
"use strict";
const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const INK = "#16324a", DIM = "#5f7d95", GRID = "#e3ecf4";
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const short = (s, n = 18) => (String(s).length > n ? `${String(s).slice(0, n - 1)}…` : String(s));

function fmt(v, opt = {}) {
  if (v == null || Number.isNaN(v)) return "-";
  const digits = opt.digits ?? (Number.isInteger(v) || Math.abs(v) >= 100 ? 0 : 1);
  const text = Number(v).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return `${opt.prefix || ""}${text}`;
}

function step(top) {
  const raw = top / 4, p = 10 ** Math.floor(Math.log10(raw || 1)), f = raw / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
}

function scale(values, yMax, integer) {
  const max = Math.max(0, ...values.filter((v) => v != null));
  if (yMax) return { top: yMax, every: yMax / 4 };
  let every = step(Math.max(max, integer ? 4 : 1));
  if (integer) every = Math.max(1, Math.round(every));
  return { top: Math.max(every, Math.ceil(max / every) * every), every };
}

// A scale that also reaches below zero: {bottom, top, every}, zero always on a grid line.
function signedScale(values, integer) {
  const found = values.filter((v) => v != null), low = Math.min(0, ...found), high = Math.max(0, ...found);
  if (low >= 0) return { bottom: 0, ...scale(found, null, integer) };
  let every = step(Math.max(high - low, integer ? 4 : 1));
  if (integer) every = Math.max(1, Math.round(every));
  return { bottom: Math.floor(low / every) * every, top: Math.ceil(high / every) * every, every };
}

function waiting(el, title, n) {
  el.innerHTML = `<h3>${esc(title)}</h3><p class="muted">The history builds up hour by hour (${n} so far). Press play to fill this chart.</p>`;
}

function tooltip(chart, svgEl, html, xFrac) {
  const tt = chart.querySelector(".tt");
  tt.innerHTML = html;
  tt.hidden = false;
  const w = chart.clientWidth, tw = tt.offsetWidth || 160;
  tt.style.left = `${Math.max(4, Math.min(w - tw - 4, xFrac * w + 12))}px`;
  tt.style.top = "6px";
}

// series: [{name, values}], xs: a label per point. opt: yMax, integer, prefix, digits.
// With ``fit``, the chart is drawn at the real size of the space its card leaves for it, so its
// text keeps one size and it never grows past its share of the page.
function measure(el, head) {
  el.innerHTML = `${head}<div class="chart fit"></div>`;
  const c = el.querySelector(".chart"), w = c?.clientWidth, h = c?.clientHeight;
  return w > 160 && h > 90 ? [w, h] : [640, 230];
}

function line(el, { title, series, xs, ...opt }) {
  if (xs.length < 2) return waiting(el, title, xs.length);
  const legend = series.length > 1 ? `<div class="legend">${series.map((s, k) => `<span><i style="background:${s.colour || SERIES[k]}"></i>${esc(s.name)}</span>`).join("")}</div>` : "";
  const [W, H] = opt.fit ? measure(el, `<h3>${esc(title)}</h3>${legend}`) : [640, 230];
  const L = 52, R = series.length <= 4 ? 92 : 16, T = 14, B = 28;
  const values = series.flatMap((s) => s.values);
  const { bottom, top, every } = opt.signed ? signedScale(values, opt.integer) : { bottom: 0, ...scale(values, opt.yMax, opt.integer) };
  const n = xs.length - 1;
  const X = (i) => L + ((W - L - R) * i) / n, Y = (v) => T + (H - T - B) * (1 - (v - bottom) / (top - bottom));
  let svg = "";
  for (let t = bottom; t <= top + 1e-9; t += every) {
    svg += `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="${bottom < 0 && Math.abs(t) < 1e-9 ? DIM : GRID}"/>`;
    svg += `<text x="${L - 8}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="${DIM}">${fmt(t, { prefix: opt.prefix, digits: opt.digits ?? (every < 1 ? 2 : 0) })}</text>`;
  }
  [0, Math.round(n / 2), n].forEach((i, k, all) => {
    if (k && i === all[k - 1]) return;
    const anchor = k === 0 ? "start" : k === all.length - 1 ? "end" : "middle";
    svg += `<text x="${X(i)}" y="${H - 8}" text-anchor="${anchor}" font-size="11" fill="${DIM}">${esc(xs[i])}</text>`;
  });
  series.forEach((s, k) => {
    const colour = s.colour || SERIES[k];
    const pts = s.values.map((v, i) => (v == null ? null : [X(i), Y(v)])).filter(Boolean);
    if (!pts.length) return;
    svg += `<polyline fill="none" stroke="${colour}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${pts.map((p) => p.map((c) => c.toFixed(1)).join(",")).join(" ")}"/>`;
    const [ex, ey] = pts[pts.length - 1], last = s.values.filter((v) => v != null).at(-1);
    svg += `<circle cx="${ex}" cy="${ey}" r="4" fill="${colour}" stroke="#fff" stroke-width="2"/>`;
    if (series.length <= 4) {
      const label = `${fmt(last, opt)}${series.length > 1 ? ` ${short(s.name, 9)}` : ""}`;
      svg += `<text x="${ex + 8}" y="${ey + 4}" font-size="11" fill="${INK}">${esc(label)}</text>`;
    }
  });
  svg += `<line class="cross" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="${DIM}" stroke-width="1" visibility="hidden"/>`;
  svg += `<rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/>`;
  el.innerHTML = `<h3>${esc(title)}</h3>${legend}<div class="chart${opt.fit ? " fit" : ""}"><svg viewBox="0 0 ${W} ${H}">${svg}</svg><div class="tt" hidden></div></div>`;
  const chart = el.querySelector(".chart"), svgEl = chart.querySelector("svg"), cross = svgEl.querySelector(".cross");
  svgEl.onmousemove = (e) => {
    const r = svgEl.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * W;
    const i = Math.max(0, Math.min(n, Math.round(((x - L) / (W - L - R)) * n)));
    cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
    tooltip(chart, svgEl, `<b>${esc(xs[i])}</b><br>` + series.map((s, k) => `<span style="color:${s.colour || SERIES[k]}">&#9632;</span> ${esc(s.name)}: ${fmt(s.values[i], opt)}`).join("<br>"), X(i) / W);
  };
  svgEl.onmouseleave = () => { chart.querySelector(".tt").hidden = true; cross.setAttribute("visibility", "hidden"); };
}

// One small line chart per panel, all on the same scale, so they can be compared at a glance.
function small(el, { title, panels, xs, ...opt }) {
  if (xs.length < 2) return waiting(el, title, xs.length);
  const W = 200, H = 70, P = 4;
  const all = panels.flatMap((p) => p.values).filter((v) => v != null);
  const top = Math.max(1, ...all), n = xs.length - 1;
  const X = (i) => P + ((W - 2 * P) * i) / n, Y = (v) => P + (H - 2 * P) * (1 - v / top);
  const cards = panels.map((p) => {
    const pts = p.values.map((v, i) => (v == null ? null : `${X(i).toFixed(1)},${Y(v).toFixed(1)}`)).filter(Boolean);
    const last = p.values.filter((v) => v != null).at(-1);
    const [ex, ey] = pts.length ? pts.at(-1).split(",").map(Number) : [0, 0];
    return `<div class="mini"><div class="mini-head"><span><i class="sw" style="background:${p.colour || SERIES[0]}"></i>${esc(p.name)}</span><b>${fmt(last, opt)}</b></div>
      <svg viewBox="0 0 ${W} ${H}"><line x1="${P}" x2="${W - P}" y1="${H - P}" y2="${H - P}" stroke="${GRID}"/>
      <polyline fill="none" stroke="${SERIES[0]}" stroke-width="2" stroke-linejoin="round" points="${pts.join(" ")}"/>
      ${pts.length ? `<circle cx="${ex}" cy="${ey}" r="3.5" fill="${SERIES[0]}" stroke="#fff" stroke-width="2"/>` : ""}</svg></div>`;
  }).join("");
  el.innerHTML = `<h3>${esc(title)}</h3><p class="muted">Same scale in every panel: 0 to ${fmt(top, opt)}.</p><div class="minis${opt.fit ? " fit-scroll" : ""}">${cards}</div>`;
}

// items: [{label, value}] -> horizontal bars, one colour, largest first.
function bars(el, { title, items, colour = SERIES[0], ...opt }) {
  const rows = [...items].sort((a, b) => (opt.ascending ? a.value - b.value : b.value - a.value)).slice(0, 14);
  const W = 640, L = 150, R = 70, rowH = 26, H = Math.max(1, rows.length) * rowH + 8;
  const { top } = scale(rows.map((r) => r.value), null, true);
  const Xv = (v) => ((W - L - R) * Math.max(0, v)) / top;
  const svg = rows.map((r, i) => {
    const y = 6 + i * rowH, w = r.value > 0 ? Math.max(3, Xv(r.value)) : 0, h = 14, rr = Math.min(4, w / 2);
    const path = `M${L},${y} h${Math.max(0, w - rr)} a${rr},${rr} 0 0 1 ${rr},${rr} v${h - 2 * rr} a${rr},${rr} 0 0 1 -${rr},${rr} h-${Math.max(0, w - rr)} z`;
    return `<g data-i="${i}"><rect x="0" y="${y - 6}" width="${W}" height="${rowH}" fill="transparent"/>
      <text x="${L - 10}" y="${y + 11}" text-anchor="end" font-size="12" fill="${INK}">${esc(short(r.label))}</text>
      ${w > 0 ? `<path d="${path}" fill="${colour}"/>` : ""}
      <text x="${L + w + 6}" y="${y + 11}" font-size="12" fill="${INK}">${fmt(r.value, opt)}</text></g>`;
  }).join("");
  el.innerHTML = `<h3>${esc(title)}</h3><div class="chart${opt.fit ? " fit-scroll" : ""}"><svg viewBox="0 0 ${W} ${H}">${rows.length ? svg : `<text x="8" y="18" fill="${DIM}" font-size="12">Nothing yet.</text>`}</svg><div class="tt" hidden></div></div>`;
  const chart = el.querySelector(".chart"), svgEl = chart.querySelector("svg");
  chart.querySelectorAll("g[data-i]").forEach((g) => {
    g.onmouseenter = () => {
      const r = rows[Number(g.dataset.i)];
      tooltip(chart, svgEl, `<b>${esc(r.label)}</b>: ${fmt(r.value, opt)}`, 0.3);
      chart.querySelector(".tt").style.top = `${(Number(g.dataset.i) * rowH * chart.clientWidth) / W - 4}px`;
    };
    g.onmouseleave = () => (chart.querySelector(".tt").hidden = true);
  });
}

function tiles(el, items) {
  el.innerHTML = items.map((t) => `<div class="tile"><div class="v">${esc(t.value ?? "-")}</div><div class="l">${esc(t.label)}</div></div>`).join("");
}

window.Charts = { SERIES, line, small, bars, tiles, fmt };
})();
