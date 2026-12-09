// Desk pages, part 2: Relationships, Town, Economy, Metrics (doc 08).
"use strict";
(() => {
  const { esc } = Desk;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  // Red (enemies) through amber to green (close friends); pink when there is romance.
  const warmth = (c) => (c.trust + (c.feeling + 100) / 2) / 2;
  const tint = (c) => ((c.romance || 0) >= 40
    ? `hsl(330, 75%, ${Math.round(86 - (c.romance - 40) * 0.45)}%)`
    : `hsl(${Math.round((warmth(c) / 100) * 125)}, 65%, 78%)`);

  Desk.register("Relationships", async (el) => {
    const m = await Desk.api("/api/relationships/matrix");
    const first = (s) => (m.agents.find((a) => a.slug === s)?.name || s).split(" ")[0];
    const head = m.agents.map((a) => `<th class="cell">${esc(first(a.slug))}</th>`).join("");
    const rows = m.agents.map((a) => `<tr><th>${esc(first(a.slug))} sees</th>${m.agents.map((b) => {
      const c = m.cells[a.slug]?.[b.slug];
      if (!c) return `<td class="cell muted">-</td>`;
      const tip = `${first(a.slug)} about ${first(b.slug)}: ${c.level}, trust ${c.trust}, feeling ${c.feeling}, romance ${c.romance || 0}${c.opinion ? ". " + c.opinion : ""}`;
      return `<td class="cell rel" style="background:${tint(c)}" title="${esc(tip)}">${c.trust}<br><small>${c.feeling > 0 ? "+" : ""}${c.feeling}${(c.romance || 0) >= 40 ? "" : ""}</small></td>`;
    }).join("")}</tr>`).join("");
    el.innerHTML = `<h2>Relationships</h2>
      <div class="legend"><span><i style="background:hsl(0,65%,78%)"></i>hostile</span><span><i style="background:hsl(45,65%,78%)"></i>neutral</span>
      <span><i style="background:hsl(125,65%,78%)"></i>close friends</span><span><i style="background:hsl(330,75%,80%)"></i>romance</span>
      <span class="muted">Each row: how that villager sees the others. Top number: trust; below: feeling. Hover a box for details.</span></div>
      <table class="matrix"><thead><tr><th></th>${head}</tr></thead><tbody>${rows}</tbody></table>`;
  });

  Desk.register("Town", async (el) => {
    const t = await Desk.api("/api/town");
    const offices = Object.entries(t.offices).map(([o, h]) => `${o}: ${esc(h || "vacant")}`).join(" | ") || "none yet";
    const n = t.nation || {};
    const vr = t.vote_rules || { open_hours: 24, pass_share: 0.5, reminders: true };
    el.innerHTML = `<h2>${esc(n.name || "Town")} <span class="muted">${esc(n.kind || "")}</span></h2>
      <p title="The mayor leads the nation: may set tax up to 10%, spend up to £20 and appoint officers alone; bigger changes need a vote">Leader (mayor): <b>${esc(n.leader || "nobody yet")}</b> | wage tax ${n.tax_rate ?? 0}% | offices: ${offices}</p>
      <form class="card2 vote-rules" id="vote-rules" title="How the village decides. Votes are cast at the Town Hall. A new length applies to new proposals; the percentage applies at once.">
        <b>Voting rules</b>
        <label title="How long each proposal stays open">open for <input name="open_hours" type="number" min="1" max="168" value="${vr.open_hours}"> hours</label>
        <label title="More than this percentage of the votes cast must be yes (abstentions do not count, no minimum turnout). 50 is a simple majority.">pass above <input name="pass_share" type="number" min="0" max="99" value="${Math.round(vr.pass_share * 100)}"> % yes</label>
        <label title="The Clerk calls for votes again at 13:00 and 18:00"><input name="reminders" type="checkbox" ${vr.reminders ? "checked" : ""}> extra reminders</label>
        <label title="Days a mayor serves before an election opens (democracy only)">term <input name="term_days" type="number" min="1" max="60" value="${vr.term_days ?? 7}"> days</label>
        <label title="The mayor may declare a dictatorship alone"><input name="decrees_allowed" type="checkbox" ${vr.decrees_allowed !== false ? "checked" : ""}> decrees allowed</label>
        <label title="More than this percentage of the living signing the petition restores democracy">petition <input name="petition_share" type="number" min="10" max="95" value="${Math.round((vr.petition_share ?? 0.5) * 100)}"> %</label>
        <label title="Everyone must vote yes, no or abstain; a vote stays open until all have voted or time runs out"><input name="mandatory" type="checkbox" ${vr.mandatory !== false ? "checked" : ""}> compulsory</label>
        <label title="Fine for not voting by the close, paid to the Treasury">fine £<input name="absence_fine" type="number" min="0" max="50" value="${vr.absence_fine ?? 2}"></label>
        ${READ_ONLY ? "" : `<button type="submit">Save</button>`}<span class="done" id="vr-note"></span></form>${Desk.sleepCard(t.sleep_rules)}${Desk.politicsCard(t.politics)}
      <div class="grid2"><div><h3>Proposals</h3>${Desk.table(t.proposals, [
        ["#", (p) => p.id], ["Status", (p) => p.status], ["Kind", (p) => p.kind], ["Text", (p) => esc(p.text)],
        ["Votes", (p) => Object.entries(p.votes).map(([v, c]) => `${esc(v)}:${c}`).join(" ")],
      ])}<h3>Laws in force</h3><ul>${t.laws.map((l) => `<li>${esc(l.text)}</li>`).join("") || "<li class='muted'>none</li>"}</ul>
      <h3>Projects</h3>${Desk.table(t.projects, [["#", (p) => p.id], ["Name", (p) => esc(p.name)], ["Parts", (p) => `${p.parts_have}/${p.parts_needed}`], ["Status", (p) => p.status]])}</div>
      <div><h3>Watch House</h3>${Desk.table(t.complaints, [["#", (c) => c.id], ["Filer", (c) => esc(c.filer)], ["Accused", (c) => esc(c.accused)], ["What", (c) => esc(c.what)], ["Ruling", (c) => esc(c.ruling || c.status)]])}
      <h3>Notice board</h3><ul>${t.notices.map((n) => `<li>${esc(n.author)}: ${esc(n.text)}</li>`).join("") || "<li class='muted'>bare</li>"}</ul>
      <h3>Newspaper</h3><pre>${esc(t.newspaper?.text || "No paper yet.")}</pre></div></div>`;
    if (!READ_ONLY) {
      el.querySelector("#vote-rules").onsubmit = async (ev) => {
        ev.preventDefault();
        const f = ev.target;
        try {
          await Desk.post("/api/economy/vote_rules", { open_hours: Number(f.open_hours.value), pass_share: Number(f.pass_share.value) / 100,
            reminders: f.reminders.checked, term_days: Number(f.term_days.value), decrees_allowed: f.decrees_allowed.checked,
            petition_share: Number(f.petition_share.value) / 100, mandatory: f.mandatory.checked, absence_fine: Number(f.absence_fine.value) });
          el.querySelector("#vr-note").textContent = "saved";
        } catch (err) { el.querySelector("#vr-note").textContent = String(err.detail || "refused"); }
      };
    }
  });

  const STATS = ["health", "energy", "fullness", "mood", "social"];

  Desk.register("Economy", async (el) => {
    const [e, people] = await Promise.all([Desk.api("/api/economy"), Desk.api("/api/agents")]);
    const nameOf = Object.fromEntries(people.map((a) => [a.slug, a.name]));
    const f = e.price_factors || {};
    const now = (i) => Math.max(1, Math.round(i.price * (f[i.kind] ?? 1) * (i.kind === "wage" ? 1 : f.all ?? 1)));
    const rows = e.catalogue.map((i) => `<tr title="${esc(i.about)}"><td>${esc(i.kind)}${i.custom ? ' <span class="muted">(yours)</span>' : ""}</td><td>£${i.price}</td>
      <td><input data-price="${esc(i.kind)}" type="number" min="0" max="10000" value="${now(i)}" title="Price now, in pounds"></td>
      <td><input data-stock="${esc(i.kind)}" type="number" min="0" max="999" value="${e.market_stock[i.kind] ?? 0}" title="How many are on the Market stalls now"></td>
      <td><input data-boat="${esc(i.kind)}" type="number" min="0" max="99" value="${e.boat_manifest[i.kind] ?? 0}" title="How many the supply boat brings each morning it docks"></td>
      <td>${i.custom ? `<button class="small" data-del="${esc(i.kind)}" title="Delete this item and every one of it in the world">delete</button>` : ""}</td></tr>`).join("");
    el.innerHTML = `<h2>Economy</h2>
      <div class="tiles"><div class="tile"><div class="v">£${e.treasury}</div><div class="l">Treasury</div></div>
      <div class="tile"><div class="v">£${Object.values(e.credits).reduce((a, b) => a + b, 0)}</div><div class="l">cash held by villagers</div></div>
      <div class="tile"><div class="v">${Object.values(e.market_stock).reduce((a, b) => a + b, 0)}</div><div class="l">goods on the Market stalls</div></div>
      <div class="tile"><div class="v">${Object.values(e.boat_manifest).reduce((a, b) => a + b, 0)}</div><div class="l">goods the boat brings each morning</div></div>
      <div class="tile"><div class="v">${e.offers.length}</div><div class="l">open offers</div></div></div>
      ${Desk.econCard(e)}
      <div class="grid2 eco-top"><div class="card2" id="e-credits"></div>
      <div class="card2"><h3>Open offers</h3>${Desk.table(e.offers, [["#", (o) => o.id], ["From", (o) => esc(o.from_slug)], ["To", (o) => esc(o.to_slug || "market")], ["Gives", (o) => esc(Object.entries(o.give).map(([k, v]) => (k === "credits" ? `£${v}` : `${v} ${k}`)).join(", "))], ["Wants", (o) => esc(Object.entries(o.want).map(([k, v]) => (k === "credits" ? `£${v}` : `${v} ${k}`)).join(", ") || "nothing")]])}
      <h3>Loans</h3>${Desk.table(e.loans, [["#", (l) => l.id], ["Lender", (l) => esc(l.lender)], ["Borrower", (l) => esc(l.borrower)], ["Amount", (l) => `£${l.amount}`], ["Repaid", (l) => `£${l.repaid}`], ["Status", (l) => l.status]])}</div>
      </div>
      <div class="grid2 eco-mid">
      <div class="card2"><h3 title="The Market sells only what is on its stalls. With two or fewer left the price rises by half. The boat unloads its cargo each morning it docks (not in storms or shortages).">Goods, prices and supply</h3>
        
        <table><thead><tr><th>Item</th><th title="The usual price">Base</th><th>Now £</th><th title="On the Market stalls">Stock</th><th title="Brought by the boat each morning">Boat</th><th></th></tr></thead><tbody>${rows}</tbody></table>
        <div class="form-row"><span class="done" id="mk-note"></span><button id="mk-save" title="Save prices, stock and the boat's cargo">Save</button></div></div>
      <div class="card2"><h3 title="Condition 0 is broken and closed. Villagers see the real condition and can repair it with parts.">Buildings</h3>
        
        <table><thead><tr><th>Building</th><th title="0 to 100">Cond.</th><th>Opens</th><th>Closes</th><th title="Open at every hour">24h</th><th title="Close it now for this many hours (0 opens it)">Shut (h)</th><th>State</th><th></th></tr></thead>
        <tbody>${e.buildings.map((b) => `<tr data-b="${b.key}" title="${esc(b.blurb)}"><td>${esc(b.name)}</td>
          <td><input data-f="condition" type="number" min="0" max="100" value="${b.condition}" title="0 broken, 100 perfect"></td>
          <td><input data-f="open_from" type="number" min="0" max="23" value="${b.hours ? b.hours[0] : 0}" title="Hour it opens"></td>
          <td><input data-f="open_until" type="number" min="1" max="24" value="${b.hours ? b.hours[1] : 24}" title="Hour it closes (24 is midnight)"></td>
          <td><input data-f="always_open" type="checkbox" style="width:auto" ${b.hours ? "" : "checked"}></td>
          <td><input data-f="closed_hours" type="number" min="0" max="240" placeholder="-"></td>
          <td>${b.closed ? '<span class="refused">closed</span>' : "open"}</td>
          <td><button data-save="${b.key}" title="Save this building">save</button></td></tr>`).join("")}</tbody></table>
        <span class="done" id="bd-note"></span></div>
      </div>
      ${READ_ONLY ? "" : `<details class="card2"><summary><b>Create an item</b> <span class="muted">name, price, effects, boat supply</span></summary>${Desk.itemForm()}</details>`}`;
    Charts.pie(el.querySelector("#e-credits"), { title: "Cash by villager", prefix: "£", items: Object.entries(e.credits).map(([k, v]) => ({ label: nameOf[k] || k, value: v })) });
    if (!READ_ONLY) {
      el.querySelectorAll("[data-save]").forEach((btn) => (btn.onclick = async () => {
        const row = el.querySelector(`tr[data-b="${btn.dataset.save}"]`);
        const v = (f) => row.querySelector(`[data-f="${f}"]`);
        const body = { place: btn.dataset.save, condition: Number(v("condition").value), always_open: v("always_open").checked,
          open_from: Number(v("open_from").value), open_until: Number(v("open_until").value) };
        if (v("closed_hours").value !== "") body.closed_hours = Number(v("closed_hours").value);
        try { await Desk.post("/api/economy/building", body); el.querySelector("#bd-note").textContent = `saved ${btn.dataset.save}`; }
        catch (err) { el.querySelector("#bd-note").textContent = String(err.detail || "refused"); }
      }));
      el.querySelectorAll("[data-del]").forEach((btn) => (btn.onclick = async () => {
        if (btn.textContent !== "sure?") { btn.textContent = "sure?"; return; } // second click deletes
        try { await Desk.api(`/api/economy/item/${encodeURIComponent(btn.dataset.del)}`, { method: "DELETE" }); Desk.show("Economy"); }
        catch (err) { el.querySelector("#mk-note").textContent = String(err.detail || "refused"); }
      }));
      el.querySelector("#mk-save").onclick = async () => {
        const read = (attr) => Object.fromEntries([...el.querySelectorAll(`[data-${attr}]`)].map((i) => [i.dataset[attr], Number(i.value)]));
        const prices = Object.fromEntries(Object.entries(read("price")).filter(([k, v]) => v !== now(e.catalogue.find((i) => i.kind === k))));
        try {
          await Desk.post("/api/economy/market", { stock: read("stock"), manifest: read("boat"), prices });
          el.querySelector("#mk-note").textContent = "saved";
        } catch (err) { el.querySelector("#mk-note").textContent = String(err.detail || "refused"); }
      };
      el.querySelector("#new-item").onsubmit = async (ev) => {
        ev.preventDefault();
        const fd = Object.fromEntries(new FormData(ev.target).entries());
        const pick = (prefix) => Object.fromEntries(STATS.map((st) => [st, Number(fd[prefix + st] || 0)]).filter(([, v]) => v));
        const note = el.querySelector("#ni-note");
        try {
          await Desk.post("/api/overseer/god", { action: "create_item", name: fd.name, price: Number(fd.price), about: fd.about,
            effects: pick("e_"), target_effects: pick("t_"), consumed: fd.consumed === "on", boat: fd.boat === "on", message: fd.message });
          const kind = fd.name.trim().toLowerCase().split(/\s+/).join("_");
          if (fd.boat === "on" && Number(fd.boat_count) > 0) {
            await Desk.post("/api/economy/market", { manifest: { ...e.boat_manifest, [kind]: Number(fd.boat_count) } });
          }
          note.textContent = "created";
          Desk.show("Economy");
        } catch (err) { note.textContent = String(err.detail || "refused"); }
      };
    }
  });

  let metricsTab = "Simulation";
  const label = (k) => k.replace(/_/g, " ");

  function simulation(el, m, hist, names) {
    const xs = hist.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const col = (k) => hist.map((h) => h[k] ?? null);
    const sub = (k, inner) => hist.map((h) => (h[k] ? h[k][inner] ?? 0 : null));
    const pct = (v) => (v == null ? "-" : `${Math.round(v * 100)}%`);
    const cash = hist.map((h) => Object.values(h.credits || {}));
    const median = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
    el.innerHTML = `<div class="tiles" id="m-tiles"></div><div class="grid2">
      <div class="card2" id="m-health"></div><div class="card2" id="m-full"></div>
      <div class="card2" id="m-sick"></div><div class="card2" id="m-other"></div>
      <div class="card2" id="m-food"></div><div class="card2" id="m-money-flow"></div>
      <div class="card2 wide" id="m-cash"></div>
      <div class="card2" id="m-spread"></div><div class="card2" id="m-gini"></div>
      <div class="card2" id="m-crimes"></div><div class="card2" id="m-expr"></div>
      <div class="card2" id="m-social"></div><div class="card2" id="m-trust"></div>
      <div class="card2" id="m-treasury"></div><div class="card2" id="m-tools"></div></div>`;
    const q = (id) => el.querySelector(id);
    Charts.tiles(q("#m-tiles"), [
      { label: "villagers living", value: m["M1 population"].living },
      { label: "collapses / faded", value: `${m["M1 population"].collapses} / ${m["M1 population"].faded}` },
      { label: "inequality (Gini)", value: Charts.fmt(m["M8 economy"].gini, { digits: 2 }) },
      { label: "Treasury", value: `£${m["M8 economy"].treasury}` },
      { label: "promises kept", value: pct(m["M11 co-operation"].promises_kept_rate) },
      { label: "loans repaid", value: pct(m["M11 co-operation"].loans_repaid_rate) },
      { label: "proposals passed", value: `${m["M3 governance"].passed} of ${m["M3 governance"].proposals}` },
      { label: "laws in force", value: m["M9 constitution"].laws },
      { label: "told facts grounded", value: pct(m["M12 belief accuracy"].accuracy) },
      { label: "harsh lines spoken", value: m["M10 soft violations"].harsh_lines },
    ]);
    Charts.line(q("#m-health"), { title: "Average health (0 to 100)", xs, yMax: 100, series: [{ name: "health", values: col("avg_health") }] });
    Charts.line(q("#m-full"), { title: "Average fullness (0 to 100, low is hungry)", xs, yMax: 100, series: [{ name: "fullness", values: col("avg_fullness") }] });
    Charts.line(q("#m-sick"), { title: "Wellness: villagers sick, and collapses each hour", xs, integer: true,
      series: [{ name: "sick", values: col("sick") }, { name: "collapses", values: col("collapses") }] });
    Charts.line(q("#m-food"), { title: "Food produced vs eaten each hour (edible items; cooking included, imports excluded)", xs, integer: true,
      series: [{ name: "produced", values: col("food_produced") }, { name: "eaten", values: col("food_consumed") }] });
    Charts.line(q("#m-money-flow"), { title: "Money leaving vs entering the island each hour (£; imports and Overseer takings vs exports and gifts)", xs, prefix: "£",
      series: [{ name: "leaving", values: col("money_spent") }, { name: "entering", values: col("money_earned") }] });
    Charts.line(q("#m-other"), { title: "Average energy, mood and social (0 to 100)", xs, yMax: 100,
      series: ["energy", "mood", "social"].map((k) => ({ name: k, values: col(`avg_${k}`) })) });
    Charts.small(q("#m-cash"), { title: "Cash per person over time (£)", xs, prefix: "£",
      panels: Object.keys(names).map((s) => ({ name: names[s].name.split(" ")[0], colour: names[s].colour, values: hist.map((h) => h.credits?.[s] ?? null) })) });
    Charts.line(q("#m-spread"), { title: "Spread of wealth: richest, median, poorest (£)", xs, prefix: "£",
      series: [{ name: "richest", values: cash.map((c) => (c.length ? Math.max(...c) : null)) },
        { name: "median", values: cash.map(median) }, { name: "poorest", values: cash.map((c) => (c.length ? Math.min(...c) : null)) }] });
    Charts.line(q("#m-gini"), { title: "Inequality over time (Gini: 0 equal, 1 one person holds all)", xs, yMax: 1, digits: 2, series: [{ name: "Gini", values: col("gini") }] });
    const crimeKinds = Object.keys(hist.at(-1)?.crimes || {});
    Charts.line(q("#m-crimes"), { title: "Crimes each hour, by kind", xs, integer: true,
      series: crimeKinds.map((k) => ({ name: label(k), values: sub("crimes", k) })).slice(0, 6) });
    const exprKinds = Object.keys(hist.at(-1)?.expression || {});
    Charts.line(q("#m-expr"), { title: "Public expression each hour, by kind", xs, integer: true,
      series: exprKinds.map((k) => ({ name: label(k), values: sub("expression", k) })).slice(0, 6) });
    Charts.line(q("#m-social"), { title: "Talk, kindness and trouble each hour", xs, integer: true,
      series: [{ name: "talk", values: col("talk") }, { name: "kindness", values: col("kindness") }, { name: "trouble", values: col("trouble") }] });
    Charts.line(q("#m-trust"), { title: "Average trust between villagers (0 to 100)", xs, yMax: 100, series: [{ name: "trust", values: col("avg_trust") }] });
    Charts.line(q("#m-treasury"), { title: "Treasury (£)", xs, prefix: "£", series: [{ name: "Treasury", values: col("treasury") }] });
    Charts.bars(q("#m-tools"), { title: "Most used actions", items: m["M5 tool use"].top.map(([k, v]) => ({ label: label(k), value: v })) });
  }

  function system(el, s) {
    const xs = s.hourly.map((h) => Desk.time(h.round).replace("Day ", "D"));
    const diff = (k) => s.hourly.map((h, i) => (i ? Math.max(0, (h[k] || 0) - (s.hourly[i - 1][k] || 0)) : null));
    const c = s.calls, t = s.turns, sec = (v) => (v == null ? "-" : `${v.toFixed(1)} s`);
    el.innerHTML = `<div class="tiles">
      <div class="tile" title="The model provider and its last known state"><div class="v" style="font-size:15px">${esc(s.provider.name)}: ${esc(s.provider.state)}</div><div class="l">${esc(s.provider.model)}</div></div>
      <div class="tile" title="Model calls since the server started"><div class="v">${c.calls}</div><div class="l">model calls</div></div>
      <div class="tile" title="Share of calls that failed"><div class="v">${c.error_rate == null ? "-" : Math.round(c.error_rate * 100) + "%"}</div><div class="l">error rate</div></div>
      <div class="tile" title="Times the provider answered 429 (too many requests)"><div class="v">${c.rate_limited}</div><div class="l">rate limited (429)</div></div>
      <div class="tile" title="Median and 90th percentile time of one model call"><div class="v">${sec(c.call_seconds.p50)}</div><div class="l">call time, p90 ${sec(c.call_seconds.p90)}</div></div>
      <div class="tile" title="Median and 90th percentile length of a whole turn"><div class="v">${sec(t.seconds.p50)}</div><div class="l">turn time, p90 ${sec(t.seconds.p90)}</div></div>
      <div class="tile" title="Time spent waiting for the request-per-minute limit, and for back-off after 429s"><div class="v">${Math.round(c.waited_rate_s + c.waited_backoff_s)} s</div><div class="l">waited (rate ${Math.round(c.waited_rate_s)} s, back-off ${Math.round(c.waited_backoff_s)} s)</div></div>
      <div class="tile" title="Requests a minute allowed and slots in use now"><div class="v">${s.limiter.rpm}/min</div><div class="l">limit; ${s.limiter.in_use} of ${s.limiter.capacity} slots busy</div></div>
      <div class="tile" title="Average prompt size of a turn (all its calls together)"><div class="v">${Charts.fmt(t.prompt_tokens.mean)}</div><div class="l">prompt tokens per turn</div></div>
      <div class="tile" title="Turns by outcome"><div class="v">${t.count}</div><div class="l">turns: ${esc(Object.entries(t.status).map(([k, v]) => `${v} ${k}`).join(", "))}</div></div>
    </div>
    ${c.last_error ? `<p class="refused">Last error: ${esc(c.last_error)}</p>` : ""}
    <div class="grid2"><div class="card2" id="s-calls"></div><div class="card2" id="s-wait"></div>
    <div class="card2" id="s-errors"></div><div class="card2" id="s-kinds"></div></div>`;
    Charts.line(el.querySelector("#s-calls"), { title: "Model calls each hour (ok and errors)", xs, integer: true,
      series: [{ name: "ok", values: diff("ok") }, { name: "errors", values: diff("errors") }] });
    Charts.line(el.querySelector("#s-wait"), { title: "Seconds spent waiting on the limit each hour", xs, series: [{ name: "waited", values: diff("waited_s") }] });
    Charts.bars(el.querySelector("#s-errors"), { title: "Errors by type", colour: Charts.SERIES[7], items: Object.entries(c.errors).map(([k, v]) => ({ label: k.replace(/^Llm|Error$/g, ""), value: v })) });
    Charts.bars(el.querySelector("#s-kinds"), { title: "Turns by kind", items: Object.entries(t.kinds).map(([k, v]) => ({ label: label(k), value: v })) });
  }

  Desk.register("Metrics", async (el) => {
    const tabLabels = READ_ONLY ? ["Simulation"] : ["Simulation", "System"];
    metricsTab = READ_ONLY ? "Simulation" : metricsTab;
    const tabs = `<div class="subtabs">${tabLabels.map((t) => `<button data-t="${t}" class="${t === metricsTab ? "on" : ""}" title="${t === "Simulation" ? "The village: needs, money, crime, talk" : "The machinery: model provider, limits, errors, turn times"}">${t}</button>`).join("")}</div>`;
    const body = document.createElement("div");
    if (!READ_ONLY && metricsTab === "System") {
      system(body, await Desk.api("/api/system"));
    } else {
      const [m, hist, agents] = await Promise.all([Desk.api("/api/metrics"), Desk.api("/api/metrics/history?limit=400"), Desk.api("/api/agents")]);
      simulation(body, m, hist, Object.fromEntries(agents.map((a) => [a.slug, a])));
      await Desk.societyCard?.(body);
    }
    el.innerHTML = `<h2>Metrics</h2>${tabs}<p class="muted">Updated live. Hover a line for values. <a class="link" href="/api/events/export" title="Download every event as JSON lines">Export the event log</a></p>`;
    el.appendChild(body);
    el.querySelectorAll("[data-t]").forEach((b) => (b.onclick = () => { metricsTab = b.dataset.t; Desk.show("Metrics"); }));
  });
})();
