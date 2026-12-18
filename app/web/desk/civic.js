// The Town page's Civic life and Rules tabs (doc 25), in the same stone hall as the Chamber:
// the Watch House ledger, public works, the notice board (pinned parchment) and the paper; and
// the rules of government on a stone panel.
"use strict";
(() => {
  const { esc } = Desk;
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
  const panel = (title, inner, cls = "") => `<section class="cv-panel ${cls}"><h3 class="ch-role">${title}</h3><div class="cv-scroll">${inner}</div></section>`;
  const none = (text) => `<p class="ch-vacant">${esc(text)}</p>`;
  const NOTE_SHORT = 240; // characters shown whole; a longer notice folds to its first lines

  // One complaint of the Watch House ledger: who against whom, its state and day on one line;
  // the complaint, then the Warden's ruling, each on full lines below. The ruling's "Upheld:" or
  // "Dismissed:" is dropped, as the state already says it.
  const complaint = (c) => {
    const bare = (c.ruling || "").replace(/^(Upheld|Dismissed):\s*/, "");
    const ruling = bare.charAt(0).toUpperCase() + bare.slice(1);
    const when = c.ruled_round != null ? `ruled ${Desk.time(c.ruled_round)}` : `filed ${Desk.time(c.round)}`;
    return `<li class="cv-case"><div class="cv-case-head"><span class="cv-who">${Desk.who(c.filer)} <i>against</i> ${Desk.who(c.accused)}</span>
      <span class="cv-state ${esc(c.status)}">${esc(c.status)}</span><span class="cv-when">${when}</span></div>
      <p class="cv-what">"${esc(c.what)}"</p>${ruling ? `<p class="cv-ruling"><b>Ruling</b> ${esc(ruling)}</p>` : ""}</li>`;
  };

  function render(t) {
    const ledger = t.complaints.length ? `<ul class="cv-ledger">${t.complaints.map(complaint).join("")}</ul>` : none("No complaints. The ledger is clean.");
    const works = t.projects.length ? t.projects.map((p) => `<div class="cv-work"><b>${esc(p.name)}</b>
        <div class="meter-bar"><i style="width:${pct(p.parts_have, p.parts_needed)}%"></i></div>
        <span class="lw-meta">${p.parts_have} of ${p.parts_needed} parts | ${esc(p.status)}</span></div>`).join("") : none("No public works under way.");
    // A long notice shows its first lines; a click opens the whole text (a <details>, no script).
    const note = (n, i) => {
      const tilt = `style="--tilt:${((i * 37) % 7) - 3}deg"`, body = `<b>${Desk.who(n.author)}</b><p>${esc(n.text)}</p>`;
      return n.text.length > NOTE_SHORT
        ? `<details class="cv-note long" ${tilt}><summary title="Click to read all">${body}</summary></details>`
        : `<div class="cv-note" ${tilt}>${body}</div>`;
    };
    const notes = t.notices.length ? `<div class="cv-board">${t.notices.map(note).join("")}</div>` : none("The board is bare.");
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
