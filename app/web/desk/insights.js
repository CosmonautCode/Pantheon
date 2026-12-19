// The Insights page (plan 19, was Metrics): Society health as a scorecard strip, then one topic
// at a time (Wellbeing, Food and work, Money, Society, Crime and politics), each with its
// headline numbers and two to five charts sized to fill the window. Nothing scrolls the page.
// The System view shows the model provider, limits and errors the same way.
"use strict";
(() => {
  const { esc } = Desk;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  const label = (k) => k.replace(/_/g, " ");
  let view = "Village", topic = "Wellbeing";

  // Every chart of the village view, by id; each draws itself into a card, fitted to it.
  function chartsOf(hist, names) {
    const xs = hist.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const col = (k) => hist.map((h) => h[k] ?? null);
    const sub = (k, inner) => hist.map((h) => (h[k] ? h[k][inner] ?? 0 : null));
    const cash = hist.map((h) => Object.values(h.credits || {}));
    const median = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
    const kinds = (k) => Object.keys(hist.at(-1)?.[k] || {});
    const L = (el, o) => Charts.line(el, { xs, fit: true, ...o });
    return {
      health: (el) => L(el, { title: "Average health (0 to 100)", yMax: 100, series: [{ name: "health", values: col("avg_health") }] }),
      other: (el) => L(el, { title: "Energy, mood and social (0 to 100)", yMax: 100, series: ["energy", "mood", "social"].map((k) => ({ name: k, values: col(`avg_${k}`) })) }),
      sick: (el) => L(el, { title: "Sick now, and collapses each hour", integer: true, series: [{ name: "sick", values: col("sick") }, { name: "collapses", values: col("collapses") }] }),
      full: (el) => L(el, { title: "Average fullness (low is hungry)", yMax: 100, series: [{ name: "fullness", values: col("avg_fullness") }] }),
      food: (el) => L(el, { title: "Food produced vs eaten each hour", integer: true, series: [{ name: "produced", values: col("food_produced") }, { name: "eaten", values: col("food_consumed") }] }),
      tools: (el, m) => Charts.bars(el, { title: "Most used actions", fit: true, items: m["M5 tool use"].top.map(([k, v]) => ({ label: label(k), value: v })) }),
      cash: (el) => Charts.small(el, { title: "Cash per person (€)", xs, prefix: "€", fit: true,
        panels: Object.keys(names).map((s) => ({ name: names[s].name.split(" ")[0], colour: names[s].colour, values: hist.map((h) => h.credits?.[s] ?? null) })) }),
      spread: (el) => L(el, { title: "Richest, median and poorest (€)", prefix: "€", series: [{ name: "richest", values: cash.map((c) => (c.length ? Math.max(...c) : null)) },
        { name: "median", values: cash.map(median) }, { name: "poorest", values: cash.map((c) => (c.length ? Math.min(...c) : null)) }] }),
      gini: (el) => L(el, { title: "Inequality (Gini: 0 equal, 1 one holds all)", yMax: 1, digits: 2, series: [{ name: "Gini", values: col("gini") }] }),
      flow: (el) => L(el, { title: "Money leaving vs entering the island each hour", prefix: "€", series: [{ name: "leaving", values: col("money_spent") }, { name: "entering", values: col("money_earned") }] }),
      treasury: (el) => L(el, { title: "Treasury (€)", prefix: "€", series: [{ name: "Treasury", values: col("treasury") }] }),
      social: (el) => L(el, { title: "Talk, kindness and trouble each hour", integer: true, series: [{ name: "talk", values: col("talk") }, { name: "kindness", values: col("kindness") }, { name: "trouble", values: col("trouble") }] }),
      trust: (el) => L(el, { title: "Average trust between villagers (0 to 100)", yMax: 100, series: [{ name: "trust", values: col("avg_trust") }] }),
      crimes: (el) => L(el, { title: "Crimes each hour, by kind", integer: true, series: kinds("crimes").map((k) => ({ name: label(k), values: sub("crimes", k) })).slice(0, 6) }),
      expr: (el) => L(el, { title: "Public expression each hour, by kind", integer: true, series: kinds("expression").map((k) => ({ name: label(k), values: sub("expression", k) })).slice(0, 6) }),
      ...Desk.moreCharts(hist, names, xs), // insights_more.js
    };
  }

  // Each topic: its charts (``tall`` spans two rows) and its headline numbers. Every topic uses
  // the same grid (ui.css), so every chart is the same size.
  const pct = (v) => (v == null ? "-" : `${Math.round(v * 100)}%`);
  const TOPICS = {
    Wellbeing: { charts: ["health", "other", "sick", "worst", "danger", "rhythm"],
      numbers: (m) => [["living", m["M1 population"].living], ["collapses / deaths", `${m["M1 population"].collapses} / ${m["M1 population"].died}`]] },
    "Food and work": { charts: ["full", "food", "tools", "where", "afford", "balance"], numbers: () => [] },
    Money: { charts: ["cash", "spread", "gini", "flow", "treasury"], tall: "cash",
      numbers: (m) => [["loans repaid", pct(m["M11 co-operation"].loans_repaid_rate)]] },
    Society: { charts: ["social", "trust", "lonely", "pairs", "range", "promises"],
      numbers: (m) => [["promises kept", pct(m["M11 co-operation"].promises_kept_rate)], ["told facts grounded", pct(m["M12 belief accuracy"].accuracy)]] },
    "Crime and politics": { charts: ["crimes", "expr", "complaints", "offenders", "purse", "votes"],
      numbers: (m) => [["proposals passed", `${m["M3 governance"].passed} of ${m["M3 governance"].proposals}`], ["laws in force", m["M9 constitution"].laws], ["harsh lines spoken", m["M10 soft violations"].harsh_lines]] },
  };

  // The lower section: the topic tabs, the topic's numbers and its charts. Switching topic
  // redraws only this, so Society health above stays as it is.
  function topicArea(area, m, hist, names) {
    const t = TOPICS[topic], draw = chartsOf(hist, names);
    let rows = [];
    try { rows = t.numbers(m); } catch (err) { console.warn(err); }
    const nums = rows.map(([l, v]) => `<span class="ins-num"><b>${esc(v)}</b> ${esc(l)}</span>`).join("");
    area.innerHTML = `${tabs()}${nums ? `<div class="ins-nums">${nums}</div>` : ""}
      <div class="ins-grid">${t.charts.map((id) => `<div class="card2 ins-card${id === t.tall ? " tall" : ""}" data-chart="${id}"></div>`).join("")}</div>`;
    // Drawn after the cards are on the page, so each chart can measure its card. A chart whose
    // data is missing (an older run) says so in its own card; the others still draw.
    area.querySelectorAll("[data-chart]").forEach((el) => {
      try { draw[el.dataset.chart](el, m); } catch (err) { el.innerHTML = `<p class="refused">This chart has no data yet.</p>`; console.warn(err); }
    });
  }

  // The metrics, with the breakdowns for the bar charts (an older server has none: empty).
  const withBreakdowns = async () => {
    const [m, br] = await Promise.all([Desk.api("/api/metrics"), Desk.api("/api/metrics/breakdowns").catch(() => ({}))]);
    return { ...m, breakdowns: br };
  };

  const tabs = () => `<div class="subtabs ins-topics">${Object.keys(TOPICS).map((x) =>
    `<button data-topic-tab="${esc(x)}" class="${x === topic ? "on" : ""}">${esc(x)}</button>`).join("")}</div>`;

  // Grey shapes of the chosen topic while its numbers and charts load.
  function skeleton(area) {
    const t = TOPICS[topic];
    area.innerHTML = `${tabs()}<div class="ins-nums"><span class="sk sk-line" style="width:220px;margin:4px 0"></span></div>
      <div class="ins-grid skeleton" aria-busy="true">${t.charts.map((id) =>
        `<div class="card2 ins-card${id === t.tall ? " tall" : ""}"><div class="sk sk-h3"></div><div class="sk" style="flex:1"></div></div>`).join("")}</div>`;
  }

  async function openTopic(area, name, names) {
    topic = name;
    skeleton(area);
    try {
      const [m, hist] = await Promise.all([withBreakdowns(), Desk.api("/api/metrics/history?limit=400")]);
      if (topic === name && area.isConnected !== false) { // not if you moved on
        topicArea(area, m, hist, names);
        [...area.children].filter((c) => !c.matches(".ins-topics")).forEach(Desk.fadeIn); // not the tabs
      }
    } catch (err) { // never leave the skeleton up for good
      if (topic === name) area.innerHTML = `${tabs()}<p class="refused">Could not load ${esc(name)}: ${esc(err.detail || err.status || err)}. It tries again on the next update.</p>`;
    }
  }

  function village(body, m, hist, names, health) {
    body.innerHTML = `${Desk.scorecard(health)}<div class="ins-topic"></div>`;
    const area = body.querySelector(".ins-topic");
    topicArea(area, m, hist, names);
    const go = (name) => { if (name && TOPICS[name]) openTopic(area, name, names); };
    area.addEventListener("click", (e) => { const b = e.target.closest?.("[data-topic-tab]"); if (b) go(b.dataset.topicTab); });
    body.querySelectorAll(".sc-chip[data-topic]").forEach((chip) => (chip.onclick = () => go(chip.dataset.topic)));
  }

  const LOG_KINDS = { backoff: "back-off", rate_limit: "rate limit", http_429: "HTTP 429" };
  const logLine = (l) => `<li><span class="t">${new Date(l.at_ms).toLocaleTimeString()}</span><b>${esc(LOG_KINDS[l.kind] || l.kind)}</b> ${esc(l.text)}</li>`;
  // A live line goes to the top of the list while Insights > System is open.
  Desk.onLog = (l) => {
    const list = document.getElementById("s-logs");
    if (!list) return;
    list.querySelector("li.muted")?.remove();
    list.insertAdjacentHTML("afterbegin", logLine(l));
    while (list.children.length > 200) list.lastElementChild.remove();
  };

  function system(body, s) {
    const xs = s.hourly.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const diff = (k) => s.hourly.map((h, i) => (i ? Math.max(0, (h[k] || 0) - (s.hourly[i - 1][k] || 0)) : null));
    const c = s.calls, t = s.turns, sec = (v) => (v == null ? "-" : `${v.toFixed(1)} s`);
    const tile = (v, l, l2 = "", tip = "") => `<div class="tile" title="${esc(tip)}"><div class="v">${v}</div><div class="l">${l}</div>${l2 ? `<div class="l2">${l2}</div>` : ""}</div>`;
    body.innerHTML = `<div class="tiles ins-tiles">
      ${tile(esc(s.provider.name), esc(s.provider.state), esc(s.provider.model), "The model provider and its last known state")}
      ${tile(c.calls, "model calls")}${tile(c.error_rate == null ? "-" : `${Math.round(c.error_rate * 100)}%`, "error rate")}
      ${tile(c.rate_limited, "rate limited (429)")}${tile(sec(c.call_seconds.p50), "call time", `p90 ${sec(c.call_seconds.p90)}`)}
      ${tile(sec(t.seconds.p50), "turn time", `p90 ${sec(t.seconds.p90)}`)}${tile(`${Math.round(c.waited_rate_s + c.waited_backoff_s)} s`, "waited")}
      ${tile(`${s.limiter.rpm}/min`, "request limit", `${s.limiter.in_use} of ${s.limiter.capacity} slots busy`)}
      ${tile(t.count, "turns", esc(Object.entries(t.status).map(([k, v]) => `${v} ${k}`).join(", ")))}</div>
      ${c.last_error ? `<p class="refused">Last error: ${esc(c.last_error)}</p>` : ""}
      <div class="ins-grid"><div class="card2 ins-card" id="s-calls"></div><div class="card2 ins-card" id="s-wait"></div>
        <div class="card2 ins-card" id="s-errors"></div><div class="card2 ins-card" id="s-kinds"></div></div>
      <div class="card2 ins-logs"><h3>Live logs</h3><p class="muted">Rate-limit back-offs and HTTP 429 replies from the provider, newest first.</p>
        <ol id="s-logs">${s.logs.map(logLine).join("") || '<li class="muted">Nothing yet.</li>'}</ol></div>`;
    const q = (id) => body.querySelector(id);
    Charts.line(q("#s-calls"), { title: "Model calls each hour (ok and errors)", xs, integer: true, fit: true, series: [{ name: "ok", values: diff("ok") }, { name: "errors", values: diff("errors") }] });
    Charts.line(q("#s-wait"), { title: "Seconds waiting on the limit each hour", xs, fit: true, series: [{ name: "waited", values: diff("waited_s") }] });
    Charts.bars(q("#s-errors"), { title: "Errors by type", fit: true, colour: Charts.SERIES[7], items: Object.entries(c.errors).map(([k, v]) => ({ label: k.replace(/^Llm|Error$/g, ""), value: v })) });
    Charts.bars(q("#s-kinds"), { title: "Turns by kind", fit: true, items: Object.entries(t.kinds).map(([k, v]) => ({ label: label(k), value: v })) });
  }

  // The event log: a download in a browser, a save dialog in the desktop app (transport.js).
  const exportLink = () => `<a class="link" id="ins-export" href="/api/events/export" title="Save every event as JSON lines">Export the event log</a>`;
  async function exportLog(e) {
    if (!Pantheon.desktop) return;  // the browser downloads the link
    e.preventDefault();
    const done = await Pantheon.saveEventLog();
    if (done.detail) e.target.textContent = "Export failed";
    else if (done.saved) e.target.textContent = "Event log saved";
  }

  Desk.insightCharts = { chartsOf, TOPICS }; // every chart, for the smoke test

  Desk.register("Insights", async (el) => {
    if (READ_ONLY) view = "Village";
    const views = READ_ONLY ? ["Village"] : ["Village", "System"];
    el.innerHTML = `<div class="insights"><div class="ins-head"><h2>Insights</h2>${Desk.subtabs(views, view, "Insights", (v) => (view = v), "ins-view")}
      ${exportLink()}</div><div class="ins-body"></div></div>`;
    el.querySelector("#ins-export").onclick = exportLog;
    const body = el.querySelector(".ins-body");
    if (view === "System") { system(body, await Desk.api("/api/system")); return; }
    const [m, hist, agents, health] = await Promise.all([withBreakdowns(), Desk.api("/api/metrics/history?limit=400"),
      Desk.api("/api/agents"), Desk.api("/api/society").catch(() => [])]); // the charts still show without the scorecard
    village(body, m, hist, Object.fromEntries(agents.map((a) => [a.slug, a])), health);
  });
})();
