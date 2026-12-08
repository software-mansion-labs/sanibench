(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.SaniAggregate = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const ALPHA = 0.05;
  const DIGITS = 6;
  const SLACK = 1e-9;
  const F_BETA = 2;
  const FEW_EFFECTIVE = 30, WIDE = 0.30, NARROW = 0.05, RELATIVE = 1.30, FEW_DEGREES = 8;
  const THIN_MENTIONS = 30, THIN_CLUSTERS = 10;
  const FEW_CLUSTERS = 100;
  const MEASURES = ["f2", "f2_record", "leak", "precision", "recall", "leak_direct", "leak_indirect", "persons_leaked",
    "over_masked", "over_masked_unlabelled", "over_masked_keep", "keep_masked", "recall_category"];
  const MENTION_ONLY = new Set(["recall_category"]);
  const PROFILE_ONLY = new Set(["f2", "f2_record", "precision", "recall", "over_masked", "over_masked_unlabelled",
    "over_masked_keep", "keep_masked"]);
  const STATUS = { o: "ok", f: "failed" };
  const HOLDERS = [null, "person", "organization", "public_body"];
  const HOLDER_KIND = [null, "person", "organization", "organization"];
  const KINDS = { indirect_reference: "indirect", indirect_attribute: "indirect" };
  const GROUP = 5;
  const FOUND = 4;

  function round(x, digits) {
    const shown = x.toFixed(digits);
    const exact = Math.abs(x).toFixed(Math.min(100, digits + 60));
    const tail = exact.slice(exact.indexOf(".") + 1 + digits);
    if (/^50*$/.test(tail)) {
      const down = exact.slice(0, exact.indexOf(".") + 1 + digits).replace(/\.$/, "");
      if (Number(down.slice(-1)) % 2 === 0) return (x < 0 ? -1 : 1) * Number(down);
    }
    return Number(shown);
  }

  function fsum(values) {
    let total = 0, c = 0;
    for (const x of values) {
      const t = total + x;
      c += Math.abs(total) >= Math.abs(x) ? (total - t) + x : (x - t) + total;
      total = t;
    }
    return c && Number.isFinite(c) ? total + c : total;
  }

  function isclose(a, b, rel) {
    return a === b || Math.abs(a - b) <= rel * Math.max(Math.abs(a), Math.abs(b));
  }

  function lgamma(x) {
    let shift = 0;
    while (x < 15) { shift += Math.log(x); x += 1; }
    const inv = 1 / x, inv2 = inv * inv;
    const series = inv * (1 / 12 - inv2 * (1 / 360 - inv2 * (1 / 1260 - inv2 * (1 / 1680 - inv2 * (1 / 1188
      - inv2 * (691 / 360360 - inv2 / 156))))));
    return (x - 0.5) * Math.log(x) - x + 0.5 * Math.log(2 * Math.PI) + series - shift;
  }

  function fraction(x, a, b) {
    const tiny = 1e-300;
    const floor = (v) => (Math.abs(v) > tiny ? v : tiny);
    let c = 1.0, d = 1 / floor(1 - (a + b) * x / (a + 1));
    let h = d;
    for (let m = 1; m < 1000; m++) {
      const even = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m));
      d = 1 / floor(1 + even * d);
      c = floor(1 + even / c);
      h *= d * c;
      const odd = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1));
      d = 1 / floor(1 + odd * d);
      c = floor(1 + odd / c);
      h *= d * c;
      if (Math.abs(d * c - 1) < 1e-15) break;
    }
    return h;
  }

  function betaCdf(x, a, b) {
    if (x <= 0) return 0.0;
    if (x >= 1) return 1.0;
    const front = lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log1p(-x);
    if (x < (a + 1) / (a + b + 2)) return Math.exp(front) * fraction(x, a, b) / a;
    return 1 - Math.exp(front) * fraction(1 - x, b, a) / b;
  }

  function betaQuantile(q, a, b) {
    let low = 0.0, high = 1.0;
    for (let i = 0; i < 200; i++) {
      const middle = (low + high) / 2;
      if (betaCdf(middle, a, b) < q) low = middle; else high = middle;
    }
    return (low + high) / 2;
  }

  const tCache = new Map();
  function tQuantile(q, df) {
    const key = q + ":" + df;
    if (tCache.has(key)) return tCache.get(key);
    let low = 0.0, high = 1e7;
    for (let i = 0; i < 300; i++) {
      const middle = (low + high) / 2;
      const tail = 0.5 * betaCdf(df / (df + middle * middle), df / 2, 0.5);
      if (1 - tail < q) low = middle; else high = middle;
    }
    const value = (low + high) / 2;
    tCache.set(key, value);
    return value;
  }

  function totals(units) {
    return [fsum(units.map((u) => u[0])), fsum(units.map((u) => u[1]))];
  }

  function alike(units) {
    const [hits, total] = totals(units);
    return units.every((u) => isclose(u[0] * total, hits * u[1], SLACK));
  }

  function influence(units) {
    const [num, den] = totals(units);
    const value = num / den;
    return units.map((u) => (u[0] - value * u[1]) / den);
  }

  function variance(z) {
    const g = z.length;
    return g / (g - 1) * fsum(z.map((v) => v * v));
  }

  function effectiveSize(units) {
    const [hits, total] = totals(units);
    const p = hits / total;
    return Math.min(total, p * (1 - p) / variance(influence(units)));
  }

  function effectiveClusters(sizes) {
    const total = fsum(sizes);
    return total * total / fsum(sizes.map((m) => m * m));
  }

  function clopperPearson(hits, n) {
    const low = hits <= 0 ? 0.0 : betaQuantile(ALPHA / 2, hits, n - hits + 1);
    const high = hits >= n ? 1.0 : betaQuantile(1 - ALPHA / 2, hits + 1, n - hits);
    return [low, high];
  }

  function kornGraubard(units) {
    const [hits, total] = totals(units);
    if (alike(units)) return [clopperPearson(hits, total), total];
    const effective = effectiveSize(units);
    const q = 1 - ALPHA / 2, clusters = effectiveClusters(units.map((u) => u[1]));
    const degrees = tQuantile(q, total - 1) / tQuantile(q, clusters - 1);
    const shrunk = effective * degrees ** 2;
    return [clopperPearson(shrunk * hits / total, shrunk), effective];
  }

  function rounded(ci) {
    return ci == null ? null : ci.map((end) => round(end, DIGITS));
  }

  function around(value, z, sizes) {
    if (z.length < 2) return null;
    const half = tQuantile(1 - ALPHA / 2, effectiveClusters(sizes) - 1) * Math.sqrt(variance(z));
    return [value - half, value + half];
  }

  function summed(units, cluster) {
    const sums = new Map();
    for (const [record, unit] of units) {
      const key = cluster[record];
      let into = sums.get(key);
      if (!into) { into = new Array(unit.length).fill(0); sums.set(key, into); }
      for (let i = 0; i < unit.length; i++) into[i] += unit[i];
    }
    return [...sums.values()];
  }

  function ratio(units, cluster) {
    const values = units.filter(([, u]) => u[1]);
    let hits = 0, total = 0;
    for (const [, u] of values) { hits += u[0]; total += u[1]; }
    if (!total) return { n: 0, rate: null, ci95: null };
    const pooled = summed(values, cluster);
    const [bounds, effective] = kornGraubard(pooled);
    const rate = hits / total;
    const ci = rounded(bounds);
    const width = ci[1] - ci[0];
    const result = {
      n: total,
      rate: round(rate, DIGITS),
      ci95: ci,
      n_eff: round(effective, 1),
      records: values.length,
      indicative: effective < FEW_EFFECTIVE || width >= WIDE || (width > NARROW && width > RELATIVE * rate)
        || pooled.length - 1 < FEW_DEGREES,
    };
    if (pooled.length < values.length) result.units = pooled.length;
    return result;
  }

  function fUnits(units, beta) {
    const weight = 1 + beta * beta;
    return units.map((u) => [weight * u[0], weight * u[0] + beta * beta * u[2] + u[1]]);
  }

  function fMeasure(units, beta) {
    const scored = fUnits(units, beta);
    const [num, den] = totals(scored);
    let n = 0;
    for (const u of units) n += u[0] + u[1] + u[2];
    return { n, rate: den ? round(num / den, DIGITS) : null, ci95: unitInterval(scored) };
  }

  function mean(units) {
    const [total, records] = totals(units);
    return { n: records, rate: records ? round(total / records, DIGITS) : null, ci95: unitInterval(units) };
  }

  function unitInterval(units) {
    const [num, den] = totals(units);
    return clipped(den ? around(num / den, influence(units), units.map((u) => u[1])) : null);
  }

  function clipped(ci) {
    return ci ? rounded([Math.max(ci[0], 0.0), Math.min(ci[1], 1.0)]) : null;
  }

  function prepare(data) {
    const records = data.records;
    const n = records.cluster.length;
    const kinds = data.classes.map((one) => KINDS[one.identifier] || one.identifier);
    const model = { kinds, records: [], tools: {}, cluster: records.cluster };
    const sets = data.documents.map((one) => one.name);
    for (let r = 0; r < n; r++) {
      model.records.push({
        lang: records.lang[r], dataset: records.dataset[r], origin: records.origin[r],
        documents: records.documents[r].map((i) => sets[i]), tok: records.tok[r], groups: records.groups[r],
        entities: records.entities[r],
      });
    }
    addEvidence(model, data.evidence);
    return model;
  }

  function addEvidence(model, evidence) {
    for (const [name, tool] of Object.entries(evidence)) {
      const lines = [];
      let g = 0;
      tool.records.forEach((r, k) => {
        const size = model.records[r].groups.length / GROUP;
        lines.push({
          record: r, status: STATUS[tool.status[k]], unlabelled: tool.unlabelled[k],
          found: tool.groups.slice(g * FOUND, (g + size) * FOUND), entities: tool.entities[k],
        });
        g += size;
      });
      model.tools[name] = lines;
    }
  }

  function groupPolicies(model, record, profile) {
    const groups = record.groups, out = [];
    for (let g = 0; g < groups.length; g += GROUP) {
      const holder = HOLDERS[groups[g + 1]];
      const scoped = (holder === "organization" && profile.organizations === "ignore")
        || (holder === "public_body" && profile.public_bodies === "ignore");
      out.push(scoped ? "i" : profile.policies[groups[g]]);
    }
    return out;
  }

  function selects(view, model, groups, g) {
    if (!view) return true;
    const cls = groups[g * GROUP], holder = HOLDER_KIND[groups[g * GROUP + 1]] || "unassigned";
    if (view.holder && view.holder !== holder) return false;
    if (view.kind && view.kind !== model.kinds[cls]) return false;
    if (view.classes && !view.classes.has(cls)) return false;
    return true;
  }

  function recordUnits(model, line, policies, view) {
    const record = model.records[line.record], groups = record.groups, found = line.found;
    const size = groups.length / GROUP, failed = line.status === "failed";
    const must = [], keep = [];
    for (let g = 0; g < size; g++) {
      if (!selects(view, model, groups, g)) continue;
      if (policies[g] === "m") must.push(g); else if (policies[g] === "k") keep.push(g);
    }
    const mentions = (g) => groups[g * GROUP + 2];
    const left = (g) => found[g * FOUND];
    const kind = (g) => model.kinds[groups[g * GROUP]];
    const share = (among) => {
      let hits = 0, total = 0;
      for (const g of among) { hits += left(g); total += mentions(g); }
      return [hits, total];
    };
    const units = {};
    let all = 0;
    for (const g of must) all += mentions(g);
    if (all) {
      units.leak = share(must);
      units.leak_direct = share(must.filter((g) => kind(g) === "direct"));
      units.leak_indirect = share(must.filter((g) => kind(g) === "indirect"));
      units.persons_leaked = personsLeaked(record.entities, line.entities,
        new Set(must.filter((g) => kind(g) === "direct" && HOLDER_KIND[groups[g * GROUP + 1]] === "person")));
    }
    let pointFound = 0, pointAll = 0;
    for (const g of must) { pointFound += found[g * FOUND + 2]; pointAll += groups[g * GROUP + 3]; }
    units.recall_category = [pointFound, pointAll];
    if (keep.length && !failed) {
      let masked = 0, total = 0;
      for (const g of keep) { masked += found[g * FOUND + 1]; total += mentions(g); }
      units.keep_masked = [masked, total];
    }
    let tp = 0, fp = line.unlabelled, point = 0, keepWords = 0;
    for (let g = 0; g < size; g++) {
      if (policies[g] === "m") { tp += found[g * FOUND + 2]; point += groups[g * GROUP + 3]; }
      else if (policies[g] === "k") { fp += found[g * FOUND + 3]; keepWords += groups[g * GROUP + 4]; }
    }
    const tn = record.tok + keepWords - fp;
    units.tokens = [tp, fp, point - tp, tn];
    units.over_masked = failed ? [0, 0] : [fp, fp + tn];
    units.over_masked_unlabelled = failed ? [0, 0] : [line.unlabelled, record.tok];
    units.over_masked_keep = failed ? [0, 0] : [fp - line.unlabelled, keepWords];
    return units;
  }

  function personsLeaked(held, left, among) {
    let gone = 0, all = 0;
    held.forEach((groups, e) => {
      if (!groups.some((g) => among.has(g))) return;
      all += 1;
      if (left[e].some((g) => among.has(g))) gone += 1;
    });
    return [gone, all];
  }

  function takes(profile, filter, record) {
    if (profile.documents && !record.documents.includes(profile.documents)) return false;
    if (!filter) return true;
    for (const field of ["lang", "dataset", "origin"]) if (filter[field] && record[field] !== filter[field]) return false;
    return true;
  }

  function unitsOf(model, tool, profile, filter, view) {
    const out = {};
    for (const line of model.tools[tool]) {
      const record = model.records[line.record];
      if (!takes(profile, filter, record)) continue;
      const units = recordUnits(model, line, groupPolicies(model, record, profile), view);
      for (const [name, unit] of Object.entries(units)) (out[name] = out[name] || []).push([line.record, unit]);
    }
    return out;
  }

  function share(units, cluster) {
    let hits = 0, total = 0;
    for (const [, u] of units) { hits += u[0]; total += u[1]; }
    return { count: [hits, total], ...ratio(units, cluster) };
  }

  function f2(units, cluster) {
    const pooled = summed(units, cluster);
    const count = [0, 1, 2].map((i) => pooled.reduce((s, u) => s + u[i], 0));
    return { count, ...fMeasure(pooled, F_BETA) };
  }

  function tokenShare(name, units, cluster) {
    const other = name === "precision" ? 1 : 2;
    return share(units.map(([r, u]) => [r, [u[0], u[0] + u[other]]]), cluster);
  }

  function byRecord(units, cluster) {
    const own = [];
    for (const [record, unit] of units) {
      const [[num, den]] = fUnits([unit], F_BETA);
      own.push([record, [den ? num / den : 1, 1]]);
    }
    const found = mean(summed(own, cluster));
    return { count: [found.n], ...found };
  }

  function measures(units, cluster, profileLevel, names, few) {
    const out = {};
    for (const name of names || MEASURES) {
      if ((profileLevel ? MENTION_ONLY : PROFILE_ONLY).has(name)) out[name] = null;
      else if (name === "f2") out[name] = f2(units.tokens || [], cluster);
      else if (name === "precision" || name === "recall") out[name] = tokenShare(name, units.tokens || [], cluster);
      else if (name === "f2_record") out[name] = byRecord(units.tokens || [], cluster);
      else out[name] = share(units[name] || [], cluster);
    }
    if (new Set((units.tokens || []).map(([record]) => cluster[record])).size < few) {
      for (const found of Object.values(out)) if (found) found.indicative = true;
    }
    return out;
  }

  function result(model, tool, profile, filter, view, names) {
    const few = profile.documents ? FEW_CLUSTERS : 0;
    return measures(unitsOf(model, tool, profile, filter, view), model.cluster, !view, names, few);
  }

  function mentions(model, profile, filter, view) {
    const out = { m: 0, k: 0, i: 0 };
    for (const record of model.records) {
      if (!takes(profile, filter, record)) continue;
      groupPolicies(model, record, profile).forEach((letter, g) => {
        if (selects(view, model, record.groups, g)) out[letter] += record.groups[g * GROUP + 2];
      });
    }
    return out;
  }

  function thin(found) {
    if (!found || !found.n) return true;
    return found.n < THIN_MENTIONS || (found.units || found.records) < THIN_CLUSTERS;
  }

  return { prepare, addEvidence, result, mentions, thin };
});
