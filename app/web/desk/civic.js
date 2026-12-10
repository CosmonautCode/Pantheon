// The Town page's Civic life and Rules tabs (doc 25), in the same stone hall as the Chamber:
// the Watch House ledger, public works, the notice board (pinned parchment) and the paper; and
// the rules of government on a stone panel.
"use strict";
(() => {
  const { esc } = Desk;
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
  const panel = (title, inner, cls = "") => `<section class="cv-panel ${cls}"><h3 class="ch-role">${title}</h3><div class="cv-scroll">${inner}</div></section>`;
  const none = (text) => `<p class="ch-vacant">${esc(text)}</p>`;

  function render(t) {
    const ledger = t.complaints.length ? `<ul class="cv-ledger">${t.complaints.map((c) => `<li><span>${Desk.who(c.filer)} against ${Desk.who(c.accused)}</span>
        <span class="cv-what">${esc(c.what)}</span><span class="tag">${esc(c.ruling || c.status)}</span></li>`).join("")}</ul>` : none("No complaints. The ledger is clean.");
    const works = t.projects.length ? t.projects.map((p) => `<div class="cv-work"><b>${esc(p.name)}</b>
        <div class="meter-bar"><i style="width:${pct(p.parts_have, p.parts_needed)}%"></i></div>
        <span class="lw-meta">${p.parts_have} of ${p.parts_needed} parts | ${esc(p.status)}</span></div>`).join("") : none("No public works under way.");
    const notes = t.notices.length ? `<div class="cv-board">${t.notices.map((n, i) => `<div class="cv-note" style="--tilt:${((i * 37) % 7) - 3}deg">
        <b>${Desk.who(n.author)}</b><p>${esc(n.text)}</p></div>`).join("")}</div>` : none("The board is bare.");
    const paper = t.newspaper?.text ? `<pre class="cv-paper">${esc(t.newspaper.text)}</pre>` : none("No paper has been printed yet.");
    return `<div class="ch-hall cv-hall">
      ${Chamber.banner("ch-side left")}${Chamber.banner("ch-side right")}
      <h2 class="ch-name">Civic life</h2>
      <div class="cv-grid">${panel("The Watch House ledger", ledger)}${panel("Public works", works)}
        ${panel("The notice board", notes, "cv-wood")}${panel("The paper", paper)}</div></div>`;
  }

  function rules(t, ed) {
    return `<div class="ch-hall cv-hall">
      ${Chamber.banner("ch-side left")}${Chamber.banner("ch-side right")}
      <h2 class="ch-name">The rules of government</h2>
      <section class="cv-panel cv-rules town-rules ${ed.cls}"><div class="cv-head"><h3 class="ch-role">Voting, elections and sleep</h3>${ed.button}</div>
        <div class="cv-scroll">${Desk.townRules(t)}</div></section></div>`;
  }

  window.Civic = { render, rules };
})();
