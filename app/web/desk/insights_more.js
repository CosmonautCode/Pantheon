// More Insights charts, drawn from the hourly snapshots (each villager's place, status, needs
// and cash, and running totals) and from /api/metrics/breakdowns (who talks to whom, crimes by
// villager, recent votes). Desk.moreCharts gives them by id, like chartsOf in insights.js.
"use strict";
(() => {
  const WORK = new Set(["farm", "olive_grove", "workshop", "clinic", "library", "press", "market", "bank", "watch_house",
    "town_hall", "graveyard", "port", "black_market"]);
  const LEISURE = new Set(["cafe", "tavern", "park", "square", "terminal"]);
  const MEAL = 3; // a hot meal at the Kettle (ECON_RULES "meal")
  const NEEDS = ["health", "energy", "fullness", "mood", "social"];

  Desk.moreCharts = (hist, names, xs) => {
    const L = (el, o) => Charts.line(el, { xs, fit: true, ...o });
    const alive = (h) => (h.bodies ? Object.values(h.bodies).filter((b) => b.status !== "dead") : null);
    const count = (test) => hist.map((h) => { const a = alive(h); return a ? a.filter(test).length : null; });
    const first = (s) => (names[s]?.name || s).split(" ")[0];
    const now = () => Object.entries(hist.at(-1)?.bodies || {}).filter(([, b]) => b.status !== "dead");
    // The change in a running total from one hour to the next (null where it is missing).
    const step = (get) => hist.map((h, i) => {
      if (!i) return null;
      const a = get(hist[i - 1]), b = get(h);
      return a == null || b == null ? null : Math.max(0, b - a);
    });
    const total = (o) => (o ? Object.values(o).reduce((s, v) => s + v, 0) : null);
    // Hourly values summed by day, for sparse events such as promises and complaints.
    const days = [...new Set(hist.map((h) => Desk.time(h.round).split(" ")[1]))];
    const byDay = (values) => days.map((d) => {
      const vs = hist.map((h, i) => (Desk.time(h.round).split(" ")[1] === d ? values[i] : null)).filter((v) => v != null);
      return vs.length ? vs.reduce((s, v) => s + v, 0) : null;
    });
    const D = (el, o) => Charts.line(el, { xs: days.map((d) => `D${d}`), fit: true, integer: true, ...o });
    return {
      // Each villager's lowest need, named, so the bar shows what is actually wrong.
      worst: (el) => Charts.bars(el, { title: "Who is worst off now: each villager's lowest need", fit: true, ascending: true,
        items: now().map(([s, b]) => {
          const [need, value] = NEEDS.map((n) => [n, b[n]]).filter(([, v]) => v != null).sort((x, y) => x[1] - y[1])[0] || ["health", 0];
          return { label: `${first(s)}: ${need}`, value };
        }) }),
      danger: (el) => L(el, { title: "Villagers in the danger zone each hour", integer: true, series: [
        { name: "hungry (fullness < 25)", values: count((b) => b.fullness < 25) },
        { name: "worn out (energy < 20)", values: count((b) => b.energy < 20) },
        { name: "unhappy (mood < 30)", values: count((b) => b.mood < 30) },
        { name: "lonely (social < 25)", values: count((b) => b.social < 25) }] }),
      rhythm: (el) => L(el, { title: "Day rhythm: awake, asleep, unconscious", integer: true, series: [
        { name: "awake", values: count((b) => b.status === "awake") },
        { name: "asleep", values: count((b) => b.status === "asleep") },
        { name: "unconscious", values: count((b) => b.status === "unconscious") },
        { name: "detained", values: count((b) => b.status === "detained") }] }),
      where: (el) => L(el, { title: "Where villagers are: at work, at home, at leisure", integer: true, series: [
        { name: "at work", values: count((b) => WORK.has(b.place)) },
        { name: "at home", values: count((b) => String(b.place).startsWith("home_")) },
        { name: "at leisure", values: count((b) => LEISURE.has(b.place)) }] }),
      afford: (el) => L(el, { title: "Hungry villagers: with and without the price of a meal", integer: true, series: [
        { name: `hungry, under €${MEAL}`, values: count((b) => b.fullness < 40 && b.cash < MEAL) },
        { name: "hungry, can pay", values: count((b) => b.fullness < 40 && b.cash >= MEAL) }] }),
      // Running totals since the first hour of every way food comes in (made here, brought to
      // the Market by the boat, bought in) against what is eaten. A balance that keeps falling
      // means the village lives off its stores; one that keeps rising means it makes too much.
      balance: (el) => {
        const run = (key) => { let sum = 0; return hist.map((h) => (h.food_produced == null ? null : (sum += h[key] || 0))); };
        const made = run("food_produced"), brought = run("food_brought"), bought = run("food_bought"), eaten = run("food_consumed");
        L(el, { title: "Food balance so far: in (made, boat, bought) minus eaten", integer: true, signed: true, series: [
          { name: "balance", values: made.map((v, i) => (v == null ? null : v + brought[i] + bought[i] - eaten[i])) },
          { name: "made here", values: made },
          { name: "brought by boat", values: brought },
          { name: "bought in", values: bought },
          { name: "eaten", values: eaten }] });
      },
      lonely: (el) => Charts.bars(el, { title: "Loneliest now: social, lowest first", fit: true, ascending: true,
        items: now().map(([s, b]) => ({ label: `${first(s)} (mood ${b.mood})`, value: b.social })) }),
      pairs: (el, m) => Charts.bars(el, { title: "Who talks to whom most", fit: true, items: m.breakdowns?.talk_pairs || [] }),
      range: (el) => L(el, { title: "Trust between villagers: lowest, average, highest", yMax: 100, series: [
        { name: "lowest", values: hist.map((h) => h.trust_min ?? null) },
        { name: "average", values: hist.map((h) => h.avg_trust ?? null) },
        { name: "highest", values: hist.map((h) => h.trust_max ?? null) }] }),
      promises: (el) => D(el, { title: "Promises made, kept and broken each day", series: [
        { name: "made", values: byDay(step((h) => total(h.promises))) },
        { name: "kept", values: byDay(step((h) => (h.promises ? h.promises.kept || 0 : null))) },
        { name: "broken", values: byDay(step((h) => (h.promises ? h.promises.broken || 0 : null))) }] }),
      complaints: (el) => D(el, { title: "Complaints each day: filed, upheld, dismissed", series: [
        { name: "filed", values: byDay(step((h) => total(h.complaints))) },
        { name: "upheld", values: byDay(step((h) => (h.complaints ? h.complaints.upheld || 0 : null))) },
        { name: "dismissed", values: byDay(step((h) => (h.complaints ? h.complaints.dismissed || 0 : null))) }] }),
      offenders: (el, m) => Charts.bars(el, { title: "Crimes by villager", fit: true, colour: Charts.SERIES[7], items: m.breakdowns?.offenders || [] }),
      purse: (el) => D(el, { title: "Treasury each day: money in and out (€)", prefix: "€", integer: false, series: [
        { name: "in (taxes, fines, duties)", values: byDay(step((h) => h.treasury_flow?.in ?? null)) },
        { name: "out (salaries, spending)", values: byDay(step((h) => h.treasury_flow?.out ?? null)) }] }),
      votes: (el, m) => {
        const found = m.breakdowns?.votes || [];
        Charts.line(el, { title: "Recent votes: turnout and yes share (%)", xs: found.map((v) => v.label), fit: true, yMax: 100,
          series: [{ name: "turnout", values: found.map((v) => v.turnout) }, { name: "yes", values: found.map((v) => v.yes) }] });
      },
    };
  };
})();
