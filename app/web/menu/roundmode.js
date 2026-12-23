// Round mode (plan 31): Turns or Dynamic, how many villagers may act at the same time, and the
// warning for the AI provider. Used on the New simulation screen (setup.js) and on the AI page
// inside a simulation (ai.js).
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const OPTIONS = [
    ["turns", "Turns", "One villager at a time. The slowest mode, and the easiest to follow."],
    ["dynamic", "Dynamic", "Villagers at different places act at the same time. Villagers at one place still take turns."],
  ];

  // Dynamic mode is faster only when the model answers more than one request at a time.
  function warning(info, lanes) {
    if (info.provider === "local") {
      const room = info.local_slots;
      if (room <= 1) return "Your graphics card has room for one request at a time. Dynamic mode will not be faster on this computer.";
      if (room < lanes) return `Your graphics card has room for ${room} requests at a time, so at most ${room} villagers think at the same time. Each one thinks a little slower.`;
      return `Up to ${lanes} villagers can think at the same time. Each one thinks a little slower.`;
    }
    let text = `${info.online} allows ${info.rpm} requests a minute per key (as set on the AI page). Dynamic mode keeps to this limit. With few keys, it may be no faster.`;
    if (lanes > info.concurrency) text += ` The ${info.online} settings allow ${info.concurrency} requests at the same time, so at most ${info.concurrency} villagers act at once.`;
    return text;
  }

  function html(info, mode, lanes = info.lanes) {
    const max = info.max_lanes || 8;
    return `<div class="round-mode">${OPTIONS.map(([key, label, about]) => `<label class="round-pick">
      <input type="radio" name="round-mode" value="${key}" ${mode === key ? "checked" : ""}><b>${label}</b><small>${about}</small>
      ${key === "dynamic" ? `<span class="round-lanes">At the same time <input type="number" id="round-lanes" min="1" max="${max}" step="1" value="${lanes}"> villagers at most</span>
      <small class="round-warn">${esc(warning(info, lanes))}</small>` : ""}</label>`).join("")}</div>`;
  }

  const read = (root) => root.querySelector('input[name="round-mode"]:checked')?.value || "turns";
  const lanes = (root, info) => Math.min(info.max_lanes || 8, Math.max(1, Math.round(Number(root.querySelector("#round-lanes")?.value) || 1)));

  // The warning follows the number as it is typed. ``onChange(mode, lanes)``: optional.
  function bind(root, info, onChange) {
    const box = root.querySelector(".round-mode");
    box.addEventListener("input", (e) => {
      if (e.target.id === "round-lanes") box.querySelector(".round-warn").textContent = warning(info, lanes(root, info));
    });
    if (onChange) box.addEventListener("change", () => onChange(read(root), lanes(root, info)));
  }

  window.RoundMode = { html, read, lanes, bind, warning };
})();
