(function () {
  "use strict";
  const { h, icon, ICONS, fill } = window.SaniUI;
  const PHONE = matchMedia("(max-width: 47.99rem)");
  const SUBS = ["measures", "categories", "tools"];
  const PAGE = 4;

  function start({ data, words: W, tables: T, controls, settings }) {
    const body = document.body, root = document.documentElement, app = document.getElementById("app");
    const tabLinks = [...document.querySelectorAll(".tabbar a[data-tab]")];
    const TOOLS = new Set(data.tools.map((tool) => tool.key));
    const view = window.SaniPhoneTool.make({ data, words: W, tables: T });
    const HOME = { tab: "overview", sub: "measures", tool: null, controls: false, rules: false }, scrolls = new Map();
    let now = HOME;

    const context = h("button", { type: "button", class: "p-context", onclick: () => go({ controls: true }) },
      icon(22, ICONS.sliders), h("span", { class: "p-context-text" }, h("b"), h("small")),
      h("span", { class: "p-context-change" }, W.phone_change, icon(16, ICONS.next)));
    const segment = h("div", { class: "p-seg", role: "group", "aria-label": W.phone_sections },
      SUBS.map((sub) => h("button", { type: "button", "data-sub": sub, onclick: () => go({ sub }) }, W["phone_sub_" + sub])));
    app.prepend(h("div", { class: "phone-view" }, segment, context));
    const sets = document.querySelector(".lead-hero li:nth-child(2)");
    const [kinds, genres] = sets ? sets.textContent.split(/(?=, )/) : [];
    if (genres) sets.replaceChildren(kinds, h("span", { class: "lead-more" }, genres));

    const sheetHead = h("div", { class: "sheet-head" }, h("h2", null, W.phone_sheet_title),
      h("button", { type: "button", class: "sheet-done", onclick: () => history.back() }, W.phone_done));
    controls.prepend(sheetHead);
    controls.append(h("div", { class: "sheet-foot" }, h("button", { type: "button", class: "btn", onclick: () => history.back() }, W.phone_show_results)));
    controls.setAttribute("role", "dialog");
    controls.setAttribute("aria-label", W.phone_sheet_title);
    let hintClosed = 0;
    document.addEventListener("beforetoggle", (event) => { if (event.newState === "closed" && event.target.matches(".mpop")) hintClosed = event.timeStamp; }, true);
    const scrim = h("div", { class: "scrim", onclick: (event) => { if (Math.abs(event.timeStamp - hintClosed) > 600) history.back(); } });
    const pageBody = h("div", { class: "p-page-body" });
    const page = h("div", { class: "push", role: "dialog", "aria-label": W.phone_detail },
      h("div", { class: "p-bar" }, h("button", { type: "button", class: "p-back", onclick: () => history.back() }, icon(22, ICONS.back), W.phone_back)), pageBody);
    const popup = h("div", { class: "mpop", popover: "auto", id: "phone-say" }, h("p"));
    body.append(scrim, page, popup);

    function drawPage() {
      if (!now.tool) return;
      const at = page.scrollTop;
      pageBody.replaceChildren(...view.tool(now.tool));
      page.scrollTop = at;
    }

    function render(next, previous) {
      const key = (one) => one.tab + "/" + one.sub, moved = previous && key(previous) !== key(next), opened = next.tool && next.tool !== now.tool;
      if (moved) scrolls.set(key(previous), scrollY);
      root.dataset.tab = next.tab;
      root.dataset.sub = next.sub;
      tabLinks.forEach((link) => link.toggleAttribute("aria-current", link.dataset.tab === next.tab));
      for (const button of segment.children) button.setAttribute("aria-pressed", String(button.dataset.sub === next.sub));
      now = next;
      if (opened) {
        page.scrollTop = 0;
        drawPage();
      }
      page.classList.toggle("open", Boolean(next.tool));
      page.toggleAttribute("inert", !next.tool);
      controls.classList.toggle("open", next.controls);
      controls.toggleAttribute("inert", PHONE.matches && !next.controls);
      scrim.classList.toggle("open", next.controls);
      if (next.rules && !settings.dialog.open) settings.open();
      if (!next.rules && settings.dialog.open) settings.dialog.dispatchEvent(new Event("cancel", { cancelable: true }));
      if (moved) scrollTo(0, scrolls.get(key(next)) || 0);
    }

    function go(change) {
      const next = { ...now, ...change };
      const name = next.tab === "overview" ? "overview" : next.sub === "measures" ? "results" : next.sub;
      history.pushState(next, "", "#" + name);
      render(next, now);
    }

    function target(hash) {
      const id = decodeURIComponent(hash.slice(1)), node = document.getElementById(id), part = node && node.closest("[data-part]");
      if (!id || id === "overview") return { tab: "overview" };
      if (SUBS.includes(id)) return { tab: "results", sub: id };
      if (!part) return {};
      if (part.dataset.part === "overview") return { tab: "overview" };
      if (part.dataset.part === "tools") return { tab: "results", sub: "tools" };
      return { tab: "results", sub: node.closest("#category-view, [aria-labelledby='category-title']") ? "categories" : "measures" };
    }

    function arrive(hash) {
      const next = target(hash), node = document.getElementById(decodeURIComponent(hash.slice(1)));
      const moved = next.tab && (next.tab !== now.tab || (next.sub && next.sub !== now.sub));
      if (moved) go({ ...next, tool: null, controls: false });
      if (node && node.closest("#app")) node.scrollIntoView();
      else if (!moved) scrollTo({ top: 0, behavior: "smooth" });
    }

    function say(text) {
      if (!PHONE.matches) return false;
      popup.firstElementChild.textContent = text;
      popup.showPopover();
      return true;
    }

    function pager(slot) {
      const dots = h("div", { class: "p-pager", role: "group", hidden: true });
      slot.after(dots);
      const box = () => slot.querySelector(".table-box");
      const columns = (one) => one.querySelectorAll("thead tr:last-child th:not(.corner):not(.count)");
      const step = (one) => columns(one)[0].getBoundingClientRect().width * PAGE;
      function mark() {
        const one = box();
        if (!one || !columns(one).length) return;
        const pages = Math.ceil(columns(one).length / PAGE), at = Math.round(one.scrollLeft / step(one));
        if (dots.children.length !== pages) {
          dots.replaceChildren(...Array.from({ length: pages }, (_, i) => h("button", { type: "button",
            "aria-label": fill(W.phone_page, { n: i + 1, total: pages }),
            onclick: () => box().scrollTo({ left: i * step(box()), behavior: "smooth" }) }, h("i"))));
        }
        dots.hidden = pages < 2;
        [...dots.children].forEach((dot, i) => dot.toggleAttribute("aria-current", i === at));
      }
      slot.addEventListener("scroll", mark, { capture: true, passive: true });
      new MutationObserver(mark).observe(slot, { childList: true });
      addEventListener("resize", mark);
      mark();
    }
    app.querySelectorAll(".edge").forEach(pager);

    function carousel(track) {
      const lists = [...track.children], arrows = [-1, 1].map((step) => h("button", { type: "button", class: "first-arrow", "data-step": step,
        "aria-label": step < 0 ? W.phone_lists_previous : W.phone_lists_next, onclick: () => to(at() + step) }));
      const dots = lists.map((list, i) => h("button", { type: "button", class: "first-dot",
        "aria-label": list.querySelector(".tool-kind").firstChild.textContent, onclick: () => to(i) }));
      const at = () => Math.round(track.scrollLeft / (lists[1].offsetLeft - lists[0].offsetLeft));
      const to = (i) => track.scrollTo({ left: lists[Math.max(0, Math.min(lists.length - 1, i))].offsetLeft - lists[0].offsetLeft, behavior: "smooth" });
      const mark = () => dots.forEach((dot, i) => dot.setAttribute("aria-current", String(i === at())));
      track.after(h("div", { class: "first-controls groups-nav" }, arrows[0], h("div", { class: "first-dots" }, dots), arrows[1]));
      track.addEventListener("scroll", mark, { passive: true });
      new ResizeObserver(mark).observe(track);
    }
    document.querySelectorAll(".tool-groups").forEach(carousel);

    document.addEventListener("click", (event) => {
      if (!PHONE.matches || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey) return;
      const head = event.target.closest(".table-box.even th.tool");
      if (head && !event.target.closest("button, a") && TOOLS.has(head.parentElement.dataset.key)) {
        go({ tool: head.parentElement.dataset.key });
        return;
      }
      const link = event.target.closest("a[href^='#']");
      if (!link) return;
      event.preventDefault();
      arrive(link.getAttribute("href"));
    });
    addEventListener("popstate", (event) => {
      if (PHONE.matches && event.state) render(event.state, now);
    });
    PHONE.addEventListener("change", () => render(now, null));
    settings.dialog.addEventListener("close", () => { if (now.rules) history.back(); });
    controls.addEventListener("click", (event) => { if (event.target.closest(".gear")) go({ rules: true }); });
    const first = { ...HOME, ...target(location.hash) };
    history.replaceState(first, "", location.href);
    render(first, null);

    return {
      say,
      show(table, numbers) {
        view.show(table, numbers);
        drawPage();
      },
      sync({ profile, tier, records }) {
        const [, name, aside] = /^(.*?)\s*(\([^()]*\))?$/.exec(profile);
        context.querySelector("b").replaceChildren(name, ...(aside ? [h("span", null, aside)] : []));
        context.querySelector("small").textContent = tier + " · " + records;
      },
    };
  }

  window.SaniPhone = { start };
})();
