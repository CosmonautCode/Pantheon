// The Local models table of the AI page (plan 28): the recommended models with fit and speed
// for this computer, the models you added, and the buttons Download, Pause, Cancel, Use and
// Remove. Speeds are estimates until a speed test runs on the model.
"use strict";
(() => {
  const { call, esc } = AppSettings;
  const GB = 1024 ** 3;
  const gb = (b) => (b ? `${(b / GB).toFixed(1)} GB` : "?");
  const FIT = { fits: ["ok", "Fits"], tight: ["warn", "Tight"], too_big: ["bad", "Too big"] };
  const WHERE = { gpu: "Graphics card", split: "Split: card and memory", cpu: "Processor" };
  // Plan 30 in-game tests: on a processor alone one game hour took 20 min or more.
  const SLOW = "No graphics card found. A local model runs on the processor and is very, very slow: "
    + "in our tests one game hour took 20 minutes or more, against about 3 minutes with a graphics card. "
    + "We recommend an online provider (above) instead.";
  const slowWarning = (s) => (s.hardware && !s.hardware.gpu ? `<p class="ai-slow" role="alert">${SLOW}</p>` : "");

  function rows(s) {
    const have = new Map(s.installed.map((m) => [m.id, m]));
    // The installed entry brings measured speed; the note and quality stay the catalog's (newer tests).
    const list = s.recommended.map((m) => ({ ...m, ...(have.get(m.id) || {}), note: m.note, quality: m.quality, installed: have.has(m.id) }));
    // Installed but not recommended (added by you, or no longer in the list): still shown, so it can be used or removed.
    for (const m of s.installed) if (!list.some((r) => r.id === m.id)) list.push({ ...m, installed: true });
    for (const [id, d] of Object.entries(s.downloads)) {
      if (id === "llama-engine") continue;  // the engine, not a model: shown in its own card
      if (!list.some((m) => m.id === id)) list.push({ id, name: id, note: "Added by link", size: d.total, fit: "fits", runs_on: "cpu", turn_minutes: null, quality: "Unknown" });
    }
    return list;
  }

  function action(m, s) {
    const d = s.downloads[m.id];
    const small = (attr, text, cls = "") => `<button class="small ${cls}" ${attr}="${esc(m.id)}">${text}</button>`;
    if (m.installed) {
      if (s.local_model === m.id) {
        const e = s.engine.model === m.id ? s.engine.state : "stopped";
        const again = s.engine.binary && (e === "stopped" || e === "failed") ? small("data-use", e === "failed" ? "Try again" : "Start") : "";
        const hint = s.provider === "nvidia" ? '<small class="muted">Choose Local or Hybrid above so the villagers use it.</small>' : "";
        return `<span class="ai-chip ok">Chosen</span>${e === "starting" ? '<span class="muted"> starting...</span>' : ""}${again}${hint}`;
      }
      const use = s.engine.binary ? small("data-use", "Use")
        : `<button class="small" disabled title="Download the engine first (Local engine, below)">Use</button>`;
      return use + small("data-del", "Remove", "danger");
    }
    if (d && d.state === "downloading") {
      const pct = d.total ? Math.min(100, (100 * d.got) / d.total) : 0;
      return `<div class="ai-bar"><i style="width:${pct.toFixed(1)}%"></i></div><small class="muted">${gb(d.got)} of ${gb(d.total)}</small>
        ${small("data-pause", "Pause")}${small("data-cancel", "Cancel", "danger")}`;
    }
    if (d && d.state === "checking") return '<span class="muted">Checking the file...</span>';
    if (d && (d.state === "paused" || d.state === "failed")) {
      return `${d.error ? `<small class="ai-warn">${esc(d.error)}</small>` : `<small class="muted">Paused at ${gb(d.got)}</small>`}
        ${m.url ? small("data-dl", "Resume") : ""}${small("data-cancel", "Cancel", "danger")}`;
    }
    return m.url ? `<button class="small" data-dl="${esc(m.id)}" data-big="${m.fit === "too_big" ? 1 : ""}">Download</button>` : "";
  }

  function render(s) {
    const body = rows(s).map((m) => {
      const [cls, word] = FIT[m.fit] || ["", m.fit];
      const turn = m.turn_minutes == null ? "?" : `about ${m.turn_minutes < 1 ? "under 1" : m.turn_minutes} min ${m.tested ? "(tested)" : "(estimate)"}`;
      return `<tr${m.recommended ? ` data-pick="${esc(m.id)}"` : ""}><th scope="row"><b>${esc(m.name)}</b>${m.recommended ? '<span class="ai-chip ok ai-pick" title="The best play for its speed in our game tests">Recommended</span>' : ""}${m.fastest ? '<span class="ai-chip ai-pick" title="The shortest turn, but more repeated speech and wasted actions">Fastest</span>' : ""}<small>${esc(m.note || "")}</small></th><td>${gb(m.size)}</td>
        <td>${WHERE[m.runs_on] || "-"}</td><td class="${cls}">${word}${m.need_gb ? `<small>needs ${m.need_gb} GB</small>` : ""}</td>
        <td>${turn}</td><td>${esc(m.quality || "")}</td><td><div class="ai-row-act">${action(m, s)}</div></td></tr>`;
    }).join("");
    return `<div class="ai-head"><h3>Local models</h3><small class="muted">Recommended for this computer, best fit first. One turn is about 6 requests.</small></div>${slowWarning(s)}
      <div class="ai-table-box"><table class="ai-table"><thead><tr><th scope="col">Model</th><th scope="col">Download</th><th scope="col">Runs on</th>
      <th scope="col">Fit</th><th scope="col">One turn</th><th scope="col">Quality</th><th scope="col">Action</th></tr></thead><tbody>${body}</tbody></table></div>`;
  }

  // Below the table, outside the part drawn again each check, so typing is not lost.
  const addForm = () => `<div class="ai-add"><span class="muted">Any other model (a GGUF file):</span>
    <input id="add-url" type="text" placeholder="https://huggingface.co/.../model-Q4_K_M.gguf"><button id="add-link">Add by link</button>
    <input id="add-path" type="text" placeholder="C:\\models\\model.gguf"><button id="add-file">Add a file on this computer</button>
    <span id="ai-note" class="ai-warn"></span></div>`;

  async function click(e, s, act) {
    const t = e.target.closest("button");
    if (!t) return;
    const id = (k) => t.dataset[k];
    if (t.dataset.dl) {
      if (t.dataset.big && !(await Confirm.ask({ title: "This model may not fit", text: "It needs more memory than this computer has free. It may run very slowly or fail to start. Download it anyway?", yes: "Download" }))) return;
      return act(() => call(`/api/ai/models/${id("dl")}/download`, "POST"));
    }
    if (t.dataset.pause) return act(() => call(`/api/ai/models/${id("pause")}/pause`, "POST"));
    if (t.dataset.cancel) return act(() => call(`/api/ai/models/${id("cancel")}/cancel`, "POST"));
    if (t.dataset.use) { t.textContent = "Starting..."; t.disabled = true; return act(() => call(`/api/ai/models/${id("use")}/use`, "POST")); }
    if (t.dataset.del) {
      if (await Confirm.ask({ title: "Remove this model?", text: "A downloaded file is deleted from this computer. A file you added from elsewhere is kept.", yes: "Remove", danger: true }))
        act(() => call(`/api/ai/models/${id("del")}`, "DELETE"));
      return;
    }
    const root = t.closest(".ai-page");
    if (t.id === "add-link") return act(() => call("/api/ai/models/add", "POST", { url: root.querySelector("#add-url").value }));
    if (t.id === "add-file") return act(() => call("/api/ai/models/add", "POST", { path: root.querySelector("#add-path").value }));
  }

  window.AiModels = { render, addForm, click, slowWarning, SLOW };
})();
