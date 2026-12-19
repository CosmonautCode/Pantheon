// The Chronicle (plan 39, feature 16): the run as a book, a chapter for each day, with portraits and
// pictures of the places. It saves as one web page that opens in any browser and needs nothing else.
"use strict";
(() => {
  const { esc } = Desk;

  function portrait(p) {
    const c = document.createElement("canvas"), z = 3.4;
    c.width = 76; c.height = 112;
    People.draw(c.getContext("2d"), Cast.look(p.slug, p.colour, p.role), 38, 106, z, { facing: "se", walk: null, noShadow: true });
    return c.toDataURL("image/png");
  }

  const ref = (e) => `<a class="ref" href="#e${e.id}" title="Event ${e.id} of the log">${e.id}</a>`;
  // The day in brief comes as lines that may start with a dash or a star.
  const brief = (text) => (text ? `<div class="brief">${text.split(/\n+/).map((l) => l.replace(/^\s*[-*\u2022]\s*/, "").trim()).filter(Boolean).map((l) => `<p>${esc(l)}</p>`).join("")}</div>` : "");

  function chapter(c, faces) {
    const top = [...c.moments].sort((a, b) => rank(b) - rank(a))[0];
    const shot = top && Viewer.shoot(top.place, { night: top.night, who: [top.actor, top.target], w: 640, h: 300, zoom: 1.7 });
    return `<section class="chapter" id="day-${c.day}"><h2>Day ${c.day}</h2><p class="sky">${esc([c.season, c.weather].filter(Boolean).join(", "))}</p>
      ${shot ? `<figure><img src="${shot}" alt="${esc(top.text)}"><figcaption>${esc(top.text)}</figcaption></figure>` : ""}
      ${brief(c.summary)}
      <ul>${c.moments.map((m) => `<li><time>${esc(m.time.split(", ")[1])}</time> ${esc(m.text)} ${ref(m)}</li>`).join("")}</ul>
      ${c.quotes.map((q) => `<blockquote>${faces[q.actor] ? `<img src="${faces[q.actor].src}" alt="">` : ""}<div><p>${esc(q.line)}</p><cite>${esc(faces[q.actor]?.name || q.actor)} ${ref(q)}</cite></div></blockquote>`).join("")}</section>`;
  }
  let weights = {};
  const rank = (e) => weights[e.kind] || 0;

  const STYLE = `.book{max-width:760px;margin:0 auto;padding:40px 28px;font:16px/1.6 Georgia,"Times New Roman",serif;color:#2b2620;background:#f7f1e3}
    .book h1{font-size:38px;text-align:center;margin:0;text-wrap:balance}.book h2{font-size:26px;margin:48px 0 0}.book .sky,.book .under{color:#75695a;margin:0 0 14px}.book .under{text-align:center}
    .book .cast{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:14px;margin:28px 0;padding:0;list-style:none;text-align:center;font-size:14px;line-height:1.35}.book .cast img{display:block;margin:0 auto 4px;height:98px}.book .cast .gone{color:#8a7d6b}
    .book figure{margin:12px 0 18px}.book figure img{width:100%;display:block;border-radius:4px}.book figcaption{font-size:14px;color:#75695a;margin-top:6px}
    .book ul{padding-left:0;list-style:none}.book li{margin:6px 0}.book time{color:#75695a;font-variant-numeric:tabular-nums;margin-right:6px}.book .ref{font:11px system-ui,sans-serif;color:#8f806a;text-decoration:none}
    .book blockquote{display:flex;gap:14px;align-items:center;margin:18px 0;font-style:italic}.book blockquote img{height:84px}.book blockquote p{margin:0}.book cite{font-style:normal;font-size:14px;color:#75695a}
    .book .log{font:12px/1.5 system-ui,sans-serif;color:#5b5145;border-top:1px solid #d8ccb4;margin-top:56px;padding-top:16px}.book .log li{margin:3px 0}`;

  function book(d, title) {
    const faces = Object.fromEntries(d.people.map((p) => [p.slug, { name: p.name, src: portrait(p) }]));
    const log = d.chapters.flatMap((c) => [...c.moments, ...c.quotes.map((q) => ({ ...q, text: `${faces[q.actor]?.name || q.actor}: ${q.line}` }))]);
    return `<article class="book"><h1>The Chronicle of ${esc(title)}</h1><p class="under">${d.chapters.length} days, to ${esc(d.time)}</p>
      <ul class="cast">${d.people.map((p) => `<li class="${p.died ? "gone" : ""}"><img src="${faces[p.slug].src}" alt=""><b>${esc(p.name)}</b><br>${esc(p.died ? `died ${p.died}` : p.role)}</li>`).join("")}</ul>
      ${d.chapters.map((c) => chapter(c, faces)).join("")}
      <section class="log"><h3>Where it comes from</h3><p>The day in brief was written by the model that night, from the log. Every other line is an event of the simulation, with its number:</p>
        <ul>${log.map((e) => `<li id="e${e.id}">${e.id}. ${esc(e.time)}. ${esc(e.text)}</li>`).join("")}</ul></section></article>`;
  }

  Desk.register("Chronicle", async (el) => {
    const [d, away, sims] = await Promise.all([Desk.api("/api/chronicle"), Desk.api("/api/chronicle/away"), Desk.api("/api/sims").catch(() => null)]);
    weights = away.weights;
    const title = sims?.simulations.find((s) => s.id === sims.open)?.name || "the island";
    const html = d.chapters.length ? book(d, title) : "";
    el.innerHTML = `<div class="fit-page"><div class="m-head"><button id="ch-back">Back to the Timeline</button><span id="ch-note" class="muted"></span><button id="ch-save" class="primary" ${html ? "" : "disabled"} title="One web page that opens in any browser">Save the book</button></div>
      <style>${STYLE}</style><div class="fit-scroll">${html || Desk.empty("The first chapter comes when something has happened.")}</div></div>`;
    el.querySelector("#ch-back").onclick = () => Desk.show("Timeline");
    el.querySelector("#ch-save").onclick = async () => {
      const page = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>The Chronicle of ${esc(title)}</title><style>body{margin:0;background:#e9dfc9}${STYLE}</style></head><body>${html}</body></html>`;
      const out = await Pantheon.saveFile("chronicle.html", new Blob([page], { type: "text/html" })).catch((e) => ({ detail: String(e) }));
      el.querySelector("#ch-note").textContent = out.saved ? `Saved: ${out.saved}` : out.detail || "";
    };
    // A number in the text jumps to its line in the list at the end.
    el.querySelectorAll(".ref").forEach((a) => (a.onclick = (e) => { e.preventDefault(); el.querySelector(a.getAttribute("href"))?.scrollIntoView({ block: "center", behavior: "smooth" }); }));
  });
})();
