// The AI page's local engine card (plans 28 and 29): the engine's state and log, the engine pack
// (Vulkan for any card, CUDA for NVIDIA: much faster there), Start and Try again, the speed
// test, and whether a thinking model may think first. ai.js draws it and routes its clicks here.
"use strict";
(() => {
  const { esc } = AppSettings;
  const mb = (bytes) => `${Math.round(bytes / 1024 / 1024)} MB`;
  const WORDS = { running: "Running", starting: "Starting", failed: "Failed", stopped: "Stopped", stopping: "Stopping" };

  // A pack downloading: one bar per file, "file 1 of 2".
  function progress(s) {
    const e = s.engine, d = s.downloads["llama-engine"];
    if (!d || !(d.state === "downloading" || d.state === "checking")) return "";
    const pct = d.total ? Math.min(100, (100 * d.got) / d.total) : 0;
    const part = e.fetching && e.fetching.parts > 1 ? ` (file ${e.fetching.part} of ${e.fetching.parts})` : "";
    return `<div class="ai-bar"><i style="width:${pct.toFixed(1)}%"></i></div><small class="muted">${d.state === "checking" ? "Checking and unpacking..." : `${pct.toFixed(0)} %`}${part}</small>`;
  }

  // No engine yet, or a faster pack for this card that is not downloaded.
  function offer(s) {
    const e = s.engine, best = e.packs[e.best], d = s.downloads["llama-engine"], bar = progress(s);
    const failed = d && d.state === "failed" ? `<small class="ai-warn">${esc(d.error || "The download failed.")}</small> ` : "";
    const button = (label) => bar || `${failed}<button class="primary" data-pack="${e.best}">${label} (${mb(best.size)})</button>`;
    if (!e.binary) {
      return `<div class="ai-missing"><p>The local engine is not installed yet. It runs the local models on this computer: llama.cpp ${esc(e.release)} (${esc(best.name)}), from GitHub, with its SHA-256 checked.</p>
        <div class="ai-row-act">${button("Download the engine")}</div></div>`;
    }
    if (best.installed || e.pack === e.best) return "";
    return `<div class="ai-missing"><p>A faster engine for your graphics card: <b>${esc(best.name)}</b>. On an NVIDIA card it writes several times faster than the engine you have now (${esc(e.packs[e.pack]?.name || e.pack)}).</p>
      <div class="ai-row-act">${button("Download the faster engine")}</div></div>`;
  }

  function card(s) {
    const e = s.engine;
    // The chosen model can start here too (the same Use request as its row in the table).
    const start = e.binary && s.local_model && (e.state === "stopped" || e.state === "failed")
      ? `<button class="primary" data-use="${esc(s.local_model)}">${e.state === "failed" ? "Try again" : "Start"}</button>` : "";
    const pack = e.pack ? (e.packs[e.pack]?.name || e.pack) : "none";
    return `<div class="ai-head"><h3>Local engine</h3><div class="ai-actions">${start}
      <button id="eng-bench" ${e.state === "running" ? "" : "disabled"} title="One request to measure this computer's speed">Speed test</button>
      <button id="eng-stop" ${e.state === "stopped" || e.state === "failed" ? "disabled" : ""}>Stop</button></div></div>
      ${offer(s)}
      <div class="ai-cells four"><div class="ai-cell"><small>State</small><b class="${e.state === "running" ? "ok" : e.state === "failed" ? "warn" : ""}">${WORDS[e.state] || e.state}</b></div>
      <div class="ai-cell"><small>Model</small><b>${esc(e.model || "none")}</b></div>
      <div class="ai-cell"><small>Engine</small><b>${esc(pack)}</b></div>
      <div class="ai-cell"><small>Placement</small><b>${e.rung ? "processor (fallback)" : e.flags && e.flags.gpu_layers ? "graphics card" : e.model ? "processor" : "-"}</b></div></div>
      <label class="ai-think"><input type="checkbox" id="eng-think" ${s.local_thinking ? "checked" : ""}>
        <span><b>Let the model think before it acts</b><small class="muted">Off: much faster. On: a model that can think writes up to ${esc(String(e.thinking_budget))} thinking tokens per request first. A model that always thinks (marked in the table) is slow either way.</small></span></label>
      ${e.error && e.binary ? `<p class="ai-warn">${esc(e.error)}</p>` : ""}
      <div class="ai-log">${(s.engine_lines.length ? s.engine_lines : ["No engine output yet."]).map((l) => `<div>${esc(l)}</div>`).join("")}</div>`;
  }

  // True when this click was the engine card's. ``act`` sends a request and redraws the page.
  function click(e, call, act) {
    const t = e.target.closest("button, input");
    if (!t) return false;
    if (t.id === "eng-stop") { act(() => call("/api/ai/engine/stop", "POST")); return true; }
    if (t.id === "eng-bench") { t.textContent = "Testing..."; act(() => call("/api/ai/engine/bench", "POST")); return true; }
    if (t.id === "eng-think") { act(() => call("/api/ai/provider", "POST", { local_thinking: t.checked })); return true; }
    if (t.dataset.pack) { t.disabled = true; act(() => call("/api/ai/engine/fetch", "POST", { pack: t.dataset.pack })); return true; }
    return false;
  }

  window.AiEngine = { card, click };
})();
