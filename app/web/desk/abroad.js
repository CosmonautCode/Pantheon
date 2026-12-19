// The Abroad tab of the Government page (plan 39): the other island, what it makes our goods cost, the treaties, the
// letter that waits and the history between us. It is a model of rules: no AI writes any of it.
"use strict";
window.Abroad = (() => {
  const { esc } = Desk;
  const TREATY = { trade: "Free trade", aid: "Help in need", fishing: "Fishing border" };
  const NATURE = { greedy: "Greedy: raises tariffs and makes demands", proud: "Proud: never asks for help, and is easily hurt", kind: "Kind: gives and forgives", wary: "Wary: slow to trust" };
  const regard = (n) => (n <= -50 ? "Angry with us" : n < -10 ? "Cold" : n < 25 ? "Civil" : n < 60 ? "Friendly" : "Devoted");
  const change = (f, what) => (Math.abs(f - 1) < 0.005 ? `${what} at the usual price` : `${what} ${Math.round(Math.abs(f - 1) * 100)}% ${f > 1 ? "dearer" : "cheaper"}`);
  const row = (k, v) => `<tr><th>${k}</th><td>${v}</td></tr>`;

  function render(n) {
    if (!n) return Desk.empty("This world has no neighbouring island. New worlds do, and the setting is under Village life.");
    const help = "The other island moves once a day, at 05:00. What it does follows from its figures and its governor's character. Only our governor can answer its letters, and only a vote or the governor can end a treaty.";
    return `<div class="abroad-page"><div class="m-head"><h2><span class="abroad-flag" style="background:${esc(n.flag)}" aria-hidden="true"></span> ${esc(n.name)}</h2><span class="help-dot" title="${esc(help)}">?</span></div>
      <div class="rumours"><section class="cv-panel"><h3>How they are</h3><table class="abroad"><tbody>
          ${row("Governor", `${esc(n.governor.name)}<br><span class="muted">${NATURE[n.governor.character]}</span>`)}
          ${row("What they think of us", `${regard(n.regard)} (${n.regard})`)}
          ${row("People", n.people)}${row("Food", `${Math.round(n.food)} days`)}${row("Money", `€${n.money}`)}${row("Mood", `${n.mood} of 100`)}
          ${n.trouble ? row("Trouble", esc(n.trouble.words)) : ""}</tbody></table>
        <h3>What it does to our boat</h3><p>${change(n.imports, "Goods from the boat are")}. ${change(n.exports, "What we sell is")}.${n.tariff ? ` They take a tariff of ${n.tariff}%.` : ""}${n.sea_closed ? " Their water is closed to us." : ""}</p>
        <h3>Treaties</h3><p>${n.treaties.length ? n.treaties.map((t) => `<span class="tag">${TREATY[t]}</span>`).join(" ") : "None. Our governor can offer one at the Government Hall or by radio."}</p></section>
      <section class="cv-panel">${n.letter ? `<h3>A letter waits for our governor</h3><p class="letter">${esc(n.letter.text)}</p><p class="muted">Until ${Desk.time(n.letter.until)}. No answer counts as a no.</p>` : ""}
        <h3>Between us</h3>${n.history.length ? `<ul class="plain">${[...n.history].reverse().map((h) => `<li><span class="t">${Desk.time(h.round)}</span> ${esc(h.text)}</li>`).join("")}</ul>` : Desk.empty("Nothing yet. Their first letter comes by boat.")}</section></div></div>`;
  }

  return { render };
})();
