// The Town page's voting parts (doc 25), shared by the Chamber (the ballot on the floor) and
// the Laws tab (the record of votes): a proposal with its tally, a decided proposal, the open
// election for governor, and this week's budget. "Who voted" rows are for the Overseer only:
// villagers never see another villager's vote unless it is told to them.
"use strict";
(() => {
  const { esc } = Desk;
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

  const living = (people) => (people || []).filter((a) => a.body?.status !== "dead");
  const names = (list) => list.length ? list.map((s) => Desk.who(s)).join(", ") : '<span class="muted">nobody</span>';

  // Who voted yes, no and abstain; on an open proposal also who has not voted yet.
  function roll(p, people, open) {
    const v = p.votes || {};
    const by = (c) => Object.keys(v).filter((s) => v[s] === c);
    const rows = [["Yes", by("yes")], ["No", by("no")], ["Abstain", by("abstain")]];
    if (open) rows.push(["Not yet", living(people).map((a) => a.slug).filter((s) => !(s in v))]);
    return `<details class="roll"><summary>Who voted (${Object.keys(v).length} of ${living(people).length || "?"})</summary>
      ${rows.map(([l, list]) => `<p><b>${l}</b> ${names(list)}</p>`).join("")}</details>`;
  }

  function card(p, rules, people) {
    const comments = p.comments || [], voters = living(people).length;
    return `<article class="bill">
      <header><span class="bill-no">Proposal ${p.id}</span><span class="tag">${esc(p.kind.replace(/_/g, " "))}</span>
        <span class="muted">by ${Desk.who(p.author)} | closes ${esc(Desk.time(p.closes_round))}</span></header>
      <p class="bill-text" title="${esc(p.text)}">${esc(p.text)}</p>${voteBar(tally(p.votes), rules.pass_share, voters)}
      <div class="bill-more">${roll(p, people, true)}${comments.length ? `<details class="debate"><summary>Debate (${comments.length})</summary>${comments.map((c) =>
        `<p><b>${Desk.who(c.author)}</b>: ${esc(c.text)}</p>`).join("")}</details>` : ""}</div></article>`;
  }

  // A request to the governor while votes are suspended: no tally, only who asked and until when.
  function request(p) {
    return `<article class="bill request"><header><span class="bill-no">Request ${p.id}</span><span class="tag">${esc(p.kind.replace(/_/g, " "))}</span>
        <span class="muted">by ${Desk.who(p.author)} | until ${esc(Desk.time(p.closes_round))}</span></header>
      <p class="bill-text" title="${esc(p.text)}">${esc(p.text)}</p><p class="muted">For the governor to grant or refuse.</p><div class="bill-more"></div></article>`;
  }

  function decided(p, people) {
    const t = tally(p.votes);
    return `<li><span class="badge ${p.status === "passed" ? "pass" : "fail"}">${esc(p.status)}</span>
      <span class="d-text">${esc(p.text)}</span><span class="muted">#${p.id} by ${Desk.who(p.author)} | ${t.yes}-${t.no}</span>${roll(p, people, false)}</li>`;
  }

  function election(e) {
    const ev = Object.values(e.votes).reduce((m, c) => ((m[c] = (m[c] || 0) + 1), m), {});
    const total = Object.values(ev).reduce((a, b) => a + b, 0);
    return `<article class="bill election"><header><span class="bill-no">Election for governor</span><span class="tag live">open</span>
        <span class="muted">${esc(e.why || "")} Closes ${esc(Desk.time(e.closes))}.</span></header>
      ${e.candidates.length ? e.candidates.map((c) => `<div class="meter"><span>${Desk.who(c)}</span><div class="meter-bar"><i style="width:${pct(ev[c] || 0, total)}%"></i></div><b>${ev[c] || 0}</b></div>`).join("")
        : '<p class="muted">No candidates yet. Anyone may stand at the Government Hall.</p>'}
      ${e.candidates.length ? `<details class="roll"><summary>Who voted (${total})</summary>${e.candidates.map((c) =>
        `<p><b>${Desk.who(c)}</b> ${names(Object.keys(e.votes).filter((s) => e.votes[s] === c))}</p>`).join("")}</details>` : ""}</article>`;
  }

  // The council's record: each item the governor put to it, its status and each vote.
  function council(items) {
    if (!(items || []).length) return "";
    const row = (i) => `<li><span class="badge ${i.status === "passed" ? "pass" : i.status === "failed" ? "fail" : ""}">${esc(i.status)}</span>
      <span class="d-text">#${i.id} ${esc(i.action)} ${esc(String(i.details?.amount ?? ""))}${i.details?.reason ? ` (${esc(i.details.reason)})` : ""}</span>
      <span class="muted">${Object.entries(i.votes || {}).map(([s, c]) => `${Desk.first(s)} ${esc(c)}`).join(", ") || "no votes yet"}</span></li>`;
    return `<details class="roll council-record"><summary>Council record (${items.length})</summary><ul class="decided">${items.map(row).join("")}</ul></details>`;
  }

  // "€3 of €20 aid, €0 of €30 repairs", or "not set".
  const budget = (b) => (b ? `€${b.spent.aid}/${b.caps.aid} aid, €${b.spent.repairs}/${b.caps.repairs} repairs` : "not set");

  window.Ballot = { tally, roll, card, request, decided, election, council, budget };
})();
