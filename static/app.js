"use strict";
const $ = id => document.getElementById(id);
const icons = {
  plus: "M5 12h14M12 5v14", chat: "M21 12a9 9 0 0 1-13.5 7.8L3 21l1.3-4.4A9 9 0 1 1 21 12ZM8 10h8m-8 4h5",
  folder: "M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 10h18",
  chart: "M3 3v16q0 2 2 2h16M8 16v-6m5 6V4m5 12V8",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  right: "m9 6 6 6-6 6", down: "m6 9 6 6 6-6", up: "M12 20V4m-7 7 7-7 7 7", arrow: "M6 18 18 6M7 6h11v11",
  menu: "M3 5h18M3 12h18M3 19h18", layers: "m12 3 10 5-10 5L2 8ZM2 12l10 5 10-5M2 16l10 5 10-5",
  upload: "M12 15V3m-5 5 5-5 5 5M3 14v5q0 2 2 2h14q2 0 2-2v-5",
  sliders: "M3 7h4m4 0h10M3 17h10m4 0h4M7 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0m6 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
  settings: "M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 11v5M12 8h.01",
  x: "M6 6l12 12M18 6 6 18", play: "m6 4 13 8-13 8Z",
  calendar: "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16M8 14h3m-3 3h6",
  bag: "M3 7h18v13H3zM9 7V4h6v3m-12 5q9 5 18 0m-9 1v3",
  monitor: "M3 4h18v13H3zM12 17v3M8 21h8", file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4",
  spark: "M10 5q1 8 8 9-7 1-8 8-1-7-8-8 7-1 8-9ZM19 2v6m-3-3h6"
};
function icon(name) {
  return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + icons[name] + '"/></svg>';
}
document.querySelectorAll("[data-icon]").forEach(el => el.outerHTML = icon(el.dataset.icon));

// 资料、文件名和回答都作为纯文本显示，不能执行其中的 HTML。
function esc(value) {
  const node = document.createElement("span");
  node.textContent = value;
  return node.innerHTML;
}
const spaces = {demo: "示例知识库", mine: "我的知识库"};
let page = "chat", space = "demo", files = [], busy = false, active = null;
let recent = [], timer;
const samples = [
  ["calendar", "入职满一年能休几天年假？"],
  ["bag", "出差回来多久内可以报销？"],
  ["monitor", "办公电脑坏了找谁修？"]
];
function notify(text) {
  clearTimeout(timer);
  $("notice").textContent = text;
  $("notice").hidden = false;
  timer = setTimeout(() => $("notice").hidden = true, 4700);
}
function dialog(title, html) {
  $("dialogTitle").textContent = title;
  $("body").innerHTML = html;
  $("dialog").showModal();
  $("dialog").scrollTop = 0;
}
async function api(path, body) {
  const options = {headers: {"X-Zhiye": "local"}};
  if (body !== undefined) {
    options.method = "POST";
    if (body instanceof FormData) options.body = body;
    else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
  }
  const response = await fetch("/api/" + path, options);
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "请求失败，请检查输入。");
  return data;
}
async function run(task) {
  if (busy) return notify("正在处理，请稍候。");
  busy = true;
  const controls = document.querySelectorAll("select, #send, #new, #upload, #drop, #run, #question");
  controls.forEach(el => el.disabled = true);
  try { await task(); }
  catch (err) { notify(err.message); }
  finally {
    controls.forEach(el => el.disabled = false);
    busy = false;
  }
}
async function checkModel(show = false) {
  try {
    const s = await api("status");
    const ok = s.online && !s.missing.length;
    document.querySelector(".light").classList.toggle("ready", ok);
    $("modelState").textContent = ok ? "本地模型已就绪" : s.online ? "待下载模型" : "请启动 Ollama";
    if (show) dialog("本地模型", "<p>聊天模型　" + esc(s.chat) + "</p><p>向量模型　" + esc(s.embedding) +
      "</p><p>" + (ok ? "两个模型均已安装。首次加载可能需要一些时间。" :
        !s.online ? "请先从开始菜单打开 Ollama。" : "请在终端逐行运行以下命令。") + "</p>" +
      (s.online ? s.missing : []).map(m => "<p><code>ollama pull " + esc(m) + "</code></p>").join("") +
      "<p>对话仅保留在当前网页内，刷新后清空。已上传的文档片段和向量会保留在本机。</p>");
  } catch { $("modelState").textContent = "请检查本地服务"; }
}
function menu(show) {
  document.body.classList.toggle("open", show);
  $("shade").hidden = !show;
}
function navigate(next) {
  menu(false);
  page = next;
  document.querySelectorAll("section").forEach(el => el.hidden = el.id !== page);
  document.querySelectorAll("nav button").forEach(el => {
    el.classList.toggle("active", el.dataset.page === page);
    if (el.dataset.page === page) $("title").textContent = el.textContent;
  });
  document.querySelector(".space").hidden = page === "eval";
  $("upload").hidden = page === "eval";
  if (page === "chat") scrollChat();
}
async function refresh() {
  const selected = space;
  const rows = await api("files?space=" + selected);
  if (selected !== space) return;
  files = rows;
  const demo = space === "demo";
  const count = files.reduce((sum, item) => sum + item.count, 0);
  $("fileCount").textContent = files.length + " 份文档";
  $("intro").textContent = demo ? "从星桥公司的示例制度中查找答案，查看每条回答的出处。" :
    files.length ? "根据你上传的资料回答，回答下方会显示引用原文和位置。" : "先上传 PDF 或 Word，再试着问一个文档里的问题。";
  $("description").textContent = demo ? "以下是虚构的星桥公司制度。上传文件后将切换到独立的「我的知识库」。" :
    "文档片段和向量保存在本机。请使用可信、已脱敏的文件。";
  $("docTotal").textContent = spaces[space] + "  ·  " + files.length + " 份文档  /  " + count + " 个片段";
  $("documents").innerHTML = files.map((file, i) =>
    '<div class="file"><button data-view="' + i + '">' + icon("file") + '<span class="truncate">' + esc(file.source) +
    '</span></button><small>' + file.count + ' 个片段</small>' + (demo ? icon("right") :
      '<button class="remove" data-remove="' + i + '">移除</button>') + '</div>').join("") || "<p>还没有文件，上传后就可以在这里查看原文。</p>";
  $("suggestions").innerHTML = demo ? samples.map(([symbol, q], i) =>
    '<button class="suggestion" data-example="' + i + '"><span>' + icon(symbol) + icon("arrow") + '</span>' + q + '</button>').join("") : "";
}
function scrollChat() {
  $("messages").scrollTop = $("messages").scrollHeight;
}
function passage(p) {
  return '<div class="source"><strong>[' + p.id + '] ' + esc(p.source) + ' · ' + esc(p.location) +
    '</strong><p>' + esc(p.text) + '</p></div>';
}
function render(pending) {
  const turns = active?.turns || [];
  const started = !!(turns.length || pending);
  $("chat").classList.toggle("started", started);
  $("welcome").hidden = $("suggestions").hidden = started;
  $("messages").hidden = !started;
  const label = '<div class="chatTitle">' + icon("spark") + '知页</div>';
  $("messages").innerHTML = turns.map(t =>
    '<div class="bubble">' + esc(t.question) + '</div><div class="reply">' + label +
    '<p class="answer">' + esc(t.answer) + '</p>' + t.passages.filter(p => p.cited).map(passage).join("") +
    '<details><summary>查看检索过程 · ' + t.passages.length + ' 个候选片段</summary><p>实际检索问题　' +
    esc(t.query) + '</p>' + t.passages.map(passage).join("") + '</details></div>').join("") +
    (pending ? '<div class="bubble">' + esc(pending) + '</div>' + label +
      '<p>正在检索原文并整理回答，首次加载模型可能较慢…</p>' : "");
  $("recent").innerHTML = recent.map((c, i) =>
    '<button class="' + (c === active ? "chosen" : "") + '" data-recent="' + i + '">' + icon("chat") +
    '<span>' + esc(c.turns[0].question) + '</span></button>').join("") || "<p>暂无对话记录</p>";
  scrollChat();
}
function resetChat() {
  active = null;
  $("question").value = "";
  render();
}
async function send(text) {
  if (!text.trim()) return $("question").focus();
  if (!files.length) { notify("请先上传文档。"); return navigate("docs"); }
  await run(async () => {
    const question = text.trim();
    const history = (active?.turns || []).slice(-3).map(({question, answer}) => ({question, answer}));
    $("question").value = "";
    render(question);
    try {
      const data = await api("ask", {space, question, k: Number($("topk").value), history});
      if (!active) {
        active = {space, turns: []};
        recent.unshift(active);
        recent = recent.slice(0, 20);
      }
      active.turns.push({question, ...data});
    } catch (err) {
      $("question").value = question;
      throw err;
    } finally { render(); }
  });
  $("question").focus();
}
async function upload(list) {
  if (!list.length) return;
  await run(async () => {
    const errors = [];
    let added = 0;
    for (const file of list) {
      const form = new FormData();
      form.append("file", file);
      notify("正在切分并索引 " + file.name + " …");
      try {
        if (file.size > 10 * 1024 * 1024) throw Error("文件超过 10 MB。");
        await api("upload", form);
        added++;
      } catch (err) { errors.push(file.name + " · " + err.message); }
    }
    $("file").value = "";
    if (added) {
      $("space").value = space = "mine";
      resetChat();
      await refresh();
      navigate("docs");
    }
    notify("已添加 " + added + " 份文档。");
    if (errors.length) dialog("未上传的文件", errors.map(e => "<p>" + esc(e) + "</p>").join(""));
  });
}
function evaluate() {
  run(async () => {
    $("result").textContent = "正在检索 6 道题的原文…";
    try {
      const r = await api("evaluate?k=" + $("evalK").value, {});
      $("result").innerHTML = '<div class="stats"><div>命中率 Hit@' + r.k + '<b>' +
        (100 * r.hit_rate).toFixed(1) + '%</b><small>命中 ' + r.hits + ' / ' + r.total +
        ' 题</small></div><div>平均倒数排名 MRR@' + r.k + '<b>' + r.mrr.toFixed(3) +
        '</b><small>越接近 1 越好</small></div></div>' +
        r.rows.map(d => '<div class="row"><div><p>' + esc(d.question) + '</p><small>目标原文　' +
          esc(d.source) + ' · 第 ' + d.chunk + ' 条</small></div><span>' +
          (d.rank ? '第 ' + d.rank + ' 名' : '未命中') + '</span></div>').join("");
    } catch (err) { $("result").textContent = err.message; }
  });
}

document.querySelectorAll("nav button").forEach(el => el.onclick = () => navigate(el.dataset.page));
$("menu").onclick = () => menu(true);
$("shade").onclick = () => menu(false);
$("new").onclick = () => { resetChat(); navigate("chat"); $("question").focus(); };
$("scope").onclick = () => navigate("docs");
$("status").onclick = () => checkModel(true);
$("close").onclick = () => $("dialog").close();
$("space").onchange = () => run(async () => {
  space = $("space").value;
  resetChat();
  await refresh();
});
$("recent").onclick = e => {
  const btn = e.target.closest("[data-recent]");
  if (btn) run(async () => {
    active = recent[btn.dataset.recent];
    $("space").value = space = active.space;
    $("question").value = "";
    await refresh();
    navigate("chat");
    render();
  });
};
$("suggestions").onclick = e => {
  const btn = e.target.closest("[data-example]");
  if (btn && !busy) send(samples[btn.dataset.example][1]);
};
$("form").onsubmit = e => { e.preventDefault(); send($("question").value); };
$("question").onkeydown = e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
    e.preventDefault();
    $("form").requestSubmit();
  }
};
$("upload").onclick = $("drop").onclick = () => $("file").click();
$("file").onchange = () => upload([...$("file").files]);
$("drop").ondragover = e => { e.preventDefault(); $("drop").classList.add("drag"); };
$("drop").ondragleave = () => $("drop").classList.remove("drag");
$("drop").ondrop = e => {
  e.preventDefault();
  $("drop").classList.remove("drag");
  upload([...e.dataTransfer.files]);
};
$("documents").onclick = e => {
  const view = e.target.closest("[data-view]");
  const remove = e.target.closest("[data-remove]");
  if (view) run(async () => {
    const source = files[view.dataset.view].source;
    const rows = await api("preview", {space, source});
    dialog(source, rows.map(r => '<div class="preview"><b>' + esc(r.location) +
      ' · 片段 ' + r.chunk + '</b><p>' + esc(r.text) + '</p></div>').join(""));
  });
  if (remove) run(async () => {
    const source = files[remove.dataset.remove].source;
    if (!confirm("移除「" + source + "」的索引，并清空本页个人库对话？原文件不受影响。")) return;
    await api("remove", {space, source});
    recent = recent.filter(c => c.space !== "mine");
    resetChat();
    await refresh();
    notify("已从个人知识库移除。");
  });
};
$("run").onclick = evaluate;
$("evalK").onchange = () => $("result").replaceChildren();
$("guide").onclick = () => dialog("用三次提问看懂 RAG",
  "<h3>1　找原文</h3><p>切到示例知识库，问「入职满一年能休几天年假？」。系统把问题转成向量，请 Chroma 找意思相近的制度。Top K 是最多取回的片段数。</p>" +
  "<h3>2　看模型怎么用原文</h3><p>检查回答下的出处。打开「查看检索过程」，对比全部候选和实际引用。LangChain 把检索到的内容填入提示词，再交给本地模型回答。先检索、再生成，这就是 RAG。</p>" +
  "<h3>3　试着追问和质疑</h3><p>追问「那要提前几天申请？」，展开检索过程，看看它如何补出「年假」。再新建对话，问「公司有健身房吗？」。即使找到了相似段落，也未必有答案。</p>" +
  "<h3>下一步</h3><p>在「检索评测」比较 K 为 1 和 3 的成绩。想自己写代码，从项目里的 <code>lessons/01_search.py</code> 开始。</p>");
render();
checkModel();
run(refresh);
