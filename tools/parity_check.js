// Checks that the web page's JavaScript gives the same numbers as the Python library.
// Usage: node tools/parity_check.js > /tmp/js.json   (then: python tools/parity_check.py /tmp/js.json)
const fs = require("fs");
const html = fs.readFileSync(__dirname + "/../docs/index.html", "utf8");
const src = html.slice(html.indexOf("// ---- Data"), html.indexOf("// ---- State"));
const out = new Function(src + `
  const res = {};
  for (const conf of [0.9, 0.95, 0.99]) for (const share of [0.25, 1]) for (const k of Object.keys(SCENARIOS)) {
    const d = designDeal(SCENARIOS[k].workflows, conf, share);
    res[[k, conf, share].join("|")] = {days: d.clocks.map(c => c.day), runs: d.clocks.map(c => c.n), pilot: d.pilot,
      contract: d.contract, rev1: Math.round(d.rev1), steady: Math.round(d.revSteady), net: Math.round(d.net)};
  }
  const acc = PORTFOLIO.map(([name, start, sc, scale]) => ({name, start, workflows: SCENARIOS[sc].workflows.map(w => ({...w, daily_volume: w.daily_volume*scale}))}));
  res.book = portfolioRevenue(acc, 12, 0.95, 0.25).map(Math.round);
  return res;`)();
console.log(JSON.stringify(out));
