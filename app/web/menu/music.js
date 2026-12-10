// The theme music, on the main menu and in a simulation. It loops, fades in at the start and
// fades out before the page changes. In a simulation it plays quieter than on the menu. The
// choice (on or off, and the volume) is kept in this browser and is set on the Settings page.
// A browser may refuse to play sound before the first click or key press: a refused start
// tries again at the first one.
"use strict";
(() => {
  const KEY = "pantheon.music";
  const SIM_SHARE = 0.35;  // in a simulation, this part of the chosen volume
  const FADE_MS = 1500;
  const audio = new Audio("/static/music/main_theme.mp3");
  audio.loop = true;
  audio.volume = 0;
  let share = 1, timer = null, waiting = false;

  function read() {
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || "{}");
      return { on: s.on !== false, volume: Number.isFinite(s.volume) ? Math.min(1, Math.max(0, s.volume)) : 0.5 };
    } catch { return { on: true, volume: 0.5 }; }
  }
  const target = () => read().volume * share;

  // Moves the volume to `to` over `ms`, then runs `done`.
  function fade(to, ms, done) {
    clearInterval(timer);
    const from = audio.volume, steps = Math.max(1, Math.round(ms / 50));
    let i = 0;
    timer = setInterval(() => {
      i += 1;
      audio.volume = Math.min(1, Math.max(0, from + ((to - from) * i) / steps));
      if (i >= steps) { clearInterval(timer); done?.(); }
    }, 50);
  }

  function play() {
    if (!read().on || !audio.paused) return;
    audio.play().then(() => fade(target(), FADE_MS), waitForGesture);  // only a refusal waits
  }

  function waitForGesture() {
    if (waiting) return;
    waiting = true;
    const go = () => {
      waiting = false;
      removeEventListener("pointerdown", go, true);
      removeEventListener("keydown", go, true);
      play();
    };
    addEventListener("pointerdown", go, true);
    addEventListener("keydown", go, true);
  }

  // Starts the music for a page: "menu" at the chosen volume, "sim" quieter.
  function start(where) {
    share = where === "sim" ? SIM_SHARE : 1;
    play();
  }

  // Saves a change from the Settings page and applies it at once.
  function set(change) {
    const s = { ...read(), ...change };
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private mode */ }
    if (!s.on) fade(0, 300, () => audio.pause());
    else if (audio.paused) play();
    else fade(target(), 150);
    dispatchEvent(new CustomEvent("pantheon-music", { detail: s }));
  }

  // Fades out before the page changes; `then` runs when the sound is gone.
  function fadeOut(ms = 450, then) {
    if (audio.paused) { then?.(); return; }
    fade(0, ms, () => { audio.pause(); then?.(); });
  }

  window.Music = { start, set, read, fadeOut };
})();
