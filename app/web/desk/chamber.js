// The Chamber (doc 25): the Town page's first sub-tab. The government as a round council hall:
// the Governor under the nation's banner, the Council below, then the Treasurer and the
// Watchman (and the Constable when there is one), with the government type and the wage tax on
// plinths at the foot, and between them the floor of the house: the ballot (ballot.js). Drawn
// in HTML and CSS; the banners are inline SVG.
"use strict";
(() => {
  const { esc } = Desk;

  // The temple emblem in gold on a hanging cloth in the flag's colour, with a fringe.
  const banner = (cls) => `<svg class="${cls}" viewBox="0 0 120 200" preserveAspectRatio="xMidYMin meet" aria-hidden="true">
    <rect x="2" y="0" width="116" height="6" rx="3" class="pole"/>
    <path d="M10 6 H110 V170 L60 196 L10 170 Z" class="cloth"/>
    <path d="M10 6 H110 V170 L60 196 L10 170 Z" class="trim"/>
    <g class="emblem" transform="translate(60 92)">
      <path d="M-30 -14 L0 -34 L30 -14 Z"/><rect x="-32" y="-12" width="64" height="5"/>
      ${[-24, -12, 0, 12, 24].map((x) => `<rect x="${x - 3}" y="-5" width="6" height="30"/>`).join("")}
      <rect x="-34" y="26" width="68" height="5"/><rect x="-38" y="32" width="76" height="5"/></g></svg>`;

  // A seat: its title, who holds it, and a note (a term, an open election).
  function seat(role, slug, people, { rank = "", note = "", empty = "vacant" } = {}) {
    const holder = slug && people.find((a) => a.slug === slug);
    const dead = holder?.body?.status === "dead";
    const who = !slug ? `<span class="ch-vacant">${esc(empty)}</span>`
      : dead ? `<span class="ch-vacant">vacant (${esc(Desk.first(slug))} died)</span>` : Desk.who(slug, true);
    return `<div class="ch-seat ${rank}"><span class="ch-role">${esc(role)}</span><span class="ch-who">${who}</span>
      ${note ? `<span class="ch-note">${note}</span>` : ""}</div>`;
  }

  const plinth = (label, value, title, cls = "") =>
    `<div class="ch-plinth" title="${esc(title)}"><span class="ch-role">${esc(label)}</span><b class="${cls}">${esc(value)}</b></div>`;

  // The floor of the house: the open election and every proposal still being voted on.
  function floor(t, p, rules, people) {
    const open = t.proposals.filter((x) => x.status === "open");
    const items = (p.election ? Ballot.election(p.election) : "") + open.map((x) => Ballot.card(x, rules, people)).join("");
    return `<section class="ch-ballot"><h3 class="ch-role">On the floor of the house</h3>
      <div class="ch-bills">${items || '<p class="ch-vacant">Nothing is up for a vote. Any villager may propose at the Government Hall.</p>'}</div></section>`;
  }

  function render(t, p, people, rules) {
    const n = t.nation || {}, offices = t.offices || {}, regime = p.regime || "democracy";
    const ruler = regime === "dictatorship";
    const term = p.term_end != null ? `term ends ${esc(Desk.time(p.term_end))}` : "";
    const vote = p.election ? `<span class="ch-ribbon" title="The election is on the floor below">Election open</span>` : "";
    const council = ruler ? `<div class="ch-seat ch-dissolved"><span class="ch-role">Council</span><span class="ch-vacant">dissolved by decree</span></div>`
      : [0, 1].map((i) => seat("Councillor", p.council[i], people)).join("");
    const constable = offices.constable ? seat("Constable", offices.constable, people) : "";
    return `<div class="ch-hall">
        ${banner("ch-side left")}${banner("ch-side right")}
        <div class="ch-crest">${banner("ch-banner")}<h2 class="ch-name">${esc(n.name || "The Republic")}</h2></div>
        <div class="ch-tier">${seat(ruler ? "Ruler" : "Governor", n.leader, people, { rank: "ch-head", note: [term, vote].filter(Boolean).join(" "), empty: "vacant: awaiting an election" })}</div>
        <div class="ch-tier">${council}</div>${ruler ? "" : Ballot.council(p.council_record)}
        <div class="ch-tier ch-wide">${seat("Treasurer", offices.treasurer, people)}${constable}${seat("Watchman", t.watchman, people)}</div>
        ${floor(t, p, rules, people)}
        <div class="ch-floor">${plinth("Government", regime, "How the island is governed")}${plinth("Wage tax", `${n.tax_rate ?? 0}%`, "Paid on wages into the Treasury")}${plinth("Budget this week", Ballot.budget(p.budget), "The governor's weekly spending limits", "ch-small")}</div>
      </div>`;
  }

  window.Chamber = { render, banner };
})();
