(function () {
  "use strict";
  const { h, icon, ICONS, token, ms, fill, count, id, tabs } = window.SaniUI;

  function radios(labelledby, options, current, onPick, disabled, why) {
    const buttons = options.map(([value, text, meaning, blocked], i) => h("button", {
      type: "button", role: "radio", "aria-checked": String(value === current), tabindex: "-1", disabled,
      "aria-disabled": blocked ? "true" : null, "aria-describedby": blocked ? why : null, "data-tip": blocked ? null : meaning,
      onclick: () => { if (value !== current && !blocked) onPick(value); },
      onkeydown: (event) => {
        const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
        if (!step) return;
        event.preventDefault();
        const next = (i + step + options.length) % options.length;
        buttons[next].focus();
        if (!options[next][3]) onPick(options[next][0]);
      },
    }, text));
    const checked = options.findIndex(([value]) => value === current);
    buttons[Math.max(0, checked)].tabIndex = 0;
    return h("div", { class: "seg", role: "radiogroup", "aria-labelledby": labelledby }, buttons);
  }

  function onOff(labelledby, describedby, now, onClick, words, blocked, why) {
    const half = (word, on) => h("span", { class: on ? "on" : null, "aria-hidden": "true" }, word);
    return h("button", { type: "button", class: "seg switch", role: "switch", "aria-checked": String(now === "on"),
      "aria-labelledby": labelledby, "aria-describedby": [describedby, blocked ? why : null].filter(Boolean).join(" ") || null,
      disabled: now === "out", "aria-disabled": blocked ? "true" : null,
      onclick: () => { if (!blocked) onClick(); } },
    half(words.on, now === "on"), half(words.off, now === "off"));
  }

  function enter(node) {
    const duration = ms("--dur-pop");
    node.getAnimations().forEach((run) => run.cancel());
    if (duration) {
      node.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }],
        { duration, easing: token("--ease-out") });
    }
  }

  function leave(node, done) {
    const timing = { duration: ms("--dur-hover"), easing: token("--ease-in"), fill: "forwards" };
    const runs = [];
    const stop = () => runs.splice(0).forEach((run) => run.cancel());
    if (!timing.duration) { done(); return stop; }
    runs.push(node.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(8px) scale(.98)" }], timing));
    try {
      runs.push(node.animate([{ opacity: 1 }, { opacity: 0 }], { ...timing, pseudoElement: "::backdrop" }));
    } catch {}
    let ended = false;
    const end = () => { if (!ended) { ended = true; done(); stop(); } };
    Promise.all(runs.map((run) => run.finished)).then(end, () => {});
    setTimeout(end, timing.duration + 50);
    return stop;
  }

  function example(text, plain) {
    const out = h("span", { class: "ex" });
    const markup = /\[\[([^\[\]|]+)\|[^\[\]|]+\]\]|\[[A-Z0-9_]+\]/g;
    let last = 0, m;
    while ((m = markup.exec(text))) {
      out.append(text.slice(last, m.index));
      if (m[1] !== undefined) out.append(plain ? m[1] : h("mark", { class: "value" }, m[1]));
      else out.append(h("span", { class: "placeholder" }, m[0]));
      last = markup.lastIndex;
    }
    out.append(text.slice(last));
    return out;
  }

  function make({ data, words: W, profile: P, tables: T, shown, current, onApply, onClose, onDraft }) {
    const CLASSES = data.classes, CATS = data.categories, OFFICIAL = P.OFFICIAL;
    const { movedSwitches } = window.SaniProfile;
    const POLICY_WORD = { m: W.must, k: W.keep, i: W.ignore };
    const SCOPE_NAME = Object.fromEntries(data.scopes.map((scope) => [scope.id, scope.name]));
    const TOOLS = [...new Set(shown.flatMap((table) => T.listed(data, table)))];
    let draft = null, panelTab = "groups";
    let going = null;

    const panelBody = h("div", { class: "panel-body", id: "panel-body", role: "tabpanel" });
    const panelTabs = tabs(W.panel_title, [["groups", W.groups], ...data.tabs.map((tab) => [tab.id, tab.name])],
      (value) => { panelTab = value; renderBody(true); enter(panelBody); }, "panel-body");
    const applyButton = h("button", { type: "button", class: "btn", onclick: () => closePanel(true) }, W.apply);
    const changesNode = h("p", { class: "changes", "aria-live": "polite" });
    const dialog = h("dialog", { class: "panel", "aria-labelledby": "panel-title", "aria-describedby": "panel-policies" },
      h("div", { class: "panel-head" }, h("h2", { id: "panel-title" }, W.panel_title),
        h("button", { type: "button", class: "close", "aria-label": W.close, onclick: () => closePanel(false) }, icon(14, ICONS.cross))),
      h("div", { class: "panel-tabs" }, panelTabs.node, h("p", { class: "policies", id: "panel-policies" }, W.panel_policies)),
      panelBody,
      h("div", { class: "panel-foot" },
        applyButton, changesNode,
        h("button", { type: "button", class: "btn ghost", onclick: () => redraft(P.copyOf(OFFICIAL)) }, W.reset),
        h("button", { type: "button", class: "text-btn", onclick: () => closePanel(false) }, W.cancel)));
    dialog.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || event.defaultPrevented || dialog.querySelector(":popover-open")) return;
      event.preventDefault();
      closePanel(false);
    });
    dialog.addEventListener("cancel", (event) => { event.preventDefault(); closePanel(false); });
    dialog.addEventListener("close", closed);

    function openPanel() {
      draft = P.copyOf(current().profile);
      panelTab = "groups";
      panelTabs.set("groups");
      renderBody(true);
      renderChanges();
      dialog.showModal();
      panelTabs.place();
      panelTabs.focus();
    }

    function closePanel(apply) {
      if (!draft || going) return;
      const leaving = going = { apply, profile: draft, stop: null };
      draft = null;
      dialog.inert = true;
      leaving.stop = leave(dialog, () => { if (going === leaving && dialog.open) dialog.close(); });
    }

    function closed() {
      const leaving = going;
      going = null;
      draft = null;
      if (leaving && leaving.stop) leaving.stop();
      dialog.inert = false;
      onClose();
      if (leaving && leaving.apply && !P.same(leaving.profile, current().profile)) onApply(leaving.profile);
    }

    function changes(a, b) {
      let n = a.organizations !== b.organizations || a.public_bodies !== b.public_bodies ? 1 : 0;
      for (const cat of CATS) {
        if (cat.classes.some((i) => !P.scopedOut(a, i) && !P.scopedOut(b, i) && a.policies[i] !== b.policies[i])) n += 1;
      }
      return n;
    }

    function renderChanges() {
      const n = changes(draft, current().profile);
      changesNode.textContent = n === 0 ? W.changes_none : fill(n === 1 ? W.change_one : W.changes, { count: count(n) });
      applyButton.disabled = P.same(draft, current().profile);
    }

    function exampleLines(one, letter) {
      const hint = one.hint, keptByDefault = one.default === "keep";
      const plain = () => example(hint.example, true);
      const lines = [[W.example, example(hint.example, false)]];
      if (letter === "m") {
        lines.push([W.good, example(keptByDefault ? hint.bad : hint.good)]);
        lines.push([W.bad, keptByDefault ? plain() : example(hint.bad)]);
      } else if (letter === "k") {
        lines.push([W.good, keptByDefault ? example(hint.good) : plain()]);
        lines.push([W.in_vain, example(keptByDefault ? hint.bad : hint.good)]);
      }
      return lines;
    }

    function hintBox(cat) {
      const box = h("div", { class: "hint" });
      if (cat.locked) box.append(h("p", null, h("strong", null, W.locked_why)));
      else if (P.categoryLetter(draft, cat) === "mixed") box.append(h("p", { class: "muted" }, W.mixed));
      for (const i of cat.classes) {
        const one = CLASSES[i], own = draft.policies[i];
        box.append(h("p", null, one.covers));
        const list = h("dl", { class: "example" });
        for (const [term, text] of exampleLines(one, own)) list.append(h("dt", null, term), h("dd", null, text));
        box.append(list);
        if (own === "i") box.append(h("p", { class: "muted" }, W.ignored));
        box.append(h("p", null, h("strong", null, W.may_stay + ": "), one.hint.may_stay));
        box.append(h("details", null, h("summary", null, W.basis),
          h("p", null, W["default_" + one.default] + " " + one.basis)));
      }
      return box;
    }

    function hintToggle(label, build) {
      const box = h("div", { class: "hint-slot", id: id("hint"), hidden: true });
      const button = h("button", {
        type: "button", class: "q", "aria-expanded": "false", "aria-controls": box.id,
        "aria-label": fill(W.hint_for, { name: label }),
        onclick: () => {
          const open = box.hidden;
          box.hidden = !open;
          button.setAttribute("aria-expanded", String(open));
          if (open) box.replaceChildren(build());
        },
      }, "?");
      return [button, box];
    }

    function rowName(name, meta, ids) {
      return h("div", { class: "row-name" }, h("span", { class: "name", id: ids.name }, name),
        meta ? h("span", { class: "meta", id: ids.meta }, meta) : null);
    }

    function lock(key, name, groups) {
      const body = groups.flatMap(([option, found]) => [option ? h("p", { class: "mpop-label" }, option) : null,
        h("ul", { class: "points" }, found.map(([tool, switches]) => h("li", null, h("strong", null, tool + ": "), switches)))]);
      return [h("button", { type: "button", class: "q mq lock", popovertarget: key, "aria-expanded": "false", "aria-describedby": key,
        "aria-label": fill(W.blocked_for, { name }) }, icon(12, ICONS.lock)),
      h("div", { class: "mpop", id: key, popover: true },
        h("p", { class: "mpop-head" }, h("strong", null, W.blocked_title)), h("p", null, W.would_move), ...body)];
    }

    function blocked(candidate) {
      const base = P.baseOf(draft).name, answers = data.tiers[0].tools[base] || {};
      const moved = (tool, profile) => movedSwitches(tool, profile.policies, data.on[answers[tool.key]] || "");
      const found = TOOLS.filter((tool) => answers[tool.key] && !moved(tool, draft).length)
        .map((tool) => [tool, moved(tool, candidate)]).filter(([, names]) => names.length)
        .map(([tool, names]) => [tool.short, names.join(", ")]);
      return found.length ? found : null;
    }

    function categoryRow(cat) {
      const letter = P.categoryLetter(draft, cat);
      const mentions = cat.classes.reduce((s, i) => s + CLASSES[i].mentions, 0);
      const ids = { name: id("name"), meta: id("meta"), why: id("why") };
      const fixed = cat.locked ? W.locked : cat.classes.every((i) => P.scopedOut(draft, i)) ? W.not_counted : null;
      const options = fixed ? [] : [["m", W.must, W.means_must], ["k", W.keep, W.means_keep], ["i", W.ignore, W.means_ignore]]
        .map((option) => [...option, blocked(P.setClasses(draft, cat.classes, option[0]))]);
      const why = options.filter((option) => option[3]).map(([, text, , found]) => [text, found]);
      const control = fixed ? h("p", { class: "fixed" }, fixed)
        : radios(ids.name, options, letter, (v) => redraft(P.setClasses(draft, cat.classes, v)), false, ids.why);
      const [button, box] = hintToggle(cat.name, () => hintBox(cat));
      return h("div", { class: "row" },
        rowName(cat.name, W["kind_" + cat.kind] + " · " + fill(W.mentions, { count: count(mentions) }), ids),
        h("div", { class: "row-control" }, control, ...(why.length ? lock(ids.why, cat.name, why) : []), button), box);
    }

    function switchRow(sw) {
      const now = P.switchState(draft, sw), scope = P.switchScope(draft, sw);
      const meta = scope ? fill(W.switch_out, { scope: SCOPE_NAME[scope] }) : now === "mixed" ? W.switch_mixed : null;
      const ids = { name: id("name"), meta: id("meta"), why: id("why") };
      const reason = blocked(P.toggle(draft, sw));
      const control = onOff(ids.name, meta ? ids.meta : null, now, () => redraft(P.toggle(draft, sw)), W, reason, ids.why);
      const [button, box] = hintToggle(sw.name, () => switchHint(sw, meta, now));
      return h("div", { class: "row" }, rowName(sw.name, meta, ids),
        h("div", { class: "row-control" }, control, ...(reason ? lock(ids.why, sw.name, [[null, reason]]) : []), button), box);
    }

    function switchHint(sw, meta, state) {
      const now = P.switchCategories(sw).map((cat) => [h("dt", null, cat.name), h("dd", null, settingOf(cat))]);
      return h("div", { class: "hint" }, meta ? h("p", null, h("strong", null, meta)) : null,
        state === "mixed" ? h("p", null, W.switch_mixed_how) : null, h("p", null, sw.hint),
        h("dl", { class: "example" }, h("dt", null, W.example), h("dd", null, sw.example),
          h("dt", null, W.on), h("dd", null, example(sw.switched))),
        h("p", { class: "label" }, W.switch_now), h("dl", { class: "example" }, now));
    }

    function settingOf(cat) {
      if (cat.locked) return W.locked;
      if (cat.classes.every((i) => P.scopedOut(draft, i))) return W.not_counted;
      const letter = P.categoryLetter(draft, cat);
      const word = letter === "mixed" ? W.mixed : POLICY_WORD[letter];
      return letter === cat.default ? word : word + " · " + fill(W.official_is, { policy: POLICY_WORD[cat.default] });
    }

    function scopeRow(scope) {
      const disabled = scope.id === "public_bodies" && draft.organizations === "ignore";
      const ids = { name: id("name"), why: id("why") };
      const options = [["count", W.counted], ["ignore", W.not_counted]]
        .map(([value, text]) => [value, text, null, blocked(P.setScope(draft, scope.id, value))]);
      const why = options.filter((option) => option[3]).map(([, text, , found]) => [text, found]);
      const control = radios(ids.name, options, draft[scope.id], (v) => redraft(P.setScope(draft, scope.id, v)), disabled, ids.why);
      const [button, box] = hintToggle(scope.name, () => h("div", { class: "hint" }, h("p", null, scope.hint),
        h("dl", { class: "example" }, h("dt", null, W.example), h("dd", null, scope.example),
          h("dt", null, W.not_counted), h("dd", null, scope.switched))));
      return h("div", { class: "row" }, rowName(scope.name, null, ids),
        h("div", { class: "row-control" }, control, ...(why.length ? lock(ids.why, scope.name, why) : []), button), box);
    }

    function renderBody(top) {
      panelBody.setAttribute("aria-labelledby", panelTabs.selected());
      if (panelTab === "groups") {
        panelBody.replaceChildren(
          h("div", { class: "rows" }, data.switches.map(switchRow)),
          h("h3", { class: "label scopes-label" }, W.scopes),
          h("div", { class: "rows" }, data.scopes.map(scopeRow)));
      } else {
        panelBody.replaceChildren(h("div", { class: "rows" }, CATS.filter((cat) => cat.tab === panelTab).map(categoryRow)));
      }
      if (top) panelBody.scrollTop = 0;
    }

    function redraft(next) {
      draft = next;
      rerenderBody();
      renderChanges();
      onDraft(draft);
    }

    function rerenderBody() {
      const scroll = panelBody.scrollTop;
      const focused = panelBody.contains(document.activeElement) ? path(document.activeElement) : null;
      renderBody(false);
      panelBody.scrollTop = scroll;
      if (focused) {
        const again = find(focused);
        if (again) again.focus();
      }
    }

    function path(node) {
      const out = [];
      while (node && node !== panelBody) {
        out.unshift([...node.parentNode.children].indexOf(node));
        node = node.parentNode;
      }
      return out;
    }

    function find(steps) {
      let node = panelBody;
      for (const i of steps) node = node && node.children[i];
      return node;
    }

    return { dialog, open: openPanel };
  }

  window.SaniSettings = { make };
})();
