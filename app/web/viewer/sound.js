// World sounds (doc 35, section 9), made in the browser with Web Audio, so no sound files are
// needed: a fire's crackle, the fire bell, the helicopter's rotor, a siren, rifle shots, zombie
// groans and hammering. A sound plays only when its source is on screen and is quieter the
// further it is from the middle. The volume is set on the Settings page, and starts at half.
(() => {
"use strict";
const KEY = "pantheon.worldSound", DEFAULT = 0.5;
let audio = null;
const noises = new WeakMap();  // a second of white noise for each audio context
const next = {};  // when each sound may play again (loops are re-struck, never stacked)

function volume() {
  try { const v = Number(JSON.parse(localStorage.getItem(KEY) || "{}").volume); return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : DEFAULT; } catch { return DEFAULT; }
}

// The audio, or null when it is off or the browser still waits for the first click. Nothing is
// queued while it waits: it would all sound at once after the click.
function ready() {
  if (volume() <= 0) return null;
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!audio && Ctx) audio = new Ctx();
  if (audio?.state === "suspended") audio.resume().catch(() => {});
  return audio?.state === "running" ? audio : null;
}
for (const kind of ["pointerdown", "keydown"]) window.addEventListener?.(kind, () => { if (audio?.state !== "running") ready(); }, true);

// How loud a sound at screen point (sx, sy) is: 0 off screen, 1 in the middle.
function near(sx, sy, w, h) {
  if (sx < -60 || sy < -60 || sx > w + 60 || sy > h + 60) return 0;
  const dx = (sx - w / 2) / (w / 2), dy = (sy - h / 2) / (h / 2);
  return Math.max(0.15, 1 - Math.hypot(dx, dy) * 0.6);
}

// A gain that rises over ``rise`` seconds and fades out by the end.
function out(ctx, gain, at, seconds, rise = 0.004) {
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0001, at);
  g.gain.exponentialRampToValueAtTime(Math.max(0.0002, gain), at + rise);
  g.gain.exponentialRampToValueAtTime(0.0001, at + seconds);
  g.connect(ctx.destination);
  return g;
}

function hiss(ctx) {
  if (!noises.has(ctx)) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    noises.set(ctx, buffer);
  }
  return noises.get(ctx);
}

function noise(ctx, gain, at, seconds, freq, type = "bandpass", rise = undefined) {
  const src = ctx.createBufferSource(), filter = ctx.createBiquadFilter();
  src.buffer = hiss(ctx); src.loop = true; filter.type = type; filter.frequency.value = freq;
  src.connect(filter); filter.connect(out(ctx, gain, at, seconds, rise));
  src.start(at, Math.random() * 0.9); src.stop(at + seconds);
}

function tone(ctx, type, from, to, gain, at, seconds) {
  const osc = ctx.createOscillator();
  osc.type = type; osc.frequency.setValueAtTime(from, at);
  osc.frequency.linearRampToValueAtTime(to, at + seconds);
  osc.connect(out(ctx, gain, at, seconds));
  osc.start(at); osc.stop(at + seconds);
}

// A throat: a wavering low note shaped by two vowel filters, with breath. A bare note buzzes.
function groan(ctx, k, at) {
  const seconds = 1.6 + Math.random() * 0.9, pitch = 78 + Math.random() * 30;
  const osc = ctx.createOscillator(), waver = ctx.createOscillator(), depth = ctx.createGain();
  osc.type = "triangle";
  osc.frequency.setValueAtTime(pitch, at);
  osc.frequency.linearRampToValueAtTime(pitch * 1.25, at + seconds * 0.35);
  osc.frequency.linearRampToValueAtTime(pitch * 0.7, at + seconds);
  waver.frequency.value = 5 + Math.random() * 2; depth.gain.value = 5;
  waver.connect(depth); depth.connect(osc.frequency);
  for (const [from, to, gain] of [[320, 520, 2.4], [750, 1000, 2.2]]) {  // "uh" opening to "aah"
    const vowel = ctx.createBiquadFilter();
    vowel.type = "bandpass"; vowel.Q.value = 3;
    vowel.frequency.setValueAtTime(from, at); vowel.frequency.linearRampToValueAtTime(to, at + seconds * 0.5);
    osc.connect(vowel); vowel.connect(out(ctx, gain * k, at, seconds, seconds * 0.35));
  }
  noise(ctx, 0.07 * k, at, seconds, 600, "bandpass", seconds * 0.4);
  for (const o of [osc, waver]) { o.start(at); o.stop(at + seconds); }
}

// Each sound, at loudness ``k`` (0 to 1), from the audio time ``at``.
const SOUNDS = {
  fire: (ctx, k, at) => { noise(ctx, 0.35 * k, at, 0.5, 500, "lowpass", 0.15); for (let i = 0; i < 4; i++) noise(ctx, 1.1 * k, at + i * 0.09 + Math.random() * 0.05, 0.05, 1800 + Math.random() * 1500); },
  bell: (ctx, k, at) => { for (let i = 0; i < 3; i++) for (const [freq, gain] of [[880, 0.3], [2110, 0.12]]) tone(ctx, "sine", freq, freq * 0.995, gain * k, at + i * 0.55, 1.4); },
  rotor: (ctx, k, at) => { for (let i = 0; i < 6; i++) noise(ctx, 3 * k, at + i * 0.087, 0.08, 320, "lowpass", 0.015); },
  siren: (ctx, k, at) => { for (let i = 0; i < 3; i++) { tone(ctx, "triangle", 620, 930, 0.28 * k, at + i * 0.7, 0.4); tone(ctx, "triangle", 930, 620, 0.28 * k, at + i * 0.7 + 0.35, 0.4); } },
  shot: (ctx, k, at) => { noise(ctx, 2 * k, at, 0.18, 1400, "lowpass", 0.001); noise(ctx, 1.6 * k, at, 0.7, 350, "lowpass", 0.01); },
  groan,
  hammer: (ctx, k, at) => { noise(ctx, 0.8 * k, at, 0.05, 2200, "bandpass", 0.001); tone(ctx, "sine", 240, 170, 0.35 * k, at, 0.09); },
};
// The least time between two of the same sound, in milliseconds.
const EVERY = { fire: () => 420, rotor: () => 520, hammer: () => 650, groan: () => 8000 + Math.random() * 8000, bell: () => 5000, siren: () => 3000, shot: () => 90 };

// Play ``name`` from a screen point, unless it is too soon after the last.
function play(name, sx, sy, w, h, now = performance.now()) {
  const k = near(sx, sy, w, h);
  if (!k || now < (next[name] || 0)) return;
  const ctx = ready();
  if (!ctx) return;
  next[name] = now + EVERY[name]();
  SOUNDS[name](ctx, k * volume(), ctx.currentTime + 0.01);
}

function set(value) {
  try { localStorage.setItem(KEY, JSON.stringify({ volume: Math.min(1, Math.max(0, value)) })); } catch { /* private mode */ }
}

window.WorldSound = { KEY, SOUNDS, play, volume, set };
})();
