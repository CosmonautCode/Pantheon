// Keyboard use on the world page (plan 39, feature 20): pause and speed, the next or previous
// villager, the Desk tabs by number, and ? for a list of every key. The camera keys are in
// viewer.js, Esc in escmenu.js and C in cinema.js. The villager badges take Tab and Enter.
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const KEYS = [
    ["Space or P", "Pause or resume"], [", and .", "Slower or faster"],
    ["[ and ]", "Previous or next villager (opens the card)"], ["1 to 9, 0", "The tabs across the top"],
    ["W A S D or arrows", "Move the camera"], ["Q and E", "Turn the camera"], ["+ and -", "Zoom"],
    ["R", "Back to the whole island"], ["F", "Follow the villager you chose, or the action"],
    ["C", "Cinema mode"], ["Tab, then Enter", "Move between buttons and villagers, and press one"],
    ["Esc", "Close a card or a list, or open the menu"], ["?", "This list"],
  ];
  let help = null;

  function shut() { help?.remove(); help = null; }
  function showHelp() {
    if (help) return shut();
    help = document.createElement("div");
    help.className = "esc-veil keys-veil";
    help.innerHTML = `<div class="esc-box keys-box" role="dialog" aria-modal="true" aria-labelledby="keys-title">
      <h2 id="keys-title">Keys</h2><table class="keys-table">${KEYS.map(([k, what]) => `<tr><th>${k}</th><td>${what}</td></tr>`).join("")}</table>
      <button id="keys-close">Close</button></div>`;
    document.body.append(help);
    help.onclick = (e) => { if (e.target === help) shut(); };
    $("keys-close").onclick = shut;
    $("keys-close").focus();
  }

  // The living villagers' badges in their order, and a step from the one chosen last (by a click
  // or a key: the bar marks it only when it next redraws).
  let chosen = null;
  document.addEventListener?.("click", (e) => { const b = e.target.closest?.("#badges .badge"); if (b) chosen = b.dataset.slug; }, true);
  const all = (q) => [...(document.querySelectorAll?.(q) ?? [])];  // none in the page tests' stand-in
  function step(by) {
    const living = all("#badges .badge:not(.dead)");
    if (!living.length) return;
    const now = living.findIndex((b) => b.dataset.slug === chosen);
    const at = now < 0 ? (by > 0 ? 0 : living.length - 1) : (now + by + living.length) % living.length;
    const next = living[at], slug = next.dataset.slug;
    next.click();
    setTimeout(() => all(`#badges .badge[data-slug="${slug}"]`)[0]?.focus(), 400);  // the bar redraws
  }

  function speed(by) {
    const s = $("speed");
    if (!s || s.disabled) return;
    const i = Math.min(s.options.length - 1, Math.max(0, s.selectedIndex + by));
    if (i === s.selectedIndex) return;
    s.selectedIndex = i;
    s.dispatchEvent(new Event("change"));
  }

  const TYPING = new Set(["INPUT", "SELECT", "TEXTAREA"]);
  window.addEventListener?.("keydown", (e) => {
    if (help && e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); shut(); return; }
    if (e.ctrlKey || e.altKey || e.metaKey || TYPING.has(e.target.tagName) || e.target.isContentEditable) return;
    const onButton = e.target.tagName === "BUTTON" || e.target.getAttribute?.("role") === "button";
    if ((e.key === "Enter" || e.key === " ") && e.target.classList?.contains("badge")) { e.preventDefault(); e.target.click(); return; }
    if (help || all(".esc-veil:not(.keys-veil)").length) return;  // a menu or a popup is open
    if (e.key === "?") { e.preventDefault(); showHelp(); return; }
    if ((e.key === " " && !onButton) || e.key.toLowerCase() === "p") { e.preventDefault(); $("play")?.click(); return; }
    if (e.key === ",") return speed(-1);
    if (e.key === ".") return speed(1);
    if (e.key === "[") return step(-1);
    if (e.key === "]") return step(1);
    if (/^[0-9]$/.test(e.key)) {
      all("#nav button")[(Number(e.key) + 9) % 10]?.click();
    }
  }, true);

  window.Keys = { showHelp, KEYS };
})();
