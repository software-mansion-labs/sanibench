(function () {
  "use strict";
  const DATA = window.SANIBENCH, A = window.SaniAggregate, T = window.SaniTables;
  const app = document.getElementById("app"), wordsNode = document.getElementById("words");
  const { h, icon, ICONS, fill, rich, count, sentences, bullets, id, edges, status, tabs, dropdown, hint } = window.SaniUI;
  const W = JSON.parse(wordsNode.textContent);
  const BLOCKS = W.blocks, SHOWN = Object.keys(BLOCKS).filter((table) => T.TABLES.includes(table));
  const model = A.prepare(DATA), P = window.SaniProfile.make(DATA);
  const PRESETS = DATA.presets, OFFICIAL = PRESETS[0], SET = Object.fromEntries(DATA.documents.map((one) => [one.name, one]));
  const LANGUAGES = [["", W.lang_all], ["pl", W.lang_pl], ["en", W.lang_en]];
  const TIERS = DATA.tiers.map((tier) => ({ ...tier, ...W.tiers.views.find((view) => view.id === tier.id) }));
  const TIER = Object.fromEntries(TIERS.map((tier) => [tier.id, tier])), TIER_IDS = TIERS.map((tier) => tier.id);
  const SHOW = "category.show", TOOL = "tool";
  const title = (table) => BLOCKS[table].title || W.main_title;
  const first = { profile: P.copyOf(OFFICIAL), lang: "", tier: TIER_IDS[0] };
  const state = Object.fromEntries(SHOWN.map((table) => [table, first]));
  const drawn = Object.fromEntries(SHOWN.map((table) => [table, first]));
  const shared = () => state[SHOWN[0]];
  const NEAR = 1.2, nearby = new Set();
  const near = (table) => nearby.has(table);

  const motion = window.SaniMotion.make((box) => render.fitRows(box));
  const rules = window.SaniRules.make({ data: DATA, words: W, profile: P });
  const render = window.SaniRender.make({ data: DATA, words: W, tables: T, caption, show: motion.show, onView: writeAddress });
  const numbers = window.SaniNumbers.make({ data: DATA, source: app.dataset.source, model, aggregate: A, tables: T,
    profile: P, state, show: (table, found) => blocks[table].show(found) });
  const settings = window.SaniSettings.make({ data: DATA, words: W, profile: P, tables: T, shown: SHOWN, current: shared,
    onApply: (profile) => {
      const preset = P.presetOf(profile);
      setView(preset ? P.chosen(preset) : { profile });
    },
    onClose: () => controls.gear.focus(),
    onDraft: (profile) => SHOWN.filter(near).forEach((table) => numbers.ask(table, { ...shared(), profile }, "draft")) });

  function readAddress() {
    const params = new URLSearchParams(location.hash.slice(1));
    adopt(P.decode(params, TIER_IDS));
    if (state.category) {
      render.category.setView(params.get(SHOW) || T.DEFAULT_VIEW);
      render.category.setTool(params.get(TOOL) || "");
    }
  }

  function adopt(view) {
    for (const table of SHOWN) state[table] = view;
  }

  function writeAddress() {
    const params = new URLSearchParams();
    P.encode(params, shared(), TIER_IDS[0]);
    if (state.category && render.category.view() !== T.DEFAULT_VIEW) params.set(SHOW, render.category.view());
    if (state.category && render.category.tool()) params.set(TOOL, render.category.tool());
    const hash = params.toString();
    if (hash) history.replaceState(null, "", "#" + hash);
    else if (location.hash && location.hash !== "#results") history.replaceState(null, "", location.pathname + location.search);
  }

  function caption(table, name) {
    const view = state[table], preset = P.presetOf(view.profile);
    const profile = !preset ? W.custom_option : preset === OFFICIAL ? W.official_option : preset.title;
    const records = view.profile.documents ? SET[view.profile.documents].title : new Map(LANGUAGES).get(view.lang);
    return fill(W.caption, { table: name || title(table), profile, tier: TIER[view.tier].name, records });
  }

  function copyText(text, button) {
    const done = () => {
      button.textContent = W.copied;
      statuses.main.say(W.copied);
      setTimeout(() => { button.textContent = W.copy_link; }, 1600);
    };
    const failed = () => statuses.main.say(W.copy_failed);
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, failed);
    else failed();
  }

  function viewControls(set) {
    const panels = SHOWN.map((table) => table + "-view").join(" ");
    const picker = dropdown(W.profile, W.profile_prefix, (name) => {
      const preset = PRESETS.find((p) => p.name === name);
      if (preset) set(P.chosen(preset));
    });
    const tierTabs = TIERS.length > 1
      ? tabs(W.tiers.label, TIERS.map((tier) => [tier.id, tier.name]), (tier) => set({ tier }), panels, true) : null;
    const pickDocuments = (value) => {
      const documents = SET[value] ? value : "";
      set({ lang: documents ? "" : value, profile: { ...shared().profile, documents } });
    };
    const sets = DATA.documents.map((one) => [one.name, one.title]);
    const chipName = h("span", { id: "documents" });
    const chip = h("span", { class: "chip", hidden: true }, chipName, hint(fill(W.hint_for, { name: W.records }), W.records_tip, W.records));
    const fixed = tabs(W.records, LANGUAGES, pickDocuments, panels, true);
    const own = tabs(W.records, [...LANGUAGES, ...sets], pickDocuments, panels, true);
    const gear = h("button", { type: "button", class: "btn ghost gear", "aria-haspopup": "dialog",
      onclick: () => settings.open() }, icon(18, ICONS.sliders), W.settings);
    const line = settingLine(set);
    const about = h("p", { class: "note tier-about" });
    const tierNote = h("div", { class: "tier-note" }, about);
    const node = h("div", { class: "block bar" }, h("div", { class: "controls" }, picker.node, tierTabs && tierTabs.node, fixed.node,
      own.node, chip, gear), line.node, tierNote);

    function show() {
      const view = shared(), active = P.presetOf(view.profile);
      const options = PRESETS.map((p) => [p.name, p === OFFICIAL ? W.official_option : p.title, p.tip]);
      if (!active) options.push(["", W.custom_option]);
      picker.set(options, active ? active.name : "");
      if (tierTabs) tierTabs.set(view.tier);
      tierNote.hidden = !TIER[view.tier].about;
      about.textContent = TIER[view.tier].about || "";
      const ruled = SET[P.baseOf(view.profile).documents], documents = active ? fixed : own;
      chip.hidden = !ruled;
      fixed.node.hidden = !active || Boolean(ruled);
      own.node.hidden = Boolean(active) || Boolean(ruled);
      if (ruled) chipName.textContent = fill(W.records_chip, { title: ruled.title, count: count(ruled.count) });
      else documents.set(view.profile.documents || view.lang);
      line.show(view.profile);
      return [tierTabs && tierTabs.selected(), ruled ? chipName.id : documents.selected()].filter(Boolean).join(" ");
    }
    return { node, show, gear, place: () => [tierTabs, fixed, own].forEach((one) => one && one.place()) };
  }

  function settingLine(set) {
    const dot = () => h("span", { class: "sep", "aria-hidden": "true" }, " · ");
    const download = h("a", { download: "reader.toml" }, W.download_profile);
    const custom = h("div", { class: "profile-line custom" },
      what(W.custom_option, W.custom, () => shared().profile),
      h("p", { class: "line-row line-actions" },
        h("button", { type: "button", class: "text-btn", onclick: () => set(P.chosen(OFFICIAL)) }, W.back), dot(),
        h("button", { type: "button", class: "text-btn", onclick: (e) => copyText(location.href, e.currentTarget) }, W.copy_link),
        dot(), download));
    const lines = new Map(PRESETS.map((preset) => [preset, presetLine(preset)]));
    const node = h("div", { class: "line-slot" }, h("p", { class: "line-loading" }, W.loading), ...lines.values(), custom);
    let url = null;

    function what(name, counts, profile) {
      return h("p", { class: "line-what" }, h("strong", null, fill(W.line_title, { title: name })), " ", counts, rules.button(name, profile));
    }
    function presetLine(preset) {
      return h("div", { class: "profile-line" }, what(preset.title, preset.counts, () => preset),
        h("p", { class: "line-row" }, h("span", { class: "line-source" }, fill(W.line_source, { source: preset.cites })), " ", source(preset)));
    }
    function source(preset) {
      const key = id("source");
      return [h("button", { type: "button", class: "q mq", popovertarget: key, "aria-expanded": "false",
        "aria-label": fill(W.hint_for, { name: W.full_source }) }, "?"),
      h("div", { class: "mpop rules", id: key, popover: true }, h("p", { class: "mpop-head" }, h("strong", null, W.full_source)),
        bullets(sentences(preset.source).map(linked)))];
    }
    function linked(line) {
      return line.split(/(https?:\/\/\S*[^\s.,;)])/).map((part, i) => (i % 2 ? h("a", { href: part, target: "_blank", rel: "noopener" }, part) : part));
    }

    function show(profile) {
      const active = P.presetOf(profile);
      for (const [preset, line] of lines) {
        line.inert = preset !== active;
      }
      custom.inert = Boolean(active);
      if (!active) {
        if (url) URL.revokeObjectURL(url);
        url = URL.createObjectURL(new Blob([P.toml(profile, W.profile_file)], { type: "text/plain" }));
        download.href = url;
      }
    }
    return { node, show };
  }

  const statuses = Object.fromEntries(SHOWN.map((table) =>
    [table, table === "category" ? render.category.status : status(h("p", { class: "status", role: "status" }))]));
  const answered = Object.fromEntries(SHOWN.map((table) => [table, h("p", { class: "note", hidden: true })]));
  const points = (items, tail) => h("ul", { class: "points" }, items.map((text) => h("li", null, text)), tail && h("li", null, tail));
  const SAMPLE = "72.5%";
  const LEGEND = {
    higher: () => h("span", { class: "legend-sample" }, "↑"),
    lower: () => h("span", { class: "legend-sample" }, "↓"),
    best: () => h("span", { class: "legend-sample win" }, SAMPLE),
    indicative: () => h("span", { class: "legend-sample indicative" }, h("span", { class: "v" }, SAMPLE)),
    interval: () => h("span", { class: "legend-sample" }, SAMPLE, h("span", { class: "pm" }, "± 1.3")),
    product: () => h("span", { class: "legend-sample kind" }, W.kind_product),
    library: () => h("span", { class: "legend-sample kind" }, W.kind_library),
    model: () => h("span", { class: "legend-sample kind" }, W.kind_model),
  };
  const legend = (items, pair) => h("dl", { class: "def-list legend" + (pair ? " pair" : "") }, items.map((item) => h("div", null,
    Array.isArray(item) ? [h("dt", null, item[0]), h("dd", null, item[1])] : [h("dt", null, LEGEND[item.sample]()), h("dd", null, item.text)])));
  const fold = (summary, ...inside) => h("details", { class: "more-rows", ontoggle: () => edges() }, h("summary", null, summary), inside);
  const note = (table) => BLOCKS[table].note && h("p", { class: "note block-note" }, rich(BLOCKS[table].note));

  const PANELS = {
    main: () => [
      h("div", { class: "table-bar" }, statuses.main.node, render.columnsButton()), render.main.slot,
      h("div", { class: "under" }, answered.main, note("main")),
      h("div", { class: "folds" },
        fold(W.general, legend(W.general_points, true),
          h("p", { class: "legend-link" }, h("a", { href: W.measures_href }, W.measures_link, h("span", { "aria-hidden": "true" }, " →")))),
        fold(W.more_title, h("p", { class: "legend-lead" }, W.more_lead), legend(W.more_points), render.main.more),
        fold(W.reference_rows, h("p", { class: "legend-lead" }, W.reference_lead), legend(W.reference_points), render.main.reference))],
    detail: () => [
      h("div", { class: "table-bar" }, statuses.detail.node), render.detail.slot,
      h("div", { class: "under" }, h("p", { class: "note" }, W.detail_note), answered.detail)],
    category: () => [
      render.category.toolbar, render.category.line, render.category.slot, render.category.empty, render.category.all,
      h("div", { class: "under" }, answered.category), render.category.slices],
    models: () => [
      h("div", { class: "table-bar" }, statuses.models.node, render.columnsButton()), render.models.slot,
      h("div", { class: "under" }, answered.models, note("models")),
      h("div", { class: "section-head" }, h("h" + W.level, { class: "block-title" }, W.internal.models_detail_title)),
      render.models.detail, h("div", { class: "under" }, points(W.detail_lead), h("p", { class: "note" }, W.detail_note))],
  };
  const controls = viewControls(setView);
  const blocks = Object.fromEntries(SHOWN.map((table) => [table, block(table)]));

  function block(table) {
    const { title: heading, lead } = BLOCKS[table];
    const view = h("div", { class: "block view", id: table + "-view", role: "tabpanel" }, PANELS[table]());
    const head = heading ? [h("div", { class: "section-head" }, h("h" + W.level, { id: table + "-title", class: "block-title" }, heading),
      lead ? hint(fill(W.hint_for, { name: heading }), lead, heading) : null)] : [];
    const node = heading ? h("section", { class: "block", "aria-labelledby": table + "-title" }, head, view)
      : h("div", { class: "block" }, view);
    return { node, view, show: (found) => { drawn[table] = state[table]; updating(table, false); render[table].show(found); } };
  }

  function renderNotes(table) {
    const view = state[table], tools = TIER[view.tier].tools[P.baseOf(view.profile).name];
    if (!numbers.loaded(view)) return;
    const answering = T.listed(DATA, table).filter((tool) => tool.kind !== "reference" && tools[tool.key]);
    const documents = view.profile.documents;
    const answeredBy = new Map(answering.map((tool) => [tool, DATA.evidence[tools[tool.key]].records
      .filter((record) => !documents || model.records[record].documents.includes(documents)).length]));
    const counts = new Map();
    for (const n of answeredBy.values()) counts.set(n, (counts.get(n) || 0) + 1);
    const most = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0];
    const fewer = answering.filter((tool) => answeredBy.get(tool) !== most);
    answered[table].hidden = !fewer.length;
    answered[table].textContent = fill(W.answered, { count: count(most), records: count(documents ? SET[documents].count : DATA.records.cluster.length),
      tools: fewer.map((tool) => tool.name + " (" + count(answeredBy.get(tool)) + ")").join(", ") });
  }

  function setView(change) {
    adopt({ ...shared(), ...change });
    writeAddress();
    SHOWN.forEach((table) => update(table));
  }

  function update(table, still) {
    const { view } = blocks[table], current = state[table];
    const label = () => view.setAttribute("aria-labelledby", controls.show());
    if (still) label();
    else motion.shift(view, label);
    renderNotes(table);
    if (!numbers.loaded(current)) {
      updating(table, true);
      busy(table, true);
      numbers.load(current).then(() => {
        if (state[table] === current) update(table, true);
      }, () => {
        if (state[table] === current) failed(table, current);
      });
      return;
    }
    busy(table, false);
    const found = numbers.get(table, state[table]);
    if (found) blocks[table].show(found);
    else {
      updating(table, true);
      numbers.ask(table, state[table], near(table) ? "view" : "far");
    }
    if (near(table)) numbers.ahead(table);
  }

  function updating(table, on) {
    blocks[table].node.toggleAttribute("data-updating", on);
    blocks[table].node.setAttribute("aria-busy", String(on));
  }

  function named(view) {
    const base = P.baseOf(view.profile);
    return TIER[view.tier].name + (base === OFFICIAL ? "" : ", " + base.title);
  }

  function failed(table, view) {
    const shown = drawn[table];
    setView(shown);
    statuses[table].say(fill(W.tier_failed, { tier: named(view), shown: named(shown) }));
  }

  function busy(table, on) {
    const node = blocks[table].node;
    node.toggleAttribute("data-loading", on);
    node.setAttribute("aria-busy", String(on));
    const loading = SHOWN.some((one) => blocks[one].node.hasAttribute("data-loading"));
    controls.node.toggleAttribute("data-loading", loading);
    controls.node.setAttribute("aria-busy", String(loading));
  }

  const watcher = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      const table = SHOWN.find((one) => blocks[one].node === target);
      if (!isIntersecting) { nearby.delete(table); numbers.drop(table); continue; }
      nearby.add(table);
      if (!numbers.get(table, state[table])) numbers.ask(table, state[table], "view");
      numbers.ahead(table);
    }
  }, { rootMargin: NEAR * 100 + "% 0px" });

  readAddress();
  app.replaceChildren(controls.node, ...SHOWN.map((table) => blocks[table].node), settings.dialog);
  numbers.start();
  controls.place();
  for (const table of SHOWN) {
    watcher.observe(blocks[table].node);
    render.tapToSay(blocks[table].view, (text) => statuses[table].say(text));
    if (numbers.loaded(state[table])) numbers.compute(table, state[table]);
    update(table, true);
  }
  [render.main.slot, render.main.more, render.main.reference, render.detail.slot, render.category.slot, render.models.slot,
    render.models.detail].forEach((slot) => motion.watch(slot));
  window.addEventListener("hashchange", () => {
    if (!location.hash.includes("=")) { writeAddress(); return; }
    readAddress();
    SHOWN.forEach((table) => update(table));
  });
  let fitting = 0;
  window.addEventListener("resize", () => {
    cancelAnimationFrame(fitting);
    fitting = requestAnimationFrame(() => { render.fitRows(); edges(); });
  });
})();
