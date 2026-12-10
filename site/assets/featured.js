(() => {
  const featured = document.querySelector("[data-featured-carousel]");
  const stacks = [...featured.querySelectorAll("[data-stack]")]
    .map(stack => ({ cards: [...stack.children], index: 0 }));
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const readingTime = 4400;
  let hovered = false;
  let visible = true;
  let upcoming;
  let transition = null;

  function showFrontCards() {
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
  }

  function canRotate() {
    return !motion.matches && !hovered && visible && !document.hidden &&
      !featured.contains(document.activeElement);
  }

  function schedule() {
    clearTimeout(upcoming);
    if (!transition && canRotate()) upcoming = setTimeout(rotate, readingTime);
  }

  function rotate() {
    if (!canRotate()) return;
    transition = stacks.map(stack => {
      const next = (stack.index + 1) % stack.cards.length;
      const outgoing = stack.cards[stack.index];
      const incoming = stack.cards[next];
      outgoing.classList.add("deck-outgoing");
      incoming.classList.add("deck-incoming");
      return { stack, next, outgoing, incoming };
    });
  }

  function finishRotation(commit) {
    if (transition) {
      if (commit) {
        for (const { stack, next } of transition) stack.index = next;
        showFrontCards();
      }
      for (const { outgoing, incoming } of transition) {
        outgoing.classList.remove("deck-outgoing");
        incoming.classList.remove("deck-incoming");
      }
      transition = null;
    }
    schedule();
  }

  featured.addEventListener("animationend", event => {
    if (event.animationName === "deck-away" && event.target === transition?.at(-1).outgoing) {
      finishRotation(true);
    }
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
  featured.addEventListener("focusin", () => finishRotation(false));
  featured.addEventListener("focusout", () => requestAnimationFrame(schedule));
  document.addEventListener("visibilitychange", () => finishRotation(false));
  motion.addEventListener("change", () => finishRotation(false));
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) schedule();
      else finishRotation(false);
    });
    observer.observe(featured);
  }

  schedule();
})();
