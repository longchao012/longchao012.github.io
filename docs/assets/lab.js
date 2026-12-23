(() => {
  const $ = selector => document.querySelector(selector);
  const demos = {
    agent: {
      title: "本月净销售额为什么下降？",
      description: "模拟一次只读分析。观察数据缺失时，Agent 如何改变报告的结论。",
      setting: "业务数据", options: ["数据齐全", "退货明细超时", "无订单读取权限"],
      reading: ["enterprise-agent-build", "售后工单 Agent 交付复盘"],
      steps(option) {
        const steps = [
          ["拆分任务", "比较本月与上月净销售额，核对订单、退款及业务范围。", "plan · 月度对比 / 异常归因 / 人工复核"],
          ["校验权限", option === 2 ? "当前角色没有订单读取权限，停止查询。" : "仅允许查询所属区域的汇总数字。", "scope · orders:read " + (option === 2 ? "拒绝" : "通过")],
        ];
        if (option === 2) return steps.concat([["转交处理", "请数据负责人确认授权范围。没有读取订单，也没有生成报告。", "status · 等待授权"]]);
        steps.push(["读取订单", "上月成交 100 万元，本月成交 96 万元。", "orders.sum · 区域=华东 / 单位=万元 / [100, 96]"]);
        if (option === 1) return steps.concat([
          ["查询退款", "本次查询和一次重试均超时，退款金额未知。", "refunds.sum · timeout × 2"],
          ["标记缺口", "成交额减少 4 万元。缺少退款数据，暂缓净销售额归因，交由业务方核实。", "report · 草稿 / 缺少退款明细"]
        ]);
        return steps.concat([
          ["核对退款", "退款从 2 万元升至 8 万元，其中同一批次退货新增 6 万元。", "refunds.sum · [2, 8] / 批次 A17"],
          ["交叉验证", "净销售额从 98 万元降至 88 万元。成交额减少 4 万元，退款增加 6 万元。", "check · (100 − 2) − (96 − 8) = 10"],
          ["生成草稿", "退款增加占净销售额降幅的 60%。建议核对 A17 批次的退货原因，待负责人确认后再发送。", "report · 等待人工复核"]
        ]);
      }
    },
    rag: {
      title: "同一个问题，为什么找到了旧规定？",
      description: "问题为“出差打车费报销需要什么材料？” 用预设片段和示例相似度，比较版本过滤与重排前后的引用。",
      setting: "检索策略", options: ["仅按相似度", "版本过滤 + 重排"],
      reading: ["rag-project-retrospective", "企业知识库项目复盘"],
      steps(option) {
        const docs = [
          { id: "A", text: "差旅旧规 · 仅需发票", score: .95, valid: false, relevant: .98 },
          { id: "B", text: "市内加班打车 · 提交审批单", score: .91, valid: true, relevant: .34 },
          { id: "C", text: "现行差旅规定 · 发票及行程单", score: .87, valid: true, relevant: .97 }
        ];
        const candidates = docs.filter(d => !option || d.valid).sort((a,b) => b.score - a.score);
        const ranked = [...candidates].sort((a,b) => option ? b.relevant - a.relevant : b.score - a.score);
        const best = ranked[0];
        return [
          ["文档切片", "按制度条款切分，并附上版本和适用范围。", docs.map(d => d.id + " · " + d.text).join("\n")],
          ["编码查询", "将“出差、打车费、报销材料”编码为检索向量。这里直接使用示例得分。", "query · 出差打车费报销需要什么材料？"],
          ["召回片段", option ? "先排除已失效的 A，再按相似度排列。" : "旧规措辞最接近问题，排在第一位。", candidates.map(d => d.id + "  " + d.score).join("   ")],
          ["选择证据", option ? "按出差场景重排，剔除市内加班场景的干扰。" : "直接取相似度最高的一条。", option ? ranked.map(d => d.id + "  " + d.relevant).join("   ") : "Top 1 · " + best.id],
          ["生成与核验", option ? "出差打车费需要发票及行程单。引用与当前制度相符。" : "回答为“仅需发票”。引用来自已失效的旧规，试试切换检索策略。", "引用 " + best.id + " · " + best.text]
        ];
      }
    },
    rpa: {
      title: "一笔流水，什么时候可以自动匹配？",
      description: "模拟财务对账。切换流水状态，比较自动核对、转人工与重复处理的分支。",
      setting: "流水状态", options: ["金额一致", "金额有差异", "重复导入"],
      reading: ["rpa-finance", "财务自动化实践"],
      steps(option) {
        const steps = [
          ["读取流水", "统一币种和金额精度，保留来源流水号。", "银行流水 B028 · CNY " + (option === 1 ? "1280.00" : "1200.00")],
          ["去重检查", option === 2 ? "本批次已处理过该流水。" : "未发现同一账户的重复流水。", "账户 A / 流水 B028 · " + (option === 2 ? "已存在" : "首次导入")]
        ];
        if (option === 2) return steps.concat([["跳过重复记录", "沿用上次核对结果，留下本次导入记录。", "新增 0 笔 · 跳过 1 笔"]]);
        return steps.concat([
          ["匹配应收", "按交易方与业务单号匹配到唯一候选单据。", "单据 INV-42 · CNY 1200.00"],
          ["核对差额", option ? "实收多出 80 元，不能自动确认。" : "金额、币种和单号一致。", "差额 · " + (option ? "8000 分" : "0 分")],
          [option ? "转交复核" : "写入匹配结果", option ? "生成差异单，附流水和应收凭证，等待财务核对。" : "记录匹配关系与来源，保留后续审批。", option ? "待复核 1 笔" : "已匹配 1 笔"]
        ]);
      }
    }
  };

  let steps = [];
  let position = 0;
  let timer;
  const run = $("#run");
  const step = $("#step");
  const setting = $("#setting");
  function pause() {
    clearTimeout(timer);
    timer = null;
    run.textContent = position === steps.length ? "重新演示" : position ? "继续演示" : "开始演示";
  }
  function reset() {
    position = 0;
    steps = demos[current].steps(setting.selectedIndex);
    pause();
    step.disabled = false;
    const intro = document.createElement("article");
    const prompt = document.createElement("strong");
    prompt.textContent = "模拟输入";
    const scenario = document.createElement("p");
    scenario.textContent = {
      agent: "请对比华东区本月和上月的净销售额，找出主要原因，生成一份待审核的分析报告。",
      rag: "出差打车费报销需要什么材料？请附上当前有效的制度依据。",
      rpa: "请核对账户 A 的银行流水 B028 与应收单 INV-42，标记需要人工确认的差异。"
    }[current];
    const config = document.createElement("code");
    config.textContent = demos[current].setting + " · " + setting.selectedOptions[0].textContent;
    intro.append(prompt, scenario, config);
    $("#events").replaceChildren(intro);
    $("#counter").textContent = "0 / " + steps.length;
    $("#timeline").replaceChildren(...steps.map(([name]) => {
      const li = document.createElement("li");
      li.textContent = name;
      return li;
    }));
  }
  function advance() {
    if (position === steps.length) return;
    const [name, result, data] = steps[position];
    if (position === 0) $("#events").replaceChildren();
    const item = document.createElement("article");
    const heading = document.createElement("strong");
    heading.textContent = name;
    const text = document.createElement("p");
    text.textContent = result;
    const value = document.createElement("code");
    value.textContent = data;
    item.append(heading, text, value);
    $("#events").prepend(item);
    $("#timeline").children[position].classList.add("done");
    position++;
    $("#counter").textContent = position + " / " + steps.length;
    if (position === steps.length) {
      step.disabled = true;
      pause();
    } else if (timer) timer = setTimeout(advance, 1900);
  }
  run.onclick = () => {
    if (timer) return pause();
    if (position === steps.length) reset();
    run.textContent = "暂停";
    timer = setTimeout(advance, 120);
  };
  step.onclick = () => { pause(); advance(); pause(); };
  $("#reset").onclick = setting.onchange = reset;

  const modules = [
    ["保存采购需求、附件和报告版本。", "接收采购分析申请，提交任务 ID。", "团队成员按项目权限查看草稿，发布需确认。"],
    ["校验操作者权限、拆解任务并记录执行状态。", "向沙箱派发任务 ID、短期授权和查询范围。", "重试时更新执行代次，拒绝旧实例回写。"],
    ["在隔离环境中执行分析工具。", "用受限授权向代理请求本季度采购汇总。", "失败时销毁运行环境，由控制面决定是否重试。"],
    ["核对目标服务、动作和数据范围。", "代为附上服务凭据，向业务接口发出只读请求。", "越权访问立即拒绝，密钥不会进入模型上下文。"],
    ["执行查询并保留审计记录。", "汇总按原路返回，控制面把结果归档到工作区。", "只返回获批的汇总字段，查询失败时保留错误状态。"]
  ];
  const buttons = [...document.querySelectorAll(".diagram button")];
  buttons.forEach((button, i) => button.onclick = () => {
    buttons.forEach(other => other.setAttribute("aria-pressed", other === button));
    $(".arch-info h3").textContent = button.textContent;
    $(".arch-info dl").replaceChildren();
    modules[i].forEach((value, j) => {
      const term = document.createElement("dt");
      term.textContent = ["职责", "数据流", "边界与异常"][j];
      const desc = document.createElement("dd");
      desc.textContent = value;
      $(".arch-info dl").append(term, desc);
    });
  });
  buttons[0].click();

  const choice = $("#choice-form");
  choice.oninput = () => {
    const { logic, api, impact } = Object.fromEntries(new FormData(choice));
    const ui = api === "no";
    const plans = {
      rules: [ui ? "RPA" : "规则工作流", "把判断条件写成可测试的规则，明确重跑时如何去重。"],
      text: ["文档识别 + 工作流", "先提取结构化字段，以样本验证准确率，低置信结果转交人工。"],
      plan: ["受限 Agent", "列出可用工具和结束条件，记录每一步调用与结果。"]
    };
    const [plan, why] = plans[logic];
    const result = choice.nextElementSibling;
    result.querySelector("h3").textContent = plan + (ui && logic !== "rules" ? " + RPA" : "");
    result.querySelector("p").textContent = why + (ui ? "用 RPA 操作界面，验证窗口状态和操作回执。" : "走授权接口，按业务单号核对结果。");
    result.lastElementChild.textContent = impact === "high" ? "先生成待办，由授权人员复核后执行，保留审批与回执。" : "先用只读样本验证覆盖率、耗时和异常处理。";
  };
  choice.oninput();
  const cost = $("#cost-form");
  const money = new Intl.NumberFormat("zh-CN", { style: "currency", currency: "CNY", maximumFractionDigits: 4 });
  cost.oninput = () => {
    const values = new FormData(cost);
    const count = Number(values.get("requests"));
    const input = count * values.get("input") * values.get("inPrice") / 1e6;
    const output = count * values.get("output") * values.get("outPrice") / 1e6;
    const result = cost.nextElementSibling;
    const valid = cost.checkValidity() && Number.isFinite((input + output) * 30);
    result.querySelector("h3").textContent = valid ? "30 天合计 " + money.format((input + output) * 30) : "请填写有效的非负数，用量须为整数";
    result.querySelector("p").textContent = valid ? "每天 " + money.format(input + output) + "，其中输入 " + money.format(input) + "，输出 " + money.format(output) : "";
    result.lastElementChild.textContent = valid ? "每日费用 = 日请求量 ×（输入量 × 输入单价 + 输出量 × 输出单价）÷ 1,000,000" : "";
  };
  cost.oninput();
  for (const form of [cost, choice]) form.onsubmit = event => event.preventDefault();
  let current;
  function show() {
    pause();
    const tabs = [...document.querySelectorAll('.lab-tabs a[href^="#"]')];
    current = tabs.find(tab => tab.hash === location.hash)?.hash.slice(1) || "agent";
    for (const tab of tabs) {
      if (tab.hash === "#" + current) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    }
    const demo = demos[current];
    for (const panel of document.querySelectorAll(".lab-panel")) panel.hidden = panel.id !== (demo ? "trace" : current + "-panel");
    if (!demo) return;
    $("#trace-title").textContent = demo.title;
    $("#trace-desc").textContent = demo.description;
    $("#setting-label").textContent = demo.setting;
    setting.replaceChildren(...demo.options.map(name => new Option(name)));
    $("#further").href = "/notes/" + demo.reading[0] + "/";
    $("#further").textContent = "阅读" + demo.reading[1] + " →";
    reset();
  }
  addEventListener("hashchange", show);
  show();
})();
