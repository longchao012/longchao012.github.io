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

  function paintDecks() {
    for (const { cards, index } of stacks) {
      cards.forEach((card, position) => {
        const depth = (position - index + cards.length) % cards.length;
        const tuckedAway = depth >= 3;
        card.dataset.depth = String(depth);
        card.inert = tuckedAway;
        card.tabIndex = tuckedAway ? -1 : 0;
        if (tuckedAway) card.setAttribute("aria-hidden", "true");
        else card.removeAttribute("aria-hidden");
        if (depth > 0 && !tuckedAway) {
          card.setAttribute("role", "button");
          card.setAttribute("aria-label", `将「${card.querySelector("strong").textContent}」移到最前`);
        } else {
          card.removeAttribute("role");
          card.removeAttribute("aria-label");
        }
      });
    }
  }

  function canRotate() {
    return !motion.matches && !hovered && visible && !document.hidden &&
      !featured.contains(document.activeElement);
  }

  function schedule() {
    clearTimeout(upcoming);
    if (!transition && canRotate()) {
      upcoming = setTimeout(() => {
        if (canRotate()) turn(stacks, 1);
      }, readingTime);
    }
  }

  function turn(decks, step, selected = null) {
    clearTimeout(upcoming);
    const pairs = decks.map(stack => {
      const next = (stack.index + step) % stack.cards.length;
      return { stack, next, outgoing: stack.cards[stack.index], incoming: stack.cards[next] };
    });
    transition = { pairs, selected };
    if (motion.matches) {
      finish(true);
      return;
    }
    for (const { outgoing, incoming } of pairs) {
      outgoing.classList.add("deck-outgoing");
      incoming.classList.add("deck-incoming");
    }
  }

  function finish(commit) {
    if (transition) {
      const { pairs, selected } = transition;
      transition = null;
      if (commit) {
        for (const { stack, next } of pairs) stack.index = next;
        paintDecks();
      }
      for (const { outgoing, incoming } of pairs) {
        outgoing.classList.remove("deck-outgoing");
        incoming.classList.remove("deck-incoming");
      }
      if (commit && selected) selected.focus({ preventScroll: true });
    }
    schedule();
  }

  featured.addEventListener("animationend", event => {
    if (event.animationName === "deck-away" && event.target === transition?.pairs.at(-1).outgoing) {
      finish(true);
    }
  });
  featured.addEventListener("click", event => {
    const card = event.target.closest(".deck-card");
    if (!card) return;
    const depth = Number(card.dataset.depth);
    if (!depth) {
      if (transition) event.preventDefault();
      return;
    }
    event.preventDefault();
    if (depth >= 3 || transition?.selected) return;
    const stack = stacks.find(deck => deck.cards.includes(card));
    if (transition) finish(false);
    turn([stack], depth, card);
  });
  featured.addEventListener("keydown", event => {
    if (event.key !== " " || !event.target.matches(".deck-card[role='button']")) return;
    event.preventDefault();
    if (!event.repeat) event.target.click();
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
  featured.addEventListener("focusin", () => {
    if (transition?.selected) return;
    finish(false);
  });
  featured.addEventListener("focusout", () => requestAnimationFrame(schedule));
  document.addEventListener("visibilitychange", () => finish(Boolean(transition?.selected)));
  motion.addEventListener("change", () => finish(Boolean(transition?.selected)));
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) schedule();
      else finish(Boolean(transition?.selected));
    });
    observer.observe(featured);
  }

  paintDecks();
  schedule();
})();
