// The Economy page (plans 17 and 20): headline tiles, then sub-tabs: Money (who holds it), Rules
// (the money rules), Market (goods, prices, the boat's cargo, new items), Buildings, and Trade
// (offers, loans). Editable cards read as text until you press Edit. The forms come from
// econ.js. The page fits the window: long tables scroll inside their cards.
"use strict";
(() => {
  const { esc } = Desk;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  const STATS = ["health", "energy", "fullness", "mood", "social"];
  let tab = "Money";

  const goods = (e) => Object.entries(e).map(([k, v]) => (k === "credits" ? `€${v}` : `${v} ${Desk.words(k)}`)).join(", ");
  const both = (read, edit) => `<span class="read-only">${read}</span><span class="edit-only">${edit}</span>`;

  function market(e, now) {
    const ed = Desk.editable("goods");
    const rows = e.catalogue.map((i) => {
      const n = now(i), arrow = n > i.price ? '<span class="up">&#9650;</span>' : n < i.price ? '<span class="down">&#9660;</span>' : "";
      return `<tr title="${esc(i.about)}"><td>${esc(Desk.words(i.kind))}${i.custom ? ' <span class="muted">(yours)</span>' : ""}</td><td class="num">€${i.price}</td>
      <td class="num">${both(`€${n} ${arrow}`, `<input data-price="${esc(i.kind)}" type="number" min="0" max="10000" value="${n}" title="Price now, in euros">`)}</td>
      <td class="num">${both(e.market_stock[i.kind] ?? 0, `<input data-stock="${esc(i.kind)}" type="number" min="0" max="999" value="${e.market_stock[i.kind] ?? 0}" title="How many are on the Market stalls now">`)}</td>
      <td class="num">${both(e.boat_manifest[i.kind] ?? 0, `<input data-boat="${esc(i.kind)}" type="number" min="0" max="99" value="${e.boat_manifest[i.kind] ?? 0}" title="How many the supply boat brings each morning it docks">`)}</td>
      <td class="edit-only">${i.custom ? `<button class="small" data-del="${esc(i.kind)}" title="Delete this item and every one of it in the world">delete</button>` : ""}</td></tr>`;
    }).join("");
    return `<div class="card2 eco-table ${ed.cls}"><div class="m-head"><h3 title="The Market sells only what is on its stalls. With two or fewer left the price rises by half. The boat unloads its cargo each morning it docks (not in storms or shortages).">Goods, prices and supply</h3>${ed.button}</div>
      <div class="fit-scroll"><table><thead><tr><th>Item</th><th title="The usual price">Base</th><th>Now</th><th title="On the Market stalls">Stock</th><th title="Brought by the boat each morning">Boat</th><th class="edit-only"></th></tr></thead><tbody>${rows}</tbody></table></div>
      <div class="form-row edit-only"><span class="done" id="mk-note"></span><button id="mk-save" class="primary" title="Save prices, stock and the boat's cargo">Save</button></div></div>
      ${READ_ONLY ? "" : `<details class="card2"><summary><b>Create an item</b> <span class="muted">name, price, effects, boat supply</span></summary>${Desk.itemForm()}</details>`}`;
  }

  // Plan 39: each shop's till, owner and the last days of its books.
  function shops(e) {
    if (!e.businesses?.length) return Desk.empty("Shops have no tills in this world. New worlds do: the setting is under Economy.");
    const who = (s) => (s === "treasury" ? "the Treasury" : Desk.nameOf(s));
    const state = (b) => (b.auction ? `auction until ${Desk.time(b.auction.until)}` : b.missed ? `${b.missed} days without its wages paid` : b.asks ? `for sale, €${b.asks}` : "");
    return `<div class="card2 fit-scroll">${Desk.table(e.businesses, [["Shop", (b) => esc(b.name)], ["Owner", (b) => esc(who(b.owner))], ["Keeper", (b) => (b.keeper ? esc(Desk.nameOf(b.keeper)) : "nobody")],
      ["Till", (b) => `€${b.till}`], ["Worth", (b) => `€${b.value}`], ["Profit, last days", (b) => b.days.slice(-7).map((d) => `€${d.profit}`).join(" ") || "-"], ["", (b) => esc(state(b))]])}
      <p class="muted">A shop's takings go into its till, and its stock and staff are paid from it. At 18:00 the profit goes to its owner. A shop of the Treasury gives its profit to its keeper. One that cannot pay its wages three days in a row is sold by the Bank.</p></div>`;
  }

  function buildings(e) {
    const ed = Desk.editable("buildings");
    const hours = (b) => (b.hours ? `${String(b.hours[0]).padStart(2, "0")}:00 to ${String(b.hours[1]).padStart(2, "0")}:00` : "always open");
    return `<div class="card2 eco-table ${ed.cls}"><div class="m-head"><h3 title="Condition 0 is broken and closed. Villagers see the real condition and can repair it with parts.">Buildings</h3>${ed.button}</div>
      <div class="fit-scroll"><table><thead><tr><th>Building</th><th>Condition</th><th>Hours</th><th class="edit-only" title="Close it now for this many hours (0 opens it)">Shut (h)</th><th>State</th><th class="edit-only"></th></tr></thead>
      <tbody>${e.buildings.map((b) => `<tr data-b="${b.key}" title="${esc(b.blurb)}"><td>${esc(b.name)}</td>
        <td>${both(Desk.bar(b.condition, "condition"), `<input data-f="condition" type="number" min="0" max="100" value="${b.condition}" title="0 broken, 100 perfect">`)}</td>
        <td>${both(hours(b), `<input data-f="open_from" type="number" min="0" max="23" value="${b.hours ? b.hours[0] : 0}" title="Hour it opens">
          <input data-f="open_until" type="number" min="1" max="24" value="${b.hours ? b.hours[1] : 24}" title="Hour it closes (24 is midnight)">
          <label title="Open at every hour"><input data-f="always_open" type="checkbox" style="width:auto" ${b.hours ? "" : "checked"}> 24h</label>`)}</td>
        <td class="edit-only"><input data-f="closed_hours" type="number" min="0" max="240" placeholder="-"></td>
        <td><span class="badge ${b.closed ? "fail" : "pass"}">${b.closed ? "closed" : "open"}</span></td>
        <td class="edit-only"><button data-save="${b.key}" title="Save this building">save</button></td></tr>`).join("")}</tbody></table></div>
      <span class="done" id="bd-note"></span></div>`;
  }

  const trade = (e) => `<div class="grid2 eco-fill"><div class="card2"><h3>Open offers</h3>${Desk.table(e.offers, [["#", (o) => o.id], ["From", (o) => Desk.who(o.from_slug)],
      ["To", (o) => (o.to_slug ? Desk.who(o.to_slug) : "the Market")], ["Gives", (o) => esc(goods(o.give))], ["Wants", (o) => esc(goods(o.want)) || "nothing"]], null, "No open offers.")}</div>
    <div class="card2"><h3>Loans</h3>${Desk.table(e.loans, [["#", (l) => l.id], ["Lender", (l) => Desk.who(l.lender)], ["Borrower", (l) => Desk.who(l.borrower)],
      ["Amount", (l) => `€${l.amount}`], ["Repaid", (l) => `€${l.repaid}`], ["Status", (l) => `<span class="tag">${esc(l.status)}</span>`]], null, "No loans.")}</div></div>`;

  Desk.register("Economy", async (el) => {
    const [e, people] = await Promise.all([Desk.api("/api/economy"), Desk.api("/api/agents")]);
    Desk.people(people);
    const f = e.price_factors || {};
    const now = (i) => Math.max(1, Math.round(i.price * (f[i.kind] ?? 1) * (i.kind === "wage" ? 1 : f.all ?? 1)));
    const sum = (o) => Object.values(o).reduce((a, b) => a + b, 0);
    const tile = (v, l) => `<div class="tile"><div class="v">${v}</div><div class="l">${l}</div></div>`;
    const body = {
      Money: () => `<div class="grid2 eco-money eco-fill">${Desk.moneyCard(e.money)}<div class="card2" id="e-credits"></div></div>`,
      Rules: () => Desk.econCard(e),
      Market: () => market(e, now), Shops: () => shops(e), Buildings: () => buildings(e), Trade: () => trade(e),
    }[tab]();
    el.innerHTML = `<div class="eco-page fit-page"><h2>Economy</h2><div class="tiles eco-tiles">${tile(`€${e.treasury}`, "Treasury")}${tile(`€${sum(e.credits)}`, "cash held by villagers")}
      ${tile(sum(e.market_stock), "goods on the Market stalls")}${tile(sum(e.boat_manifest), "goods the boat brings each morning")}
      ${tile(e.offers.length, "open offers")}${tile(e.loans.filter((l) => l.status !== "repaid").length, "loans not repaid")}</div>
      ${Desk.subtabs(["Money", "Rules", "Market", "Shops", "Buildings", "Trade"], tab, "Economy", (t) => (tab = t))}<div class="eco-body">${body}</div></div>`;
    if (tab === "Money") {
      Charts.pie(el.querySelector("#e-credits"), { title: "Cash by villager", prefix: "€", items: Object.entries(e.credits).map(([k, v]) => ({ label: Desk.nameOf(k), value: v })) });
    }
    if (READ_ONLY) return;
    const note = (id, text) => { const n = el.querySelector(id); if (n) n.textContent = text; };
    el.querySelectorAll("[data-save]").forEach((btn) => (btn.onclick = async () => {
      const row = el.querySelector(`tr[data-b="${btn.dataset.save}"]`);
      const v = (k) => row.querySelector(`[data-f="${k}"]`);
      const req = { place: btn.dataset.save, condition: Number(v("condition").value), always_open: v("always_open").checked,
        open_from: Number(v("open_from").value), open_until: Number(v("open_until").value) };
      if (v("closed_hours").value !== "") req.closed_hours = Number(v("closed_hours").value);
      try { await Desk.post("/api/economy/building", req); note("#bd-note", `saved ${btn.dataset.save}`); }
      catch (err) { note("#bd-note", String(err.detail || "refused")); }
    }));
    el.querySelectorAll("[data-del]").forEach((btn) => (btn.onclick = async () => {
      if (btn.textContent !== "sure?") { btn.textContent = "sure?"; return; } // second click deletes
      try { await Desk.api(`/api/economy/item/${encodeURIComponent(btn.dataset.del)}`, { method: "DELETE" }); Desk.show("Economy"); }
      catch (err) { note("#mk-note", String(err.detail || "refused")); }
    }));
    const save = tab === "Market" ? el.querySelector("#mk-save") : null;
    if (save) save.onclick = async () => {
      const read = (attr) => Object.fromEntries([...el.querySelectorAll(`[data-${attr}]`)].map((i) => [i.dataset[attr], Number(i.value)]));
      const prices = Object.fromEntries(Object.entries(read("price")).filter(([k, v]) => v !== now(e.catalogue.find((i) => i.kind === k))));
      try { await Desk.post("/api/economy/market", { stock: read("stock"), manifest: read("boat"), prices }); note("#mk-note", "saved"); }
      catch (err) { note("#mk-note", String(err.detail || "refused")); }
    };
    const form = tab === "Market" ? el.querySelector("#new-item") : null;
    if (form) form.onsubmit = async (ev) => {
      ev.preventDefault();
      const fd = Object.fromEntries(new FormData(ev.target).entries());
      const pick = (prefix) => Object.fromEntries(STATS.map((st) => [st, Number(fd[prefix + st] || 0)]).filter(([, v]) => v));
      try {
        await Desk.post("/api/overseer/god", { action: "create_item", name: fd.name, price: Number(fd.price), about: fd.about,
          effects: pick("e_"), target_effects: pick("t_"), consumed: fd.consumed === "on", boat: fd.boat === "on", message: fd.message });
        const kind = fd.name.trim().toLowerCase().split(/\s+/).join("_");
        if (fd.boat === "on" && Number(fd.boat_count) > 0) {
          await Desk.post("/api/economy/market", { manifest: { ...e.boat_manifest, [kind]: Number(fd.boat_count) } });
        }
        note("#ni-note", "created");
        Desk.show("Economy");
      } catch (err) { note("#ni-note", String(err.detail || "refused")); }
    };
  });
})();
