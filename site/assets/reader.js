(() => {
  const topButton = document.querySelector("#back-top");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const behavior = () => reduced.matches ? "instant" : "smooth";
  topButton.onclick = () => scrollTo({ top: 0, behavior: behavior() });
  let previousY = scrollY;
  function updateTop() {
    const atBottom = scrollY + innerHeight >= document.documentElement.scrollHeight - 4;
    const readingDown = innerWidth <= 860 && scrollY > previousY && !atBottom;
    topButton.hidden = scrollY < 520 || readingDown;
    previousY = scrollY;
  }
  addEventListener("scroll", updateTop, { passive: true });
  updateTop();
  if (!document.querySelector(".home-page")) {
    document.addEventListener("keydown", event => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        location.assign("/?search=#notes");
      }
    });
  }

  const content = document.querySelector(".original-content");
  if (!content) return;

  // The same article always gets the same drawing. A rotating cross-section
  // travels along a sinusoid, like a pen plotter tracing the surface of a coil.
  const plot = document.querySelector(".note-plot");
  if (plot) {
    const seed = [...location.pathname].reduce((n, ch) => (n * 31 + ch.charCodeAt(0)) >>> 0, 0);
    const phase = (seed % 360) * Math.PI / 180;
    const turns = .68 + (seed % 49) / 100;
    const accent = 17 + seed % 30;
    for (let i = 0; i <= 64; i++) {
      const t = i / 64;
      const a = phase + turns * t * 2 * Math.PI;
      const ring = document.createElementNS(plot.namespaceURI, "ellipse");
      ring.setAttribute("rx", 22 + 10 * Math.cos(a));
      ring.setAttribute("ry", 51 - 13 * Math.sin(a));
      ring.setAttribute("transform", `translate(${55 + t * 190} ${95 + 26 * Math.sin(a)}) rotate(${42 * Math.cos(a)})`);
      if (Math.abs(i - accent) <= 4) ring.setAttribute("stroke", "var(--accent)");
      plot.append(ring);
    }
  }
  if (document.referrer) {
    const last = new URL(document.referrer);
    if (last.origin === location.origin && last.pathname === "/" &&
        (last.searchParams.has("search") || last.searchParams.has("topic"))) {
      document.querySelector(".back-link").href = "/" + last.search + "#notes";
    }
  }
  const toc = document.querySelector(".toc");
  const details = toc.querySelector("details");
  const toggle = document.querySelector("#toc-toggle");
  document.querySelector(".header-tools").prepend(toggle);
  const links = [...toc.querySelectorAll("a")];
  const headings = links.map(link => document.getElementById(link.hash.slice(1)));
  const progress = document.querySelector("#reading-progress");
  const percent = document.querySelector(".read-percent");
  const mobile = matchMedia("(max-width: 860px)");
  const resume = document.querySelector("#resume");
  const storageKey = "reading:" + location.pathname;
  let lastHeading;
  let saving;
  let previous;
  try { previous = JSON.parse(localStorage.getItem(storageKey)); } catch {}
  const target = previous && headings.find(h => h.id === previous.id);
  if (target && !location.hash && scrollY < 100) {
    resume.hidden = false;
    resume.onclick = () => {
      const offset = Math.max(0, Math.min(1, previous.fraction || 0));
      const next = headings[headings.indexOf(target) + 1];
      const end = next?.offsetTop ?? content.offsetTop + content.offsetHeight;
      scrollTo({ top: target.offsetTop + offset * (end - target.offsetTop) - 100, behavior: behavior() });
      resume.hidden = true;
    };
  }

  function closePanel() {
    toc.classList.remove("floating");
    details.open = !mobile.matches;
    toggle.setAttribute("aria-expanded", "false");
  }
  closePanel();
  mobile.addEventListener("change", closePanel);
  toggle.onclick = () => {
    if (toc.classList.contains("floating")) return closePanel();
    toc.classList.add("floating");
    details.open = true;
    toggle.setAttribute("aria-expanded", "true");
    details.querySelector("summary").focus({ preventScroll: true });
  };
  details.addEventListener("toggle", () => {
    if (!details.open && toc.classList.contains("floating")) closePanel();
  });
  document.addEventListener("click", event => {
    if (event.target.closest(".toc a") && mobile.matches) {
      const section = document.getElementById(event.target.closest("a").hash.slice(1));
      closePanel();
      requestAnimationFrame(() => section.scrollIntoView());
    } else if (!toc.contains(event.target) && event.target !== toggle && toc.classList.contains("floating")) {
      closePanel();
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && toc.classList.contains("floating")) {
      closePanel();
      toggle.focus();
    }
  });

  function remember() {
    if (scrollY < 150 || !lastHeading) return;
    const next = headings[headings.indexOf(lastHeading) + 1];
    const end = next?.offsetTop ?? content.offsetTop + content.offsetHeight;
    const fraction = (scrollY + 100 - lastHeading.offsetTop) / Math.max(1, end - lastHeading.offsetTop);
    try {
      if (scrollY + innerHeight >= content.offsetTop + content.offsetHeight - 5) localStorage.removeItem(storageKey);
      else localStorage.setItem(storageKey, JSON.stringify({ id: lastHeading.id, fraction }));
    } catch {}
  }
  function track() {
    const total = Math.max(1, content.offsetTop + content.offsetHeight - innerHeight);
    const portion = Math.max(0, Math.min(1, scrollY / total));
    progress.style.transform = "scaleX(" + portion + ")";
    const label = Math.round(portion * 100) + "%";
    if (percent && percent.textContent !== label) percent.textContent = label;
    toggle.hidden = !mobile.matches || scrollY < 250;
    if (toggle.hidden && toc.classList.contains("floating")) closePanel();
    const active = headings.findLastIndex(h => h.getBoundingClientRect().top <= 110);
    if (lastHeading !== headings[active]) {
      lastHeading = headings[active];
      links.forEach((link, i) => {
        if (i === active) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
      const nav = toc.querySelector("nav");
      const selected = links[active];
      if (!mobile.matches && selected) {
        const rect = selected.getBoundingClientRect();
        const box = nav.getBoundingClientRect();
        if (rect.top < box.top || rect.bottom > box.bottom) nav.scrollTop += rect.top - box.top - 32;
      }
    }
  }
  track();
  addEventListener("scroll", () => {
    track();
    clearTimeout(saving);
    saving = setTimeout(remember, 450);
  }, { passive: true });
  addEventListener("pagehide", remember);
  addEventListener("resize", track);

  for (const pre of content.querySelectorAll("pre")) {
    const button = document.createElement("button");
    button.className = "copy";
    button.textContent = "复制";
    const wrap = document.createElement("div");
    wrap.className = "code-wrap";
    pre.replaceWith(wrap);
    wrap.append(button, pre);
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        button.textContent = "已复制";
      } catch {
        getSelection().selectAllChildren(pre);
        button.textContent = "已选中，请手动复制";
      }
      setTimeout(() => button.textContent = "复制", 1800);
    };
  }

  const viewer = document.createElement("dialog");
  viewer.className = "viewer";
  viewer.setAttribute("aria-label", "查看大图");
  viewer.innerHTML = '<div><button>缩小</button><button>适应屏幕</button><button>放大</button><button>关闭</button></div><section><img alt=""></section>';
  document.body.append(viewer);
  const image = viewer.querySelector("img");
  const [less, fit, more, close] = viewer.querySelectorAll("button");
  let zoom = 1;
  function resize(factor) {
    zoom = Math.max(1, Math.min(5, factor));
    image.style.width = zoom === 1 ? "" : Math.round(zoom * viewer.clientWidth) + "px";
    image.style.maxHeight = zoom === 1 ? "" : "none";
    less.disabled = zoom === 1;
    more.disabled = zoom >= 5;
  }
  more.onclick = () => resize(zoom + .5);
  less.onclick = () => resize(zoom - .5);
  fit.onclick = () => resize(1);
  close.onclick = () => viewer.close();
  image.onclick = () => resize(zoom === 1 ? 2 : 1);
  viewer.onclick = event => {
    if (event.target === viewer || event.target === image.parentElement) viewer.close();
  };
  content.addEventListener("click", event => {
    const link = event.target.closest(".original-image");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    image.src = link.href;
    image.alt = link.querySelector("img").alt;
    viewer.showModal();
    resize(1);
  });
})();
