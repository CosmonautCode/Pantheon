// The building popup (click a building or its name): what it holds, and for the Overseer,
// fields to change its stock, prices, condition and hours.
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .then((r) => (r.ok ? r.json() : r.json().then((e) => Promise.reject(e))));

  function rows(p) {
    const prices = Object.fromEntries((p.stock || []).filter((s) => s.price !== undefined).map((s) => [s.item, s.price]));
    const held = p.held || {};
    const kinds = [...new Set([...Object.keys(held), ...Object.keys(prices).filter((k) => !["hot meal", "drink"].includes(k))])].sort();
    const line = (k) => `<tr><td>${esc(k.replace(/_/g, " "))}</td>
      <td><input data-count="${esc(k)}" type="number" min="0" max="999" value="${held[k] ?? 0}" title="How many it holds"></td>
      <td>${prices[k] !== undefined ? `<input data-price="${esc(k)}" type="number" min="0" max="9999" value="${prices[k]}" title="Price here, in euros">` : ""}</td></tr>`;
    const shopPrices = ["meal", "drink"].filter((k) => held[k] === undefined && prices[k === "meal" ? "hot meal" : "drink"] !== undefined)
      .map((k) => `<tr><td>${k}</td><td></td><td><input data-price="${k}" type="number" min="0" max="9999" value="${prices[k === "meal" ? "hot meal" : "drink"]}"></td></tr>`).join("");
    const add = `<tr><td><select id="pc-add"><option value="">add an item...</option>${(p.items || []).map((k) => `<option>${esc(k)}</option>`).join("")}</select></td>
      <td><input id="pc-add-n" type="number" min="0" max="999" value="1"></td><td></td></tr>`;
    return `<table class="pc"><tr><th>Item</th><th>${p.key === "port" ? "Boat brings" : "Holds"}</th><th>Price</th></tr>${kinds.map(line).join("")}${shopPrices}${add}</table>`;
  }

  async function open(state, key) {
    const el = $("card");
    const p = await (await fetch(`/api/places/${encodeURIComponent(key)}`)).json();
    state.selected = null;
    const hours = p.hours || [0, 24];
    const editable = p.key !== "square" && p.key !== "park" && p.key !== "terminal";
    el.innerHTML = `<span class="close" id="card-close">x</span>
      <h3>${esc(p.name)}</h3><div class="row muted">${esc(p.blurb || "")}</div>
      <div class="row">${p.closed ? '<span class="refused">closed</span>' : "open"}${p.owner ? ` | run by ${esc(p.owner)}` : ""}${p.residents ? ` | lives here: ${p.residents.map(esc).join(", ") || "nobody"}` : ""}</div>
      <div class="row">Here now: ${(p.people || []).map((x) => esc(x.name) + (x.status === "awake" ? "" : ` (${x.status})`)).join(", ") || "nobody"}</div>
      ${p.bank ? `<div class="row">Reserve €${p.bank.reserve} | on loan €${p.bank.outstanding} | can lend €${p.bank.lendable}</div>` : ""}
      ${editable ? rows(p) : ""}
      <div class="row pc-edit">condition <input id="pc-cond" type="number" min="0" max="100" value="${p.condition ?? 100}">
        ${p.residents ? "" : `opens <input id="pc-open" type="number" min="0" max="23" value="${hours[0]}"> closes <input id="pc-close" type="number" min="1" max="24" value="${hours[1]}">
        <label title="Open at every hour"><input id="pc-always" type="checkbox" ${p.hours ? "" : "checked"}> always open</label>`}</div>
      <div class="row"><button id="pc-save" title="Save stock, prices, condition and hours">Save</button> <span class="done" id="pc-note"></span></div>`;
    el.classList.remove("hidden");
    $("card-close").onclick = () => el.classList.add("hidden");
    $("pc-save").onclick = async () => {
      const stock = Object.fromEntries([...el.querySelectorAll("[data-count]")].map((i) => [i.dataset.count, Number(i.value)]));
      const prices = Object.fromEntries([...el.querySelectorAll("[data-price]")].map((i) => [i.dataset.price, Number(i.value)]));
      if ($("pc-add")?.value) stock[$("pc-add").value] = Number($("pc-add-n").value);
      const note = $("pc-note");
      try {
        if (editable) await post(`/api/economy/place/${encodeURIComponent(key)}`, { stock, prices });
        const b = { place: key, condition: Number($("pc-cond").value) };
        if ($("pc-open")) Object.assign(b, { always_open: $("pc-always").checked, open_from: Number($("pc-open").value), open_until: Number($("pc-close").value) });
        await post("/api/economy/building", b);
        note.textContent = "saved";
        open(state, key);
      } catch (err) { note.textContent = String(err.detail || "refused"); }
    };
  }

  window.PlaceCard = { open };
})();
