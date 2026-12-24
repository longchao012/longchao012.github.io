(() => {
  const controls = document.querySelector(".notes-controls");
  const search = document.querySelector(".search input");
  const filters = [...controls.querySelectorAll("[data-filter]")];
  const cards = [...document.querySelectorAll(".note-card")].map(card => {
    const title = card.querySelector("h3");
    const summary = card.querySelector("p");
    return { card, title, summary, name: title.textContent, intro: summary.textContent,
      topic: card.querySelector(".tag").textContent };
  });
  const empty = document.querySelector(".empty-state");
  const status = document.querySelector("#result-count");
  const params = new URLSearchParams(location.search);
  let active = filters.find(button => button.dataset.filter === params.get("topic"))?.dataset.filter || "all";
  const showAll = document.querySelector("#all-notes");
  const limit = 8;
  let expanded = history.state?.expanded || false;
  showAll.onclick = () => {
    expanded = true;
    history.replaceState({ expanded }, "");
    render();
    cards[limit].card.querySelector("a").focus({preventScroll:true});
  };
  let index;
  let loading = false;
  let failed = false;

  async function loadIndex() {
    if (index || loading) return;
    loading = true;
    failed = false;
    try {
      const response = await fetch("/assets/search.json", { cache: "no-cache" });
      if (!response.ok) throw Error();
      index = await response.json();
    } catch { failed = true; }
    loading = false;
    render();
  }

  function highlight(element, value, terms) {
    element.replaceChildren();
    const lower = value.toLowerCase();
    let from = 0;
    while (from < value.length) {
      let start = value.length;
      let length = 0;
      for (const term of terms) {
        const found = lower.indexOf(term, from);
        if (found >= 0 && found < start) {
          start = found;
          length = term.length;
        }
      }
      element.append(value.slice(from, start));
      if (!length) break;
      const mark = document.createElement("mark");
      mark.textContent = value.slice(start, start + length);
      element.append(mark);
      from = start + length;
    }
  }

  function render() {
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const preview = !expanded && !terms.length && active === "all" && cards.length > limit;
    showAll.hidden = !preview;
    let count = 0;
    for (const { card, title, summary, name, intro, topic } of cards) {
      const body = index?.[card.dataset.slug] || "";
      const head = [topic, name, intro].join(" ").toLowerCase();
      const full = head + " " + body.toLowerCase();
      card.hidden = (active !== "all" && active !== card.dataset.topic) || !terms.every(t => full.includes(t));
      if (card.hidden) continue;
      count++;
      if (preview && count > limit) { card.hidden = true; continue; }
      const missing = terms.find(term => !head.includes(term));
      let excerpt = intro;
      if (missing) {
        const start = Math.max(0, body.toLowerCase().indexOf(missing) - 26);
        excerpt = (start ? "…" : "") + body.slice(start, start + 74) + "…";
      }
      highlight(title, name, terms);
      highlight(summary, excerpt, terms);
    }
    for (const button of filters) button.setAttribute("aria-pressed", button.dataset.filter === active);
    const waiting = terms.length && loading;
    empty.hidden = count !== 0 || waiting;
    status.textContent = terms.length || active !== "all" ? "找到 " + count + " 篇笔记" : "";
    if (waiting) status.textContent = "正在检索正文…";
    if (terms.length && failed) status.textContent += " · 正文索引暂不可用，当前仅匹配卡片";
  }

  function update() {
    if (search.value.trim()) loadIndex();
    const params = new URLSearchParams(location.search);
    if (search.value) params.set("search", search.value);
    else params.delete("search");
    if (active !== "all") params.set("topic", active);
    else params.delete("topic");
    const query = params.toString();
    history.replaceState({ expanded }, "", "/" + (query ? "?" + query : "") + "#notes");
    render();
  }
  function focusSearch() {
    document.querySelector("#notes").scrollIntoView();
    search.focus({ preventScroll: true });
    search.select();
  }
  search.addEventListener("focus", loadIndex);
  search.addEventListener("input", update);
  filters.forEach(button => button.onclick = () => {
    active = button.dataset.filter;
    update();
  });
  document.querySelector("#reset-search").onclick = () => {
    search.value = "";
    active = "all";
    update();
    focusSearch();
  };
  document.addEventListener("keydown", event => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      focusSearch();
    }
  });
  document.querySelector(".search-link").addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    focusSearch();
  });
  if (!/Mac|iPhone|iPad/.test(navigator.platform)) document.querySelector(".search kbd").textContent = "Ctrl K";
  controls.hidden = false;
  search.value = params.get("search") || "";
  if (params.has("search")) {
    loadIndex();
    focusSearch();
  }
  render();
  addEventListener("pageshow", render);
})();
