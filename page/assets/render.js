(function () {
  "use strict";
  const { h, icon, ICONS, fill, count, decimal, id, edges, status, tabs, dropdown, hint } = window.SaniUI;

  function make({ data, words: W, tables: T, caption, show }) {
    const TOOL = Object.fromEntries(data.tools.map((tool) => [tool.key, tool]));
    const REFERENCE = T.listed(data, "main").filter((tool) => tool.kind === "reference");
    const TAB_NAME = Object.fromEntries(data.tabs.map((tab) => [tab.id, tab.name]));
    const INTERNAL = W.internal || {}, MARKED = INTERNAL.marked || {};
    const PHONE = window.matchMedia("(max-width: 47.99rem)");

    function cell(found, headers, classes, win = false) {
      const shown = T.face(found), attrs = { class: ["num", classes, win && "win"].filter(Boolean).join(" "), headers };
      if (!shown) return h("td", { ...attrs, "aria-label": W.no_value }, h("span", { class: "val" }, "–"));
      if (shown.indicative) attrs.class += " indicative";
      const interval = shown.pm !== null ? fill(W.interval, { low: decimal(shown.low), high: decimal(shown.high) }) : null;
      if (interval) attrs["data-tip"] = interval;
      return h("td", attrs, h("span", { class: "val" }, h("span", { class: "v" }, shown.indicative ? h("span", { class: "approx" }, "≈") : null, decimal(shown.value) + "%"),
        interval ? h("span", { class: "pm", "aria-hidden": "true" }, "± " + decimal(shown.pm)) : null,
        interval ? h("span", { class: "visually-hidden" }, " (" + interval + ")") : null,
        win ? h("span", { class: "visually-hidden" }, ", " + W.best_cell) : null));
    }

    function measureHead(key, attrs, sorted) {
      const { name, higher, tip } = W.measures[key];
      return h("th", { scope: "col", ...attrs, "aria-sort": sorted ? "descending" : null, "aria-description": tip },
        h("span", { "data-tip": tip }, name),
        h("span", { class: "dir", "aria-hidden": "true" }, higher ? "↑" : "↓"),
        h("span", { class: "visually-hidden" }, ", " + (higher ? W.higher : W.lower)));
    }

    function toolCell(tool, cellId, note) {
      const kind = W["kind_" + tool.kind] || tool.kind, what = INTERNAL.what && INTERNAL.what[tool.key];
      const name = h("span", { class: "name", translate: "no" }, tool.short, tool.name !== tool.short ? h("span", { class: "visually-hidden" }, ` (${tool.name})`) : null);
      const about = fill(W.hint_for, { name: tool.short });
      const hints = [...(MARKED[tool.key] ? hint(about, MARKED[tool.key], null, true) : []), ...(note && note.hint ? hint(about, note.hint) : [])];
      return h("th", { scope: "row", class: "tool", id: cellId, "data-tip": tool.name },
        hints.length ? h("span", { class: "name-row" }, name, ...hints) : name,
        h("span", { class: "kind" }, kind, what ? " · " + what : null), typeof note === "string" ? h("span", { class: "kind same" }, note) : null);
    }

    function noteOf(numbers) {
      return (tool) => (numbers.away.includes(tool.key) ? W.not_set_up
        : numbers.tier === "task" && tool.shipped ? { hint: W.shipped_only } : null);
    }

    function box(caption, headRows, bodyRows, extra, pinned) {
      const cols = [headRows].flat().pop().cells.length - 1;
      const node = h("div", { class: "table-box " + extra, role: "region", tabindex: "0", "aria-label": caption, style: "--cols: " + cols },
        h("table", null, h("caption", { class: "visually-hidden" }, caption), h("thead", null, headRows),
          pinned ? h("tbody", { class: "pinned" }, pinned) : null, h("tbody", null, bodyRows)));
      node.addEventListener("scroll", () => edges([node]), { passive: true });
      return node;
    }


    const ORDER_BY = "f2";
    const GROUP_WORD = { overall: W.group_overall, identifier: W.group_identifier, origin: W.group_origin,
      f2: W.group_f2, fpr: W.group_fpr, recall: W.group_recall };
    let allColumns = false;

    function measureBox(columns, caption, tools, found, { best = {}, note = () => null, phone = false, corner = W.tool } = {}) {
      const first = columns[0][1], groupIds = {}, colIds = columns.map(() => id("col"));
      for (const [, group] of columns) groupIds[group] = groupIds[group] || id("group");
      const starts = (c) => c > 0 && columns[c - 1][1] !== columns[c][1];
      const more = (group) => phone && group !== first && "more";
      const classes = (group, c) => [starts(c) && "start", more(group)].filter(Boolean).join(" ") || null;
      const groups = [h("td", { class: "corner" })];
      columns.forEach(([, group], c) => {
        if (c && !starts(c)) return;
        const width = columns.filter((col) => col[1] === group).length;
        groups.push(h("th", { scope: "colgroup", colspan: String(width), id: groupIds[group], class: more(group) || null },
          GROUP_WORD[group]));
      });
      const head = [h("tr", { class: "groups" }, groups), h("tr", null, h("th", { scope: "col", class: "corner" }, corner),
        columns.map(([key, group], c) => measureHead(key, { id: colIds[c], class: classes(group, c) }, key === ORDER_BY)))];
      const rows = tools.map((tool) => {
        const rowId = id("row");
        return h("tr", { class: tool.kind === "reference" ? "reference" : MARKED[tool.key] ? "marked" : null, "data-key": tool.key }, toolCell(tool, rowId, note(tool)),
          columns.map(([key, group], c) => cell(found[tool.key][key], [rowId, groupIds[group], colIds[c]].join(" "),
            classes(group, c), (best[key] || []).includes(tool.key))));
      });
      const node = box(caption, head, rows, phone ? "even main" : "even");
      if (phone) {
        node.classList.toggle("all", allColumns);
        node.style.setProperty("--first-cols", columns.filter(([, group]) => group === first).length);
      }
      return node;
    }

    const columnButtons = [];
    function columnsButton() {
      const button = h("button", { type: "button", class: "text-btn columns", onclick: () => { allColumns = !allColumns; renderColumns(); } });
      columnButtons.push(button);
      renderColumns();
      return button;
    }

    function renderColumns() {
      for (const button of columnButtons) {
        button.setAttribute("aria-expanded", String(allColumns));
        button.textContent = allColumns ? W.fewer_columns : W.more_columns;
      }
      for (const node of document.querySelectorAll(".table-box.main")) node.classList.toggle("all", allColumns);
      edges();
    }

    function detailBox(caption, numbers, corner) {
      const groups = T.HOLDER_GROUPS, columns = T.HOLDER_COLUMNS, note = noteOf(numbers);
      const groupIds = groups.map(() => id("group"));
      const colIds = groups.map(() => columns.map(() => id("col")));
      const groupName = ([holder, kind]) => (holder === "person" ? W.people : W.organizations) + ", " + W["kind_" + kind].toLowerCase();
      const head = [
        h("tr", { class: "groups" }, h("td", { class: "corner" }),
          groups.map((g, n) => h("th", { scope: "colgroup", colspan: String(columns.length), id: groupIds[n] }, groupName(g)))),
        h("tr", null, h("th", { scope: "col", class: "corner" }, corner),
          groups.map((g, n) => columns.map(([, words], m) => measureHead(words, { class: m === 0 ? "start" : null, id: colIds[n][m] })))),
      ];
      const rows = numbers.order.map((key) => {
        const tool = TOOL[key], rowId = id("row");
        return h("tr", { class: MARKED[key] ? "marked" : null, "data-key": key }, toolCell(tool, rowId, note(tool)), groups.map((g, n) => columns.map((c, m) =>
          cell(numbers.detail[key][n][m], `${rowId} ${groupIds[n]} ${colIds[n][m]}`, m === 0 ? "start" : "",
            numbers.bestHolders[n][m].includes(key)))));
      });
      return box(caption, head, rows, "even people");
    }

    const mainSlot = h("div", { class: "edge", id: "main-table" }), moreSlot = h("div", { class: "slot edge" });
    const referenceSlot = h("div", { class: "slot edge" }), detailSlot = h("div", { class: "edge" });
    const modelsSlot = h("div", { class: "edge" }), modelsDetailSlot = h("div", { class: "edge" });

    function showMain(numbers) {
      const tools = numbers.order.map((key) => TOOL[key]), note = noteOf(numbers);
      show(mainSlot, measureBox(T.MAIN, caption("main"), tools, numbers.found, { best: numbers.best, note, phone: true }));
      show(moreSlot, measureBox(T.MORE, caption("main", W.more_title), tools, numbers.found, { best: numbers.best, note }));
      show(referenceSlot, measureBox(T.MAIN, W.reference_rows, REFERENCE.filter((tool) => numbers.found[tool.key]), numbers.found,
        { note, phone: true }));
    }

    function showDetail(numbers) {
      show(detailSlot, detailBox(caption("detail"), numbers, W.tool));
    }

    function showModels(numbers) {
      const tools = numbers.order.map((key) => TOOL[key]), corner = INTERNAL.model_head;
      show(modelsSlot, measureBox(T.MODELS, caption("models"), tools, numbers.found,
        { best: numbers.best, note: noteOf(numbers), phone: true, corner }));
      show(modelsDetailSlot, detailBox(caption("models", INTERNAL.models_detail_title), numbers, corner));
    }


    const VIEWS = T.VIEWS, catSort = { by: "mentions", reverse: false }, byTab = T.byGroup(data.tabs);
    let catShow = T.DEFAULT_VIEW, catNumbers = null, catRows = [], catGroups = [], catTools = [], allRows = false;
    const openTabs = new Set(), tabRows = new Map();
    const rowsShown = () => (PHONE.matches ? 10 : 12);
    PHONE.addEventListener("change", () => renderShown());
    const viewWords = (show) => W.measures[VIEWS[show].words];
    const inGroups = () => catSort.by === "mentions" || catSort.by === "settings";

    const viewTabs = tabs(fill(W.for_table, { control: W.show, table: W.category_title }),
      Object.keys(VIEWS).map((show) => [show, viewWords(show).name]), setView, "category-table");
    const viewLines = Object.fromEntries(Object.keys(VIEWS).map((show) => {
      const words = viewWords(show), direction = VIEWS[show].higher ? W.higher : W.lower;
      return [show, h("p", { class: "line-what" }, h("strong", null, fill(W.view_title, { name: words.name, direction })), " ", words.what)];
    }));
    const viewLine = h("div", { class: "line-slot view-line" }, Object.values(viewLines));
    setView(catShow);

    function setView(show) {
      const was = catShow;
      catShow = show;
      viewTabs.set(catShow);
      for (const [one, line] of Object.entries(viewLines)) line.inert = one !== catShow;
      if (catNumbers && catShow !== was) resort();
    }

    function rateOf(row, key) {
      const found = T.categoryCell(row, key, catShow).found;
      return found && found.rate != null ? found.rate : null;
    }

    function sortedRows() {
      const rows = [...catRows], turn = catSort.reverse ? -1 : 1;
      if (catSort.by === "mentions") rows.sort((a, b) => byTab(a, b) || turn * T.byMentions(a, b));
      else if (catSort.by === "settings") rows.sort((a, b) => byTab(a, b) || a.place - b.place);
      else if (catSort.by === "name") rows.sort((a, b) => a.cat.name.localeCompare(b.cat.name) || a.place - b.place);
      else {
        const sign = turn * (VIEWS[catShow].higher ? -1 : 1);
        rows.sort((a, b) => {
          const x = rateOf(a, catSort.by), y = rateOf(b, catSort.by);
          if (x === null || y === null) return (x === null) - (y === null) || a.place - b.place;
          return sign * (x - y) || a.place - b.place;
        });
      }
      return rows;
    }

    function categoryCell(row, key, headers, best) {
      const one = T.categoryCell(row, key, catShow);
      if (!one.counts) return cell(one.found, headers, "", best);
      const counts = fill(W.of, { left: count(one.counts[0]), total: count(one.counts[1]) });
      const reason = fill(W.thin, { counts, unit: W[VIEWS[catShow].unit] });
      return h("td", { class: "num thin", "data-tip": reason, headers },
        h("span", { class: "val" }, h("span", { class: "v" }, counts), h("span", { class: "visually-hidden" }, ` (${reason})`)));
    }

    function pinnedRow(measure, colIds, countId) {
      const rowId = id("row"), whole = measure === "precision";
      const name = whole ? W.row_precision : W.row_all_must;
      const kind = whole ? W.row_precision_kind : W.row_all_must_kind;
      const mentions = whole ? "" : count(catNumbers.mentions.m);
      const top = T.bestAt(catNumbers.found, catTools.map((tool) => tool.key), measure);
      return h("tr", { "data-key": "pinned:" + measure },
        h("th", { scope: "row", class: "tool", id: rowId, "data-tip": kind }, h("span", { class: "name" }, name)),
        h("td", { class: "num count", headers: rowId + " " + countId }, mentions),
        catTools.map((tool, j) => cell(catNumbers.found[tool.key][measure], rowId + " " + colIds[j], "", top.has(tool.key))));
    }

    function dataRow(row, attrs, head, cols) {
      const rowId = id("row"), best = T.bestOf(row, cols.keys, catShow);
      return h("tr", attrs, head(rowId), h("td", { class: "num count", headers: rowId + " " + cols.countId }, count(row.mentions)),
        catTools.map((tool, j) => categoryCell(row, tool.key, rowId + " " + cols.colIds[j], best.has(tool.key))));
    }

    function groupRow(group, cols, hidden) {
      const filtering = Boolean(filterInput.value.trim());
      const toggle = h("button", { type: "button", class: "group-toggle", disabled: filtering,
        "aria-expanded": String(filtering || openTabs.has(group.tab)), onclick: () => openGroup(group.tab, toggle) },
      h("span", { class: "name" }, TAB_NAME[group.tab]));
      return dataRow(group, { class: "group", "data-key": "group:" + group.tab, hidden },
        (rowId) => h("th", { scope: "rowgroup", class: "tool", id: rowId }, toggle), cols);
    }

    const CALM = matchMedia("(prefers-reduced-motion: reduce)");
    function openGroup(tab, toggle) {
      const open = !openTabs.has(tab), rows = tabRows.get(tab) || [];
      if (open) openTabs.add(tab);
      else openTabs.delete(tab);
      toggle.setAttribute("aria-expanded", String(open));
      const settle = () => { renderShown(); fitRows(); edges(); };
      if (CALM.matches) {
        rows.forEach((tr) => { tr.hidden = !open; });
        settle();
        return;
      }
      if (open) {
        rows.forEach((tr, k) => {
          tr.style.setProperty("--k", k);
          tr.classList.add("row-in");
          tr.hidden = false;
          tr.addEventListener("animationend", () => tr.classList.remove("row-in"), { once: true });
        });
        settle();
        return;
      }
      const box = categorySlot.querySelector(".table-box"), last = rows[rows.length - 1];
      const siblings = last ? [...last.parentElement.children] : [];
      const below = siblings.slice(siblings.indexOf(last) + 1).filter((tr) => !tr.hidden);
      const before = below.map((tr) => tr.getBoundingClientRect().top);
      if (!box.closest("dialog")) box.style.height = box.getBoundingClientRect().height + "px";
      rows.forEach((tr) => { tr.hidden = true; });
      settle();
      below.forEach((tr, i) => {
        tr.style.setProperty("--dy", before[i] - tr.getBoundingClientRect().top + "px");
        tr.classList.add("lift");
      });
      void box.offsetHeight;
      below.forEach((tr) => { tr.classList.add("slide"); tr.style.setProperty("--dy", "0px"); });
      if (!box.closest("dialog")) box.style.height = getComputedStyle(box).maxHeight;
      setTimeout(() => {
        if (!box.closest("dialog")) box.style.height = "";
        below.forEach((tr) => { tr.classList.remove("lift", "slide"); tr.style.removeProperty("--dy"); });
      }, 480);
    }

    const filterInput = h("input", { type: "search", id: "filter", name: "filter", placeholder: W.filter, autocomplete: "off", spellcheck: "false",
      oninput: () => refilter() });
    const clearButton = h("button", { type: "button", class: "clear", "aria-label": W.clear, hidden: true, onclick: clearFilter },
      icon(12, ICONS.cross));
    const sortPicker = dropdown(W.sort, W.sort_prefix, (by) => {
      Object.assign(catSort, { by, reverse: false });
      resort();
    });
    const shown = status(h("p", { class: "shown", role: "status" }));
    const emptyNode = h("p", { class: "note empty", hidden: true });
    const categorySlot = h("div", { class: "edge", id: "category-table" });
    const expandButton = h("button", { type: "button", class: "btn ghost expand-btn", "aria-haspopup": "dialog", onclick: openTable }, W.expand_table);
    const toolbar = h("div", { class: "toolbar" }, viewTabs.node,
      h("div", { class: "filter" }, h("label", { for: "filter", class: "visually-hidden" }, W.filter), filterInput, clearButton),
      sortPicker.node, shown.node, expandButton);
    const tableHome = document.createComment("table"), toolbarHome = document.createComment("toolbar");
    const closeButton = h("button", { type: "button", class: "btn ghost", onclick: () => tableDialog.close() }, W.close_table);
    const dialogBody = h("div", { class: "table-dialog-body" });
    const tableDialog = h("dialog", { class: "table-dialog", "aria-label": W.category_title },
      h("div", { class: "table-dialog-head" }, h("p", { class: "table-dialog-title" }, W.category_title), closeButton), dialogBody);
    tableDialog.addEventListener("close", () => {
      toolbarHome.replaceWith(toolbar);
      tableHome.replaceWith(categorySlot);
      expandButton.hidden = false;
      expandButton.focus();
      window.dispatchEvent(new Event("resize"));
      edges(categorySlot.querySelectorAll(".table-box"));
    });
    function openTable() {
      if (!tableDialog.isConnected) document.body.append(tableDialog);
      toolbar.replaceWith(toolbarHome);
      categorySlot.replaceWith(tableHome);
      expandButton.hidden = true;
      dialogBody.replaceChildren(toolbar, categorySlot);
      tableDialog.style.width = "";
      tableDialog.showModal();
      tableDialog.style.width = tableDialog.getBoundingClientRect().width + "px";
      edges(categorySlot.querySelectorAll(".table-box"));
    }
    const allButton = h("button", { type: "button", class: "text-btn", "aria-controls": "category-table", onclick: toggleRows });
    const allLine = h("p", { class: "rows-more", hidden: true }, allButton);

    function renderSortOptions() {
      sortPicker.set([["mentions", W.sort_mentions], ["settings", W.sort_settings], ["name", W.sort_name],
        ...catTools.map((tool) => [tool.key, fill(W.sort_tool, { tool: tool.short })])], catSort.by);
    }

    function sortMark(key) {
      if (catSort.by !== key) return "none";
      return (key === "mentions" || VIEWS[catShow].higher) !== catSort.reverse ? "descending" : "ascending";
    }

    function sortBy(key) {
      if (catSort.by === key) catSort.reverse = !catSort.reverse;
      else Object.assign(catSort, { by: key, reverse: false });
      resort();
    }

    function resort() {
      renderSortOptions();
      refilter();
    }

    function refilter() {
      renderShown();
      show(categorySlot, categoryBox(), true);
    }

    function clearFilter() {
      filterInput.value = "";
      refilter();
      filterInput.focus();
    }

    function matcher() {
      const query = filterInput.value.trim().toLowerCase();
      return (cat) => !query || cat.name.toLowerCase().includes(query);
    }

    function renderShown() {
      const match = matcher(), all = catRows, rows = all.filter((row) => match(row.cat));
      shown.rest(filterInput.value.trim() ? fill(W.shown, { shown: count(rows.length), rows: count(all.length) }) : "");
      clearButton.hidden = !filterInput.value;
      emptyNode.hidden = rows.length > 0 || !all.length;
      if (!emptyNode.hidden) {
        emptyNode.replaceChildren(fill(W.no_match, { query: filterInput.value.trim() }) + " ",
          h("button", { type: "button", class: "text-btn", onclick: clearFilter }, W.clear), ".");
      }
      const open = inGroups() && !filterInput.value.trim() ? rows.filter((row) => openTabs.has(row.tab)) : rows;
      const groups = inGroups() ? new Set(rows.map((row) => row.tab)).size : 0;
      allLine.hidden = open.length + groups <= rowsShown();
      allButton.textContent = allRows ? W.fewer_rows : W.all_rows;
      allButton.setAttribute("aria-expanded", String(allRows));
    }

    function toggleRows() {
      allRows = !allRows;
      renderShown();
      const node = categorySlot.firstElementChild;
      node.classList.toggle("full", allRows);
      fitRows(node);
      edges();
      if (!allRows && node.getBoundingClientRect().top < 0) node.scrollIntoView({ block: "start" });
    }

    function categoryBox() {
      const view = VIEWS[catShow], match = matcher(), keys = catTools.map((tool) => tool.key), grouped = inGroups();
      const colIds = catTools.map(() => id("col")), countId = id("col"), cols = { keys, colIds, countId };
      const filtering = Boolean(filterInput.value.trim());
      const sortHead = (key, label, attrs, name) => h("th", { scope: "col", "data-key": key, "aria-sort": sortMark(key), ...attrs },
        h("button", { type: "button", class: "sort-head" + (name ? " name" : ""), "data-tool": key, onclick: () => sortBy(key) }, label));
      const head = h("tr", null, h("th", { scope: "col", class: "corner" }, W.category),
        sortHead("mentions", W.mentions_head, { id: countId, class: "count" }),
        catTools.map((tool, j) => {
          const said = catNumbers.away.includes(tool.key) ? tool.name + ": " + W.not_set_up : tool.name;
          return sortHead(tool.key, [tool.short, said !== tool.short ? h("span", { class: "visually-hidden" }, ", " + said) : null],
            { id: colIds[j], "data-tip": said }, true);
        }));
      const rows = [], ordered = sortedRows(), groups = new Map(catGroups.map((group) => [group.tab, group]));
      tabRows.clear();
      ordered.forEach((row, i) => {
        if (grouped && (i === 0 || ordered[i - 1].tab !== row.tab)) {
          const hidden = !ordered.some((one) => one.tab === row.tab && match(one.cat));
          rows.push(groupRow(groups.get(row.tab), cols, hidden));
        }
        const shut = grouped && !filtering && !openTabs.has(row.tab);
        const tr = dataRow(row, { "data-key": row.cat.id, hidden: shut || !match(row.cat) },
          (rowId) => h("th", { scope: "row", class: "tool", id: rowId },
            h("span", { class: "name", "data-tip": fill(W.category_tip, row.cat.tip) }, row.cat.name),
            grouped ? null : h("span", { class: "tab" }, TAB_NAME[row.tab])),
          cols);
        if (!tabRows.has(row.tab)) tabRows.set(row.tab, []);
        tabRows.get(row.tab).push(tr);
        rows.push(tr);
      });
      const pinned = view.pinned.map((measure) => pinnedRow(measure, colIds, countId));
      const node = box(fill(W.caption_view, { caption: caption("category"), measure: viewWords(catShow).name }), head, rows,
        "scroll", pinned);
      node.style.setProperty("--cols", catTools.length);
      node.classList.toggle("full", allRows);
      return node;
    }

    function fitColumns(node) {
      node.style.removeProperty("--measure-col");
      if (node.scrollWidth <= node.clientWidth + 1) return;
      const head = node.querySelector("thead tr:last-child"), width = (th) => th.getBoundingClientRect().width;
      const fixed = [...head.querySelectorAll("th.corner, th.count")].reduce((sum, th) => sum + width(th), 0);
      const step = width(head.querySelector("th:not(.corner):not(.count)")), room = node.clientWidth - fixed;
      const shown = Math.max(1, Math.floor(room / step));
      node.style.setProperty("--measure-col", room / shown + "px");
      const cols = [...head.querySelectorAll("th:not(.corner):not(.count)")];
      const gap = node.getBoundingClientRect().left + node.clientLeft + node.clientWidth - cols[shown - 1].getBoundingClientRect().right;
      node.style.setProperty("--measure-col", room / shown + gap / shown + "px");
      node.style.setProperty("--count-left", width(head.querySelector("th.corner")) + "px");
      node.style.scrollPaddingLeft = fixed + "px";
    }

    function fitRows(node = categorySlot.firstElementChild) {
      if (!node || !node.classList.contains("scroll") || !node.offsetWidth) return;
      if (PHONE.matches) {
        node.style.removeProperty("--measure-col");
        node.style.scrollPaddingLeft = "";
      } else fitColumns(node);
      let top = node.querySelector("thead").getBoundingClientRect().height;
      for (const row of node.querySelectorAll("tbody.pinned tr")) {
        row.style.setProperty("--pin", top + "px");
        top += row.getBoundingClientRect().height;
      }
      node.classList.toggle("fits", node.scrollWidth <= node.clientWidth + 1);
      if (allRows) { node.style.removeProperty("--fit-h"); return; }
      const rows = [...node.querySelectorAll("tbody:not(.pinned) tr")].filter((row) => !row.hidden);
      const seen = rows.slice(0, rowsShown()).reduce((sum, row) => sum + row.getBoundingClientRect().height, 0);
      const frame = node.offsetHeight - node.clientHeight;
      node.style.setProperty("--fit-h", Math.ceil(top + seen + frame) + "px");
    }

    const SLICE_WORDS = { masked: [W.slices_masked_title, W.slices_masked_what], leaks: [W.slices_leaks_title, W.slices_leaks_what] };
    const pct = (rate) => decimal(T.shown(rate)) + "%";
    let sliceTool = "";
    const toolPicker = dropdown(W.slices_tool, W.slices_tool_prefix, setTool);
    const sliceMessage = h("p", { class: "note empty", hidden: true }), sliceCharts = h("div", { class: "charts" });
    const slicePanel = h("div", { class: "slices", hidden: true }, h("div", { class: "section-head" }, h("h" + W.level, { class: "block-title" }, W.slices_title),
        hint(fill(W.hint_for, { name: W.slices_title }), W.slices_lead, W.slices_title)), h("div", { class: "toolbar" }, toolPicker.node), sliceMessage, sliceCharts);

    function setTool(key) {
      sliceTool = key;
      if (catNumbers) renderSlices();
    }

    function rank(kind, row, leaked, bar = true) {
      const masked = row.must - row.left, share = leaked ? row.left / leaked : 0;
      const counts = fill(W.of, { left: count(row.left), total: count(row.must) });
      const note = row.thin ? fill(W.thin, { counts, unit: W.thin_left })
        : kind === "masked" ? fill(W.slices_masked_count, { masked: count(masked), total: count(row.must) })
          : fill(W.slices_share, { share: pct(share), rate: pct(row.left / row.must) });
      const width = kind === "masked" ? (row.thin ? null : masked / row.must) : share;
      return h("li", { class: "rank" }, h("span", { class: "rank-name" }, data.categories[row.cat].name),
        h("span", { class: "rank-value" }, kind === "masked" && !row.thin ? pct(masked / row.must) : fill(W.slices_left, { left: count(row.left) })),
        bar && width !== null ? h("span", { class: "rank-track", "aria-hidden": "true" },
          h("span", { class: "rank-fill", style: "--to: " + Math.round(1000 * width) / 10 + "%" })) : null,
        h("span", { class: "rank-note" }, note));
    }

    function allDialog(kind, title, rows, leaked) {
      const dialog = h("dialog", { class: "panel list", "aria-label": title },
        h("div", { class: "panel-head" }, h("h2", null, title),
          h("button", { type: "button", class: "close", autofocus: true, "aria-label": W.close, onclick: () => dialog.close() }, icon(14, ICONS.cross))),
        h("div", { class: "panel-body", tabindex: "0" }, h("ol", { class: "ranks all " + kind }, rows.map((row) => rank(kind, row, leaked, false)))));
      dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
      return dialog;
    }

    function chart(kind, tool, found) {
      const [title, what] = SLICE_WORDS[kind], { top, other } = found[kind], leaked = found.left;
      const all = other.length ? allDialog(kind, title + ": " + tool.name, [...top, ...other], leaked) : null;
      const open = all && h("button", { type: "button", class: "text-btn", "aria-haspopup": "dialog", onclick: () => all.showModal() },
        fill(W.slices_all, { count: count(top.length + other.length) }));
      return h("section", { class: "chart" }, h("h" + (W.level + 2), { class: "chart-title" }, title), h("p", { class: "note" }, what),
        top.length ? h("ol", { class: "ranks " + kind }, top.map((row) => rank(kind, row, leaked))) : h("p", { class: "note" }, W.slices_nothing),
        h("p", { class: "rows-more" }, open), all);
    }

    function renderSlices() {
      const tool = catTools.find((one) => one.key === sliceTool) || catTools[0];
      toolPicker.set(catTools.map((one) => [one.key, one.short]), tool.key);
      const found = T.slices(catNumbers, tool.key);
      const message = catNumbers.away.includes(tool.key) ? tool.name + ": " + W.not_set_up : found.must ? "" : W.slices_empty;
      sliceMessage.textContent = message;
      sliceMessage.hidden = !message;
      sliceCharts.replaceChildren(...(message ? [] : ["masked", "leaks"].map((kind) => chart(kind, tool, found))));
      slicePanel.hidden = false;
    }

    function showCategory(numbers) {
      catNumbers = numbers;
      catTools = numbers.order.map((key) => TOOL[key]);
      catRows = numbers.categories.map((row, place) => ({ ...row, cat: data.categories[row.cat], place }));
      catGroups = numbers.groups;
      if (TOOL[catSort.by] && !numbers.order.includes(catSort.by)) Object.assign(catSort, { by: "mentions", reverse: false });
      renderSortOptions();
      renderShown();
      show(categorySlot, categoryBox());
      renderSlices();
    }


    function tapToSay(node, say) {
      node.addEventListener("pointerup", (event) => {
        if (event.pointerType !== "touch" && event.pointerType !== "pen") return;
        const head = event.target.closest("th"), tip = head && head.querySelector("[data-tip]");
        if (tip && node.contains(head)) { say(headName(head) + ": " + tip.dataset.tip); return; }
        const td = event.target.closest("td[data-tip]");
        if (!td || !node.contains(td)) return;
        const names = (td.getAttribute("headers") || "").split(" ").map((one) => document.getElementById(one)).filter(Boolean);
        say(names.map(headName).join(" · ") + ": " + td.dataset.tip);
      });
    }

    function headName(th) {
      const name = th.querySelector(".name");
      if (name) return name.textContent;
      return [...th.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE || !node.matches(".dir, .visually-hidden"))
        .map((node) => node.textContent).join("").trim();
    }

    return {
      main: { slot: mainSlot, more: moreSlot, reference: referenceSlot, show: showMain },
      detail: { slot: detailSlot, show: showDetail },
      category: { toolbar, line: viewLine, slot: categorySlot, empty: emptyNode, all: allLine, status: shown, show: showCategory,
        slices: slicePanel },
      models: { slot: modelsSlot, detail: modelsDetailSlot, show: showModels },
      columnsButton, fitRows, tapToSay,
    };
  }

  window.SaniRender = { make };
})();
