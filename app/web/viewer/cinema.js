// Cinema mode (plan 39, feature 16): no panels, and the camera goes by itself to what matters most,
// stays for what is said there, and moves on. Any click gives the camera back. And a clip of the
// map: up to 60 seconds, saved as a video.
"use strict";
window.Cinema = (() => {
  const HOLD_MS = 7000, READ_MS = 55, LONGEST_MS = 14000;  // a scene stays this long, and longer for long words
  const FADE = 1 / 45000;  // what happened a while ago is worth less
  const ZOOM = 1.7, CLIP_MS = 60000;
  let on = false, weights = {}, waiting = [], scene = null, until = 0, bar = null;

  const words = (e) => (e.data?.line && e.text && !e.text.includes(e.data.line) ? `${e.text} "${e.data.line}"` : e.text || "");
  const worth = (item, now) => item.weight * Math.max(0, 1 - (now - item.at) * FADE);

  // Every live event comes by here; the best ones wait for the camera.
  function note(e) {
    const weight = weights[e.kind] || 0;
    if (!on || !weight || !e.text || e.public === false && weight < 20) return;
    waiting.push({ e, weight, at: performance.now() });
    if (waiting.length > 60) waiting.shift();
  }

  function next(now) {
    waiting = waiting.filter((item) => worth(item, now) > 3);
    if (!waiting.length) return null;
    const best = waiting.reduce((a, b) => (worth(b, now) > worth(a, now) ? b : a));
    waiting.splice(waiting.indexOf(best), 1);
    return best;
  }

  function play(item, now) {
    scene = item;
    const text = words(item.e);
    until = now + Math.min(LONGEST_MS, Math.max(HOLD_MS, text.length * READ_MS));
    bar.textContent = text;
    bar.classList.remove("in"); void bar.offsetWidth; bar.classList.add("in");
  }

  // Where the camera should look: at who did it, else at the place, else at whoever is acting.
  function target() {
    const { state } = Viewer, e = scene?.e;
    const who = e && (state.agents[e.actor] || state.agents[e.target]);
    if (who?.body && who.gx !== undefined && who.body.status !== "away") return [who.gx, who.gy];
    const p = e && state.places[e.place];
    if (p) return [p.x + p.w / 2, p.y + p.h / 2];
    const acting = Object.values(state.agents).find((a) => a.acting && a.gx !== undefined);
    return acting ? [acting.gx, acting.gy] : null;
  }

  // Each frame (viewer.js): true while the camera is ours.
  function steer(now) {
    if (!on) return false;
    const hot = scene && waiting.some((item) => item.weight >= 80 && item.weight > scene.weight && now - item.at < 4000);
    if (now > until || (hot && now > until - HOLD_MS / 2)) {
      const item = next(now);
      if (item) play(item, now);
      else if (now > until + 4000) { scene = null; bar.textContent = ""; }
    }
    const at = target(), { Cam } = Iso, { w, h } = Viewer.state.view;
    if (Math.abs(Cam.zoom - ZOOM) > 0.02) Iso.zoomAt(ZOOM / Cam.zoom, w / 2, h / 2);
    if (at) {
      const [lx, ly] = Iso.local(at[0], at[1]);
      Cam.x += (w / 2 - lx * Cam.zoom - Cam.x) * 0.035;
      Cam.y += (h / 2 - ly * Cam.zoom - Cam.y) * 0.035;
    }
    return true;
  }

  async function start() {
    if (on) return;
    const answer = await fetch("/api/chronicle/away").catch(() => null);
    if (!answer?.ok) return;
    weights = (await answer.json()).weights;
    on = true; waiting = []; scene = null; until = 0;
    document.body.classList.add("cinema");
    bar = document.createElement("div");
    bar.className = "cinema-line"; bar.setAttribute("role", "status");
    document.getElementById("stage").append(bar);
    window.dispatchEvent(new Event("resize"));
    setTimeout(() => window.addEventListener("pointerdown", stop, { capture: true, once: true }), 0);
  }

  function stop(e) {
    if (!on) return;
    e?.stopPropagation?.(); e?.preventDefault?.();
    on = false; scene = null; bar?.remove(); bar = null;
    window.removeEventListener("pointerdown", stop, { capture: true });
    document.body.classList.remove("cinema");
    window.dispatchEvent(new Event("resize"));
  }

  // A clip of the map, as you see it.
  let recorder = null;
  function clip() {
    const button = document.getElementById("clip"), canvas = document.getElementById("map");
    if (recorder) { recorder.stop(); return; }
    if (!window.MediaRecorder || !canvas.captureStream) { button.textContent = "no video here"; button.disabled = true; return; }
    const parts = [], type = ["video/webm;codecs=vp9", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
    recorder = new MediaRecorder(canvas.captureStream(30), { mimeType: type, videoBitsPerSecond: 8e6 });
    recorder.ondataavailable = (e) => e.data.size && parts.push(e.data);
    const started = Date.now(), tick = setInterval(() => (button.textContent = `stop (${Math.max(0, Math.ceil((CLIP_MS - (Date.now() - started)) / 1000))})`), 500);
    const limit = setTimeout(() => recorder?.stop(), CLIP_MS);
    recorder.onstop = async () => {
      clearInterval(tick); clearTimeout(limit);
      recorder = null; button.textContent = "record"; button.classList.remove("on");
      await Pantheon.saveFile(`pantheon-${Viewer.state.world?.time?.replace(/[^0-9a-z]+/gi, "-") || "clip"}.webm`, new Blob(parts, { type: "video/webm" })).catch(() => {});
    };
    recorder.start(1000);
    button.classList.add("on"); button.textContent = "stop (60)";
  }

  document.getElementById("cinema").onclick = start;
  document.getElementById("clip").onclick = clip;
  window.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName) || e.ctrlKey || e.metaKey) return;
    if (on && e.key === "Escape") { e.stopImmediatePropagation(); stop(); } else if (e.key.toLowerCase() === "c") (on ? stop : start)();
  }, true);

  return { note, steer, start, stop, playing: () => on };
})();
