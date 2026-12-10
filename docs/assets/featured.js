(() => {
  const featured = document.querySelector("[data-featured-carousel]");
  const openedAt = performance.now();
  const stacks = [...featured.querySelectorAll("[data-stack]")].map(element => {
    const isTopics = element.dataset.stack === "topics";
    return {
      element,
      cards: [...element.children],
      index: 0,
      readingTime: isTopics ? 6200 : 4900,
      readyAt: openedAt + (isTopics ? 3400 : 6600),
    };
  });
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const selectionReadingTime = 5800;
  const betweenTurns = 1000;
  let visible = true;
  let upcoming;
  let transition = null;
  let nextTurnAfter = 0;

  function paintDeck({ cards, index }) {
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

  function canRotate() {
    const focus = document.activeElement;
    const keyboardFocus = featured.contains(focus) && focus.matches(":focus-visible");
    return !motion.matches && visible && !document.hidden && !keyboardFocus;
  }

  function schedule() {
    clearTimeout(upcoming);
    if (transition || !canRotate()) return;
    const stack = stacks.reduce((earliest, other) => other.readyAt < earliest.readyAt ? other : earliest);
    const delay = Math.max(stack.readyAt, nextTurnAfter) - performance.now();
    upcoming = setTimeout(() => {
      if (canRotate()) turn(stack, 1);
    }, delay);
  }

  function turn(stack, step, selected = null, keyboard = false) {
    clearTimeout(upcoming);
    const next = (stack.index + step) % stack.cards.length;
    const outgoing = stack.cards[stack.index];
    const incoming = stack.cards[next];
    transition = { stack, next, outgoing, incoming, selected, keyboard };
    if (motion.matches) {
      finish(true);
      return;
    }
    outgoing.classList.add("deck-outgoing");
    incoming.classList.add("deck-incoming");
  }

  function finish(commit) {
    if (transition) {
      const { stack, next, outgoing, incoming, selected, keyboard } = transition;
      transition = null;
      const now = performance.now();
      stack.readyAt = now + (commit && selected ? selectionReadingTime : stack.readingTime);
      nextTurnAfter = now + betweenTurns;
      if (commit) {
        stack.index = next;
        paintDeck(stack);
      }
      outgoing.classList.remove("deck-outgoing");
      incoming.classList.remove("deck-incoming");
      if (commit && keyboard) selected.focus({ preventScroll: true });
    }
    schedule();
  }

  featured.addEventListener("animationend", event => {
    if (event.animationName === "deck-away" && event.target === transition?.outgoing) {
      finish(true);
    }
  });
  featured.addEventListener("click", event => {
    const card = event.target.closest(".deck-card");
    if (!card) return;
    const stack = stacks.find(deck => deck.element === card.parentElement);
    const depth = Number(card.dataset.depth);
    if (!depth) {
      if (transition?.stack === stack) event.preventDefault();
      return;
    }
    event.preventDefault();
    if (depth >= 3 || transition?.selected) return;
    if (transition) finish(false);
    turn(stack, depth, card, event.detail === 0);
  });
  featured.addEventListener("keydown", event => {
    if (event.key !== " " || !event.target.matches(".deck-card[role='button']")) return;
    event.preventDefault();
    if (!event.repeat) event.target.click();
  });
  featured.addEventListener("focusin", event => {
    if (!transition?.selected && event.target.matches(":focus-visible")) finish(false);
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

  stacks.forEach(paintDeck);
  schedule();
})();
