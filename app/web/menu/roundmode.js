// Round mode (plan 31): Turns or Dynamic, with the warning for the AI provider. Used on the
// New simulation screen (setup.js) and in the Esc menu (escmenu.js).
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const OPTIONS = [
    ["turns", "Turns", "One villager at a time. The slowest mode, and the easiest to follow."],
    ["dynamic", "Dynamic", "Villagers at different places act at the same time. Villagers at one place still take turns."],
  ];

  // Dynamic mode is faster only when the model answers more than one request at a time.
  function warning(info) {
    if (info.provider === "local") {
      return info.local_slots > 1
        ? `Up to ${info.local_slots} villagers can think at the same time. Each one thinks a little slower.`
        : "Your graphics card has room for one request at a time. Dynamic mode will not be faster on this computer.";
    }
    return `NVIDIA allows ${info.rpm} requests a minute per key. Dynamic mode keeps to this limit. With few keys, it may be no faster.`;
  }

  function html(info, mode) {
    return `<div class="round-mode">${OPTIONS.map(([key, label, about]) => `<label class="round-pick">
      <input type="radio" name="round-mode" value="${key}" ${mode === key ? "checked" : ""}><b>${label}</b><small>${about}</small>
      ${key === "dynamic" ? `<small class="round-warn">${esc(warning(info))}</small>` : ""}</label>`).join("")}</div>`;
  }

  const read = (root) => root.querySelector('input[name="round-mode"]:checked')?.value || "turns";

  window.RoundMode = { html, read, warning };
})();
