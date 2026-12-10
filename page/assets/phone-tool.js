(function () {
  "use strict";
  const { h, fill, count, decimal } = window.SaniUI;

  function make({ data, words: W, tables: T }) {
    const TOOL = Object.fromEntries(data.tools.map((tool) => [tool.key, tool]));
    const TAB_NAME = Object.fromEntries(data.tabs.map((tab) => [tab.id, tab.name]));
    const GROUPS = [["overall", W.group_overall], ["identifier", W.group_identifier], ["origin", W.group_origin],
      ["f2", W.group_f2], ["fpr", W.group_fpr], ["recall", W.group_recall]];
    const latest = { main: null, detail: null, models: null, category: null };
    const note = (tool, numbers) => (numbers.away.includes(tool.key) ? W.not_set_up
      : numbers.tier === "task" && tool.shipped ? W.phone_shipped : null);

    function value(found, best) {
      const face = T.face(found);
      if (!face) return h("span", { class: "p-val", "aria-label": W.no_value }, h("b", null, "–"));
      const interval = face.pm !== null ? fill(W.interval, { low: decimal(face.low), high: decimal(face.high) }) : null;
      return h("span", { class: "p-val" + (best ? " best" : "") + (face.indicative ? " indicative" : "") },
        h("b", null, face.indicative ? h("span", { class: "approx" }, "≈") : null, decimal(face.value) + "%"),
        interval ? h("small", { "aria-hidden": "true" }, "± " + decimal(face.pm)) : null,
        interval ? h("span", { class: "visually-hidden" }, " (" + interval + ")") : null,
        best ? h("span", { class: "visually-hidden" }, ", " + W.best_cell) : null);
    }

    function strip(found, best) {
      const face = T.face(found);
      if (!face) return null;
      const share = (text) => Number(text) / 100;
      return h("span", { class: "p-strip" + (best ? " best" : ""), "aria-hidden": "true",
        style: `--v:${share(face.value)};--lo:${share(face.low ?? face.value)};--hi:${share(face.high ?? face.value)}` },
      h("i", { class: "ln" }), h("i", { class: "tk", style: "left:50%" }), h("i", { class: "band" }), h("i", { class: "dot" }));
    }

    function measureRows(tool, from, rows) {
      const higher = (measure) => W.measures[measure].higher, keys = from.order.filter((one) => !from.away.includes(one));
      const mine = (key, measure) => { const found = from.found[key][measure]; return found && found.rate != null ? Number(T.shown(found.rate)) : null; };
      const place = (measure) => {
        if (mine(tool.key, measure) === null) return null;
        const better = keys.filter((key) => mine(key, measure) !== null
          && (higher(measure) ? mine(key, measure) > mine(tool.key, measure) : mine(key, measure) < mine(tool.key, measure)));
        return fill(W.phone_order, { n: better.length + 1, total: keys.filter((key) => mine(key, measure) !== null).length });
      };
      return rows.map(([measure]) => {
        const best = (from.best[measure] || []).includes(tool.key), found = from.found[tool.key][measure];
        return h("div", { class: "p-row" }, h("span", { class: "p-top" }, h("span", { class: "p-name" },
          h("b", null, W.measures[measure].name), h("small", null, [higher(measure) ? W.higher : W.lower, place(measure)].filter(Boolean).join(" · "))),
        value(found, best)), strip(found, best));
      });
    }

    function holderRows(numbers, key) {
      const name = ([holder, kind]) => (holder === "person" ? W.people : W.organizations) + ", " + W["kind_" + kind].toLowerCase();
      return [h("div", { class: "p-slab" }, h("h3", null, W.detail_title)),
        h("div", { class: "p-card" }, T.HOLDER_GROUPS.map((group, n) => h("div", { class: "p-row" },
          h("b", { class: "p-sub" }, name(group)),
          T.HOLDER_COLUMNS.map(([, words], m) => h("div", { class: "p-pair" }, h("span", null, W.measures[words].name),
            value(numbers.detail[key][n][m], numbers.bestHolders[n][m].includes(key)))))))];
    }

    function leakRows(key) {
      const numbers = latest.category;
      if (!numbers || numbers.away.includes(key)) return [];
      const one = (row) => T.categoryCell(row, key, "leak");
      const line = (row, name) => {
        const cell = one(row);
        return h("span", { class: "p-top" }, h("span", { class: "p-name" }, h("b", null, name),
          h("small", null, fill(W.mentions, { count: count(row.mentions) }))),
        cell.counts ? h("span", { class: "p-val thin" }, h("b", null, fill(W.of, { left: count(cell.counts[0]), total: count(cell.counts[1]) })),
          h("small", null, W.thin_left)) : value(cell.found, false));
      };
      const bar = (row) => (one(row).found ? strip(one(row).found, false) : null);
      return [h("div", { class: "p-slab" }, h("h3", null, W.phone_leak_groups)),
        h("div", { class: "p-card" }, numbers.groups.map((group) => {
          const inner = h("div", { class: "p-sub-list", hidden: true }, numbers.categories.filter((row) => row.tab === group.tab).map((row) =>
            h("div", { class: "p-row flat" }, line(row, data.categories[row.cat].name), bar(row))));
          const head = h("button", { type: "button", class: "p-row", "aria-expanded": "false", onclick: () => {
            inner.hidden = !inner.hidden;
            head.setAttribute("aria-expanded", String(!inner.hidden));
          } }, line(group, TAB_NAME[group.tab]), bar(group));
          return h("div", { class: "p-acc" }, head, inner);
        }))];
    }

    function tool(key) {
      const one = TOOL[key], from = one.kind === "model" ? latest.models : latest.main;
      if (!from) return [];
      const columns = one.kind === "model" ? T.MODELS : [...T.MAIN, ...T.MORE];
      const sections = GROUPS.map(([id, name]) => [name, columns.filter(([, group]) => group === id)]).filter(([, rows]) => rows.length)
        .flatMap(([name, rows]) => [h("div", { class: "p-slab" }, h("h3", null, name)), h("div", { class: "p-card" }, measureRows(one, from, rows))]);
      const holders = one.kind === "model" ? latest.models : latest.detail;
      return [h("header", { class: "p-dhead" }, h("h1", { translate: "no" }, one.name),
        h("p", { class: "p-meta" }, h("span", { class: "p-kind " + one.kind }, W["kind_" + one.kind]), note(one, from))),
      ...sections, ...(holders && holders.detail && holders.detail[key] ? holderRows(holders, key) : []), ...leakRows(key)];
    }

    return { show: (table, numbers) => { latest[table] = numbers; }, tool };
  }

  window.SaniPhoneTool = { make };
})();
