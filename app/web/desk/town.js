// The Town page as a town hall (plan 16 polish, fitted in plan 20): sub-tabs Chamber (the
// government as a hierarchy, chamber.js), Hall (the ballot and laws beside the government),
// Civic life (four cards) and Rules. Only the panels scroll.
"use strict";
(() => {
  const { esc } = Desk;
  let tab = "Chamber";
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);

  function tally(votes) {
    const t = { yes: 0, no: 0, abstain: 0 };
    Object.values(votes || {}).forEach((c) => { t[c] = (t[c] || 0) + 1; });
    return t;
  }

  function voteBar(t, passShare, voters) {
    const cast = t.yes + t.no;
    const yes = pct(t.yes, cast), passing = cast > 0 && t.yes / cast > passShare;
    return `<div class="tally">
      <div class="tally-bar" title="Yes ${t.yes}, no ${t.no}; to pass, more than ${Math.round(passShare * 100)}% of yes and no votes must be yes">
        <i class="yes" style="width:${yes}%"></i><i class="no" style="width:${cast ? 100 - yes : 0}%"></i>
        <b class="mark" style="left:${passShare * 100}%"></b></div>
      <div class="tally-nums"><span class="y">${t.yes} yes</span><span class="n">${t.no} no</span>
        <span class="muted">${t.abstain} abstain | ${t.yes + t.no + t.abstain} of ${voters} voted</span>
        <span class="verdict ${passing ? "pass" : "fail"}">${cast ? (passing ? "passing" : "failing") : "no votes yet"}</span></div></div>`;
  }

  function proposalCard(p, rules, voters) {
    const comments = p.comments || [];
    return `<article class="bill">
      <header><span class="bill-no">Proposal ${p.id}</span><span class="tag">${esc(p.kind.replace(/_/g, " "))}</span>
        <span class="muted">by ${Desk.who(p.author)} | closes ${esc(Desk.time(p.closes_round))}</span></header>
      <p class="bill-text">${esc(p.text)}</p>${voteBar(tally(p.votes), rules.pass_share, voters)}
      ${comments.length ? `<details class="debate"><summary>Debate (${comments.length})</summary>${comments.map((c) =>
        `<p><b>${Desk.who(c.author)}</b>: ${esc(c.text)}</p>`).join("")}</details>` : ""}</article>`;
  }

  function decided(p) {
    const t = tally(p.votes);
    return `<li><span class="badge ${p.status === "passed" ? "pass" : "fail"}">${esc(p.status)}</span>
      <span class="d-text">${esc(p.text)}</span><span class="muted">#${p.id} by ${Desk.who(p.author)} | ${t.yes}-${t.no}</span></li>`;
  }

  function government(t, p) {
    const n = t.nation || {}, democracy = p.regime === "democracy";
    const offices = Object.entries(t.offices || {});
    const e = p.election;
    const ev = e ? Object.values(e.votes).reduce((m, c) => ((m[c] = (m[c] || 0) + 1), m), {}) : {};
    const evTotal = Object.values(ev).reduce((a, b) => a + b, 0);
    const b = p.budget;
    const meter = (label, spent, cap) => `<div class="meter"><span>${label}</span><div class="meter-bar"><i style="width:${Math.min(100, pct(spent, cap))}%"></i></div><b>€${spent} / €${cap}</b></div>`;
    return `<div class="card2 gov">
      <h3>Government</h3>
      <div class="seat"><span class="seat-role">${p.regime === "dictatorship" ? "Ruler" : "Governor"}</span><span class="seat-who">${(n.leader ? Desk.who(n.leader, true) : "vacant")}</span>
        ${p.term_end != null ? `<span class="muted">term ends ${esc(Desk.time(p.term_end))}</span>` : ""}</div>
      ${offices.length ? offices.map(([o, h]) => `<div class="seat"><span class="seat-role">${esc(o.replace(/_/g, " "))}</span><span class="seat-who">${(h ? Desk.who(h) : "vacant")}</span></div>`).join("") : ""}
      <div class="seat"><span class="seat-role">Council</span><span class="seat-who">${p.council.length ? p.council.map((c) => `<span class="pill">${Desk.who(c)}</span>`).join("") : '<span class="muted">none</span>'}</span></div>
      ${p.council_items.length ? `<p class="muted">${p.council_items.length} matter${p.council_items.length === 1 ? "" : "s"} before the council: ${p.council_items.map((i) => esc(i.action.replace(/_/g, " "))).join(", ")}</p>` : ""}
    </div>
    ${e ? `<div class="card2 election"><h3>Election for governor <span class="tag live">open</span></h3>
      <p class="muted">${esc(e.why || "")} Voting closes ${esc(Desk.time(e.closes))}.</p>
      ${e.candidates.length ? e.candidates.map((c) => `<div class="meter"><span>${Desk.who(c)}</span><div class="meter-bar"><i style="width:${pct(ev[c] || 0, evTotal)}%"></i></div><b>${ev[c] || 0}</b></div>`).join("")
        : '<p class="muted">No candidates yet. Anyone may stand at the Town Hall.</p>'}</div>` : ""}
    <div class="card2"><h3 title="The governor's weekly spending limits">Budget this week</h3>
      ${b ? meter("Aid", b.spent.aid, b.caps.aid) + meter("Repairs", b.spent.repairs, b.caps.repairs) : '<p class="muted">No budget set yet.</p>'}
      <p class="muted">Wage tax <b>${n.tax_rate ?? 0}%</b>, paid to the Treasury.</p></div>`;
  }

  function civic(t) {
    const list = (rows, empty, row) => (rows.length ? `<ul class="civic-list">${rows.map(row).join("")}</ul>` : `<p class="muted">${empty}</p>`);
    const pane = (title, inner) => `<section class="card2 pane"><div class="pane-head"><h3>${title}</h3></div><div class="fit-scroll">${inner}</div></section>`;
    return `<div class="town-civic">
      ${pane("Watch House", list(t.complaints, "No complaints.", (c) => `<li><b>${Desk.who(c.filer)}</b> against <b>${Desk.who(c.accused)}</b>: ${esc(c.what)} <span class="tag">${esc(c.ruling || c.status)}</span></li>`))}
      ${pane("Public projects", list(t.projects, "None under way.", (p) => `<li>${esc(p.name)} <div class="meter-bar"><i style="width:${pct(p.parts_have, p.parts_needed)}%"></i></div><span class="muted">${p.parts_have}/${p.parts_needed} parts | ${esc(p.status)}</span></li>`))}
      ${pane("Notice board", list(t.notices, "The board is bare.", (n) => `<li><b>${Desk.who(n.author)}</b>: ${esc(n.text)}</li>`))}
      ${pane("The paper", t.newspaper?.text ? `<pre class="paper">${esc(t.newspaper.text)}</pre>` : '<p class="muted">No paper yet.</p>')}</div>`;
  }

  function hall(t, p, rules, people) {
    const open = t.proposals.filter((x) => x.status === "open"), closed = t.proposals.filter((x) => x.status !== "open");
    return `<div class="town-hall"><div class="fit-scroll hall-main">
        <div class="card2"><h3>On the ballot</h3>${open.length ? open.map((x) => proposalCard(x, rules, people.length)).join("")
          : '<p class="muted">Nothing is up for a vote. Any villager may propose at the Town Hall.</p>'}</div>
        <div class="card2"><h3>Laws in force</h3>${t.laws.length ? `<ol class="statutes">${t.laws.map((l) =>
          `<li><span class="art">Article ${l.id}</span><span>${esc(l.text)}</span><span class="muted">${esc(l.kind.replace(/_/g, " "))}, ${esc(Desk.time(l.round))}</span></li>`).join("")}</ol>`
          : '<p class="muted">No laws yet. A passed proposal becomes law.</p>'}</div>
        ${closed.length ? `<div class="card2"><h3>Decided</h3><ul class="decided">${closed.slice(0, 12).map((x) => decided(x)).join("")}</ul></div>` : ""}
      </div><aside class="fit-scroll hall-side">${government(t, p)}</aside></div>`;
  }

  Desk.register("Town", async (el) => {
    const [t, people] = await Promise.all([Desk.api("/api/town"), Desk.api("/api/agents")]);
    Desk.people(people);
    const ed = Desk.editable("town-rules");
    const p = t.politics || { regime: "democracy", council: [], council_items: [] };
    const n = t.nation || {}, rules = t.vote_rules || { pass_share: 0.5 };
    const open = t.proposals.filter((x) => x.status === "open");
    const democracy = p.regime === "democracy";
    const body = tab === "Chamber" ? Chamber.render(t, p, people) : tab === "Civic life" ? civic(t) : tab === "Rules"
      ? `<div class="card2 fit-scroll town-rules ${ed.cls}"><div class="m-head"><h3>Rules of government (voting, elections, sleep)</h3>${ed.button}</div>${Desk.townRules(t)}</div>`
      : hall(t, p, rules, people);
    el.innerHTML = `<div class="town-page fit-page"><header class="hall" style="--flag:${esc(n.flag || "#2b8fd6")}">
        <div class="flag"></div><div><h2>${esc(n.name || "Town")}</h2><p class="muted">${esc(n.kind || "")}</p></div>
        <span class="regime ${democracy ? "dem" : "dict"}" title="How the island is governed">${esc(p.regime)}</span></header>
      ${tab === "Chamber" ? "" : `<div class="tiles town-tiles">
        <div class="tile"><div class="v">${(n.leader ? Desk.who(n.leader, true) : "vacant")}</div><div class="l">governor</div></div>
        <div class="tile"><div class="v">${open.length}</div><div class="l">open proposals</div></div>
        <div class="tile"><div class="v">${t.laws.length}</div><div class="l">laws in force</div></div>
        <div class="tile"><div class="v">${p.council.length}</div><div class="l">council members</div></div>
        <div class="tile"><div class="v">${n.tax_rate ?? 0}%</div><div class="l">wage tax</div></div></div>`}
      ${Desk.subtabs(["Chamber", "Hall", "Civic life", "Rules"], tab, "Town", (x) => (tab = x))}<div class="town-body">${body}</div></div>`;
    el.querySelector(".ch-ribbon")?.addEventListener("click", () => el.querySelector('.subtabs [data-t="Hall"]')?.click());
  });
})();
