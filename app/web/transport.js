// How the pages reach the app (plan 33). Each page loads this script first.
//
// In the desktop window the pages are files and there is no server: a fetch("/api/...") goes
// through the pywebview bridge to the app in the same process, and comes back as a normal
// Response. In a browser (python -m app.main, the development mode) fetch goes over HTTP as
// usual. So the other scripts call fetch("/api/...") the same way in both.
//
// Live events: Pantheon.subscribe(handler). The desktop app pushes them in batches
// (Pantheon.onEvents); a browser reads them from /api/stream.
"use strict";
(() => {
  const desktop = location.protocol === "file:";
  const handlers = [];
  // The bridge is there once pywebview says so; a call made before that waits for it.
  const ready = !desktop ? Promise.resolve() : new Promise((resolve) => {
    if (window.pywebview?.api?.call) resolve();
    else window.addEventListener("pywebviewready", () => resolve(), { once: true });
  });
  const NO_BODY = new Set([204, 205, 304]);  // a Response with these statuses must have no body

  if (desktop) {
    const native = window.fetch.bind(window);
    window.fetch = async (input, init = {}) => {
      const url = typeof input === "string" ? input : input.url;
      if (!url.startsWith("/api/")) return native(input, init);
      await ready;
      const type = new Headers(init.headers || {}).get("content-type");
      const reply = await window.pywebview.api.call(init.method || "GET", url, init.body ?? null, type);
      return new Response(NO_BODY.has(reply.status) ? null : reply.body,
        { status: reply.status, headers: { "content-type": reply.type || "application/json" } });
    };
  }

  function subscribe(handler) {
    if (desktop) { handlers.push(handler); return; }
    const source = new EventSource("/api/stream");
    source.onmessage = (m) => handler(JSON.parse(m.data));
  }

  // Called by the desktop app with a list of events (app/api/bridge/events.py).
  function onEvents(batch) {
    for (const message of batch) {
      for (const handler of handlers) {
        try { handler(message); } catch (err) { console.error(err); }
      }
    }
  }

  // The event log, saved where the user chooses (desktop only; a browser downloads the link).
  async function saveEventLog() {
    await ready;
    return window.pywebview.api.save_event_log();
  }

  // The stats of an ended world (doc 34), the same way.
  async function saveStats() {
    await ready;
    return window.pywebview.api.save_stats();
  }

  // A file the page made (a chronicle, a clip). Desktop: the app asks where to save it. Browser: a
  // download. Returns {saved} or {detail}, as the two above.
  async function saveFile(name, blob) {
    if (!desktop) {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = name;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
      return { saved: name };
    }
    await ready;
    const bytes = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(blob);
    });
    return window.pywebview.api.save_file(name, bytes);
  }

  // A whole simulation as a file (plan 39). Desktop: the app writes and reads it after a dialog.
  // Browser: a download, and an upload of a file the user picked.
  async function saveSimulation(simId) {
    if (!desktop) { location.href = `/api/share/sims/${encodeURIComponent(simId)}/file`; return { saved: `${simId}.pantheon` }; }
    await ready;
    return window.pywebview.api.save_simulation(simId);
  }
  async function openSimulationFile() {
    if (desktop) { await ready; return window.pywebview.api.open_simulation_file(); }
    const file = await new Promise((resolve) => {
      const input = Object.assign(document.createElement("input"), { type: "file", accept: ".pantheon" });
      input.onchange = () => resolve(input.files[0] || null);
      input.click();
    });
    if (!file) return {};
    const r = await fetch("/api/share/sims/upload", { method: "POST", headers: { "content-type": "application/octet-stream" }, body: file });
    const out = await r.json().catch(() => ({}));
    return r.ok ? out : { detail: out.detail || "refused" };
  }

  window.Pantheon = { desktop, subscribe, onEvents, saveEventLog, saveStats, saveFile, saveSimulation, openSimulationFile };
})();
