// The Diplomacy tab of the Government page (plan 39; it was Abroad): one panel per nation, Malden
// and Altis, in the same stone hall as Civic life. Each shows its flag, our relation on a bar from
// -100 to +100 in seven levels (hover it: what the relation does now), its figures, the treaties,
// the letter that waits and the history between us. All of it comes from rules: no AI writes it.
"use strict";
window.Diplomacy = (() => {
  const { esc } = Desk;
  // The seven levels (functions/levels.py) and the lowest regard in each.
  const LEVELS = [["Hostile", -100], ["Dismissive", -75], ["Wary", -50], ["Neutral", -25], ["Cooperative", 25], ["Friendly", 50], ["Allied", 75]];
  const TONE = { Hostile: "#c8584c", Dismissive: "#cf7a4f", Wary: "#c9a45c", Neutral: "#8f9ca6", Cooperative: "#8fbf8a", Friendly: "#5fae7d", Allied: "#3f9a6c" };
  const TREATY = { trade: "Trade", aid: "Help in need", fishing: "Fishing border" };
  const NATURE = { greedy: "Greedy: tariffs and demands", proud: "Proud: never asks, easily hurt", kind: "Kind: gives and forgives", wary: "Wary: slow to trust" };
  const EVENT = { war: "At war across the sea: boat goods 25% dearer, ours sold 15% cheaper, help 2 hours later.", harvest: "A good harvest: food from the boat 15% cheaper.", strike: "Dockers on strike: the boat brings half its load, 15% dearer.", plague: "A plague: its medics cost half as much again and come 3 hours later." };
  const STARS = [...Array(7)].map((_, i) => { const a = (i / 7) * Math.PI * 2 - Math.PI / 2; return `<circle cx="${(18 + Math.cos(a) * 5.2).toFixed(2)}" cy="${(10 + Math.sin(a) * 5.2).toFixed(2)}" r="1.1" fill="#fff"/>`; }).join("");
  const FLAG = {
    malden: '<svg viewBox="0 0 30 20"><rect width="30" height="20" fill="#1f7a7a"/><rect y="6.5" width="30" height="7" fill="#f4f1e6"/><path d="M15 7.6 L15 12.6 L11.6 12.6 Z M15.8 8.4 L15.8 12.6 L18.6 12.6 Z" fill="#d4a23a"/></svg>',
    altis: `<svg viewBox="0 0 30 20"><rect width="30" height="20" fill="#1d2f6b"/><rect width="6" height="20" fill="#c9a43b"/>${STARS}</svg>`,
  };
  const KIND = { malden: "A trading republic of one island, led by an elected Speaker", altis: "A federal state of seven islands. Our helicopters, soldiers and supply boat come from Altis. We are not part of it" };

  function bar(n) {
    const at = ((n.regard + 100) / 200) * 100, sign = n.regard > 0 ? "+" : "";
    const tip = esc(`${n.level} (${sign}${n.regard}). ${effect(n)}`);
    const cells = LEVELS.map(([name, low], i) => {
      const high = i + 1 < LEVELS.length ? LEVELS[i + 1][1] : 101;
      return `<i class="${name === n.level ? "on" : ""}" style="--c:${TONE[name]};flex:${high - low}" title="${name}: ${low} to ${high - 1}"></i>`;
    }).join("");
    return `<div class="dp-rel" title="${tip}"><div class="dp-rel-head"><b style="color:${TONE[n.level]}">${n.level}</b><span>${sign}${n.regard}</span></div>
      <div class="dp-bar" role="meter" aria-label="Relation with ${esc(n.name)}" aria-valuemin="-100" aria-valuemax="100" aria-valuenow="${n.regard}" aria-valuetext="${n.level}">${cells}<b class="dp-mark" style="left:${at}%"></b></div>
      <div class="dp-ends"><span>Hostile</span><span>Neutral</span><span>Allied</span></div></div>`;
  }

  const row = (k, v) => `<tr><th>${k}</th><td>${v}</td></tr>`;
  const change = (f, what) => (Math.abs(f - 1) < 0.005 ? `${what} at the usual price` : `${what} ${Math.round(Math.abs(f - 1) * 100)}% ${f > 1 ? "dearer" : "cheaper"}`);
  const people = (n) => (n >= 1e6 ? `about ${(n / 1e6).toFixed(1)} million` : n.toLocaleString());

  function figures(n) {
    if (n.id === "altis") {
      return [row("Leader", `${esc(n.governor.title)} ${esc(n.governor.name)}`), row("Islands", n.islands), row("People", people(n.people)),
        row("Help sent to us", n.flights ? `${n.flights} flight${n.flights === 1 ? "" : "s"}, €${n.paid}` : "none yet"),
        n.arms ? row("Rifles at the Hall", `${n.arms} M16s, for the governor to hand out`) : ""].join("");
    }
    return [row("Leader", `Speaker ${esc(n.governor.name)}<br><span class="dp-dim">${NATURE[n.governor.character] || ""}</span>`),
      row("People", people(n.people)), row("Food", `${Math.round(n.food)} days`), row("Money", `€${n.money}`),
      row("Tariff on us", n.tariff ? `${n.tariff}%` : "none"), n.trouble ? row("Trouble", esc(n.trouble.words)) : ""].join("");
  }

  // What the relation does now, in words: the bar's tooltip.
  function effect(n) {
    if (n.id === "altis") {
      const hours = n.aid_hours === 1 ? "1 hour" : `${n.aid_hours} hours`;
      const now = `Help from Altis costs ${Math.round(n.aid_share * 100)}% of the usual price now and lands in ${hours}. Allied: 30% and 1 hour. Hostile: twice the price and 8 hours. Altis never refuses help.`;
      return [now, ...n.on.map((k) => EVENT[k])].join(" ");
    }
    return `${change(n.imports, "Goods from the boat are")}. ${change(n.exports, "What we sell is")}.${n.sea_closed ? " Their water is closed to us." : ""} Friendlier: a trade treaty, better prices, people who need a home come here. Hostile: tariffs, and they close their water to us.`;
  }

  function card(n) {
    const hist = n.history.length ? `<ul class="dp-hist">${[...n.history].reverse().map((h) => `<li><span class="cv-when">${Desk.time(h.round)}</span> ${esc(h.text)}</li>`).join("")}</ul>` : '<p class="dp-dim">Nothing yet.</p>';
    return `<section class="cv-panel dp-card"><h3 class="ch-role">${esc(n.full)}</h3><div class="cv-scroll">
      <div class="dp-head"><span class="dp-flag" aria-hidden="true">${FLAG[n.id] || ""}</span><p class="dp-dim">${KIND[n.id] || ""}</p></div>
      ${bar(n)}<table class="dp-table"><tbody>${figures(n)}</tbody></table>
      ${n.on?.length ? n.on.map((k) => `<p class="dp-event">${EVENT[k]}</p>`).join("") : ""}
      <h4>Treaties</h4><p>${n.treaties.length ? n.treaties.map((t) => `<span class="cv-state">${TREATY[t] || esc(t)}</span>`).join(" ") : '<span class="dp-dim">None. Our governor can offer one at the Government Hall or by radio.</span>'}</p>
      ${n.letter ? `<h4>A letter waits for our governor</h4><p class="dp-letter">${esc(n.letter.text)}</p><p class="dp-dim">Until ${Desk.time(n.letter.until)}. No answer counts as a no.</p>` : ""}
      <h4>Between us</h4>${hist}</div></section>`;
  }

  function render(nations) {
    const hall = (inner) => `<div class="ch-hall cv-hall">${Chamber.banner("ch-side left")}${Chamber.banner("ch-side right")}<h2 class="ch-name">Diplomacy</h2>${inner}</div>`;
    if (!nations) return hall('<p class="ch-vacant">This world has no other nations. New worlds do, and the setting is under Village life.</p>');
    return hall(`<div class="dp-grid">${nations.map(card).join("")}</div>`);
  }

  return { render, LEVELS };
})();
