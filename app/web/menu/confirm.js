// "Are you sure?" as a popup in the middle of the screen (plan 21), for every action that once
// took a second click: deleting, removing a key, and leaving with unsaved changes.
// Confirm.ask({ title, text, yes, no, danger }) resolves true (go ahead) or false (stay).
// Enter confirms, Esc or a click outside cancels.
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  let open = null;

  function ask({ title = "Are you sure?", text = "", yes = "Yes", no = "Cancel", danger = false } = {}) {
    open?.(false);
    return new Promise((resolve) => {
      const back = document.createElement("div");
      back.className = "confirm-back";
      back.innerHTML = `<div class="confirm-box" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title">
        <h3 id="confirm-title">${esc(title)}</h3>${text ? `<p>${esc(text)}</p>` : ""}
        <div class="confirm-row"><button class="confirm-no">${esc(no)}</button><button class="confirm-yes${danger ? " danger" : ""}">${esc(yes)}</button></div></div>`;
      const done = (answer) => {
        open = null;
        document.removeEventListener("keydown", keys, true);
        back.classList.add("closing");
        setTimeout(() => back.remove(), 120);
        resolve(answer);
      };
      const keys = (e) => {
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); done(false); }
        else if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); done(true); }
        else if (e.key !== "Tab") e.stopPropagation(); // the page behind (an editor) gets no keys
      };
      back.querySelector(".confirm-no").onclick = () => done(false);
      back.querySelector(".confirm-yes").onclick = () => done(true);
      back.onclick = (e) => { if (e.target === back) done(false); };
      document.addEventListener("keydown", keys, true);
      document.body.append(back);
      back.querySelector(danger ? ".confirm-no" : ".confirm-yes").focus();
      open = done;
    });
  }

  // Leaving with unsaved changes: true when there is nothing to lose, or you chose to discard.
  const leave = (what = "your changes") => ask({ title: "Leave without saving?", text: `You have unsaved changes. If you leave now, ${what} will be lost.`, yes: "Discard and leave", no: "Stay", danger: true });

  window.Confirm = { ask, leave };
})();
