// World sounds (doc 35, section 9), made in the browser with Web Audio, so no sound files are
// needed: a fire's crackle, the fire bell, the helicopter's rotor, a siren, rifle shots, zombie
// groans and hammering. A sound plays only when its source is on screen and is quieter the
// further it is from the middle. The volume is set on the Settings page; it is 0 (off) until the
// player turns it up, so nothing surprises anyone.
(() => {
"use strict";
const KEY = "pantheon.worldSound";
let audio = null, noiseBuffer = null;
const last = {};  // when each sound last played (loops are re-struck, never stacked)

function volume() {
  try { const v = Number(JSON.parse(localStorage.getItem(KEY) || "{}").volume); return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 0; } catch { return 0; }
}

function ready() {
  if (volume() <= 0) return null;
  if (!audio) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    audio = new Ctx();
    noiseBuffer = audio.createBuffer(1, audio.sampleRate, audio.sampleRate);
    const data = noiseBuffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  if (audio.state === "suspended") audio.resume().catch(() => {});
  return audio;
}

// How loud a sound at screen point (sx, sy) is: 0 off screen, 1 in the middle.
function near(sx, sy, w, h) {
  if (sx < -60 || sy < -60 || sx > w + 60 || sy > h + 60) return 0;
  const dx = (sx - w / 2) / (w / 2), dy = (sy - h / 2) / (h / 2);
  return Math.max(0.15, 1 - Math.hypot(dx, dy) * 0.6);
}

function out(ctx, gain, seconds) {
  const g = ctx.createGain();
  g.gain.setValueAtTime(gain * volume(), ctx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + seconds);
  g.connect(ctx.destination);
  return g;
}

function noise(ctx, gain, seconds, freq) {
  const src = ctx.createBufferSource(), filter = ctx.createBiquadFilter();
  src.buffer = noiseBuffer; filter.type = "bandpass"; filter.frequency.value = freq;
  src.connect(filter); filter.connect(out(ctx, gain, seconds));
  src.start(); src.stop(ctx.currentTime + seconds);
}

function tone(ctx, type, from, to, gain, seconds) {
  const osc = ctx.createOscillator();
  osc.type = type; osc.frequency.setValueAtTime(from, ctx.currentTime);
  osc.frequency.linearRampToValueAtTime(to, ctx.currentTime + seconds);
  osc.connect(out(ctx, gain, seconds));
  osc.start(); osc.stop(ctx.currentTime + seconds);
}

const SOUNDS = {
  fire: (ctx, k) => { for (let i = 0; i < 4; i++) setTimeout(() => noise(ctx, 0.25 * k, 0.08, 1800 + Math.random() * 1500), i * 90); },
  bell: (ctx, k) => tone(ctx, "sine", 880, 870, 0.35 * k, 1.6),
  rotor: (ctx, k) => { for (let i = 0; i < 6; i++) setTimeout(() => noise(ctx, 0.5 * k, 0.06, 120), i * 85); },
  siren: (ctx, k) => tone(ctx, "triangle", 620, 920, 0.2 * k, 1.2),
  shot: (ctx, k) => noise(ctx, 0.9 * k, 0.25, 900),
  groan: (ctx, k) => tone(ctx, "sawtooth", 110, 70, 0.12 * k, 1.4),
  hammer: (ctx, k) => noise(ctx, 0.3 * k, 0.05, 2500),
};
const EVERY = { fire: 400, rotor: 520, hammer: 650, groan: 4000, bell: 5000, siren: 3000, shot: 0 };

// Play ``name`` from a screen point, at most once in its interval.
function play(name, sx, sy, w, h, now = performance.now()) {
  const k = near(sx, sy, w, h);
  if (!k || now - (last[name] || 0) < EVERY[name]) return;
  const ctx = ready();
  if (!ctx) return;
  last[name] = now;
  SOUNDS[name](ctx, k);
}

function set(value) {
  try { localStorage.setItem(KEY, JSON.stringify({ volume: Math.min(1, Math.max(0, value)) })); } catch { /* private mode */ }
}

window.WorldSound = { KEY, play, volume, set };
})();
