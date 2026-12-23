// The online provider's card on the AI page (plan 41): any provider that speaks the OpenAI chat
// format. A dropdown of presets (NVIDIA, OpenAI, Gemini, Anthropic, xAI, DeepSeek, Mistral,
// Ollama, LM Studio, Custom); each keeps its own keys, address and model. "List models" asks
// the provider which models it serves. ai.js wires the keys, Save and Test; this file the rest.
"use strict";
(() => {
  const esc = (t) => AppSettings.esc(t);
  const name = (s) => s.nvidia.preset.name;

  // The first provider button and the words that name the online provider.
  const about = (p) => p.local ? `A model server on this computer (${p.name}). No key.`
    : p.id === "custom" ? "Any provider that speaks the OpenAI format, at an address you give."
      : `Hosted models from ${p.name}. Limited by each key's quota.`;
  const badge = (p) => p.keys === "required" ? "needs a key" : p.keys === "optional" ? "key if needed" : "no key";

  function keyList(s) {
    const p = s.nvidia.preset;
    if (p.keys === "none") return '<p class="muted">This server needs no key.</p>';
    return `<ul class="key-list">${s.nvidia.keys.map((k, i) => `<li><span>${esc(k)}</span><button class="danger" data-remove="${i}" title="Remove this key">Remove</button></li>`).join("")
      || `<li class="muted">No key yet.${p.keys === "optional" ? " Add one only if the provider asks for it." : ""}</li>`}</ul>
      <div class="add-key"><input id="new-key" type="password" placeholder="Paste a key${p.key_hint ? `: ${esc(p.key_hint)}` : ""}" autocomplete="off"><button id="add-key" class="primary">Add key</button></div>
      ${p.keys_at ? `<p class="muted">Keys come from ${esc(p.keys_at)}.</p>` : ""}`;
  }

  const field = (k, label, help, value, extra = "", block = false) => `<div class="setting${block ? " block" : ""}"><div class="lbl"><b>${label}</b><small>${help}</small></div>
    <div class="control">${extra || `<input data-k="${k}" type="${k === "llm_rpm" || k === "llm_concurrency" ? "number" : "text"}" value="${esc(value)}">`}</div></div>`;

  function card(s) {
    const n = s.nvidia, p = n.preset;
    const options = s.presets.map((o) => `<option value="${o.id}"${o.id === p.id ? " selected" : ""}>${esc(o.name)}</option>`).join("");
    const model = `<div class="ol-model"><input data-k="llm_model" type="text" list="ol-models" value="${esc(n.model)}" placeholder="Choose with List models">
      <datalist id="ol-models"></datalist><button id="ol-list" class="small">List models</button></div>`;
    return `<section class="card2" id="ai-nvidia"><div class="ai-head"><h3>${esc(name(s))}</h3>
      <label class="ol-pick"><span class="muted">Provider</span><select id="ol-preset" aria-label="Online provider">${options}</select></label></div>
      ${p.note ? `<p class="ai-warn">${esc(p.note)}</p>` : ""}
      ${keyList(s)}
      <div class="settings-form">
        ${field("llm_base_url", "Address", "The provider's OpenAI-compatible address, ending in /v1 for most", n.base_url, "", true)}
        ${field("llm_model", "Model", "The model every villager thinks with. It must support tool calls.", n.model, model, true)}
        ${field("llm_rpm", "Requests a minute", "Per key: the most the provider allows you", n.rpm)}
        ${field("llm_concurrency", "Requests at once", "How many villagers may think at the same time", n.concurrency)}</div>
      <div class="key-test"><button id="test-key">Test the connection</button><button id="save-pace">Save</button><span id="key-note"></span></div></section>`;
  }

  // ``act`` and ``call`` come from ai.js, so a refusal shows in the card's note.
  function wire(el, call, act) {
    el.querySelector("#ol-preset").onchange = (e) => act(() => call("/api/ai/online/provider", "POST", { provider: e.target.value }), "#key-note");
    el.querySelector("#ol-list").onclick = async () => {
      const note = el.querySelector("#key-note");
      note.innerHTML = '<span class="state wait">asking the provider...</span>';
      try {
        const { models } = await call("/api/ai/online/models");
        el.querySelector("#ol-models").innerHTML = models.map((m) => `<option value="${esc(m)}"></option>`).join("");
        note.innerHTML = `<span class="state ok">${models.length} models. Click the Model box to choose one, then Save.</span>`;
        el.querySelector('[data-k="llm_model"]').focus();
      } catch (e) {
        note.innerHTML = `<span class="state error">${esc(e.detail || "The provider did not answer.")}</span>`;
      }
    };
  }

  window.AiOnline = { card, wire, name, about, badge };
})();
