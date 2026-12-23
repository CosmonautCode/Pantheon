// A clip of the map, as you see it: up to 60 seconds, saved as a video (the record button).
"use strict";
(() => {
  const CLIP_MS = 60000;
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

  document.getElementById("clip").onclick = clip;
})();
