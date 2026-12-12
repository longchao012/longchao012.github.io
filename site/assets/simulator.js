import { cases } from "./simulator-cases.js?v=3";

const STORAGE = "longchao-communication-v1";
const REPLY_DELAY = 760;
const REVIEW_DELAY = 1000;
const RUBRIC = [
  ["问题定义", "追到实际卡点"],
  ["量化指标", "明确样本和指标"],
  ["范围收敛", "划清首期边界"],
  ["利益相关方", "找到确认与验收人"],
];
const $ = selector => document.querySelector(selector);
const caseFor = id => cases.find(entry => entry.id === id);

function validAnswers(entry, answers) {
  const valid = [];
  if (Array.isArray(answers)) {
    for (const index of answers) {
      if (!Number.isInteger(index) || !entry.rounds[valid.length]?.options[index]) break;
      valid.push(index);
    }
  }
  return valid;
}

function readState() {
  let data;
  try {
    data = JSON.parse(localStorage.getItem(STORAGE));
  } catch {
    // An unavailable or unreadable store starts a fresh browser session.
  }
  return {
    active: caseFor(data?.active)?.id ?? cases[0].id,
    progress: Object.fromEntries(cases.map(entry => [entry.id, validAnswers(entry, data?.progress?.[entry.id])])),
  };
}

function node(tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

function reviewURL(entry, answers) {
  // A result can be reopened after a reload without requiring browser storage.
  return `/simulator/review/#${entry.id}/${answers.join("")}`;
}

function message(transcript, entry, kind, text) {
  const self = kind === "self";
  const item = node("div", "", `sim-message ${kind}`);
  const avatar = node("span", self ? "我" : "业", "message-avatar");
  avatar.setAttribute("aria-hidden", "true");
  const body = node("div", "", "message-body");
  const label = node("span", self ? "我 · FDE" : `业务方 · ${entry.role}`, "message-label");
  const bubble = node("p", text, "message-bubble");
  if (kind === "typing") {
    const dots = node("span", "", "typing-dots");
    dots.setAttribute("aria-hidden", "true");
    for (let tick = 0; tick < 3; tick += 1) dots.append(node("i", ""));
    bubble.append(dots);
  }
  body.append(label, bubble);
  item.append(avatar, body);
  transcript.append(item);
  return item;
}

function startChat() {
  const state = readState();
  const transcript = $("#transcript");
  const choices = $("#choices");
  const scenario = $("#scenario");
  const play = $("#play");
  const complete = $("#chat-complete");
  const status = $("#completion-status");
  const review = $("#view-review");
  let pending = null;

  function save() {
    try {
      localStorage.setItem(STORAGE, JSON.stringify(state));
    } catch {
      $("#sim-privacy").textContent = "场景根据常见业务问题模拟。当前浏览器无法保存进度。";
    }
  }

  function cancelPending() {
    clearTimeout(pending);
    pending = null;
  }

  function scrollChat() {
    transcript.scrollTop = transcript.scrollHeight;
  }

  function actions(entry, answers, preparingReview = false) {
    const next = entry.rounds[answers.length];
    $("#round").textContent = next
      ? `第 ${answers.length + 1} / ${entry.rounds.length} 轮`
      : `已完成 ${entry.rounds.length} 轮`;
    play.hidden = !next;
    play.removeAttribute("aria-busy");
    complete.hidden = Boolean(next);
    status.textContent = next ? "" : preparingReview ? "正在整理本次沟通复盘…" : "对话已完成，可以查看本次总评。";
    review.hidden = preparingReview;
    review.href = reviewURL(entry, answers);
    choices.replaceChildren();
    if (!next) return;
    $("#goal").textContent = next.goal;
    next.options.forEach(([question], index) => {
      const button = node("button", "", "sim-choice");
      button.type = "button";
      button.append(node("span", String(index + 1), "sim-key"), node("span", question));
      button.addEventListener("click", () => answer(index));
      choices.append(button);
    });
  }

  function renderSession() {
    cancelPending();
    const entry = caseFor(state.active);
    const answers = state.progress[entry.id];
    $("#area").textContent = entry.area;
    $("#brief").textContent = entry.brief;
    $("#chat-participants").textContent = `${entry.role} · FDE`;
    transcript.replaceChildren();
    message(transcript, entry, "customer", entry.opening);
    answers.forEach((option, index) => {
      const [question, reply] = entry.rounds[index].options[option];
      message(transcript, entry, "self", question);
      message(transcript, entry, "customer", reply);
    });
    actions(entry, answers);
    scrollChat();
  }

  function answer(index) {
    if (pending !== null) return;
    const entry = caseFor(state.active);
    const answers = state.progress[entry.id];
    const choice = entry.rounds[answers.length]?.options[index];
    if (!choice) return;
    const [question, reply] = choice;
    [...choices.children].forEach((button, key) => {
      button.disabled = true;
      button.classList.toggle("is-picked", key === index);
    });
    play.setAttribute("aria-busy", "true");
    message(transcript, entry, "self", question);
    const thinking = message(transcript, entry, "typing", "正在思考…");
    scrollChat();

    pending = setTimeout(() => {
      pending = null;
      thinking.remove();
      message(transcript, entry, "customer", reply);
      answers.push(index);
      save();
      const finished = answers.length === entry.rounds.length;
      actions(entry, answers, finished);
      scrollChat();
      if (finished) {
        pending = setTimeout(() => {
          pending = null;
          actions(entry, answers);
          location.assign(reviewURL(entry, answers));
        }, REVIEW_DELAY);
      } else {
        $("#goal").focus({ preventScroll: true });
      }
    }, REPLY_DELAY);
  }

  const replay = caseFor(new URLSearchParams(location.search).get("replay"));
  if (replay) {
    state.active = replay.id;
    state.progress[replay.id] = [];
    history.replaceState(null, "", location.pathname);
    save();
  }
  for (const entry of cases) {
    const option = node("option", entry.name);
    option.value = entry.id;
    scenario.append(option);
  }
  scenario.value = state.active;
  scenario.addEventListener("change", () => {
    state.active = scenario.value;
    save();
    renderSession();
  });
  $("#restart").addEventListener("click", () => {
    state.progress[state.active] = [];
    save();
    renderSession();
    $("#goal").focus({ preventScroll: true });
  });
  document.addEventListener("keydown", event => {
    if (event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        !/^[1-4]$/.test(event.key) || event.target.closest?.("input, select, textarea, [contenteditable]")) return;
    event.preventDefault();
    answer(Number(event.key) - 1);
  });
  $("#simulator").hidden = false;
  renderSession();
}

function drawScores(scores) {
  $("#total-score").textContent = scores.reduce((sum, score) => sum + score, 0);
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

function drawReview(entry, answers) {
  const scores = RUBRIC.map(() => 0);
  const rounds = answers.map((choice, index) => {
    const [question, reply, gains, remark] = entry.rounds[index].options[choice];
    gains.forEach((gain, metric) => { scores[metric] = Math.min(25, scores[metric] + gain); });
    const round = node("article", "", "review-round");
    const heading = node("header", "", "review-round-header");
    heading.append(node("span", `第 ${index + 1} 轮`, "review-round-badge"),
      node("h3", entry.rounds[index].goal));

    const exchange = node("dl", "", "review-exchange");
    const own = node("div", "", "review-voice self");
    own.append(node("dt", "我的提问"), node("dd", question));
    const customer = node("div", "", "review-voice customer");
    customer.append(node("dt", `业务方回应 · ${entry.role}`), node("dd", reply));
    exchange.append(own, customer);

    const feedback = node("div", "", "review-round-feedback");
    feedback.append(node("h4", "本轮点评"), node("p", remark));
    round.append(heading, exchange, feedback);
    return round;
  });
  const covered = [];
  const gaps = [];
  scores.forEach((score, index) => (score >= 20 ? covered : gaps).push(index));
  gaps.sort((a, b) => scores[a] - scores[b]);
  const name = index => RUBRIC[index][0];
  if (!gaps.length) {
    $("#review-summary").textContent = entry.conclusion;
  } else {
    const opening = covered.length
      ? `这次沟通已问清${covered.map(name).join("、")}。`
      : "这次沟通还没有把业务方的诉求变成可验收的任务。";
    $("#review-summary").textContent = `${opening}先补问${name(gaps[0])}，再和业务方确认首期要交付什么、怎么验收。`;
  }
  const next = gaps.length ? gaps.map(index => [name(index), entry.followUps[index]]) : [
    ["确认共识", "把今天确认的问题、样本、试点范围和验收人写成一页纪要，再请业务方确认。"],
  ];
  $("#review-next").replaceChildren(...next.map(([label, question]) => {
    const li = node("li", "");
    li.append(node("strong", label), node("p", question));
    return li;
  }));
  drawScores(scores);
  $("#review-rounds").replaceChildren(...rounds);
  $("#review-scene").textContent = `${entry.name} · ${answers.length} 轮对话已完成`;
  $("#retry-case").href = `/simulator/?replay=${entry.id}`;
  const companion = document.querySelector(".review-actions .text-link");
  const readings = {
    reconciliation: ["rpa-finance", "阅读财务自动化实践"],
    knowledge: ["rag-project-retrospective", "阅读知识库项目复盘"],
    legacy: ["legacy-systems", "阅读旧系统梳理笔记"],
    reports: ["requirements-delivery", "阅读需求交付笔记"]
  };
  if (readings[entry.id]) {
    const [slug, title] = readings[entry.id];
    companion.href = "/notes/" + slug + "/";
    companion.textContent = title;
  }
  $("#review").hidden = false;
}

function startReview() {
  const state = readState();
  const route = location.hash.slice(1).split("/");
  const entry = location.hash ? caseFor(route[0]) : caseFor(state.active);
  const encoded = route[1] || "";
  const answers = entry && (location.hash
    ? validAnswers(entry, /^\d+$/.test(encoded) ? Array.from(encoded, Number) : [])
    : state.progress[entry.id]);
  if (!entry || answers.length !== entry.rounds.length ||
      (location.hash && (route.length !== 2 || encoded.length !== entry.rounds.length))) {
    $("#review-empty").hidden = false;
    return;
  }
  drawReview(entry, answers);
}

if ($("#simulator")) startChat();
else startReview();
