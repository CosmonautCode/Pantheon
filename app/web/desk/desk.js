// The Desk shell: tabs, fetch helpers, table rendering. Pages live in pages.js.
"use strict";

const Desk = {
  pages: {},
  api: (path, opts) => fetch(path, opts).then((r) => (r.ok ? r.json() : Promise.reject(r))),
  post(path, body) {
    return Desk.api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  },
  esc: (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]),
  time(round) { const h = (6 + round) % 24, d = Math.floor((6 + round) / 24) + 1; return `Day ${d} ${String(h).padStart(2, "0")}:00`; },
  table(rows, cols, onclick) {
    const head = cols.map(([label]) => `<th>${label}</th>`).join("");
    const body = rows.map((r, i) => `<tr ${onclick ? `class="click" data-i="${i}"` : ""}>${cols.map(([, f]) => `<td>${f(r)}</td>`).join("")}</tr>`).join("");
    return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
  },
  bindRows(el, rows, onclick) {
    el.querySelectorAll("tr.click").forEach((tr) => (tr.onclick = () => onclick(rows[Number(tr.dataset.i)])));
  },
  register(name, render) { Desk.pages[name] = render; },
  async show(name, arg) {
    document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.page === name));
    const el = document.getElementById("page");
    el.innerHTML = "<p class='muted'>Loading...</p>";
    try { await Desk.pages[name](el, arg); } catch (err) { el.innerHTML = `<p class="refused">Could not load: ${Desk.esc(err.status || err)}</p>`; }
  },
  start(order) {
    document.getElementById("tabs").innerHTML = order.map((n) => `<button data-page="${n}">${n}</button>`).join("");
    document.querySelectorAll("#tabs button").forEach((b) => (b.onclick = () => Desk.show(b.dataset.page)));
    Desk.show(order[0]);
  },
};
window.Desk = Desk;
