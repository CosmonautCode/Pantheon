// The loading bar for Pause and Run (plan 21). Pressing Run shows "Starting..." on the button and
// a moving bar under the header until the village shows a sign of life (a turn starts, or the
// status line speaks); pressing Pause shows it until the server confirms. It gives up after 30 s.
"use strict";
(() => {
  const LIMIT_MS = 30000;
  let job = null; // { label, timer }

  function bar() {
    let el = document.getElementById("busy-bar");
    if (!el) {
      el = document.createElement("div");
      el.id = "busy-bar";
      el.className = "busy-bar";
      el.innerHTML = "<i></i>";
      document.querySelector("header.bar")?.append(el);
    }
    return el;
  }

  function start(button, label) {
    stop();
    job = { button, label, timer: setTimeout(stop, LIMIT_MS) };
    button.classList.add("busy");
    button.disabled = true;
    button.dataset.label = label;
    bar().classList.add("on");
  }

  function stop() {
    if (!job) return;
    clearTimeout(job.timer);
    job.button.classList.remove("busy");
    job.button.disabled = false;
    delete job.button.dataset.label;
    job = null;
    document.getElementById("busy-bar")?.classList.remove("on");
  }

  // Every live message: a turn or a status line means the world is moving again.
  function seen(msg) {
    if (job?.waitFor === "life" && (msg.type === "turn.started" || msg.type === "system.status")) stop();
  }

  // Run: wait for life. Pause: wait for the server's answer only.
  async function press(button, resume, send) {
    start(button, resume ? "Starting..." : "Pausing...");
    job.waitFor = resume ? "life" : "answer";
    try { await send(); } catch { stop(); return; }
    if (!resume) stop();
  }

  window.Busy = { press, seen, stop };
})();
