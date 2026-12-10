// The Desk inside the world page: header tabs switch between the island and the pages
// under the hood. Pages re-render live (debounced) as the village changes.
(() => {
"use strict";
const LIVE_PAGES = new Set(["Overview", "Agents", "Turn", "Relationships", "Town", "Economy", "Insights", "Events"]);
const Desk = {
  pages: {}, current: "World", arg: null, timer: null,
  api: (path, opts) => fetch(path, opts).then((r) => (r.ok ? r.json() : r.json().then((b) => Promise.reject(b)))),
  post(path, body) {
    return Desk.api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  },
  esc: (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]),
  time(round) { const h = (6 + round) % 24, d = Math.floor((6 + round) / 24) + 1; return `Day ${d} ${String(h).padStart(2, "0")}:00`; },
  table(rows, cols, onclick, empty = "Nothing yet.") {
    if (!rows || !rows.length) return `<p class="muted empty">${Desk.esc(empty)}</p>`;
    const head = cols.map(([label]) => `<th>${label}</th>`).join("");
    const body = rows.map((r, i) => `<tr ${onclick ? `class="click" data-i="${i}"` : ""}>${cols.map(([, f]) => `<td>${f(r)}</td>`).join("")}</tr>`).join("");
    return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
  },
  bindRows(el, rows, onclick) {
    el.querySelectorAll("tr.click").forEach((tr) => (tr.onclick = () => onclick(rows[Number(tr.dataset.i)])));
  },
  register(name, render) { Desk.pages[name] = render; },
  async show(name, arg, quiet = false) {
    Desk.current = name;
    Desk.arg = arg;
    document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("on", b.dataset.page === name));
    // The Overseer takes the whole app into its theme (overseer.css); any other page brings back
    // the normal one. The colours fade, so it feels like one app changing mood.
    document.body.classList.toggle("theme-overseer", name === "Overseer");
    const world = name === "World";
    document.getElementById("world-view").classList.toggle("hidden", !world);
    const old = document.getElementById("page");
    old.classList.toggle("hidden", world);
    if (world) { window.dispatchEvent(new Event("resize")); return; }
    // A live refresh draws the new page out of sight, charts and all, then swaps it in whole,
    // so nothing blanks or flashes. A page you open shows a skeleton of its layout while it loads.
    const el = quiet ? old.cloneNode(false) : old;
    const kept = quiet ? Desk.keep?.snapshot(old) : null; // open sections, unsaved values
    if (quiet) {
      el.removeAttribute("id");
      el.style.cssText = `position:absolute; visibility:hidden; pointer-events:none; left:${old.offsetLeft}px; top:${old.offsetTop}px; width:${old.clientWidth}px; height:${old.clientHeight}px`;
      old.after(el);
    } else el.innerHTML = Desk.skeleton ? Desk.skeleton(name) : "";
    try { await Desk.pages[name](el, arg); } catch (err) { el.innerHTML = `<p class="refused">Could not load: ${Desk.esc(err.detail || err.status || err)}</p>`; }
    if (!quiet) return;
    if (Desk.current !== name || !old.isConnected) { el.remove(); return; } // you moved on meanwhile
    const scroll = old.scrollTop;
    Desk.keep?.restore(el, kept);
    el.style.cssText = "";
    old.replaceWith(el);
    el.id = "page";
    el.scrollTop = scroll;
  },
  // Called for every live message: refresh the open page a moment after the village changes.
  live(msg) {
    if (!LIVE_PAGES.has(Desk.current) || !/^(world\.event|turn\.ended|round\.)/.test(msg.type)) return;
    const active = document.activeElement;
    // While you are typing in a field the refresh waits; anything else is kept across it.
    if (active && ["INPUT", "TEXTAREA", "SELECT"].includes(active.tagName) && document.getElementById("page").contains(active)) return;
    clearTimeout(Desk.timer);
    Desk.timer = setTimeout(() => Desk.show(Desk.current, Desk.arg, true), 2500);
  },
  start(order) {
    const readOnly = document.documentElement.dataset.readOnly === "1";
    if (readOnly) {
      order = order.filter((n) => n !== "Overseer" && n !== "Timeline");
    }
    document.getElementById("nav").innerHTML = ["World", ...order].map((n) => `<button data-page="${n}">${n}</button>`).join("");
    document.querySelectorAll("#nav button").forEach((b) => (b.onclick = () => Desk.show(b.dataset.page)));
    Desk.show(location.pathname.startsWith("/desk") ? "Overview" : "World");
  },
};
window.Desk = Desk;
})();
