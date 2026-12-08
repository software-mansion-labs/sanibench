(function () {
  "use strict";
  const { h, token, ms, edges } = window.SaniUI;

  function make(fit) {
    const flights = new Map();
    const seen = new Set();
    const watcher = new IntersectionObserver((entries) => {
      for (const entry of entries) seen[entry.isIntersecting ? "add" : "delete"](entry.target);
    });

    function timing() {
      return { out: ms("--dur-out"), in: ms("--dur-in"), glide: ms("--dur-glide"), easeIn: token("--ease-in"),
        easeOut: token("--ease-out"), calm: token("--ease-calm") };
    }

    function show(slot, next, fresh) {
      const t = timing(), old = slot.firstElementChild;
      if (!old || !t.in || !seen.has(slot)) {
        settle(slot);
        put(slot, next, fresh);
        return;
      }
      const flight = { next, fresh, swapped: false, runs: [], held: [], from: new Map() };
      hold(slot, flight);
      flights.set(slot, flight);
      const plan = compare(old, next), before = geometry(old);
      const out = (node) => {
        const from = flight.from.has(node) ? flight.from.get(node) : 1;
        if (from > 0) {
          flight.runs.push(node.animate([{ opacity: from }, { opacity: 0 }],
            { duration: t.out * from, easing: t.easeIn, fill: "forwards" }));
        }
      };
      for (const one of plan.cells) {
        if (one.changed && one.a && before.sees(one.rowA, one.key)) parts(one.a).forEach(out);
      }
      for (const row of plan.leaving) {
        [...row.cells].forEach((cell, j) => { if (before.sees(row, plan.keysA[j])) out(cell); });
      }
      if (!flight.runs.length) glide(slot, flight, plan, before, t);
      else whenDone(slot, flight, () => glide(slot, flight, plan, before, t));
    }

    function hold(slot, flight) {
      const prior = flights.get(slot);
      if (!prior) return;
      if (!prior.swapped) prior.from.forEach((value, node) => flight.from.set(node, value));
      for (const run of prior.runs) {
        run.pause();
        const node = run.effect.target;
        if (run.effect.getKeyframes().some((frame) => "opacity" in frame)) {
          flight.from.set(node, Number(getComputedStyle(node).opacity));
        }
      }
      flight.held = prior.held.concat(prior.runs);
    }

    function glide(slot, flight, plan, before, t) {
      flight.held.concat(flight.runs).forEach((run) => run.cancel());
      flight.held = [];
      flight.runs = [];
      flight.swapped = true;
      put(slot, flight.next, flight.fresh);
      const after = geometry(flight.next), moved = travel(flight, plan, before, after, t);
      arrive(flight, plan, after, moved, t);
      if (flight.runs.length) whenDone(slot, flight, () => land(slot, flight));
      else land(slot, flight);
    }

    function travel(flight, plan, before, after, t) {
      const view = after.view, rows = new Map(), cols = new Map();
      const edge = (y, height) => Math.min(Math.max(y, view.top - height), view.bottom);
      for (const [rowA, rowB] of plan.pairs) {
        const was = before.rows.get(rowA), now = after.rows.get(rowB);
        if (!before.rowSeen(was) && !after.rowSeen(now)) continue;
        const height = now.bottom - now.top;
        rows.set(rowB, { from: edge(was.top, height) - now.top, to: edge(now.top, height) - now.top, travel: now.top - was.top });
      }
      for (const key of plan.keysB) {
        const was = before.cols.get(key), now = after.cols.get(key);
        if (!before.colSeen(was) && !after.colSeen(now)) continue;
        cols.set(key, { from: was ? was.left - now.left : 0, travel: was ? now.left - was.left : 0 });
      }
      const rank = (map) => new Map([...map].filter(([, m]) => Math.abs(m.travel) >= 0.5)
        .sort((x, y) => y[1].travel - x[1].travel).map(([key], i) => [key, i + 1]));
      const rowZ = rank(rows), colZ = rank(cols), span = colZ.size + 1;
      const pace = { duration: t.glide, easing: t.calm };
      const move = (cell, x, from, to, z) => {
        cell.classList.add("moving");
        cell.style.setProperty("--z", z);
        flight.runs.push(cell.animate([{ transform: `translate(${x}px, ${from}px)` }, { transform: `translate(0, ${to}px)` }], pace));
      };
      for (const [row, m] of rows) {
        [...row.cells].forEach((cell, j) => {
          const key = plan.keysB[j], c = cols.get(key);
          if (c && (Math.abs(m.from) >= 0.5 || Math.abs(m.to) >= 0.5 || Math.abs(c.from) >= 0.5)) {
            move(cell, c.from, m.from, m.to, (rowZ.get(row) || 0) * span + (colZ.get(key) || 0));
          }
        });
      }
      if (after.headSeen) {
        [...lastHead(flight.next).cells].forEach((cell, j) => {
          const key = plan.keysB[j];
          if (colZ.has(key)) move(cell, cols.get(key).from, 0, 0, colZ.get(key));
        });
      }
      return { rows, cols, glided: flight.runs.length > 0 };
    }

    function arrive(flight, plan, after, moved, t) {
      const come = (node, from, rise) => flight.runs.push(node.animate(rise
        ? [{ opacity: from, transform: `translateY(${rise}px)` }, { opacity: 1, transform: "none" }]
        : [{ opacity: from }, { opacity: 1 }],
      { duration: t.in * (1 - from), delay: moved.glided ? t.glide : 0, easing: t.easeOut, fill: "backwards" }));
      const opacity = (node) => (node && flight.from.has(node) ? flight.from.get(node) : 1);
      for (const one of plan.cells) {
        if (!moved.rows.has(one.rowB) || !moved.cols.has(one.key)) continue;
        const cellFrom = opacity(one.a);
        if (cellFrom < 1) come(one.b, cellFrom, 0);
        const from = one.changed ? 0 : opacity(one.a && parts(one.a)[0]);
        if (from < 1) parts(one.b).forEach((part) => come(part, from, one.changed ? 2 : 0));
      }
      for (const row of plan.entering) {
        if (!after.rowSeen(after.rows.get(row))) continue;
        [...row.cells].forEach((cell, j) => { if (after.colSeen(after.cols.get(plan.keysB[j]))) come(cell, 0, 0); });
      }
      const win = (cell) => cell.classList.contains("win");
      for (const one of plan.cells) {
        if (!one.a || win(one.a) === win(one.b) || !moved.rows.has(one.rowB) || !moved.cols.has(one.key)) continue;
        const layer = h("span", { class: "shade" + (win(one.a) ? " win" : ""), "aria-hidden": "true" });
        one.b.prepend(layer);
        flight.runs.push(layer.animate([{ opacity: 1 }, { opacity: 0 }],
          { duration: moved.glided ? t.glide : t.in, easing: t.calm, fill: "forwards" }));
      }
    }

    function whenDone(slot, flight, then) {
      Promise.all(flight.runs.map((run) => run.finished)).then(() => { if (flights.get(slot) === flight) then(); }, () => {});
    }

    function land(slot, flight) {
      flights.delete(slot);
      for (const layer of slot.querySelectorAll(".shade")) layer.remove();
      for (const cell of slot.querySelectorAll(".moving")) {
        cell.classList.remove("moving");
        cell.style.removeProperty("--z");
      }
      flight.runs.forEach((run) => run.cancel());
    }

    function settle(slot) {
      const flight = flights.get(slot);
      if (!flight) return;
      flights.delete(slot);
      flight.held.concat(flight.runs).forEach((run) => run.cancel());
    }

    function put(slot, box, fresh) {
      const old = slot.firstElementChild;
      const focused = old && old.contains(document.activeElement) ? document.activeElement : null;
      const left = old ? old.scrollLeft : 0, down = old && !fresh ? old.scrollTop : 0;
      slot.replaceChildren(box);
      fit(box);
      box.style.scrollBehavior = "auto";
      box.scrollLeft = left;
      box.scrollTop = down;
      box.style.scrollBehavior = "";
      edges([box]);
      const again = !focused ? null : focused === old ? box
        : box.querySelector(`.sort-head[data-tool="${CSS.escape(focused.dataset.tool || "")}"]`);
      if (again) again.focus({ preventScroll: true });
    }

    function shift(node, change) {
      const before = node.getBoundingClientRect().top;
      change();
      const by = before - node.getBoundingClientRect().top, duration = ms("--dur-glide");
      if (!duration || Math.abs(by) < 0.5 || before > innerHeight) return;
      node.animate([{ transform: `translateY(${by}px)` }, { transform: "none" }], { duration, easing: token("--ease-calm") });
    }

    return { show, shift, watch: (slot) => watcher.observe(slot) };
  }

  function compare(a, b) {
    const before = shownRows(a), after = shownRows(b), keysA = columnKeys(a), keysB = columnKeys(b);
    const left = new Map(before.map((row) => [row.dataset.key, row]));
    const pairs = [], entering = [];
    for (const row of after) {
      if (!left.has(row.dataset.key)) { entering.push(row); continue; }
      pairs.push([left.get(row.dataset.key), row]);
      left.delete(row.dataset.key);
    }
    const index = new Map(keysA.map((key, j) => [key, j]));
    const cells = pairs.flatMap(([rowA, rowB]) => [...rowB.cells].map((cell, j) => {
      const key = keysB[j], prior = index.has(key) ? rowA.cells[index.get(key)] : null;
      return { rowA, rowB, key, a: prior, b: cell, changed: !prior || face(prior) !== face(cell) };
    }));
    return { pairs, cells, entering, leaving: [...left.values()], keysA, keysB };
  }

  function shownRows(box) { return [...box.querySelector("tbody:not(.pinned)").rows].filter((row) => !row.hidden); }
  function lastHead(box) { const rows = box.querySelector("thead").rows; return rows[rows.length - 1]; }
  function columnKeys(box) { return [...lastHead(box).cells].map((cell, j) => cell.dataset.key || "#" + j); }

  function face(node) {
    let text = [...node.classList].filter((name) => name !== "moving" && name !== "win").join(" ") + "|";
    for (const child of node.childNodes) {
      if (child.nodeType === Node.TEXT_NODE) text += child.data;
      else if (!child.matches(".visually-hidden, .shade")) text += face(child);
    }
    return text;
  }

  function parts(cell) { return [...cell.children].filter((child) => !child.classList.contains("shade")); }

  function geometry(box) {
    const frame = box.getBoundingClientRect();
    const fixed = box.classList.contains("scroll") ? box.querySelectorAll("thead, tbody.pinned") : [];
    const head = Math.max(0, ...[...fixed].map((part) => part.getBoundingClientRect().bottom - frame.top));
    const view = {
      top: Math.max(head, box.clientTop, -frame.top), bottom: Math.min(box.clientTop + box.clientHeight, innerHeight - frame.top),
      left: Math.max(box.clientLeft, -frame.left), right: Math.min(box.clientLeft + box.clientWidth, innerWidth - frame.left),
    };
    const rows = new Map(shownRows(box).map((row) => {
      const r = row.cells[0].getBoundingClientRect();
      return [row, { top: r.top - frame.top, bottom: r.bottom - frame.top }];
    }));
    const heads = lastHead(box).cells;
    const cols = new Map(columnKeys(box).map((key, j) => {
      const r = heads[j].getBoundingClientRect();
      return [key, { left: r.left - frame.left, right: r.right - frame.left }];
    }));
    const rowSeen = (place) => Boolean(place) && place.bottom > view.top && place.top < view.bottom;
    const colSeen = (place) => Boolean(place) && view.bottom > view.top && place.right > view.left && place.left < view.right;
    const headSeen = view.bottom > view.top && frame.top < innerHeight && frame.top + head > 0;
    return { view, rows, cols, rowSeen, colSeen, headSeen, sees: (row, key) => rowSeen(rows.get(row)) && colSeen(cols.get(key)) };
  }

  window.SaniMotion = { make };
})();
