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

  function engineCard(s) {
    const e = s.engine, words = { running: "Running", starting: "Starting", failed: "Failed", stopped: "Stopped", stopping: "Stopping" };
    return `<div class="ai-head"><h3>Local engine</h3><div class="ai-actions">
      <button id="eng-bench" ${e.state === "running" ? "" : "disabled"} title="One request to measure this computer's speed">Speed test</button>
      <button id="eng-stop" ${e.state === "stopped" ? "disabled" : ""}>Stop</button></div></div>
      <div class="ai-cells four"><div class="ai-cell"><small>State</small><b class="${e.state === "running" ? "ok" : e.state === "failed" ? "warn" : ""}">${words[e.state] || e.state}</b></div>
      <div class="ai-cell"><small>Model</small><b>${esc(e.model || "none")}</b></div>
      <div class="ai-cell"><small>Context</small><b>${e.context ? `${Math.round(e.context / 1024)} K tokens` : "-"}</b></div>
      <div class="ai-cell"><small>Placement</small><b>${e.rung ? "processor (fallback)" : e.flags && e.flags.gpu_layers ? "graphics card" : e.model ? "processor" : "-"}</b></div></div>
      ${e.error ? `<p class="ai-warn">${esc(e.error)}</p>` : ""}
      <div class="ai-log">${(s.engine_lines.length ? s.engine_lines : ["No engine output yet."]).map((l) => `<div>${esc(l)}</div>`).join("")}</div>`;
  }

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="settings-grid"><div class="card2 full"><div class="sk sk-h3"></div></div></div></div>`;
    let s = await call("/api/ai");
    const token = Symbol("ai");
    el.dataset.page = "ai";
    el.aiToken = token;
    const paint = () => {
      el.innerHTML = `<div class="menu-panel wide ai-page"><div class="page-head"><h2>AI</h2><div class="ai-chips" id="ai-chips">${chips(s)}</div></div>
        <p class="muted ai-lead">Where the villagers think. Pantheon recommends. You choose, download and connect.</p>
        <div class="settings-grid scroll">${providerCard(s)}${computerCard(s.hardware)}${nvidiaCard(s)}
          <section class="card2 full"><div id="ai-models">${AiModels.render(s)}</div>${AiModels.addForm()}</section>
          <section class="card2 full" id="ai-engine">${engineCard(s)}</section></div>
        <div class="settings-save"><span class="muted">Changes apply at once. Downloads continue when you leave this page.</span>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
      wire();
    };
    const refresh = async (full) => {
      s = await call("/api/ai");
      if (el.aiToken !== token) return;
      if (full) return paint();
      el.querySelector("#ai-chips").innerHTML = chips(s);
      el.querySelector("#ai-models").innerHTML = AiModels.render(s);
      el.querySelector("#ai-engine").innerHTML = engineCard(s);
    };
    const act = async (fn, note) => {
      try { await fn(); } catch (e) {  // keep the page as it is, so the reason stays in view
        const t = el.querySelector(note || "#ai-note");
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
      if (e.target.closest("#eng-bench")) { e.target.textContent = "Testing..."; return act(() => call("/api/ai/engine/bench", "POST")); }
      AiModels.click(e, s, act);
    };
    if (!el.aiBound) { el.addEventListener("click", (e) => el.aiClick?.(e)); el.aiBound = true; }
    paint();
    const timer = setInterval(() => { if (el.aiToken !== token || !document.body.contains(el)) return clearInterval(timer); refresh(false).catch(() => {}); }, 2000);
  }

  window.AiPage = { show };
})();
