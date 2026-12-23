// World sounds (doc 35, section 9), made in the browser with Web Audio: a fire's crackle, the
// fire bell, the helicopter's rotor, a siren, rifle shots and hammering. Only the zombie groans
// are recordings. A sound plays only when its source is on screen and is quieter the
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
  if (!audio && Ctx) { audio = new Ctx(); loadGroans(audio).catch((e) => console.warn("No zombie groans:", e)); }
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

// Zombie groans are recordings (web/sounds/CREDITS.md), fetched once when the sound starts.
const GROANS = [1, 2, 3, 4, 5, 6].map((n) => `../sounds/zombie_${n}.mp3`), groans = [];
async function loadGroans(ctx) {
  await Promise.all(GROANS.map(async (url) => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const buffer = await ctx.decodeAudioData(await r.arrayBuffer()), data = buffer.getChannelData(0);
    const rms = Math.sqrt(data.reduce((sum, v) => sum + v * v, 0) / data.length);
    const peak = data.reduce((most, v) => Math.max(most, Math.abs(v)), 0.01);
    groans.push({ buffer, level: Math.min(0.2 / Math.max(rms, 0.01), 1 / peak) });  // about equally loud, never distorted
  }));
}

// A different voice each time: any of the recordings, a little slower and deeper.
function groan(ctx, k, at) {
  if (!groans.length) return;
  const { buffer, level } = groans[Math.floor(Math.random() * groans.length)];
  const src = ctx.createBufferSource(), g = ctx.createGain();
  src.buffer = buffer; src.playbackRate.value = 0.7 + Math.random() * 0.3; g.gain.value = level * k;
  src.connect(g); g.connect(ctx.destination); src.start(at);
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
  next[name] = now + EVERY[name]();
  window.Comfort?.caption(name);  // plan 39: shown even when the sound cannot play
  const ctx = ready();
  if (!ctx) return;
  SOUNDS[name](ctx, k * volume(), ctx.currentTime + 0.01);
}

function set(value) {
  try { localStorage.setItem(KEY, JSON.stringify({ volume: Math.min(1, Math.max(0, value)) })); } catch { /* private mode */ }
}

window.WorldSound = { KEY, SOUNDS, loadGroans, play, volume, set };
})();
