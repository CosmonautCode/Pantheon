// The AI page (plan 28), shared by the main menu and the Esc menu: the provider (NVIDIA, Local
// or Hybrid), this computer, the NVIDIA keys and pace, the local models (ai_models.js) and the
// local engine. Pantheon only recommends: nothing downloads or switches without a press. While
// the page is open it checks the server every 2 s, so downloads and the engine stay current.
"use strict";
(() => {
  const { call, esc } = AppSettings;
  const PROVIDERS = [
    ["nvidia", "NVIDIA", "needs a key", "Hosted models. Fast and strong. Limited by each key's quota."],
    ["local", "Local", "no key", "A model on this computer. Free and private. Speed depends on your hardware."],
    ["hybrid", "Hybrid", "key + local", "NVIDIA first. When NVIDIA fails too often, the local model takes over while the keys cool off."],
  ];
  const PACE = [
    ["llm_model", "Model", "text", "The NVIDIA model every villager thinks with"],
    ["llm_rpm", "Requests a minute", "number", "Per key: the most the provider allows you"],
    ["llm_concurrency", "Requests at once", "number", "How many villagers may think at the same time"],
  ];
  const chip = (cls, text) => `<span class="ai-chip ${cls}">${esc(text)}</span>`;

  function chips(s) {
    const eng = s.engine.state, using = s.route.using === "local" ? "Local" : "NVIDIA";
    return [
      s.ready.has_key ? chip("ok", "NVIDIA: key set") : chip("", "NVIDIA: no key"),
      eng === "running" ? chip("ok", "Local: running") : eng === "starting" ? chip("wait", "Local: starting") : eng === "failed" ? chip("warn", "Local: failed") : chip("", "Local: stopped"),
      chip("", `Now thinking with: ${s.provider === "local" ? "Local" : using}`),
      s.ready.ready ? "" : chip("warn", "Not ready to start a simulation"),
    ].join("");
  }

  const providerCard = (s) => `<section class="card2 full"><h3>Provider</h3><div class="ai-providers">${PROVIDERS.map(([id, name, badge, about]) =>
    `<button class="ai-prov${s.provider === id ? " on" : ""}" data-provider="${id}" aria-pressed="${s.provider === id}">
      <span class="ai-prov-head"><b>${name}</b><small>${badge}</small></span><span class="ai-prov-about">${about}</span></button>`).join("")}</div>
    ${s.provider === "hybrid" ? `<div class="ai-hybrid">
      <label><b>Switch to local after</b><span><input id="h-limit" type="number" min="1" max="50" value="${s.hybrid.hybrid_fail_limit}"> failed NVIDIA requests in
        <input id="h-window" type="number" min="10" max="3600" value="${s.hybrid.hybrid_window_seconds}"> s</span></label>
      <label><b>Let NVIDIA cool off for</b><span><input id="h-cool" type="number" min="10" max="7200" value="${s.hybrid.hybrid_cooloff_seconds}"> s, then try it again</span></label>
      <label><b>A failure is</b><span class="muted">HTTP 429, a timeout, or a server error</span></label>
      <div class="ai-hybrid-save"><button id="h-save">Save</button><span class="muted">${s.route.breaker === "open" ? `NVIDIA cools off: ${s.route.cooloff_left} s left` : `NVIDIA is ${s.route.breaker === "trial" ? "on trial" : "in use"}`}</span></div></div>` : ""}
    ${s.ready.why ? `<p class="ai-warn">${esc(s.ready.why)}</p>` : ""}</section>`;

  function computerCard(hw) {
    const gpu = hw.gpu;
    const cell = (k, v, sub) => `<div class="ai-cell"><small>${k}</small><b>${esc(v)}</b><small>${esc(sub)}</small></div>`;
    const level = { gpu: "Graphics card", gpu_small: "Small graphics card", cpu: "Processor", cpu_small: "Small processor", too_small: "Too small for a local model" }[hw.profile];
    return `<section class="card2"><div class="ai-head"><h3>This computer</h3><button id="hw-again" class="small">Check again</button></div><div class="ai-cells">
      ${cell("Graphics card", gpu ? gpu.name : "none found", gpu ? `${gpu.vram_gb.toFixed(1)} GB, ${gpu.backend}` : "local models run on the processor")}
      ${cell("Processor", hw.cpu, `${hw.threads} threads`)}
      ${cell("Memory", `${hw.ram_gb} GB`, `${hw.ram_free_gb} GB free now`)}
      ${cell("Disk for models", `${hw.disk_free_gb} GB free`, hw.models_folder)}</div>
      <p class="muted">Level: <b>${level}</b>.${hw.engine_found ? "" : " The local engine (llama-server) is not in this copy of Pantheon, so a model cannot start yet."}</p></section>`;
  }

  const nvidiaCard = (s) => `<section class="card2"><h3>NVIDIA</h3>
    <ul class="key-list">${s.nvidia.keys.map((k, i) => `<li><span>${esc(k)}</span><button class="danger" data-remove="${i}" title="Remove this key">Remove</button></li>`).join("")
      || '<li class="muted">No key yet.</li>'}</ul>
    <div class="add-key"><input id="new-key" type="password" placeholder="Paste a key: nvapi-..." autocomplete="off"><button id="add-key" class="primary">Add key</button></div>
    <div class="settings-form">${PACE.map(([k, label, kind, help]) => `<div class="setting"><div class="lbl"><b>${label}</b><small>${help}</small></div>
      <div class="control"><input data-k="${k}" type="${kind}" value="${esc(s.nvidia[k.replace("llm_", "")])}"></div></div>`).join("")}</div>
    <div class="key-test"><button id="test-key">Test the connection</button><button id="save-pace">Save</button><span id="key-note"></span></div></section>`;

  // No engine in this copy: offer to download it (the pinned llama.cpp release, SHA-256 checked).
  function engineMissing(s) {
    const e = s.engine, d = s.downloads["llama-engine"], mb = Math.round(e.download_size / 1024 / 1024);
    let act = `<button class="primary" id="eng-fetch">Download the engine (${mb} MB)</button>`;
    if (d && (d.state === "downloading" || d.state === "checking")) {
      const pct = d.total ? Math.min(100, (100 * d.got) / d.total) : 0;
      act = `<div class="ai-bar"><i style="width:${pct.toFixed(1)}%"></i></div><small class="muted">${d.state === "checking" ? "Checking and unpacking..." : `${pct.toFixed(0)} %`}</small>`;
    } else if (d && d.state === "failed") act = `<small class="ai-warn">${esc(d.error || "The download failed.")}</small> ${act}`;
    return `<div class="ai-missing"><p>The local engine is not installed yet. It runs the local models on this computer: llama.cpp ${esc(e.release)}, from GitHub, with its SHA-256 checked.</p>
      <div class="ai-row-act">${act}</div></div>`;
  }

  function engineCard(s) {
    const e = s.engine, words = { running: "Running", starting: "Starting", failed: "Failed", stopped: "Stopped", stopping: "Stopping" };
    // The chosen model can start here too (the same Use request as its row in the table).
    const start = e.binary && s.local_model && (e.state === "stopped" || e.state === "failed")
      ? `<button class="primary" data-use="${esc(s.local_model)}">${e.state === "failed" ? "Try again" : "Start"}</button>` : "";
    return `<div class="ai-head"><h3>Local engine</h3><div class="ai-actions">${start}
      <button id="eng-bench" ${e.state === "running" ? "" : "disabled"} title="One request to measure this computer's speed">Speed test</button>
      <button id="eng-stop" ${e.state === "stopped" || e.state === "failed" ? "disabled" : ""}>Stop</button></div></div>
      ${e.binary ? "" : engineMissing(s)}
      <div class="ai-cells four"><div class="ai-cell"><small>State</small><b class="${e.state === "running" ? "ok" : e.state === "failed" ? "warn" : ""}">${words[e.state] || e.state}</b></div>
      <div class="ai-cell"><small>Model</small><b>${esc(e.model || "none")}</b></div>
      <div class="ai-cell"><small>Context</small><b>${e.context ? `${Math.round(e.context / 1024)} K tokens` : "-"}</b></div>
      <div class="ai-cell"><small>Placement</small><b>${e.rung ? "processor (fallback)" : e.flags && e.flags.gpu_layers ? "graphics card" : e.model ? "processor" : "-"}</b></div></div>
      ${e.error && e.binary ? `<p class="ai-warn">${esc(e.error)}</p>` : ""}
      <div class="ai-log">${(s.engine_lines.length ? s.engine_lines : ["No engine output yet."]).map((l) => `<div>${esc(l)}</div>`).join("")}</div>`;
  }

  // Something changes on its own (a download, the engine starting): check often. Else seldom.
  const busy = (s) => s.engine.state === "starting" || Object.values(s.downloads).some((d) => d.state === "downloading" || d.state === "checking");

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="settings-grid"><div class="card2 full"><div class="sk sk-h3"></div></div></div></div>`;
    let s = await call("/api/ai");
    const token = Symbol("ai");
    el.dataset.page = "ai";
    el.aiToken = token;
    const parts = {};  // the last drawn HTML of each live part: unchanged parts are not touched
    const put = (id, html) => {
      if (parts[id] === html) return;
      parts[id] = html;
      const node = el.querySelector(`#${id}`);
      if (node) node.innerHTML = html;
    };
    const paint = () => {
      const scroller = el.querySelector(".ai-page .scroll");
      const top = scroller ? scroller.scrollTop : 0;  // a redraw after a button keeps your place
      parts["ai-chips"] = chips(s); parts["ai-models"] = AiModels.render(s); parts["ai-engine"] = engineCard(s);
      el.innerHTML = `<div class="menu-panel wide ai-page"><div class="page-head"><h2>AI</h2><div class="ai-chips" id="ai-chips">${parts["ai-chips"]}</div></div>
        <p class="muted ai-lead">Where the villagers think. Pantheon recommends. You choose, download and connect.</p>
        <p class="ai-warn ai-msg" id="ai-msg" role="status"></p>
        <div class="settings-grid scroll">${providerCard(s)}${computerCard(s.hardware)}${nvidiaCard(s)}
          <section class="card2 full"><div id="ai-models">${parts["ai-models"]}</div>${AiModels.addForm()}</section>
          <section class="card2 full" id="ai-engine">${parts["ai-engine"]}</section></div>
        <div class="settings-save"><span class="muted">Changes apply at once. Downloads continue when you leave this page.</span>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
      if (top) el.querySelector(".ai-page .scroll").scrollTop = top;
      if (el.classList.contains("ai-page-shown")) el.querySelector(".ai-page").style.animation = "none";
      el.classList.add("ai-page-shown");
      wire();
    };
    const refresh = async (full) => {
      s = await call("/api/ai");
      if (el.aiToken !== token) return;
      if (full) return paint();
      put("ai-chips", chips(s));
      put("ai-models", AiModels.render(s));
      put("ai-engine", engineCard(s));
    };
    const act = async (fn, note) => {
      try { await fn(); } catch (e) {  // keep the page as it is, so the reason stays in view
        const t = el.querySelector(note || "#ai-msg");
        if (t) t.textContent = String(e.detail?.message || e.detail?.[0]?.msg || e.detail || "refused");
        return refresh(false);
      }
      await refresh(true);
    };
    function wire() {
      if (back) el.querySelector("#back").onclick = () => { el.aiToken = null; el.aiClick = null; back(); };
      el.querySelectorAll("[data-provider]").forEach((b) => (b.onclick = () => act(() => call("/api/ai/provider", "POST", { ai_provider: b.dataset.provider }))));
      el.querySelector("#h-save")?.addEventListener("click", () => act(() => call("/api/ai/provider", "POST", {
        hybrid_fail_limit: Number(el.querySelector("#h-limit").value), hybrid_window_seconds: Number(el.querySelector("#h-window").value),
        hybrid_cooloff_seconds: Number(el.querySelector("#h-cool").value) })));
      el.querySelector("#hw-again").onclick = () => act(() => call("/api/ai/hardware", "POST"));
      el.querySelector("#add-key").onclick = () => act(() => call("/api/ai/nvidia/keys", "POST", { key: el.querySelector("#new-key").value }), "#key-note");
      el.querySelectorAll("[data-remove]").forEach((b) => (b.onclick = async () => {
        if (await Confirm.ask({ title: "Remove this key?", text: "The key is removed from Pantheon. You can add it again later.", yes: "Remove", danger: true }))
          act(() => call(`/api/ai/nvidia/keys/${b.dataset.remove}`, "DELETE"));
      }));
      el.querySelector("#save-pace").onclick = () => act(() => call("/api/ai/nvidia", "POST", Object.fromEntries([...el.querySelectorAll("[data-k]")].map((i) =>
        [i.dataset.k, i.type === "number" ? Number(i.value) : i.value]))), "#key-note");
      el.querySelector("#test-key").onclick = async () => {
        const note = el.querySelector("#key-note");
        note.innerHTML = '<span class="state wait">testing...</span>';
        const r = await call("/api/ai/nvidia/test", "POST").catch((e) => ({ state: "error", detail: e.detail }));
        note.innerHTML = `<span class="state ${r.state === "ready" ? "ok" : "error"}">${r.state === "ready" ? "Connected: the model is ready" : esc(`${r.state}${r.detail ? `: ${r.detail}` : ""}`)}</span>`;
      };
    }
    // The models table and the engine card are drawn again on each check, so one click listener
    // on the page's element serves them. It is bound once; each opening of the page swaps it.
    el.aiClick = (e) => {
      if (el.aiToken !== token) return;
      if (e.target.closest("#eng-stop")) return act(() => call("/api/ai/engine/stop", "POST"));
      if (e.target.closest("#eng-fetch")) { e.target.disabled = true; return act(() => call("/api/ai/engine/fetch", "POST")); }
      if (e.target.closest("#eng-bench")) { e.target.textContent = "Testing..."; return act(() => call("/api/ai/engine/bench", "POST")); }
      AiModels.click(e, s, act);
    };
    if (!el.aiBound) { el.addEventListener("click", (e) => el.aiClick?.(e)); el.aiBound = true; }
    el.classList.remove("ai-page-shown");
    paint();
    // Check every 2 s while something moves on its own, else every 8 s. Hidden tab: not at all.
    const tick = async () => {
      if (el.aiToken !== token || !document.body.contains(el)) return;
      if (!document.hidden) await refresh(false).catch(() => {});
      setTimeout(tick, busy(s) ? 2000 : 8000);
    };
    setTimeout(tick, 2000);
  }

  window.AiPage = { show };
})();
