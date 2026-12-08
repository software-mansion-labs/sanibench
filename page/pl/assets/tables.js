(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./aggregate.js"), require("./profile.js"));
  else root.SaniTables = factory(root.SaniAggregate, root.SaniProfile);
})(typeof self !== "undefined" ? self : this, function (A, Profile) {
  "use strict";

  const MEASURES = ["f2", "f2_record", "leak", "persons_leaked", "precision", "recall", "leak_direct", "leak_indirect",
    "over_masked", "over_masked_unlabelled", "over_masked_keep"];
  const HOLDER_GROUPS = [["person", "direct"], ["person", "indirect"], ["organization", "direct"], ["organization", "indirect"]];
  const HOLDER_COLUMNS = [["leak", "leak"], ["recall_category", "recall"]];
  const BY_ORIGIN = { f2: "", recall: "recall_", over_masked: "over_masked_" };

  const MAIN = [
    ["f2", "overall"], ["leak", "overall"], ["persons_leaked", "overall"], ["over_masked", "overall"],
    ["precision", "overall"], ["recall", "overall"],
    ["leak_direct", "identifier"], ["leak_indirect", "identifier"],
    ["human", "origin"], ["generated", "origin"],
  ];
  const MORE = [
    ["f2_record", "f2"],
    ["over_masked_unlabelled", "fpr"], ["over_masked_keep", "fpr"], ["over_masked_human", "fpr"], ["over_masked_generated", "fpr"],
    ["recall_human", "recall"], ["recall_generated", "recall"],
  ];
  const MODELS = MAIN;
  const LOWER = new Set(["leak", "persons_leaked", "over_masked", "leak_direct", "leak_indirect", "over_masked_unlabelled",
    "over_masked_keep", "over_masked_human", "over_masked_generated"]);

  const VIEWS = {
    recall: { measure: "recall_category", words: "recall_category", higher: true,
      counts: "recall_category", unit: "thin_found", pinned: ["precision", "recall"] },
    leak: { measure: "leak", words: "leak_category", higher: false, counts: "leak",
      unit: "thin_left", pinned: ["precision", "leak"] },
  };
  const DEFAULT_VIEW = "recall";
  const TOP = 5;
  const CATEGORY = ["leak", "recall_category"];
  const PINNED = [...new Set(Object.values(VIEWS).flatMap((view) => view.pinned))];

  function measures(model, key, profile, filter) {
    const out = A.result(model, key, profile, filter, null, MEASURES);
    for (const origin of ["human", "generated"]) {
      const found = A.result(model, key, profile, { ...filter, origin }, null, Object.keys(BY_ORIGIN));
      for (const [measure, prefix] of Object.entries(BY_ORIGIN)) out[prefix + origin] = found[measure];
    }
    return out;
  }

  function order(tools, found) {
    const high = (x) => (x == null ? -1 : x), low = (x) => (x == null ? Infinity : x);
    return tools.slice().sort((a, b) => {
      const fa = found[a.key].f2, fb = found[b.key].f2;
      return high(fb && fb.rate) - high(fa && fa.rate)
        || low(found[a.key].leak.rate) - low(found[b.key].leak.rate)
        || (a.name < b.name ? -1 : +(a.name > b.name));
    }).map((tool) => tool.key);
  }

  const NO_HOLDERS = HOLDER_GROUPS.map(() => HOLDER_COLUMNS.map(() => null));

  function holders(model, key, profile, filter) {
    const asked = HOLDER_COLUMNS.map(([measure]) => measure);
    return HOLDER_GROUPS.map(([holder, kind]) => {
      const found = A.result(model, key, profile, filter, { holder, kind, classes: null }, asked);
      return asked.map((measure) => found[measure]);
    });
  }

  function* pooled(model, tools, answers, profile, filter, classes, where) {
    const chosen = classes.filter((i) => profile.policies[i] === "m");
    if (!chosen.length) return null;
    const view = { holder: null, kind: null, classes: new Set(chosen) }, found = {};
    for (const tool of tools) {
      found[tool.key] = A.result(model, answers[tool.key], profile, filter, view, CATEGORY);
      yield;
    }
    return { ...where, mentions: A.mentions(model, profile, filter, view).m, found };
  }

  function* categories(model, data, tools, answers, profile, filter) {
    const out = { categories: [], groups: [] };
    const row = function* (classes, where, into) {
      const one = yield* pooled(model, tools, answers, profile, filter, classes, where);
      if (one) into.push(one);
    };
    for (const [c, cat] of data.categories.entries()) yield* row(cat.classes, { cat: c, tab: cat.tab }, out.categories);
    for (const tab of data.tabs) {
      const classes = data.categories.filter((cat) => cat.tab === tab.id).flatMap((cat) => cat.classes);
      yield* row(classes, { tab: tab.id }, out.groups);
    }
    return out;
  }

  const TABLES = ["main", "detail", "category", "models"];
  const ASKED = { detail: ["f2", "leak"], category: [...new Set([...PINNED, "f2", "leak"])] };

  function listed(data, table) {
    const rows = data.rows && data.rows[table];
    return data.tools.filter((tool) => (rows ? rows.includes(tool.key) : table === "main" || tool.kind !== "reference"));
  }

  function* steps(model, data, profile, lang, tier = "task", table = "main") {
    const base = profile.base || profile.name || data.presets[0].name;
    const filter = { lang }, answers = data.tiers.find((one) => one.id === tier).tools[base] || {};
    const rows = listed(data, table).filter((tool) => (tool.kind === "reference" || tool.key in answers));
    const tools = rows.filter((tool) => tool.kind !== "reference");
    const away = tools.filter((tool) => !answers[tool.key]
      || (tier === "task" && Profile.movedSwitches(tool, profile.policies, data.on[answers[tool.key]] || "").length));
    const set = tools.filter((tool) => !away.includes(tool)), none = away.map((tool) => tool.key);
    const found = Object.fromEntries(none.map((key) => [key, {}]));
    for (const tool of rows.filter((one) => !away.includes(one))) {
      const key = tool.kind === "reference" ? tool.key : answers[tool.key];
      found[tool.key] = table === "main" || table === "models" ? measures(model, key, profile, filter)
        : A.result(model, key, profile, filter, null, ASKED[table]);
      yield;
    }
    const out = { table, tier, base, order: [...order(set, found), ...none], away: none, found };
    const keys = set.map((tool) => tool.key);
    if (table === "main") out.best = winners([...MAIN, ...MORE], keys, found);
    if (table === "models") out.best = winners(MODELS, keys, found);
    if (table === "detail" || table === "models") {
      out.detail = {};
      for (const tool of tools) {
        out.detail[tool.key] = away.includes(tool) ? NO_HOLDERS : holders(model, answers[tool.key], profile, filter);
        yield;
      }
      out.bestHolders = HOLDER_GROUPS.map((group, n) => HOLDER_COLUMNS.map(([measure], m) =>
        [...best(keys, (key) => out.detail[key][n][m], !LOWER.has(measure))]));
    }
    if (table === "category") {
      Object.assign(out, yield* categories(model, data, set, answers, profile, filter));
      out.mentions = A.mentions(model, profile, filter, null);
    }
    return out;
  }

  function numbers(...asked) {
    const run = steps(...asked);
    let next = run.next();
    while (!next.done) next = run.next();
    return next.value;
  }

  function shown(rate) { return (Math.floor((Math.round(1e6 * rate) + 500) / 1000) / 10).toFixed(1); }
  function face(found) {
    if (!found || found.rate == null) return null;
    const ci = found.ci95;
    return { value: shown(found.rate), pm: ci ? (50 * (ci[1] - ci[0])).toFixed(1) : null,
      low: ci ? shown(ci[0]) : null, high: ci ? shown(ci[1]) : null, indicative: Boolean(found.indicative) };
  }

  function best(keys, found, higher) {
    const values = keys.map((key) => {
      const one = found(key);
      return one && one.rate != null ? Number(shown(one.rate)) : null;
    });
    const known = values.filter((v) => v !== null);
    if (known.length < 2 || known.every((v) => v === known[0])) return new Set();
    const top = higher ? Math.max(...known) : Math.min(...known);
    return new Set(keys.filter((key, i) => values[i] === top && !found(key).indicative));
  }

  function bestAt(found, keys, measure) {
    return best(keys, (key) => found[key][measure], !LOWER.has(measure));
  }

  function winners(columns, keys, found) {
    return Object.fromEntries(columns.map(([measure]) => [measure, [...bestAt(found, keys, measure)]]));
  }

  function categoryCell(row, key, show) {
    const view = VIEWS[show], found = row.found[key], base = found && found.leak;
    if (!base || !base.n) return {};
    return A.thin(base) ? { counts: found[view.counts].count.slice(0, 2) } : { found: found[view.measure] };
  }

  function bestOf(row, keys, show) {
    return best(keys, (key) => categoryCell(row, key, show).found, VIEWS[show].higher);
  }

  function byMentions(a, b) { return b.mentions - a.mentions || a.place - b.place; }

  function slices(numbers, key, top = TOP) {
    const rows = [];
    numbers.categories.forEach((row, place) => {
      const found = row.found[key] && row.found[key].leak;
      if (!found || !found.n) return;
      const [left, must] = found.count;
      rows.push({ cat: row.cat, left, must, mentions: row.mentions, place, thin: A.thin(found) });
    });
    const masked = (row) => (row.must - row.left) / row.must;
    const rated = rows.filter((row) => !row.thin).sort((a, b) => masked(b) - masked(a) || byMentions(a, b));
    const thin = rows.filter((row) => row.thin).sort(byMentions);
    const leaving = rows.slice().sort((a, b) => b.left - a.left || byMentions(a, b));
    const lead = leaving.slice(0, top).filter((row) => row.left > 0);
    return { left: rows.reduce((sum, row) => sum + row.left, 0), must: rows.reduce((sum, row) => sum + row.must, 0),
      masked: { top: rated.slice(0, top), other: [...rated.slice(top), ...thin] },
      leaks: { top: lead, other: leaving.slice(lead.length) } };
  }

  function byGroup(tabs) {
    const at = Object.fromEntries(tabs.map((tab, i) => [tab.id, i]));
    return (a, b) => at[a.tab] - at[b.tab];
  }

  function drive(run, ms) {
    const stop = performance.now() + ms;
    let step = run.next();
    while (!step.done && performance.now() < stop) step = run.next();
    return step;
  }

  return { numbers, steps, drive, listed, TABLES, HOLDER_GROUPS, HOLDER_COLUMNS, MAIN, MORE, MODELS, VIEWS, DEFAULT_VIEW, face, shown, categoryCell, bestOf, bestAt,
    byMentions, byGroup, slices };
});
