// The island's colours by government type, for the banners of the Government page and the flags on
// the map. Democracy (and emergency rule) fly the republic's own blue with its gold temple;
// communism a red cloth with a gold star between ears of wheat; a dictatorship a black cloth with
// a silver eagle holding a sword. Both emblems are made up for this island.
"use strict";
(() => {
  const temple = `<path d="M-30 -14 L0 -34 L30 -14 Z"/><rect x="-32" y="-12" width="64" height="5"/>
    ${[-24, -12, 0, 12, 24].map((x) => `<rect x="${x - 3}" y="-5" width="6" height="30"/>`).join("")}
    <rect x="-34" y="26" width="68" height="5"/><rect x="-38" y="32" width="76" height="5"/>`;

  const starPoints = (cx, cy, r) => Array.from({ length: 10 }, (_, i) => {
    const a = -Math.PI / 2 + (i * Math.PI) / 5, q = i % 2 ? r * 0.4 : r;
    return `${(cx + Math.cos(a) * q).toFixed(1)},${(cy + Math.sin(a) * q).toFixed(1)}`;
  }).join(" ");
  // One ear of wheat curving up the side: a stalk with pairs of grains.
  const ear = (s) => `<path d="M${4 * s} 40 Q${36 * s} 30 ${34 * s} -8" fill="none" stroke="currentColor" stroke-width="3"/>
    ${[[15, 35, 60], [25, 27, 45], [32, 16, 25], [35, 4, 8], [34, -9, -5]].map(([x, y, a]) =>
      `<ellipse cx="${x * s}" cy="${y}" rx="3.6" ry="8" transform="rotate(${a * s} ${x * s} ${y})"/>`).join("")}`;
  const star = `<polygon points="${starPoints(0, -6, 26)}"/>${ear(1)}${ear(-1)}<rect x="-9" y="37" width="18" height="6" rx="2"/>`;

  // A wing: five feathers, each shorter and lower than the last.
  const wing = (s) => [[40, -24], [37, -15], [32, -6], [26, 3], [19, 12]].map(([x, y]) =>
    `<path d="M${5 * s} ${y + 4} L${x * s} ${y} L${(x - 4) * s} ${y + 7} L${5 * s} ${y + 11} Z"/>`).join("");
  const eagle = `${wing(1)}${wing(-1)}<path d="M-6 -22 Q0 -30 6 -22 L7 16 L0 26 L-7 16 Z"/>
    <path d="M-5 -24 Q-6 -37 3 -37 Q9 -36 12 -30 L5 -30 L5 -22 Z"/>
    <path d="M-2.5 24 H2.5 V50 L0 56 L-2.5 50 Z"/><rect x="-11" y="28" width="22" height="4"/>`;

  const REPUBLIC = { cloth: null, trim: "#c9a45c", emblem: "#e8d29a", art: temple };
  const STYLES = {
    communism: { cloth: "#b3160f", trim: "#e0b13a", emblem: "#f2c94c", art: star },
    dictatorship: { cloth: "#121214", trim: "#b9bec5", emblem: "#e4e7ea", art: eagle },
  };
  const of = (style) => STYLES[style] || REPUBLIC;
  const cloth = (style, own) => of(style).cloth || own || "#2b8fd6";

  // A hanging banner (an SVG) with a fringe. ``own``: the republic's flag colour.
  function banner(cls, style, own) {
    const look = of(style);
    return `<svg class="${cls}" viewBox="0 0 120 200" preserveAspectRatio="xMidYMin meet" aria-hidden="true">
    <rect x="2" y="0" width="116" height="6" rx="3" class="pole"/>
    <path d="M10 6 H110 V170 L60 196 L10 170 Z" fill="${cloth(style, own)}"/>
    <path d="M10 6 H110 V170 L60 196 L10 170 Z" fill="none" stroke="${look.trim}" stroke-width="3"/>
    <g fill="${look.emblem}" color="${look.emblem}" transform="translate(60 88)">${look.art}</g></svg>`;
  }

  // A flag on a pole on the map: (x, y) its top, ``z`` the zoom.
  function flag(ctx, x, y, z, now, world, size = 1) {
    const style = world?.government, w = 13 * z * size, h = 8 * z * size, wave = Math.sin(now / 250) * 1.5 * z;
    ctx.fillStyle = cloth(style, world?.flag);
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w, y + wave); ctx.lineTo(x + w, y + h + wave); ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill();
    ctx.fillStyle = of(style).emblem;
    ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2 + wave / 2, 2 * z * size, 0, Math.PI * 2); ctx.fill();
  }

  window.Banners = { banner, cloth, flag };
})();
