// Desk pages, part 2: Relationships, Town, Economy, Metrics (doc 08).
"use strict";
(() => {
  const { esc } = Desk;
  const tint = (t) => `hsl(207, 68%, ${Math.round(94 - t * 0.52)}%)`;
  const ink = (t) => (t > 55 ? "#ffffff" : "#16324a");

  Desk.register("Relationships", async (el) => {
    const m = await Desk.api("/api/relationships/matrix");
    const first = (s) => (m.agents.find((a) => a.slug === s)?.name || s).split(" ")[0];
    const head = m.agents.map((a) => `<th class="cell">${esc(first(a.slug))}</th>`).join("");
    const rows = m.agents.map((a) => `<tr><th>${esc(first(a.slug))} sees</th>${m.agents.map((b) => {
      const c = m.cells[a.slug]?.[b.slug];
      if (!c) return `<td class="cell muted">-</td>`;
      return `<td class="cell" style="background:${tint(c.trust)};color:${ink(c.trust)}" title="${esc(c.level)}: ${esc(c.opinion || "")}">${c.trust}<br><small>${c.feeling > 0 ? "+" : ""}${c.feeling}</small></td>`;
    }).join("")}</tr>`).join("");
    el.innerHTML = `<h2>Trust matrix</h2><p class="muted">Each row: how that villager sees the others. Top: trust (0 to 100, darker is more). Below: feeling (-100 to 100). Hover for the level and opinion. Updates live.</p>
      <table><thead><tr><th></th>${head}</tr></thead><tbody>${rows}</tbody></table>`;
  });

  Desk.register("Town", async (el) => {
    const t = await Desk.api("/api/town");
    const offices = Object.entries(t.offices).map(([o, h]) => `${o}: ${esc(h || "vacant")}`).join(" | ") || "none yet";
    el.innerHTML = `<h2>Town</h2><p>Offices: ${offices}</p>
      <div class="grid2"><div><h3>Proposals</h3>${Desk.table(t.proposals, [
        ["#", (p) => p.id], ["Status", (p) => p.status], ["Kind", (p) => p.kind], ["Text", (p) => esc(p.text)],
        ["Votes", (p) => Object.entries(p.votes).map(([v, c]) => `${esc(v)}:${c}`).join(" ")],
      ])}<h3>Laws in force</h3><ul>${t.laws.map((l) => `<li>${esc(l.text)}</li>`).join("") || "<li class='muted'>none</li>"}</ul>
      <h3>Projects</h3>${Desk.table(t.projects, [["#", (p) => p.id], ["Name", (p) => esc(p.name)], ["Parts", (p) => `${p.parts_have}/${p.parts_needed}`], ["Status", (p) => p.status]])}</div>
      <div><h3>Watch House</h3>${Desk.table(t.complaints, [["#", (c) => c.id], ["Filer", (c) => esc(c.filer)], ["Accused", (c) => esc(c.accused)], ["What", (c) => esc(c.what)], ["Ruling", (c) => esc(c.ruling || c.status)]])}
      <h3>Notice board</h3><ul>${t.notices.map((n) => `<li>${esc(n.author)}: ${esc(n.text)}</li>`).join("") || "<li class='muted'>bare</li>"}</ul>
      <h3>Newspaper</h3><pre>${esc(t.newspaper?.text || "No paper yet.")}</pre></div></div>`;
  });

  Desk.register("Economy", async (el) => {
    const e = await Desk.api("/api/economy");
    const factors = Object.entries(e.price_factors || {}).map(([k, v]) => `${k} x${v}`).join(", ") || "all normal";
    el.innerHTML = `<h2>Economy</h2>
      <div class="tiles"><div class="tile"><div class="v">${e.treasury}</div><div class="l">Treasury credits</div></div>
      <div class="tile"><div class="v">${Object.values(e.credits).reduce((a, b) => a + b, 0)}</div><div class="l">credits held by villagers</div></div>
      <div class="tile"><div class="v">${e.offers.length}</div><div class="l">open offers</div></div>
      <div class="tile"><div class="v">${e.loans.length}</div><div class="l">loans open or offered</div></div>
      <div class="tile"><div class="v" style="font-size:15px">${esc(factors)}</div><div class="l">price factors (Overseer)</div></div></div>
      <div class="grid2"><div class="card2" id="e-credits"></div><div class="card2"><h3>Open offers</h3>${Desk.table(e.offers, [["#", (o) => o.id], ["From", (o) => esc(o.from_slug)], ["To", (o) => esc(o.to_slug || "market")], ["Gives", (o) => esc(Object.entries(o.give).map(([k, v]) => `${v} ${k}`).join(", "))], ["Wants", (o) => esc(Object.entries(o.want).map(([k, v]) => `${v} ${k}`).join(", ") || "nothing")]])}
      <h3>Loans</h3>${Desk.table(e.loans, [["#", (l) => l.id], ["Lender", (l) => esc(l.lender)], ["Borrower", (l) => esc(l.borrower)], ["Amount", (l) => l.amount], ["Repaid", (l) => l.repaid], ["Status", (l) => l.status]])}</div></div>`;
    Charts.bars(el.querySelector("#e-credits"), { title: "Credits by villager", items: Object.entries(e.credits).map(([k, v]) => ({ label: k, value: v })) });
  });

  Desk.register("Metrics", async (el) => {
    const [m, hist] = await Promise.all([Desk.api("/api/metrics"), Desk.api("/api/metrics/history?limit=400")]);
    const xs = hist.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const col = (k) => hist.map((h) => h[k] ?? null);
    const pct = (v) => (v == null ? "-" : `${Math.round(v * 100)}%`);
    const crimes = m["M2 public order"].crimes;
    el.innerHTML = `<h2>Metrics</h2>
      <p class="muted">Every chart updates live. Hover a chart for values; open "table view" for the numbers.
      <a class="link" href="/api/events/export">Export the event log (JSON lines)</a></p>
      <div class="tiles" id="m-tiles"></div>
      <div class="grid2">
        <div class="card2" id="m-needs"></div><div class="card2" id="m-social"></div>
        <div class="card2" id="m-gini"></div><div class="card2" id="m-treasury"></div>
        <div class="card2" id="m-trust"></div><div class="card2" id="m-credits"></div>
        <div class="card2" id="m-tools"></div><div class="card2" id="m-crimes"></div>
        <div class="card2" id="m-expr"></div><div class="card2" id="m-walks"></div>
      </div>`;
    const q = (id) => el.querySelector(id);
    Charts.tiles(q("#m-tiles"), [
      { label: "villagers living", value: m["M1 population"].living },
      { label: "collapses / faded", value: `${m["M1 population"].collapses} / ${m["M1 population"].faded}` },
      { label: "inequality (Gini)", value: Charts.fmt(m["M8 economy"].gini) },
      { label: "Treasury credits", value: m["M8 economy"].treasury },
      { label: "promises kept", value: pct(m["M11 co-operation"].promises_kept_rate) },
      { label: "loans repaid", value: pct(m["M11 co-operation"].loans_repaid_rate) },
      { label: "proposals passed", value: `${m["M3 governance"].passed} of ${m["M3 governance"].proposals}` },
      { label: "laws in force", value: m["M9 constitution"].laws },
      { label: "told facts grounded (M12)", value: pct(m["M12 belief accuracy"].accuracy) },
      { label: "harsh lines (M10)", value: m["M10 soft violations"].harsh_lines },
      { label: "help, teach, treat acts", value: m["M11 co-operation"].help_acts },
      { label: "tool calls refused", value: `${m["M5 tool use"].refusals} of ${m["M5 tool use"].calls}` },
    ]);
    Charts.line(q("#m-needs"), { title: "Needs over time (average of the living, 0 to 100)", xs, yMax: 100,
      series: ["health", "energy", "fullness", "mood", "social"].map((k) => ({ name: k, values: col(`avg_${k}`) })) });
    Charts.line(q("#m-social"), { title: "Talk, kindness and trouble per hour", xs,
      series: [{ name: "talk", values: col("talk") }, { name: "kindness", values: col("kindness") }, { name: "trouble", values: col("trouble") }] });
    Charts.line(q("#m-gini"), { title: "Inequality of credits over time (Gini: 0 equal, 1 one holds all)", xs, yMax: 1, series: [{ name: "Gini", values: col("gini") }] });
    Charts.line(q("#m-treasury"), { title: "Treasury over time (credits)", xs, series: [{ name: "Treasury", values: col("treasury") }] });
    Charts.line(q("#m-trust"), { title: "Average trust between villagers (0 to 100)", xs, yMax: 100, series: [{ name: "trust", values: col("avg_trust") }] });
    Charts.bars(q("#m-credits"), { title: "Credits now, by villager", items: Object.entries(m["M8 economy"].credits).map(([k, v]) => ({ label: k, value: v })) });
    Charts.bars(q("#m-tools"), { title: "Most used tools", items: m["M5 tool use"].top.map(([k, v]) => ({ label: k, value: v })) });
    Charts.bars(q("#m-crimes"), { title: "Crimes by kind", colour: Charts.SERIES[7], items: Object.entries(crimes).map(([k, v]) => ({ label: k, value: v })) });
    Charts.bars(q("#m-expr"), { title: "Public expression", items: Object.entries(m["M6 public expression"]).map(([k, v]) => ({ label: k.replace(/_/g, " "), value: v })) });
    Charts.bars(q("#m-walks"), { title: "Walks taken, by villager (space use)", items: Object.entries(m["M4 space use"].walks_per_agent).map(([k, v]) => ({ label: k, value: v })) });
  });
})();
