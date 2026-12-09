const controls = document.querySelector(".notes-controls");
const search = controls.querySelector("input");
const filters = [...controls.querySelectorAll("[data-filter]")];
const cards = [...document.querySelectorAll(".note-card")];
const emptyState = document.querySelector(".empty-state");
const status = document.querySelector("#result-count");
let activeTopic = "all";

function updateNotes() {
  const terms = search.value.trim().toLocaleLowerCase().split(/\s+/);
  let visible = 0;
  for (const card of cards) {
    const inTopic = activeTopic === "all" || card.dataset.topic === activeTopic;
    const text = card.textContent.toLocaleLowerCase();
    card.hidden = !inTopic || !terms.every(term => text.includes(term));
    if (!card.hidden) visible += 1;
  }
  emptyState.hidden = visible !== 0;
  status.textContent = `找到 ${visible} 篇笔记`;
}

function chooseTopic(topic) {
  activeTopic = topic;
  for (const button of filters) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === topic));
  }
  updateNotes();
}

search.addEventListener("input", updateNotes);
for (const button of filters) {
  button.addEventListener("click", () => chooseTopic(button.dataset.filter));
}
document.querySelector("#reset-search").addEventListener("click", () => {
  search.value = "";
  chooseTopic("all");
  search.focus();
});
controls.hidden = false;
