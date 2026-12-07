// The Economy page's settings card (plan 14): wage, meal, upkeep, salaries, public jobs and
// the Bank's terms, plus the Bank's figures. Bound once: the page re-renders live.
"use strict";
(() => {
  const esc = (s) => Desk.esc(String(s ?? ""));
  const PUBLIC = ["clinic", "watch_house", "graveyard", "library", "farm", "workshop", "cafe", "press", "market", "park", "town_hall", "tavern", "bank", "black_market", "port"];
  const num = (name, label, value, title, step = 1) =>
    `<label title="${esc(title)}">${label} <input name="${name}" type="number" step="${step}" min="0" value="${value}"></label>`;

  const STATS = ["health", "energy", "fullness", "mood", "social"];
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";

  Desk.itemForm = () => {
    const inputs = (prefix, what) => STATS.map((st) => `<input name="${prefix}${st}" type="number" min="-100" max="100" placeholder="${st}" title="Change to ${what} ${st}">`).join("");
    return `<form id="new-item" class="eco-form">
      <p class="muted">Invent an item with a name, price and effects. Effects on the user apply when it is eaten or used; effects on a target apply when it is used on someone (negative effects count as an attack and are judged by the Warden). Tick "brought by the boat" and set how many arrive each morning.</p>
      <div class="form-row"><input name="name" placeholder="name, e.g. lucky charm" maxlength="40" required><input name="price" type="number" min="0" max="10000" value="10" title="Price in pounds"><input name="boat_count" type="number" min="0" max="50" value="3" title="How many the boat brings each morning"></div>
      <div class="form-row"><input name="about" placeholder="what it is (villagers read this)" maxlength="200"></div>
      <p class="muted">Effect on the user:</p><div class="form-row">${inputs("e_", "the user's")}</div>
      <p class="muted">Effect on a target:</p><div class="form-row">${inputs("t_", "the target's")}</div>
      <div class="form-row"><label title="Gone after one use"><input type="checkbox" name="consumed" checked style="width:auto"> used up</label>
        <label title="The supply boat brings it and its trader sells it"><input type="checkbox" name="boat" checked style="width:auto"> brought by the boat</label></div>
      <textarea name="message" rows="2" maxlength="600" placeholder="announcement (optional)"></textarea>
      <div class="form-row"><span class="done" id="ni-note"></span><button type="submit">Create</button></div></form>`;
  };

  Desk.moneyCard = (m) => m ? `<div class="card2 vote-rules" title="A closed economy: money only enters or leaves through the boat (and the Overseer's gifts)"><b>Money</b>
      <span title="All money on the island">supply <b>£${m.total}</b></span><span>villagers £${m.villagers}</span><span>Treasury £${m.treasury}</span><span>Bank £${m.bank}</span>
      <span title="Today, with the Mainland">imports £${m.imports} | exports £${m.exports} | customs £${m.customs} | gifts £${m.gifts}</span>
      <span style="color:${m.exports - m.imports >= 0 ? "#2e8b57" : "#c0392b"}" title="Exports minus imports today">trade balance £${m.exports - m.imports}</span></div>` : "";

  Desk.econCard = (e) => {
    const r = e.rules || {}, b = e.bank || {};
    const jobs = PUBLIC.map((p) => `<label title="Paid a daily salary from the Treasury instead of shift wages"><input type="checkbox" name="pj" value="${p}" ${r.public_jobs?.includes(p) ? "checked" : ""}> ${p.replace("_", " ")}</label>`).join(" ");
    const debts = Object.entries(e.upkeep_debts || {}).map(([s, d]) => `${esc(s)} £${d.owed} (${d.days}d)`).join(", ") || "none";
    return `${Desk.moneyCard(e.money)}<form class="card2 vote-rules" id="econ-rules"><b title="Changes apply from the next shift, meal or payday">Money rules</b>
      ${num("wage", "usual wage £", r.wage, "A guide for hiring: employers set the wage they pay")}
      ${num("meal", "meal £", r.meal, "A hot meal at the Cafe")}
      ${num("upkeep", "upkeep £/day", r.upkeep, "Each villager's house, paid to the Treasury at 07:00")}
      ${num("salary", "salary £/day", r.salary, "Paid to public servants at 18:00 from the Treasury, if they worked that day")}
      ${num("mayor_salary", "mayor £/day", r.mayor_salary, "The mayor's pay, only when the Treasury can pay the public servants first")}
      ${num("councillor_salary", "councillor £/day", r.councillor_salary, "Each councillor's pay")}
      <span class="muted">Public jobs:</span> ${jobs}
      ${num("import_duty", "import duty %", r.import_duty, "Customs on goods bought from the boat, to the Treasury")}
      ${num("export_duty", "export duty %", r.export_duty, "Customs on goods sold to the boat, to the Treasury")}
      ${num("stall_fee", "stall fee £", r.stall_fee, "Paid to the Market trader to list goods")}
      ${num("boat_buys", "boat buys/day", r.boat_buys, "Most items the boat buys from the island each day")}
      <b title="The Bank lends from its reserve: its capital plus deposits">Bank</b>
      ${num("bank_capital", "capital £", r.bank_capital, "The Bank's own money when it opens (used only before the reserve exists)")}
      ${num("loan_interest", "interest %", r.loan_interest, "Added when a loan is made")}
      ${num("max_loan", "max loan £", r.max_loan, "Largest single loan")}
      ${num("lend_share", "lend share", r.lend_share, "Most of the reserve that may be out on loan (0 to 1)", 0.05)}
      ${num("savings_rate", "savings %/day", r.savings_rate, "Interest on savings, paid at midnight when the reserve can afford it")}
      ${READ_ONLY ? "" : `<button type="submit">Save</button>`}<span class="done" id="er-note"></span>
      <span class="muted" title="Cash the Bank holds; money out on loan; what it may still lend">Reserve £${b.reserve ?? 0} | on loan £${b.outstanding ?? 0} | can lend £${b.lendable ?? 0} | requests waiting ${(b.requests || []).length} | upkeep debts: ${debts}</span></form>`;
  };

  window.addEventListener("submit", async (ev) => {
    if (READ_ONLY) return;
    if (!ev.target || ev.target.id !== "econ-rules") return;
    ev.preventDefault();
    const f = ev.target, body = {};
    ["wage", "meal", "upkeep", "import_duty", "export_duty", "stall_fee", "boat_buys", "salary", "mayor_salary", "councillor_salary", "bank_capital", "loan_interest", "max_loan", "lend_share", "savings_rate"]
      .forEach((k) => (body[k] = Number(f[k].value)));
    body.public_jobs = [...f.querySelectorAll("[name=pj]:checked")].map((c) => c.value);
    const note = document.getElementById("er-note");
    try { await Desk.post("/api/economy/rules", body); note.textContent = "saved"; }
    catch (err) { note.textContent = String(err.detail || "refused"); }
  });
})();
