(function () {
  "use strict";
  const GAP = 6, EDGE = 12, WIDTH = 352;
  let invoker = null;

  function place(pop) {
    if (!invoker) return;
    const r = invoker.getBoundingClientRect();
    const width = pop.offsetWidth || Math.min(WIDTH, innerWidth - 2 * EDGE), height = pop.offsetHeight;
    const room = innerHeight - r.bottom - GAP - EDGE;
    const above = height > room && r.top - GAP - EDGE > room;
    pop.style.left = Math.max(EDGE, Math.min(r.left, innerWidth - width - EDGE)) + "px";
    pop.style.top = Math.max(EDGE, Math.min(above ? r.top - GAP - height : r.bottom + GAP, innerHeight - height - EDGE)) + "px";
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest(".mq[popovertarget]");
    if (button) invoker = button;
  });

  document.addEventListener("beforetoggle", (event) => {
    if (event.newState === "open" && event.target.matches(".mpop")) place(event.target);
  }, true);
  document.addEventListener("toggle", (event) => {
    const pop = event.target, open = event.newState === "open";
    if (!pop.matches(".mpop")) return;
    if (open) place(pop);
    for (const button of document.querySelectorAll(`.mq[popovertarget="${pop.id}"]`)) {
      button.setAttribute("aria-expanded", String(open && button === invoker));
    }
  }, true);

  const again = () => document.querySelectorAll(".mpop:popover-open").forEach(place);
  addEventListener("scroll", again, { passive: true, capture: true });
  addEventListener("resize", again);
})();
