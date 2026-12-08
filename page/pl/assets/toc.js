(function () {
  "use strict";
  const links = [...document.querySelectorAll(".toc a[href^='#'], .contents a[href^='#']")]
    .map((a) => ({ a, target: document.getElementById(a.hash.slice(1)) }))
    .filter((one) => one.target);
  if (!links.length) return;
  let queued = false;
  function mark() {
    queued = false;
    const line = window.innerHeight * 0.2;
    const current = links.filter((one) => one.target.getBoundingClientRect().top <= line).pop() || links[0];
    for (const { a } of links) {
      if (a === current.a) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    }
    const box = current.a.closest(".contents");
    if (box && box.scrollHeight > box.clientHeight) {
      const at = current.a.getBoundingClientRect(), edge = box.getBoundingClientRect();
      if (at.top < edge.top || at.bottom > edge.bottom) box.scrollTop += at.top - edge.top - edge.height / 2;
    }
  }
  function queue() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(mark);
  }
  addEventListener("scroll", queue, { passive: true });
  addEventListener("resize", queue);
  mark();
})();
