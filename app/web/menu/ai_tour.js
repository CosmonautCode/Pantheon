// A walk round the AI page (plan 30): on the first visit, and from "Show me around". Each step
// frames one part of the page and says what it is for. The last step names the model the page
// marks Recommended for this computer and offers to set it up. Finish or Skip saves
// ai_tour_done, so the walk does not start by itself again.
"use strict";
(() => {
  const { call, esc } = AppSettings;
  const STEPS = [
    ["#ai-chips", "What is ready", "These marks show the state of the AI at a glance. When one says \"Not ready to start a simulation\", set up one provider below first."],
    ["#ai-provider", "Where the villagers think", "<b>Online</b> (the first button, named after the provider you choose below): NVIDIA, OpenAI, Gemini, Anthropic, and any other provider that speaks the OpenAI format. <b>Local</b>: a model on this computer, free and private. <b>Hybrid</b>: the online provider first, and the local model when it fails."],
    ["#ai-computer", "This computer", "What Pantheon found here: the graphics card, the processor and the memory. It decides which local models fit and how fast a turn is."],
    ["#ai-nvidia", "The online provider", "Choose a provider in the list, paste its key, press List models to pick a model, then Save and Test the connection. Each provider keeps its own keys. Skip this card if you use a local model."],
    ["#ai-models", "Local models", "Models that run on this computer, best fit first, with the time one villager turn takes. Download a model, then press Use."],
    ["#ai-engine", "The local engine", "The program that runs a local model. Download it once. Pantheon picks the fastest version for your graphics card."],
  ];
  let open = null;  // { layer, ring, card, i, s, act, el, frame }

  const pick = (s) => s.recommended.find((m) => m.recommended);
  const installed = (s, id) => s.installed.some((m) => m.id === id);

  function last(s) {
    const m = pick(s);
    if (!m) return ["#ai-models", "Where to start", "No tested model fits this computer well. Set up an online provider above, or download the model at the top of the list."];
    const turn = m.turn_minutes < 1 ? "under a minute" : `about ${m.turn_minutes} min`;
    const slow = s.hardware && !s.hardware.gpu ? `<b>${AiModels.SLOW}</b> If you still want a local model, this is the best one. ` : "";
    const quick = s.recommended.find((f) => f.fastest);
    const alt = quick ? ` If speed matters most, ${esc(quick.name)} (marked Fastest) has shorter turns, but its villagers repeat themselves more.` : "";
    return [`[data-pick="${m.id}"]`, `We recommend ${m.name}`,
      `${slow}In our game tests ${esc(m.name)} gave the best play for its speed on a computer like this: one villager turn takes ${turn}.${alt} Press <b>Set it up</b>: Pantheon chooses Local, downloads the engine and the model, and you press Use when the download ends.`];
  }

  function draw() {
    const { card, i, s } = open;
    const [, title, text] = i < STEPS.length ? STEPS[i] : last(s);
    const end = i === STEPS.length;
    const m = pick(s);
    const ready = m && installed(s, m.id);
    card.innerHTML = `<small class="muted">${i + 1} of ${STEPS.length + 1}</small><h3>${esc(title)}</h3><p>${text}</p>
      <div class="tour-row"><button class="back" id="tour-skip">${end ? "Close" : "Skip"}</button><span></span>
      ${i ? '<button class="back" id="tour-prev">Back</button>' : ""}
      ${end && m ? `<button class="primary" id="tour-setup">${ready ? `Use ${esc(m.name)}` : "Set it up"}</button>` : `<button class="primary" id="tour-next">${end ? "Finish" : "Next"}</button>`}</div>`;
    card.querySelector("#tour-skip").onclick = finish;
    card.querySelector("#tour-prev")?.addEventListener("click", () => go(i - 1));
    card.querySelector("#tour-next")?.addEventListener("click", () => (end ? finish() : go(i + 1)));
    card.querySelector("#tour-setup")?.addEventListener("click", () => setup(m, ready));
    card.querySelector(".primary").focus({ preventScroll: true });
    open.size = [card.offsetWidth, card.offsetHeight];  // measured once a step, not each frame
    glide();
    const target = document.querySelector(i < STEPS.length ? STEPS[i][0] : last(s)[0]);
    target?.scrollIntoView({ block: "center", behavior: calm() ? "auto" : "smooth" });
  }

  const calm = () => Comfort.calm();

  // A new step: the frame and the card slide to it (transform only), and the card's text fades
  // in. Between steps they follow the page at once, with no animation to lag behind a scroll.
  function glide() {
    const { layer, card } = open;
    layer.classList.add("glide");
    card.classList.remove("fresh");
    void card.offsetWidth;  // restart the fade
    card.classList.add("fresh");
    clearTimeout(open.glideTimer);
    open.glideTimer = setTimeout(() => open && layer.classList.remove("glide"), 320);
  }

  // The page draws itself again every few seconds: find the target each frame and follow it.
  // Styles are written only when the target moved.
  function follow() {
    if (!open) return;
    const { ring, card, i, s } = open;
    const target = document.querySelector(i < STEPS.length ? STEPS[i][0] : last(s)[0]);
    if (target) {
      const r = target.getBoundingClientRect(), pad = 6, gap = 14;
      const [w, h] = open.size;
      const below = r.bottom + pad + gap + h < innerHeight;
      const top = Math.min(below ? r.bottom + pad + gap : Math.max(12, r.top - pad - gap - h), innerHeight - h - 12);
      const left = Math.min(Math.max(12, r.left), innerWidth - w - 12);
      const key = [r.left, r.top, r.width, r.height, left, top].map(Math.round).join();
      if (key !== open.key) {
        open.key = key;
        ring.style.transform = `translate3d(${r.left - pad}px, ${r.top - pad}px, 0)`;
        ring.style.width = `${r.width + pad * 2}px`;
        ring.style.height = `${r.height + pad * 2}px`;
        ring.style.opacity = "1";
        card.style.transform = `translate3d(${left}px, ${top}px, 0)`;
      }
    } else if (open.key !== "none") { open.key = "none"; ring.style.opacity = "0"; }
    open.frame = requestAnimationFrame(follow);
  }

  function go(i) {
    open.i = i;
    open.s = open.state();
    draw();
  }

  // One download runs at a time: the engine first (when missing), then the model.
  async function setup(m, ready) {
    const { act, s } = open;
    finish();
    await act(async () => {
      await call("/api/ai/provider", "POST", { ai_provider: "local" });
      if (ready) return call(`/api/ai/models/${m.id}/use`, "POST");
      if (!s.engine.binary) {
        await call("/api/ai/engine/fetch", "POST", {});
        for (let t = 0; t < 900; t++) {  // up to 30 min
          await new Promise((done) => setTimeout(done, 2000));
          const now = await call("/api/ai");
          const d = now.downloads["llama-engine"];
          if (now.engine.binary && (!d || d.state === "done")) break;
          if (d && (d.state === "failed" || d.state === "cancelled")) return;  // the engine card says why
        }
      }
      return call(`/api/ai/models/${m.id}/download`, "POST");
    });
  }

  function finish() {
    if (!open) return;
    cancelAnimationFrame(open.frame);
    clearTimeout(open.glideTimer);
    open.layer.remove();
    removeEventListener("keydown", keys, true);
    open = null;
    call("/api/settings", "POST", { ai_tour_done: true }).catch(() => {});
  }

  // Esc ends the walk (and not the Esc menu behind it). The arrow keys step.
  function keys(e) {
    if (!open) return;
    if (e.key === "Escape") { e.stopImmediatePropagation(); e.preventDefault(); finish(); }
    else if (e.key === "ArrowRight" && open.i < STEPS.length) go(open.i + 1);
    else if (e.key === "ArrowLeft" && open.i > 0) go(open.i - 1);
  }

  function start(el, state, act) {
    if (open) return;
    const layer = document.createElement("div");
    layer.className = "tour-layer";
    layer.innerHTML = '<div class="tour-ring"></div><div class="tour-card" role="dialog" aria-modal="true" aria-live="polite"></div>';
    document.body.append(layer);
    open = { layer, ring: layer.firstChild, card: layer.lastChild, i: 0, s: state(), state, act, el, frame: 0, key: "", size: [0, 0] };
    addEventListener("keydown", keys, true);
    draw();
    layer.classList.remove("glide");  // the first step appears in place, not from a corner
    follow();
  }

  window.AiTour = { start };
})();
