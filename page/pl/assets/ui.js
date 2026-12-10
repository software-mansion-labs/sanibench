(function () {
  "use strict";

  function h(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : String(child));
    }
    return node;
  }

  function icon(size, shapes) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    for (const [key, value] of Object.entries({ viewBox: "0 0 20 20", width: size, height: size, "aria-hidden": "true",
      fill: "none", stroke: "currentColor", "stroke-width": "1.5", "stroke-linecap": "round" })) svg.setAttribute(key, value);
    svg.style.width = svg.style.height = size / 16 + "rem";
    for (const [tag, attrs] of shapes) {
      const shape = document.createElementNS(ns, tag);
      for (const [key, value] of Object.entries(attrs)) shape.setAttribute(key, value);
      svg.append(shape);
    }
    return svg;
  }
  const ICONS = {
    sliders: [[5, 13], [10, 7], [15, 11]].flatMap(([y, x]) => [
      ["path", { d: `M3 ${y}H17` }], ["circle", { cx: x, cy: y, r: 2, fill: "currentColor" }]]),
    cross: [["path", { d: "M4 4L16 16M16 4L4 16" }]],
    back: [["path", { d: "M12 5L7 10L12 15", "stroke-linejoin": "round" }]],
    next: [["path", { d: "M8 5L13 10L8 15", "stroke-linejoin": "round" }]],
    lock: [["rect", { x: 4.5, y: 9, width: 11, height: 8, rx: 1.5 }], ["path", { d: "M7 9V6.5a3 3 0 0 1 6 0V9" }]],
  };

  const ROOT = getComputedStyle(document.documentElement);
  function token(name) { return ROOT.getPropertyValue(name).trim(); }
  function ms(name) { return parseFloat(token(name)) || 0; }

  function fill(text, values) {
    return text.replace(/\{(\w+)\}/g, (all, key) => (key in values ? values[key] : all));
  }

  function rich(text) {
    return text.split(/<strong>(.*?)<\/strong>/).map((part, i) => (i % 2 ? h("strong", null, part) : part));
  }

  function sentences(text) { return text.split(/(?<=[\p{Ll})\d]{3}\.) (?=\p{Lu})/u); }
  function bullets(lines, attrs) { return h("ul", { class: "points", ...attrs }, lines.map((line) => h("li", null, line))); }

  function count(n) { return n.toLocaleString(document.documentElement.lang); }

  function decimal(text) { return Number(text).toLocaleString(document.documentElement.lang, { minimumFractionDigits: 1 }); }
  let uid = 0;
  function id(prefix) { uid += 1; return prefix + "-" + uid; }

  function edges(nodes = document.querySelectorAll(".results .table-box")) {
    const more = [...nodes].map((node) => [node, node.scrollLeft + node.clientWidth < node.scrollWidth - 1,
      node.scrollTop + node.clientHeight < node.scrollHeight - 1]);
    for (const [node, right, below] of more) {
      node.classList.toggle("more-right", right);
      node.classList.toggle("more-below", below);
    }
  }

  const SAYING = 4000;
  function status(node) {
    let rest = "", timer = null;
    const bar = () => node.closest(".table-bar, .toolbar");
    return {
      node,
      rest(text) {
        rest = text;
        if (!timer) node.textContent = text;
      },
      say(text) {
        clearTimeout(timer);
        node.textContent = text;
        bar().classList.add("saying");
        timer = setTimeout(() => {
          timer = null;
          bar().classList.remove("saying");
          node.textContent = rest;
        }, SAYING);
      },
    };
  }

  function tabs(label, items, onPick, controls, visible) {
    const prefix = id("tabs");
    const knob = h("span", { class: "knob", "aria-hidden": "true" });
    const name = visible ? h("span", { class: "field-name", id: prefix + "-name" }, label) : null;
    const list = h("div", { class: "tab-list", role: "tablist", "aria-label": visible ? null : label,
      "aria-labelledby": visible ? name.id : null }, knob);
    const chevron = (side) => h("button", { type: "button", class: "tab-scroll " + side, tabindex: "-1",
      "aria-hidden": "true", hidden: true, onclick: () => scrollTabs(side === "back" ? -1 : 1) }, icon(16, ICONS[side]));
    const back = chevron("back"), next = chevron("next");
    const track = h("div", { class: "tabs" }, list, back, next);
    const EDGE = 56;
    let current = 0, placed = false;
    const buttons = items.map(([, text], i) => h("button", {
      type: "button", role: "tab", id: prefix + "-" + i, "aria-controls": controls, "aria-selected": "false", tabindex: "-1",
      onclick: () => pick(i),
      onkeydown: (event) => {
        const step = { ArrowRight: 1, ArrowLeft: -1, Home: -i, End: items.length - 1 - i }[event.key];
        if (step === undefined) return;
        event.preventDefault();
        const next = (i + step + items.length) % items.length;
        pick(next);
        buttons[next].focus();
      },
    }, text));
    list.append(...buttons);

    function fade() {
      const before = list.scrollLeft > 1, after = list.scrollLeft + list.clientWidth < list.scrollWidth - 1;
      track.classList.toggle("more-before", before);
      track.classList.toggle("more-after", after);
      back.hidden = !before;
      next.hidden = !after;
    }
    function scrollTabs(direction) {
      const view = [list.scrollLeft + EDGE, list.scrollLeft + list.clientWidth - EDGE];
      const cut = direction > 0
        ? buttons.find((tab) => tab.offsetLeft + tab.offsetWidth > view[1])
        : buttons.slice().reverse().find((tab) => tab.offsetLeft < view[0]);
      if (!cut) return;
      const left = direction > 0 ? cut.offsetLeft + cut.offsetWidth + EDGE - list.clientWidth : cut.offsetLeft - EDGE;
      list.scrollTo({ left, behavior: ms("--dur-in") ? "smooth" : "auto" });
    }
    function place() {
      const tab = buttons[current];
      if (!tab.offsetWidth) return;
      if (!placed) knob.style.transition = "none";
      knob.style.left = tab.offsetLeft + "px";
      knob.style.width = tab.offsetWidth + "px";
      if (!placed) { void knob.offsetWidth; knob.style.transition = ""; placed = true; }
      list.classList.add("knobbed");
      fade();
    }
    function show(i) {
      current = i;
      buttons.forEach((button, j) => {
        button.setAttribute("aria-selected", String(i === j));
        button.tabIndex = i === j ? 0 : -1;
      });
      place();
      const tab = buttons[i];
      if (list.scrollWidth > list.clientWidth) {
        if (tab.offsetLeft - EDGE < list.scrollLeft) list.scrollLeft = Math.max(0, tab.offsetLeft - EDGE);
        else if (tab.offsetLeft + tab.offsetWidth + EDGE > list.scrollLeft + list.clientWidth) {
          list.scrollLeft = tab.offsetLeft + tab.offsetWidth + EDGE - list.clientWidth;
        }
      }
    }
    function pick(i) {
      if (i === current) return;
      show(i);
      onPick(items[i][0]);
    }
    list.addEventListener("scroll", fade, { passive: true });
    new ResizeObserver(place).observe(list);
    show(0);
    return {
      node: visible ? h("div", { class: "field" }, name, track) : track, place,
      set: (value) => {
        const i = Math.max(0, items.findIndex(([v]) => v === value));
        if (i !== current) show(i);
      },
      focus: () => buttons[current].focus(),
      selected: () => buttons[current].id,
    };
  }

  function dropdown(name, prefix, onPick) {
    const listId = id("list"), labelId = id("label");
    const current = h("span", { class: "dd-current" }), sizer = h("span", { class: "dd-sizer", "aria-hidden": "true" });
    const control = h("div", { class: "dd-control", role: "combobox", tabindex: "0", "aria-haspopup": "listbox",
      "aria-expanded": "false", "aria-controls": listId, "aria-labelledby": labelId },
    h("span", { class: "dd-prefix", "aria-hidden": "true" }, prefix), h("span", { class: "dd-value" }, current, sizer));
    const list = h("div", { class: "dd-list", role: "listbox", id: listId, "aria-labelledby": labelId, tabindex: "-1", hidden: true });
    const node = h("div", { class: "dd" }, h("span", { class: "visually-hidden", id: labelId }, name), control, list);
    let items = [], value = null, active = -1, typed = "", typedAt = 0;

    function set(options, chosen) {
      items = options;
      value = chosen;
      list.replaceChildren(...options.map(([v, text, tip], i) => h("div", {
        role: "option", id: listId + "-" + i, class: "dd-option", "aria-selected": String(v === chosen),
        "data-tip": tip, "data-tip-title": tip ? text : null, onclick: () => choose(i), onpointermove: () => move(i, false),
      }, text)));
      sizer.replaceChildren(...options.map(([, text]) => h("span", null, text)));
      current.textContent = (options.find(([v]) => v === chosen) || options[0])[1];
    }
    function isOpen() { return !list.hidden; }
    function open(at) {
      if (!isOpen()) {
        list.hidden = false;
        control.setAttribute("aria-expanded", "true");
        document.addEventListener("pointerdown", outside, true);
      }
      move(at === undefined ? Math.max(0, items.findIndex(([v]) => v === value)) : at);
    }
    function close() {
      if (!isOpen()) return;
      list.hidden = true;
      control.setAttribute("aria-expanded", "false");
      control.removeAttribute("aria-activedescendant");
      document.removeEventListener("pointerdown", outside, true);
    }
    function outside(event) { if (!node.contains(event.target)) close(); }
    function move(i, scroll = true) {
      active = Math.max(0, Math.min(items.length - 1, i));
      [...list.children].forEach((option, j) => option.classList.toggle("active", j === active));
      control.setAttribute("aria-activedescendant", list.children[active].id);
      if (scroll) list.children[active].scrollIntoView({ block: "nearest" });
    }
    function choose(i, keepFocus = true) {
      close();
      if (keepFocus) control.focus();
      if (items[i][0] !== value) onPick(items[i][0]);
    }
    function typeahead(letter) {
      const now = Date.now();
      typed = (now - typedAt > 500 ? "" : typed) + letter.toLowerCase();
      typedAt = now;
      const from = typed.length === 1 ? active + 1 : active;
      for (let step = 0; step < items.length; step += 1) {
        const i = (Math.max(0, from) + step) % items.length;
        if (items[i][1].toLowerCase().startsWith(typed)) { open(i); return; }
      }
    }

    control.addEventListener("click", () => (isOpen() ? close() : open()));
    control.addEventListener("blur", close);
    list.addEventListener("pointerdown", (event) => event.preventDefault());
    control.addEventListener("keydown", (event) => {
      const key = event.key, last = items.length - 1;
      if (key === "Tab") { if (isOpen()) choose(active, false); return; }
      if (key.length === 1 && key !== " " && !event.ctrlKey && !event.metaKey && !event.altKey) { typeahead(key); return; }
      if (!isOpen()) {
        const at = { ArrowDown: undefined, ArrowUp: undefined, Enter: undefined, " ": undefined, Home: 0, End: last };
        if (!(key in at)) return;
        open(at[key]);
      } else if (key === "Enter" || key === " " || (key === "ArrowUp" && event.altKey)) choose(active);
      else if (key === "Escape") close();
      else {
        const to = { ArrowDown: active + 1, ArrowUp: active - 1, Home: 0, End: last, PageDown: active + 10, PageUp: active - 10 }[key];
        if (to === undefined) return;
        move(to);
      }
      event.preventDefault();
    });
    return { node, set };
  }

  function hint(label, text, title, alert = false) {
    const key = id("tip");
    const body = title
      ? [h("p", { class: "mpop-head" }, h("strong", null, title)),
        bullets(Array.isArray(text) ? text : sentences(text), { id: key + "-what" })]
      : [h("p", { id: key + "-what" }, text)];
    return [h("button", { type: "button", class: "q mq" + (alert ? " alert" : ""), popovertarget: key, "aria-expanded": "false",
      "aria-describedby": key + "-what", "aria-label": label }, alert ? "!" : "?"),
    h("div", { class: "mpop" + (alert ? " alert" : ""), id: key, popover: true }, ...body)];
  }

  function tips() {
    const GAP = 6, EDGE = 12;
    const bubble = h("div", { class: "tip", role: "tooltip", popover: "manual" });
    document.body.append(bubble);
    let shown = null;
    const hide = () => { shown = null; if (bubble.matches(":popover-open")) bubble.hidePopover(); };
    document.addEventListener("pointerover", (event) => {
      if (event.pointerType !== "mouse") return;
      const node = event.target.closest("[data-tip]");
      if (node === shown) return;
      if (!node) { hide(); return; }
      shown = node;
      const { tip, tipTitle } = node.dataset;
      bubble.replaceChildren(...(tipTitle
        ? [h("p", { class: "mpop-head" }, h("strong", null, tipTitle)), bullets(sentences(tip))] : [tip]));
      if (!bubble.matches(":popover-open")) bubble.showPopover();
      const r = node.getBoundingClientRect(), width = bubble.offsetWidth, height = bubble.offsetHeight;
      const below = r.bottom + GAP + height <= innerHeight - EDGE;
      bubble.style.left = Math.max(EDGE, Math.min(r.left + (r.width - width) / 2, innerWidth - width - EDGE)) + "px";
      bubble.style.top = (below ? r.bottom + GAP : r.top - GAP - height) + "px";
    });
    document.addEventListener("pointerout", (event) => { if (!event.relatedTarget) hide(); });
    addEventListener("scroll", hide, { passive: true, capture: true });
  }

  window.SaniUI = { h, icon, ICONS, token, ms, fill, rich, count, decimal, sentences, bullets, id, edges, status, tabs, dropdown, hint };
  tips();
})();
