(() => {
  const featured = document.querySelector("[data-featured-carousel]");
  const stacks = [...featured.querySelectorAll("[data-stack]")]
    .map(stack => ({ cards: [...stack.children], index: 0 }));
  const controls = featured.querySelector(".featured-controls");
  const count = featured.querySelector(".featured-count");
  const announcement = featured.querySelector("[data-feature-announcement]");
  const toggle = featured.querySelector("[data-rotation]");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const interval = 6500;
  let paused = motion.matches;
  let hovered = false;
  let visible = true;
  let timer;

  function paint() {
    for (const { cards, index } of stacks) {
      cards.forEach((card, position) => {
        const depth = (position - index + cards.length) % cards.length;
        card.dataset.depth = String(depth);
        card.inert = depth !== 0;
        card.tabIndex = depth ? -1 : 0;
        if (depth) card.setAttribute("aria-hidden", "true");
        else card.removeAttribute("aria-hidden");
      });
    }
    const { cards, index } = stacks[0];
    count.textContent = `${index + 1} / ${cards.length}`;
    toggle.textContent = paused ? "继续轮播" : "暂停轮播";
  }

  function schedule() {
    clearTimeout(timer);
    if (!paused && !hovered && visible && !document.hidden && !featured.contains(document.activeElement)) {
      timer = setTimeout(() => advance(1), interval);
    }
  }

  function advance(step, userInitiated = false) {
    for (const stack of stacks) {
      stack.index = (stack.index + step + stack.cards.length) % stack.cards.length;
    }
    paint();
    if (userInitiated) {
      const { cards, index } = stacks[0];
      announcement.textContent = `第 ${index + 1} 张，共 ${cards.length} 张，${cards[index].querySelector("strong").textContent}`;
    }
    schedule();
  }

  for (const button of featured.querySelectorAll("[data-step]")) {
    button.addEventListener("click", () => advance(Number(button.dataset.step), true));
  }
  toggle.addEventListener("click", () => {
    paused = !paused;
    paint();
    schedule();
  });
  featured.addEventListener("pointerenter", event => {
    if (event.pointerType === "mouse") {
      hovered = true;
      schedule();
    }
  });
  featured.addEventListener("pointerleave", () => {
    hovered = false;
    schedule();
  });
  featured.addEventListener("focusin", schedule);
  featured.addEventListener("focusout", () => requestAnimationFrame(schedule));
  document.addEventListener("visibilitychange", schedule);
  motion.addEventListener("change", () => {
    if (motion.matches) paused = true;
    paint();
    schedule();
  });
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      schedule();
    });
    observer.observe(featured);
  }

  paint();
  controls.hidden = false;
  featured.classList.add("is-ready");
  schedule();
})();
