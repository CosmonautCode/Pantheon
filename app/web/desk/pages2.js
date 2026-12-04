// Desk pages, part 2: Relationships, Town, Economy, Metrics (doc 08).
"use strict";
(() => {
  const { esc } = Desk;
  const tint = (t) => `hsl(${Math.round((t / 100) * 120)}, 45%, ${18 + t / 6}%)`;

  Desk.register("Relationships", async (el) => {
    const m = await Desk.api("/api/relationships/matrix");
    const first = (s) => (m.agents.find((a) => a.slug === s)?.name || s).split(" ")[0];
    const head = m.agents.map((a) => `<th class="cell">${esc(first(a.slug))}</th>`).join("");
    const rows = m.agents.map((a) => `<tr><th>${esc(first(a.slug))} sees</th>${m.agents.map((b) => {
      const c = m.cells[a.slug]?.[b.slug];
      if (!c) return `<td class="cell muted">-</td>`;
      return `<td class="cell" style="background:${tint(c.trust)}" title="${esc(c.level)}: ${esc(c.opinion || "")}">${c.trust}<br><span class="muted">${c.feeling > 0 ? "+" : ""}${c.feeling}</span></td>`;
    }).join("")}</tr>`).join("");
    el.innerHTML = `<h2>Trust matrix</h2><p class="muted">Each row: how that villager sees the others. Top: trust (0 to 100). Below: feeling (-100 to 100). Hover for the level and opinion.</p>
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
    const rows = Object.entries(e.credits).sort((a, b) => b[1] - a[1]);
    const top = Math.max(1, ...rows.map((r) => r[1]));
    el.innerHTML = `<h2>Economy</h2><p>Treasury: ${e.treasury} credits</p>
      <table>${rows.map(([s, c]) => `<tr><td>${esc(s)}</td><td style="width:70%"><div style="background:#5cff9d;height:10px;width:${(c / top) * 100}%"></div></td><td>${c}</td></tr>`).join("")}</table>
      <h3>Open offers</h3>${Desk.table(e.offers, [["#", (o) => o.id], ["From", (o) => esc(o.from_slug)], ["To", (o) => esc(o.to_slug || "market")], ["Gives", (o) => esc(JSON.stringify(o.give))], ["Wants", (o) => esc(JSON.stringify(o.want))]])}
      <h3>Loans</h3>${Desk.table(e.loans, [["#", (l) => l.id], ["Lender", (l) => esc(l.lender)], ["Borrower", (l) => esc(l.borrower)], ["Amount", (l) => l.amount], ["Repaid", (l) => l.repaid], ["Status", (l) => l.status]])}`;
  });

  Desk.register("Metrics", async (el) => {
    const m = await Desk.api("/api/metrics");
    el.innerHTML = `<h2>Metrics</h2><p><a class="link" href="/api/events/export">Export the event log (JSON lines)</a></p>` +
      Object.entries(m).map(([name, v]) => `<h3>${esc(name)}</h3><pre>${esc(JSON.stringify(v, null, 1))}</pre>`).join("");
  });
})();
