import { cases } from "./simulator-cases.js";

const STORAGE = "longchao-communication-v1";
const RUBRIC = [
  ["问题定义", "追到实际卡点"],
  ["量化指标", "明确样本和指标"],
  ["范围收敛", "划清首期边界"],
  ["利益相关方", "找到确认与验收人"],
];
const $ = selector => document.querySelector(selector);
const transcript = $("#transcript");
const choices = $("#choices");
const scenario = $("#scenario");
let canSave = true;
let state;

function readState() {
  try {
    const data = JSON.parse(localStorage.getItem(STORAGE)) || {};
    const progress = {};
    for (const entry of cases) {
      const answers = data.progress?.[entry.id];
      progress[entry.id] = Array.isArray(answers) ? answers.slice(0, entry.rounds.length) : [];
      const invalid = progress[entry.id].findIndex(
        (choice, round) => !Number.isInteger(choice) || !entry.rounds[round].options[choice],
      );
      if (invalid !== -1) progress[entry.id].splice(invalid);
    }
    return {active: cases.some(entry => entry.id === data.active) ? data.active : cases[0].id, progress};
  } catch {
    return {active: cases[0].id, progress: Object.fromEntries(cases.map(entry => [entry.id, []]))};
  }
}

function save() {
  try {
    localStorage.setItem(STORAGE, JSON.stringify(state));
  } catch {
    if (canSave) $("#sim-privacy").textContent = "练习场景为虚构案例。当前浏览器无法保存进度。";
    canSave = false;
  }
}

function node(tag, value, className) {
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  return element;
}

function message(role, text, type) {
  const item = node("div", "", `sim-message ${type}`);
  item.append(node("span", role), node("p", text));
  transcript.append(item);
}

function drawScores(scores) {
  const total = scores.reduce((sum, score) => sum + score, 0);
  $("#total-score").textContent = total;
  $("#mobile-score").textContent = `${total} / 100`;
  $("#dimensions").replaceChildren(...RUBRIC.map(([name, hint], index) => {
    const score = scores[index];
    const li = node("li", "");
    const label = node("div", "", "sim-dimension-label");
    label.append(node("span", name), node("strong", `${score} / 25`));
    const meter = node("progress", "");
    meter.max = 25;
    meter.value = score;
    meter.setAttribute("aria-label", name);
    li.append(label, meter, node("span", hint, "sim-dimension-hint"));
    return li;
  }));
}

function drawDebrief(scores, remarks) {
  const incomplete = RUBRIC.filter((_, index) => scores[index] < 20).map(([name]) => name);
  $("#debrief-intro").textContent = incomplete.length
    ? `下一次可以优先补问：${incomplete.join("、")}。`
    : "这次对话覆盖了关键环节。可以换一条问法，比较拿到的证据有什么不同。";
  $("#debrief-notes").replaceChildren(...remarks.map((text, index) => {
    const item = node("li", "");
    item.append(node("strong", `第 ${index + 1} 轮`), node("span", text));
    return item;
  }));
}

function render(cause) {
  const entry = cases.find(item => item.id === state.active);
  const answers = state.progress[entry.id];
  const next = entry.rounds[answers.length];
  const scores = RUBRIC.map(() => 0);
  const remarks = [];
  $("#area").textContent = entry.area;
  $("#brief").textContent = entry.brief;
  $("#round").textContent = next
    ? `第 ${answers.length + 1} / ${entry.rounds.length} 轮`
    : `完成 ${entry.rounds.length} 轮`;
  transcript.replaceChildren();
  message(entry.role, entry.opening, "customer");
  answers.forEach((option, index) => {
    const [question, reply, gains, remark] = entry.rounds[index].options[option];
    message("你", question, "self");
    message(entry.role, reply, "customer");
    gains.forEach((gain, metric) => { scores[metric] = Math.min(25, scores[metric] + gain); });
    remarks.push(remark);
  });
  transcript.scrollTop = cause === "answer" ? transcript.scrollHeight : 0;
  drawScores(scores);
  const lastFeedback = remarks.at(-1);
  $("#mobile-feedback").hidden = !lastFeedback;
  $("#mobile-feedback").textContent = lastFeedback || "";
  $("#feedback").replaceChildren(
    node("strong", lastFeedback ? "本轮反馈" : "练习提示"),
    node("p", lastFeedback || "先问一个能让对方讲出具体例子的问题。"),
  );
  $("#play").hidden = !next;
  $("#debrief").hidden = Boolean(next);
  choices.replaceChildren();
  if (next) {
    $("#goal").textContent = next.goal;
    next.options.forEach(([label], index) => {
      const button = node("button", "", "sim-choice");
      button.type = "button";
      button.append(node("span", String(index + 1), "sim-key"), node("span", label));
      button.addEventListener("click", () => answer(index));
      choices.append(button);
    });
  } else {
    drawDebrief(scores, remarks);
  }
  if (cause === "answer") (next ? $("#goal") : $("#debrief-title")).focus({preventScroll: true});
}

function answer(index) {
  const entry = cases.find(item => item.id === state.active);
  const answers = state.progress[entry.id];
  if (!entry.rounds[answers.length]?.options[index]) return;
  answers.push(index);
  save();
  render("answer");
}

state = readState();
for (const entry of cases) {
  const option = node("option", entry.name);
  option.value = entry.id;
  scenario.append(option);
}
scenario.value = state.active;
scenario.addEventListener("change", () => {
  state.active = scenario.value;
  save();
  render();
});
$("#restart").addEventListener("click", () => {
  state.progress[state.active] = [];
  save();
  render();
  $("#goal").focus({preventScroll: true});
});
document.addEventListener("keydown", event => {
  if (event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
      !/^[1-4]$/.test(event.key) || event.target.closest?.("input, select, textarea, [contenteditable]")) return;
  event.preventDefault();
  answer(Number(event.key) - 1);
});
$("#simulator").hidden = false;
render();
