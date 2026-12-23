// The Economy page's settings card (plan 14): wage, meal, upkeep, salaries, public jobs and
// the Bank's terms, plus the Bank's figures. Bound once: the page re-renders live.
"use strict";
(() => {
  const esc = (s) => Desk.esc(String(s ?? ""));
  const PUBLIC = ["clinic", "watch_house", "graveyard", "library", "farm", "workshop", "cafe", "press", "market", "park", "town_hall", "tavern", "bank", "black_market", "port"];

  const STATS = ["health", "energy", "fullness", "mood", "social"];
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";

  Desk.itemForm = () => {
    const inputs = (prefix, what) => STATS.map((st) => `<input name="${prefix}${st}" type="number" min="-100" max="100" placeholder="${st}" title="Change to ${what} ${st}">`).join("");
    return `<form id="new-item" class="eco-form">
      <p class="muted">Invent an item with a name, price and effects. Effects on the user apply when it is eaten or used; effects on a target apply when it is used on someone (negative effects count as an attack and are judged by the Warden). Tick "brought by the boat" and set how many arrive each morning.</p>
      <div class="form-row"><input name="name" placeholder="name, e.g. lucky charm" maxlength="40" required><input name="price" type="number" min="0" max="10000" value="10" title="Price in euros"><input name="boat_count" type="number" min="0" max="50" value="3" title="How many the boat brings each morning"></div>
      <div class="form-row"><input name="about" placeholder="what it is (villagers read this)" maxlength="200"></div>
      <p class="muted">Effect on the user:</p><div class="form-row">${inputs("e_", "the user's")}</div>
      <p class="muted">Effect on a target:</p><div class="form-row">${inputs("t_", "the target's")}</div>
      <div class="form-row"><label title="Gone after one use"><input type="checkbox" name="consumed" checked style="width:auto"> used up</label>
        <label title="The supply boat brings it and its trader sells it"><input type="checkbox" name="boat" checked style="width:auto"> brought by the boat</label></div>
      <textarea name="message" rows="2" maxlength="600" placeholder="announcement (optional)"></textarea>
      <div class="form-row"><span class="done" id="ni-note"></span><button type="submit">Create</button></div></form>`;
  };

  // Money and Money rules (plan 16 polish): figures as tiles, a bar of who holds the money, and
  // the rules in labelled groups, each field with its unit and a one-line help.
  const gbp = (v) => `€${Number(v ?? 0).toLocaleString()}`;
  const stat = (value, label, title, cls = "") => `<div class="m-stat ${cls}" title="${esc(title)}"><div class="v">${value}</div><div class="l">${label}</div></div>`;

  Desk.moneyCard = (m) => {
    if (!m) return "";
    const parts = [["villagers", m.villagers, "#2b8fd6"], ["Treasury", m.treasury, "#e0a526"], ["Bank", m.bank, "#4caf7a"], ["public works", m.works || 0, "#9a7bc8"]];
    const share = (v) => (m.total ? (100 * v) / m.total : 0);
    const balance = m.exports - m.imports;
    return `<div class="card2 money-card" title="A closed economy: money only enters or leaves through the boat (and the Overseer's gifts)">
      <div class="m-head"><h3>Money on the island</h3><span class="m-total" title="All money on the island">${gbp(m.total)}</span></div>
      <div class="m-bar" title="Who holds the money">${parts.map(([n, v, c]) => `<i style="width:${share(v)}%;background:${c}" title="${n}: ${gbp(v)} (${Math.round(share(v))}%)"></i>`).join("")}</div>
      <div class="m-legend">${parts.map(([n, v, c]) => `<span><i style="background:${c}"></i>${n} <b>${gbp(v)}</b> <span class="muted">${Math.round(share(v))}%</span></span>`).join("")}</div>
      <h4>Trade with Altis today</h4>
      <div class="m-stats">
        ${stat(gbp(m.imports), "imports", "Spent on goods from the boat: money leaving the island")}
        ${stat(gbp(m.exports), "exports", "Earned selling to the boat: money arriving")}
        ${stat(gbp(m.customs), "customs", "Duty collected by the Treasury")}
        ${stat(gbp(m.gifts), "gifts", "Money the Overseer added or took")}
        ${stat(`${balance >= 0 ? "+" : "-"}${gbp(Math.abs(balance))}`, "trade balance", "Exports minus imports today", balance >= 0 ? "up" : "down")}
      </div></div>`;
  };

  const field = (name, label, value, unit, help, step = 1) => `<label class="r-field" title="${esc(help)}">
      <span class="r-label">${label}</span>
      <span class="r-input"><span class="r-pre">${unit === "€" ? "€" : ""}</span><input name="${name}" type="number" step="${step}" min="0" value="${value ?? 0}"><span class="r-unit">${unit === "€" ? "" : unit}</span></span>
      <span class="r-help">${esc(help)}</span></label>`;
  const group = (title, help, body) => `<fieldset class="r-group"><legend title="${esc(help)}">${title}</legend><div class="r-fields">${body}</div></fieldset>`;

  Desk.econCard = (e) => {
    const r = e.rules || {}, b = e.bank || {};
    const jobs = PUBLIC.map((p) => `<label class="chip" title="Paid a daily salary from the Treasury instead of shift wages"><input type="checkbox" name="pj" value="${p}" ${r.public_jobs?.includes(p) ? "checked" : ""}><span>${p.replace(/_/g, " ")}</span></label>`).join("");
    const debts = Object.entries(e.upkeep_debts || {});
    const ed = Desk.editable("money-rules");
    return `<form class="card2 rules-card ${ed.cls}" id="econ-rules">
      <div class="m-head"><h3 title="Changes apply from the next shift, meal or payday">Money rules</h3>
        <span>${READ_ONLY ? "" : `<span class="done" id="er-note"></span> <button type="submit" class="primary edit-only">Save rules</button> ${ed.button}`}</span></div>
      <div class="r-groups">
      ${group("Living costs", "What everyone pays and earns day to day",
        field("wage", "Usual wage", r.wage, "€", "A guide for hiring; employers set their own")
        + field("meal", "Meal", r.meal, "€", "A hot meal at the Cafe")
        + field("upkeep", "House upkeep", r.upkeep, "€/day", "Paid to the Treasury at 07:00"))}
      ${group("Public pay", "Paid from the Treasury at 18:00",
        field("salary", "Public servant", r.salary, "€/day", "If they worked that day")
        + field("mayor_salary", "Governor", r.mayor_salary, "€/day", "Only after public servants are paid")
        + field("councillor_salary", "Councillor", r.councillor_salary, "€/day", "Each councillor"))}
      ${group("Trade", "The boat, the Market and customs",
        field("import_duty", "Import duty", r.import_duty, "%", "On goods bought from the boat")
        + field("export_duty", "Export duty", r.export_duty, "%", "On goods sold to the boat")
        + field("stall_fee", "Stall fee", r.stall_fee, "€", "Paid to list goods at the Market")
        + field("boat_buys", "Boat buys", r.boat_buys, "items/day", "Most the boat takes each day"))}
      ${group("Bank", "The Bank lends from its reserve: its capital plus deposits",
        field("bank_capital", "Starting capital", r.bank_capital, "€", "Used only before the reserve exists")
        + field("loan_interest", "Loan interest", r.loan_interest, "%", "Added when a loan is made")
        + field("max_loan", "Largest loan", r.max_loan, "€", "One loan at most")
        + field("lend_share", "Lend share", r.lend_share, "0 to 1", "Most of the reserve out on loan", 0.05)
        + field("savings_rate", "Savings interest", r.savings_rate, "%/day", "Paid at midnight if affordable"))}
      </div>
      <fieldset class="r-group"><legend title="These jobs earn a daily salary instead of shift wages">Public jobs</legend><div class="chips">${jobs}</div></fieldset>
      <div class="r-footer">
        <div class="m-stats">
          ${stat(gbp(b.reserve), "Bank reserve", "Cash the Bank holds")}
          ${stat(gbp(b.outstanding), "out on loan", "Money lent and not yet repaid")}
          ${stat(gbp(b.lendable), "can still lend", "What the Bank may lend now")}
          ${stat((b.requests || []).length, "loan requests", "Waiting for the banker")}
        </div>
        <div class="r-debts"><b>Upkeep debts</b> ${debts.length ? debts.map(([s, d]) => `<span class="debt">${Desk.who(s)} <b>€${d.owed}</b> <span class="muted">${d.days}d</span></span>`).join("") : '<span class="muted">none</span>'}</div>
      </div></form>`;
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
