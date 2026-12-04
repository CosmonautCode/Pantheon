// Pixel drawing for the Viewer: tiles, buildings, sprites, bubbles, weather and night.
(() => {
"use strict";

const T = 16;
const ROOFS = {
  home: "#b5553c", library: "#6d4c8c", press: "#8c3b3b", terminal: "#1c3b2a", cafe: "#c9742e",
  town_hall: "#7b6b4e", watch_house: "#34507a", clinic: "#e8e8e8", workshop: "#4f6f6f",
};

function hash(x, y) {
  let h = (x * 374761393 + y * 668265263) | 0;
  h = (h ^ (h >>> 13)) * 1274126177;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

function tile(ctx, ch, x, y, now) {
  const px = x * T, py = y * T, r = hash(x, y);
  const fill = (c) => { ctx.fillStyle = c; ctx.fillRect(px, py, T, T); };
  if (ch === "~") {
    fill("#3f87b5");
    ctx.fillStyle = "#6fb0d8";
    const w = Math.floor((now / 300 + x * 3 + y) % T);
    ctx.fillRect(px + w % 12, py + 4 + (y % 2) * 6, 4, 1);
    return;
  }
  if (ch === ".") { fill("#d6bd8a"); if (r > 0.7) { ctx.fillStyle = "#c2a673"; ctx.fillRect(px + r * 12, py + r * 9, 2, 2); } return; }
  if (ch === "P") { fill("#c7b79e"); ctx.fillStyle = "#b3a389"; ctx.fillRect(px, py + 7, T, 1); ctx.fillRect(px + (y % 2 ? 4 : 11), py, 1, T); return; }
  if (ch === "F") { fill(y % 2 ? "#8a6a43" : "#6f9a45"); if (y % 2 === 0 && r > 0.5) { ctx.fillStyle = "#e0c341"; ctx.fillRect(px + 6, py + 5, 2, 2); } return; }
  if (ch === "G") { fill("#0b2a17"); ctx.fillStyle = "#5cff9d"; ctx.fillRect(px + 3, py + 2, 10, 12); return; }
  fill(ch === "," ? "#8fca6e" : "#79ae61");
  if (r > 0.82) { ctx.fillStyle = "#5f9a4d"; ctx.fillRect(px + r * 13, py + (1 - r) * 13, 2, 2); }
  if (ch === "," && r > 0.9) { ctx.fillStyle = "#f2a7c3"; ctx.fillRect(px + 7, py + 7, 2, 2); }
  if (ch === "T") {
    ctx.fillStyle = "#6b4a2b"; ctx.fillRect(px + 7, py + 10, 3, 6);
    ctx.fillStyle = "#2f6b35"; ctx.beginPath(); ctx.arc(px + 8, py + 7, 7, 0, Math.PI * 2); ctx.fill();
  }
}

function building(ctx, p) {
  const x = p.x * T, y = p.y * T, w = p.w * T, h = p.h * T;
  ctx.fillStyle = ROOFS[p.kind] || "#8a7a6a";
  ctx.fillRect(x, y, w, h - T);
  ctx.fillStyle = "rgba(0,0,0,0.18)";
  for (let i = 0; i < w; i += 6) ctx.fillRect(x + i, y, 1, h - T);
  ctx.fillStyle = "#e9dcc3"; ctx.fillRect(x, y + h - T, w, T);
  ctx.fillStyle = "#7ab3d6";
  for (let i = T / 2; i < w - 6; i += T * 1.5) ctx.fillRect(x + i, y + h - T + 4, 5, 5);
  const [dx, dy] = p.door;
  ctx.fillStyle = "#5a3b22"; ctx.fillRect(dx * T + 4, (dy - 1) * T + 3, 8, 13);
  if (p.kind === "terminal") {
    ctx.fillStyle = "#5cff9d"; ctx.font = "8px monospace";
    for (let i = 0; i < 5; i++) ctx.fillText("01"[i % 2], x + 6 + i * 14, y + 12 + (i % 2) * 8);
  }
}

function label(ctx, p) {
  if (p.kind === "home") return;
  ctx.font = "9px monospace";
  const text = p.name.replace(/^the /, "").replace(/ \(the cafe\)/, "");
  const width = ctx.measureText(text).width + 6;
  const x = p.x * T + (p.w * T - width) / 2, y = p.y * T - 2;
  ctx.fillStyle = p.open ? "rgba(13,26,20,0.75)" : "rgba(60,20,20,0.75)";
  ctx.fillRect(x, y - 9, width, 11);
  ctx.fillStyle = p.open ? "#d8f0dc" : "#ffb35c";
  ctx.fillText(text, x + 3, y);
}

function sprite(ctx, a, now) {
  const b = a.body, x = Math.round(a.x), y = Math.round(a.y);
  if (b.status === "faded") return;
  if (a.acting) {
    ctx.strokeStyle = "#5cff9d"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.ellipse(x, y + 7, 8, 3, 0, 0, Math.PI * 2); ctx.stroke();
  }
  if (b.status === "asleep" || b.status === "unconscious") {
    ctx.fillStyle = a.colour; ctx.fillRect(x - 6, y + 2, 12, 5);
    ctx.fillStyle = "#f1c27d"; ctx.fillRect(x - 9, y + 2, 4, 4);
    ctx.fillStyle = "#d8f0dc"; ctx.font = "8px monospace";
    ctx.fillText(b.status === "asleep" ? "z" : "x", x + 4, y - 2 - ((now / 400) % 4));
    return;
  }
  const bob = a.moving ? Math.round(Math.sin(now / 90) * 1) : 0;
  ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.fillRect(x - 4, y + 6, 8, 2);
  ctx.fillStyle = "#3b3b4a"; ctx.fillRect(x - 3, y + 2 + bob, 2, 5); ctx.fillRect(x + 1, y + 2 - bob, 2, 5);
  ctx.fillStyle = a.colour; ctx.fillRect(x - 4, y - 5, 8, 8);
  ctx.fillStyle = "#f1c27d"; ctx.fillRect(x - 3, y - 11, 6, 6);
  ctx.fillStyle = a.hair; ctx.fillRect(x - 3, y - 12, 6, 2);
  ctx.fillStyle = "#1a1a1a"; ctx.fillRect(x - 2, y - 9, 1, 1); ctx.fillRect(x + 1, y - 9, 1, 1);
  if (b.status === "detained") { ctx.fillStyle = "#888"; for (let i = -5; i <= 5; i += 3) ctx.fillRect(x + i, y - 14, 1, 20); }
}

function bubble(ctx, a, now) {
  if (!a.bubble || now > a.bubbleUntil) return;
  ctx.font = "9px monospace";
  const words = a.bubble.split(" "), lines = [];
  let line = "";
  for (const w of words) {
    if ((line + " " + w).length > 26) { lines.push(line); line = w; } else line = line ? line + " " + w : w;
  }
  lines.push(line);
  const shown = lines.slice(0, 3), width = Math.max(...shown.map((l) => ctx.measureText(l).width)) + 8;
  const h = shown.length * 10 + 4, x = Math.min(768 - width, Math.max(0, a.x - width / 2)), y = a.y - 18 - h;
  ctx.fillStyle = "rgba(250,248,235,0.95)"; ctx.fillRect(x, y, width, h);
  ctx.fillStyle = "rgba(250,248,235,0.95)"; ctx.fillRect(a.x - 2, y + h, 4, 3);
  ctx.fillStyle = "#1d2b22";
  shown.forEach((l, i) => ctx.fillText(l, x + 4, y + 10 + i * 10));
}

function sky(ctx, world, now) {
  if (world.weather === "rain" || world.weather === "storm") {
    ctx.strokeStyle = "rgba(190,210,255,0.35)"; ctx.lineWidth = 1;
    for (let i = 0; i < 140; i++) {
      const x = (hash(i, 1) * 768 + now / 7) % 768, y = (hash(i, 2) * 512 + now / 3) % 512;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 2, y + 6); ctx.stroke();
    }
  }
  if (world.weather === "heatwave") { ctx.fillStyle = "rgba(255,180,60,0.08)"; ctx.fillRect(0, 0, 768, 512); }
  if (world.night) {
    ctx.fillStyle = "rgba(6,24,16,0.55)"; ctx.fillRect(0, 0, 768, 512);
    ctx.fillStyle = "rgba(92,255,157,0.55)"; ctx.font = "9px monospace";
    for (let i = 0; i < 14; i++) {
      const x = 740 + (i % 3) * 9, y = (hash(i, 3) * 512 + now / (20 + i)) % 512;
      ctx.fillText(String.fromCharCode(0x30a0 + Math.floor(hash(i, Math.floor(now / 500)) * 90)), x, y);
    }
  }
}

function overseer(ctx, o, now) {
  const x = Math.round(o.x), y = Math.round(o.y), glow = 0.5 + Math.sin(now / 300) * 0.25;
  ctx.fillStyle = `rgba(92,255,157,${glow * 0.35})`;
  ctx.beginPath(); ctx.ellipse(x, y + 4, 10, 14, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#0b2a17"; ctx.fillRect(x - 4, y - 5, 8, 12);
  ctx.fillStyle = "#5cff9d"; ctx.fillRect(x - 3, y - 11, 6, 6);
  ctx.fillStyle = "#0b2a17"; ctx.fillRect(x - 2, y - 9, 1, 1); ctx.fillRect(x + 1, y - 9, 1, 1);
}

window.Draw = { T, tile, building, label, sprite, bubble, sky, overseer };
})();
