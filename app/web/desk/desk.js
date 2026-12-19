// The Desk inside the world page: header tabs switch between the island and the pages
// under the hood. Pages re-render live (debounced) as the village changes.
(() => {
"use strict";
const LIVE_PAGES = new Set(["Overview", "Agents", "Turn", "Relationships", "Rumours", "Government", "Economy", "Insights", "Events"]);
const FADE_MS = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? 0 : 220;
const SKELETON_AFTER_MS = 120; // a page ready sooner fades straight in, with no skeleton between
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

// A copy of the page box, laid exactly over the shown page, where the next page is drawn out of
// sight. It becomes #page when it has faded in.
function ghost(old) {
  const el = old.cloneNode(false);
  el.removeAttribute("id");
  el.classList.remove("fade-in");
  el.classList.add("page-ghost");
  el.style.cssText = `position:absolute; visibility:hidden; pointer-events:none; left:${old.offsetLeft}px; top:${old.offsetTop}px; width:${old.clientWidth}px; height:${old.clientHeight}px`;
  old.after(el);
  return el;
}

// The shown page fades out while the ghost fades in over it; then the ghost takes its place.
// False if you opened another page meanwhile (that page's settle() clears this one).
async function crossfade(old, el, seq) {
  el.style.opacity = "0";
  el.style.visibility = "";
  old.classList.add("page-fading");
  el.getBoundingClientRect(); // both start from where they are now
  el.style.opacity = "1";
  old.style.opacity = "0";
  await wait(FADE_MS);
  if (seq !== Desk.seq || !old.isConnected) return false;
  el.style.cssText = "";
  el.classList.remove("page-ghost");
  old.remove(); // not replaceWith: moving el would restart its animations (the Overseer's rise)
  el.id = "page";
  return true;
}

// Clear a page change that was still fading when you clicked again.
function settle() {
  document.querySelectorAll(".page-ghost").forEach((g) => g.remove());
  const page = document.getElementById("page");
  page.classList.remove("page-fading");
  page.style.opacity = "";
}

const Desk = {
  pages: {}, current: "World", arg: null, timer: null, seq: 0, busy: false, tabbing: false,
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
  // Content that replaces a skeleton inside a page fades in.
  fadeIn(el) {
    el.classList.remove("fade-in");
    void el.offsetWidth; // restart the animation
    el.classList.add("fade-in");
  },
  // ``tab``: a sub-tab switch on the open page. It redraws in place at once (no crossfade), the
  // page may reuse the data it last loaded (Desk.tabbing), and it cancels anything still drawing,
  // so a quick run of clicks always ends on the last tab clicked.
  async show(name, arg, quiet = false, tab = false) {
    if (quiet && !tab && Desk.busy) return; // a page change is fading: the next live message refreshes
    const seq = quiet && !tab ? Desk.seq : ++Desk.seq;
    if (!quiet || tab) settle();
    Desk.current = name;
    Desk.arg = arg;
    document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("on", b.dataset.page === name));
    // The Overseer takes the whole app into its theme (overseer.css); any other page brings back
    // the normal one. The colours fade, so it feels like one app changing mood.
    document.body.classList.toggle("theme-overseer", name === "Overseer");
    const world = name === "World";
    document.getElementById("world-view").classList.toggle("hidden", !world);
    const old = document.getElementById("page");
    const wasShown = !old.classList.contains("hidden") && old.childElementCount > 0;
    old.classList.toggle("hidden", world);
    if (world) { Desk.busy = false; window.dispatchEvent(new Event("resize")); return; }
    // Every page is drawn out of sight, charts and all, then shown whole, so nothing blanks.
    // A page you open crossfades from the last one, through a skeleton if it is slow to load.
    // A live refresh swaps in at once (a fade every few seconds would distract).
    const el = quiet ? old.cloneNode(false) : ghost(old);
    const kept = quiet && !tab ? Desk.keep?.snapshot(old) : null; // open sections, unsaved values
    if (quiet) {
      el.removeAttribute("id");
      el.classList.remove("fade-in"); // a live swap does not replay the fade
      el.style.cssText = `position:absolute; visibility:hidden; pointer-events:none; left:${old.offsetLeft}px; top:${old.offsetTop}px; width:${old.clientWidth}px; height:${old.clientHeight}px`;
      old.after(el);
    }
    Desk.tabbing = tab; // read by the page before its first await
    const render = (async () => {
      try { await Desk.pages[name](el, arg); } catch (err) { el.innerHTML = `<p class="refused">Could not load: ${Desk.esc(err.detail || err.status || err)}</p>`; }
    })();
    Desk.tabbing = false;
    if (!quiet) return Desk.open(name, old, el, render, wasShown, seq);
    await render;
    // You moved on meanwhile (another page, or a later tab or page change), or a newer draw won.
    if (Desk.current !== name || !old.isConnected || seq !== Desk.seq) { el.remove(); return; }
    const scroll = tab ? 0 : old.scrollTop;
    Desk.keep?.restore(el, kept);
    el.style.cssText = "";
    old.remove(); // el already sits after it, and stays put
    el.id = "page";
    el.scrollTop = scroll;
    Desk.keep?.scroll?.(el, kept);
    if (tab) Desk.busy = false; // a tab switch may have cut short a page change that set it
  },
  // Old page -> skeleton (only if the page is slow) -> new page, each step a crossfade.
  async open(name, old, el, render, wasShown, seq) {
    Desk.busy = true;
    try {
      const skeleton = Desk.skeleton ? Desk.skeleton(name) : "";
      let from = old;
      if (!wasShown) { // from the World: the skeleton fades in on its own
        old.innerHTML = skeleton;
        Desk.fadeIn(old);
      } else if (!(await Promise.race([render.then(() => true), wait(SKELETON_AFTER_MS).then(() => false)]))) {
        if (seq !== Desk.seq) return;
        const sk = ghost(old);
        sk.innerHTML = skeleton;
        if (!(await crossfade(old, sk, seq))) return;
        from = sk;
      }
      await render;
      if (seq === Desk.seq) await crossfade(from, el, seq);
    } finally {
      if (seq === Desk.seq) Desk.busy = false;
    }
  },
  // Called for every live message: refresh the open page a moment after the village changes.
  live(msg) {
    if (msg.type === "system.log") { Desk.onLog?.(msg); return; } // Insights > System > Live logs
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
    Desk.show(location.hash === "#desk" ? "Overview" : "World");  // /desk opens the Overview
  },
};
window.Desk = Desk;
})();
