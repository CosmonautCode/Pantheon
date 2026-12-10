// Desk pages, part 2: Relationships and Metrics (doc 08). Town is in town.js, Economy in
// economy.js.
"use strict";
(() => {
  const { esc } = Desk;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  let relSort = "name";
  const SORTS = { name: "by name", liked: "most liked", trusted: "most trusted" };

  Desk.register("Relationships", async (el) => {
    const [m, agents] = await Promise.all([Desk.api("/api/relationships/matrix"), Desk.api("/api/agents")]);
    Desk.people(agents);
    const first = Desk.first, cell = (a, b) => m.cells[a]?.[b];
    const mean = (xs) => (xs.length ? Math.round(xs.reduce((s, x) => s + x, 0) / xs.length) : null);
    // Given: how warmly (or trustingly) the others see someone. Felt: how someone sees the others.
    const given = (b, f = Desk.warmth) => mean(m.agents.map((a) => cell(a.slug, b)).filter(Boolean).map(f));
    const felt = (a) => mean(m.agents.map((b) => cell(a, b.slug)).filter(Boolean).map(Desk.warmth));
    const score = (s) => given(s, relSort === "trusted" ? (c) => c.trust : Desk.warmth) ?? -1;
    const order = [...m.agents].sort(relSort === "name"
      ? (x, y) => first(x.slug).localeCompare(first(y.slug)) : (x, y) => score(y.slug) - score(x.slug));
    const avgCell = (v) => (v == null ? '<td class="cell avg muted">-</td>'
      : `<td class="cell avg" style="background:hsl(${Math.round((v / 100) * 125)}, 65%, 86%)">${v}</td>`);
    const head = order.map((a, i) => `<th class="cell" data-c="${i}">${Desk.who(a.slug)}</th>`).join("");
    const rows = order.map((a) => `<tr><th>${Desk.who(a.slug)} <span class="muted">sees</span></th>${order.map((b, i) => {
      const c = cell(a.slug, b.slug);
      if (!c) return `<td class="cell muted" data-c="${i}">-</td>`;
      const tip = `${first(a.slug)} about ${first(b.slug)}: ${c.level}, trust ${c.trust}, feeling ${c.feeling}, romance ${c.romance || 0}${c.opinion ? ". " + c.opinion : ""}`;
      return `<td class="cell rel" data-c="${i}" style="background:${Desk.tint(c)}" title="${esc(tip)}">${c.trust}<br><small>${c.feeling > 0 ? "+" : ""}${c.feeling}</small></td>`;
    }).join("")}${avgCell(felt(a.slug))}</tr>`).join("");
    el.innerHTML = `<h2>Relationships</h2>
      <div class="m-head"><div class="legend"><span><i style="background:hsl(0,65%,78%)"></i>hostile</span><span><i style="background:hsl(45,65%,78%)"></i>neutral</span>
        <span><i style="background:hsl(125,65%,78%)"></i>close friends</span><span><i style="background:hsl(330,75%,80%)"></i>romance</span></div>
        <label class="sort">Sort <select id="rel-sort">${Object.entries(SORTS).map(([k, v]) => `<option value="${k}" ${k === relSort ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
      <p class="muted">Each row is how that villager sees the others. Top number: trust. Below: feeling. Hover a box for details.
        The last column is how warmly they feel about others on average. The last row is how warmly the others feel about them.</p>
      <div class="card2 matrix-card"><table class="matrix"><thead><tr><th></th>${head}<th class="cell avg">feels</th></tr></thead><tbody>${rows}
        <tr class="avg-row"><th>others feel</th>${order.map((b) => avgCell(given(b.slug))).join("")}<td></td></tr></tbody></table></div>`;
    el.querySelector("#rel-sort").onchange = (e) => { relSort = e.target.value; Desk.show("Relationships"); };
    const table = el.querySelector("table.matrix");
    if (table) table.onmouseover = (e) => { // light up the column under the pointer
      const i = e.target.closest?.("[data-c]")?.dataset.c;
      table.querySelectorAll(".col-on").forEach((c) => c.classList.remove("col-on"));
      if (i !== undefined) table.querySelectorAll(`[data-c="${i}"]`).forEach((c) => c.classList.add("col-on"));
    };
  });

  let metricsTab = "Simulation";
  const label = (k) => k.replace(/_/g, " ");

  function simulation(el, m, hist, names) {
    const xs = hist.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const col = (k) => hist.map((h) => h[k] ?? null);
    const sub = (k, inner) => hist.map((h) => (h[k] ? h[k][inner] ?? 0 : null));
    const pct = (v) => (v == null ? "-" : `${Math.round(v * 100)}%`);
    const cash = hist.map((h) => Object.values(h.credits || {}));
    const median = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
    const sec = (title, ids) => `<details class="m-section" open><summary>${title}</summary><div class="grid2">${ids.map((id) =>
      `<div class="card2${id === "m-cash" || id === "m-treasury" ? " wide" : ""}" id="${id}"></div>`).join("")}</div></details>`;
    el.innerHTML = `<div class="tiles" id="m-tiles"></div>
      ${sec("Wellbeing", ["m-health", "m-other", "m-sick"])}${sec("Food", ["m-full", "m-food"])}
      ${sec("Money", ["m-cash", "m-spread", "m-gini", "m-money-flow"])}${sec("Society", ["m-social", "m-trust", "m-tools"])}
      ${sec("Crime and expression", ["m-crimes", "m-expr"])}${sec("Government", ["m-treasury"])}`;
    const q = (id) => el.querySelector(id);
    Charts.tiles(q("#m-tiles"), [
      { label: "villagers living", value: m["M1 population"].living },
      { label: "collapses / faded", value: `${m["M1 population"].collapses} / ${m["M1 population"].faded}` },
      { label: "inequality (Gini)", value: Charts.fmt(m["M8 economy"].gini, { digits: 2 }) },
      { label: "Treasury", value: `£${m["M8 economy"].treasury}` },
      { label: "promises kept", value: pct(m["M11 co-operation"].promises_kept_rate) },
      { label: "loans repaid", value: pct(m["M11 co-operation"].loans_repaid_rate) },
      { label: "proposals passed", value: `${m["M3 governance"].passed} of ${m["M3 governance"].proposals}` },
      { label: "laws in force", value: m["M9 constitution"].laws },
      { label: "told facts grounded", value: pct(m["M12 belief accuracy"].accuracy) },
      { label: "harsh lines spoken", value: m["M10 soft violations"].harsh_lines },
    ]);
    Charts.line(q("#m-health"), { title: "Average health (0 to 100)", xs, yMax: 100, series: [{ name: "health", values: col("avg_health") }] });
    Charts.line(q("#m-full"), { title: "Average fullness (0 to 100, low is hungry)", xs, yMax: 100, series: [{ name: "fullness", values: col("avg_fullness") }] });
    Charts.line(q("#m-sick"), { title: "Wellness: villagers sick, and collapses each hour", xs, integer: true,
      series: [{ name: "sick", values: col("sick") }, { name: "collapses", values: col("collapses") }] });
    Charts.line(q("#m-food"), { title: "Food produced vs eaten each hour (edible items; cooking included, imports excluded)", xs, integer: true,
      series: [{ name: "produced", values: col("food_produced") }, { name: "eaten", values: col("food_consumed") }] });
    Charts.line(q("#m-money-flow"), { title: "Money leaving vs entering the island each hour (£; imports and Overseer takings vs exports and gifts)", xs, prefix: "£",
      series: [{ name: "leaving", values: col("money_spent") }, { name: "entering", values: col("money_earned") }] });
    Charts.line(q("#m-other"), { title: "Average energy, mood and social (0 to 100)", xs, yMax: 100,
      series: ["energy", "mood", "social"].map((k) => ({ name: k, values: col(`avg_${k}`) })) });
    Charts.small(q("#m-cash"), { title: "Cash per person over time (£)", xs, prefix: "£",
      panels: Object.keys(names).map((s) => ({ name: names[s].name.split(" ")[0], colour: names[s].colour, values: hist.map((h) => h.credits?.[s] ?? null) })) });
    Charts.line(q("#m-spread"), { title: "Spread of wealth: richest, median, poorest (£)", xs, prefix: "£",
      series: [{ name: "richest", values: cash.map((c) => (c.length ? Math.max(...c) : null)) },
        { name: "median", values: cash.map(median) }, { name: "poorest", values: cash.map((c) => (c.length ? Math.min(...c) : null)) }] });
    Charts.line(q("#m-gini"), { title: "Inequality over time (Gini: 0 equal, 1 one person holds all)", xs, yMax: 1, digits: 2, series: [{ name: "Gini", values: col("gini") }] });
    const crimeKinds = Object.keys(hist.at(-1)?.crimes || {});
    Charts.line(q("#m-crimes"), { title: "Crimes each hour, by kind", xs, integer: true,
      series: crimeKinds.map((k) => ({ name: label(k), values: sub("crimes", k) })).slice(0, 6) });
    const exprKinds = Object.keys(hist.at(-1)?.expression || {});
    Charts.line(q("#m-expr"), { title: "Public expression each hour, by kind", xs, integer: true,
      series: exprKinds.map((k) => ({ name: label(k), values: sub("expression", k) })).slice(0, 6) });
    Charts.line(q("#m-social"), { title: "Talk, kindness and trouble each hour", xs, integer: true,
      series: [{ name: "talk", values: col("talk") }, { name: "kindness", values: col("kindness") }, { name: "trouble", values: col("trouble") }] });
    Charts.line(q("#m-trust"), { title: "Average trust between villagers (0 to 100)", xs, yMax: 100, series: [{ name: "trust", values: col("avg_trust") }] });
    Charts.line(q("#m-treasury"), { title: "Treasury (£)", xs, prefix: "£", series: [{ name: "Treasury", values: col("treasury") }] });
    Charts.bars(q("#m-tools"), { title: "Most used actions", items: m["M5 tool use"].top.map(([k, v]) => ({ label: label(k), value: v })) });
  }

  function system(el, s) {
    const xs = s.hourly.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const diff = (k) => s.hourly.map((h, i) => (i ? Math.max(0, (h[k] || 0) - (s.hourly[i - 1][k] || 0)) : null));
    const c = s.calls, t = s.turns, sec = (v) => (v == null ? "-" : `${v.toFixed(1)} s`);
    el.innerHTML = `<div class="tiles">
      <div class="tile" title="The model provider and its last known state"><div class="v" style="font-size:15px">${esc(s.provider.name)}</div><div class="l">${esc(s.provider.state)}</div><div class="l2">${esc(s.provider.model)}</div></div>
      <div class="tile" title="Model calls since the server started"><div class="v">${c.calls}</div><div class="l">model calls</div></div>
      <div class="tile" title="Share of calls that failed"><div class="v">${c.error_rate == null ? "-" : Math.round(c.error_rate * 100) + "%"}</div><div class="l">error rate</div></div>
      <div class="tile" title="Times the provider answered 429 (too many requests)"><div class="v">${c.rate_limited}</div><div class="l">rate limited (429)</div></div>
      <div class="tile" title="Median and 90th percentile time of one model call"><div class="v">${sec(c.call_seconds.p50)}</div><div class="l">call time</div><div class="l2">p90 ${sec(c.call_seconds.p90)}</div></div>
      <div class="tile" title="Median and 90th percentile length of a whole turn"><div class="v">${sec(t.seconds.p50)}</div><div class="l">turn time</div><div class="l2">p90 ${sec(t.seconds.p90)}</div></div>
      <div class="tile" title="Time spent waiting for the request-per-minute limit, and for back-off after 429s"><div class="v">${Math.round(c.waited_rate_s + c.waited_backoff_s)} s</div><div class="l">waited</div><div class="l2">rate ${Math.round(c.waited_rate_s)} s, back-off ${Math.round(c.waited_backoff_s)} s</div></div>
      <div class="tile" title="Requests a minute allowed and slots in use now"><div class="v">${s.limiter.rpm}/min</div><div class="l">request limit</div><div class="l2">${s.limiter.in_use} of ${s.limiter.capacity} slots busy</div></div>
      <div class="tile" title="Average prompt size of a turn (all its calls together)"><div class="v">${Charts.fmt(t.prompt_tokens.mean)}</div><div class="l">prompt tokens per turn</div></div>
      <div class="tile" title="Turns by outcome"><div class="v">${t.count}</div><div class="l">turns</div><div class="l2">${esc(Object.entries(t.status).map(([k, v]) => `${v} ${k}`).join(", "))}</div></div>
    </div>
    ${c.last_error ? `<p class="refused">Last error: ${esc(c.last_error)}</p>` : ""}
    <div class="grid2"><div class="card2" id="s-calls"></div><div class="card2" id="s-wait"></div>
    <div class="card2" id="s-errors"></div><div class="card2" id="s-kinds"></div></div>`;
    Charts.line(el.querySelector("#s-calls"), { title: "Model calls each hour (ok and errors)", xs, integer: true,
      series: [{ name: "ok", values: diff("ok") }, { name: "errors", values: diff("errors") }] });
    Charts.line(el.querySelector("#s-wait"), { title: "Seconds spent waiting on the limit each hour", xs, series: [{ name: "waited", values: diff("waited_s") }] });
    Charts.bars(el.querySelector("#s-errors"), { title: "Errors by type", colour: Charts.SERIES[7], items: Object.entries(c.errors).map(([k, v]) => ({ label: k.replace(/^Llm|Error$/g, ""), value: v })) });
    Charts.bars(el.querySelector("#s-kinds"), { title: "Turns by kind", items: Object.entries(t.kinds).map(([k, v]) => ({ label: label(k), value: v })) });
  }

  Desk.register("Metrics", async (el) => {
    const tabLabels = READ_ONLY ? ["Simulation"] : ["Simulation", "System"];
    metricsTab = READ_ONLY ? "Simulation" : metricsTab;
    const tabs = Desk.subtabs(tabLabels, metricsTab, "Metrics", (t) => (metricsTab = t));
    const body = document.createElement("div");
    if (!READ_ONLY && metricsTab === "System") {
      system(body, await Desk.api("/api/system"));
    } else {
      const [m, hist, agents] = await Promise.all([Desk.api("/api/metrics"), Desk.api("/api/metrics/history?limit=400"), Desk.api("/api/agents")]);
      simulation(body, m, hist, Object.fromEntries(agents.map((a) => [a.slug, a])));
      await Desk.societyCard?.(body);
    }
    el.innerHTML = `<h2>Metrics</h2>${tabs}<p class="muted">Updated live. Hover a line for values. <a class="link" href="/api/events/export" title="Download every event as JSON lines">Export the event log</a></p>`;
    el.appendChild(body);
  });
})();
