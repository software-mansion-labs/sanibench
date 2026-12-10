(function () {
  "use strict";
  const tiles = document.querySelectorAll(".release-tile");
  if (tiles.length && "IntersectionObserver" in window && matchMedia("(prefers-reduced-motion: no-preference)").matches) {
    document.documentElement.classList.add("reveal-tiles");
    const seen = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      tiles.forEach((tile) => tile.classList.add("shown"));
      seen.disconnect();
    }, { threshold: 0.2 });
    seen.observe(tiles[0].parentElement);
  }

  const carousel = document.querySelector(".first-carousel");
  if (carousel) {
    const cards = [...carousel.querySelectorAll(".first-card")], dots = [...carousel.querySelectorAll(".first-dot")];
    const track = carousel.querySelector(".first-track"), n = cards.length, still = !matchMedia("(prefers-reduced-motion: no-preference)").matches;
    let at = 0, timer = null;
    const fit = () => { track.style.setProperty("--track-h", Math.max(...cards.map((card) => card.offsetHeight)) + 12 + "px"); };
    const show = (next) => {
      at = (next + n) % n;
      cards.forEach((card, i) => {
        card.classList.toggle("is-current", i === at);
        card.classList.toggle("is-prev", i === (at - 1 + n) % n);
        card.classList.toggle("is-next", i === (at + 1) % n);
        card.setAttribute("aria-hidden", String(i !== at));
      });
      dots.forEach((dot, i) => dot.setAttribute("aria-current", String(i === at)));
    };
    const wait = 7000;
    carousel.style.setProperty("--first-wait", wait + "ms");
    const restart = () => {
      carousel.classList.remove("timed");
      void carousel.offsetWidth;
      carousel.classList.toggle("timed", !still);
    };
    const play = () => {
      clearInterval(timer);
      if (still) return;
      restart();
      timer = setInterval(() => { show(at + 1); restart(); }, wait);
    };
    const go = (next) => { show(next); play(); };
    carousel.addEventListener("click", (event) => {
      const step = event.target.closest("[data-step]"), dot = event.target.closest("[data-go]"), card = event.target.closest(".first-card");
      if (step) go(at + Number(step.dataset.step));
      else if (dot) go(Number(dot.dataset.go));
      else if (card && !card.classList.contains("is-current")) go(Number(card.dataset.i));
    });
    carousel.addEventListener("keydown", (event) => {
      if (event.key === "ArrowRight") go(at + 1);
      if (event.key === "ArrowLeft") go(at - 1);
    });
    let from = 0;
    carousel.addEventListener("touchstart", (event) => { from = event.touches[0].clientX; }, { passive: true });
    carousel.addEventListener("touchend", (event) => {
      const moved = event.changedTouches[0].clientX - from;
      if (matchMedia("(max-width: 47.99rem)").matches && Math.abs(moved) > 40) go(at + (moved < 0 ? 1 : -1));
    });
    addEventListener("resize", fit);
    fit();
    show(0);
    play();
  }
  const demo = document.querySelector("[data-demo]");
  if (!demo) return;
  const moving = matchMedia("(prefers-reduced-motion: no-preference)").matches;
  const counter = demo.querySelector("[data-count]");
  const bars = [...demo.querySelectorAll(".cv-bar")];
  let covered = 0;

  function show() {
    counter.textContent = counter.dataset.count.replace("{n}", covered).replace("{total}", bars.length);
  }

  const choose = (view) => {
    demo.dataset.view = view;
    for (const button of control.children) button.setAttribute("aria-pressed", String(button.dataset.view === view));
  };
  const control = document.createElement("div");
  control.className = "demo-seg";
  ["in", "out"].forEach((view) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.view = view;
    button.textContent = demo.querySelector(".pane-" + view + " .pane-cap").textContent;
    button.addEventListener("click", () => choose(view));
    control.append(button);
  });
  demo.prepend(control);
  choose("in");
  if (!moving) return;

  function grown(bar) {
    const running = bar.getAnimations();
    return running.length > 0 && running.every((a) => a.playState === "finished");
  }

  demo.addEventListener("animationend", (event) => {
    if (!event.target.classList.contains("cv-bar")) return;
    covered = Math.min(bars.length, covered + 1);
    show();
  });

  covered = bars.filter(grown).length;
  show();
})();
