// Desk pages, part 2: Relationships (doc 08). Town is in town.js, Economy in economy.js,
// Insights (was Metrics) in insights.js.
"use strict";
(() => {
  const { esc } = Desk;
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
    const rows = order.map((a) => `<tr><th>${Desk.who(a.slug)}</th>${order.map((b, i) => {
      if (a.slug === b.slug) return `<td class="cell self" data-c="${i}"></td>`;
      const c = cell(a.slug, b.slug);
      if (!c) return `<td class="cell muted" data-c="${i}">-</td>`;
      const tip = `${first(a.slug)} about ${first(b.slug)}: ${c.level}, trust ${c.trust}, feeling ${c.feeling}, romance ${c.romance || 0}${c.opinion ? ". " + c.opinion : ""}`;
      return `<td class="cell rel" data-c="${i}" style="background:${Desk.tint(c)}" title="${esc(tip)}">${c.trust}<br><small>${c.feeling > 0 ? "+" : ""}${c.feeling}</small></td>`;
    }).join("")}${avgCell(felt(a.slug))}</tr>`).join("");
    const help = "Each row is how that villager sees the others. Top number: trust. Below: feeling. Hover a box for details. "
      + "The last column is how warmly they feel about others on average; the last row is how warmly the others feel about them.";
    el.innerHTML = `<div class="rel-page fit-page"><div class="m-head"><h2>Relationships</h2>
        <div class="legend"><span><i style="background:hsl(0,65%,78%)"></i>hostile</span><span><i style="background:hsl(45,65%,78%)"></i>neutral</span>
        <span><i style="background:hsl(125,65%,78%)"></i>close friends</span><span><i style="background:hsl(330,75%,80%)"></i>romance</span></div>
        <span class="help-dot" title="${esc(help)}">?</span>
        <label class="sort">Sort <select id="rel-sort">${Object.entries(SORTS).map(([k, v]) => `<option value="${k}" ${k === relSort ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
      <div class="card2 matrix-card"><table class="matrix"><thead><tr><th title="Each row sees the columns">rows see &rarr;</th>${head}<th class="cell avg">feels</th></tr></thead><tbody>${rows}
        <tr class="avg-row"><th>others feel</th>${order.map((b) => avgCell(given(b.slug))).join("")}<td></td></tr></tbody></table></div></div>`;
    el.querySelector("#rel-sort").onchange = (e) => { relSort = e.target.value; Desk.show("Relationships"); };
    const table = el.querySelector("table.matrix");
    if (table) table.onmouseover = (e) => { // light up the column under the pointer
      const i = e.target.closest?.("[data-c]")?.dataset.c;
      table.querySelectorAll(".col-on").forEach((c) => c.classList.remove("col-on"));
      if (i !== undefined) table.querySelectorAll(`[data-c="${i}"]`).forEach((c) => c.classList.add("col-on"));
    };
  });

})();
