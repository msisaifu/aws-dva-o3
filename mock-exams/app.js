(() => {
  const KEY = "dva-mock-exam";
  const MS_PER_QUESTION = 2 * 60 * 1000; // The real exam allows 130 minutes for 65 questions.
  const TARGET = 75;
  const SEEN = "dva-mock-exam-seen";
  const SIZES = [5, 10, 15, 20, 30, 40, 50, 65];
  const data = window.EXAM_DATA;
  const app = document.getElementById("app");
  const timer = document.getElementById("timer");
  let state = null;
  let exam = null;
  let confirming = false;
  let view = home;

  // Interface text in the selected language. Questions stay in English, like the real exam.
  const t = (en, bn) => (document.documentElement.lang === "bn" ? bn : en);

  // Text is always inserted as text nodes, so question content can't inject HTML.
  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else if (key in node) node[key] = value;
      else node.setAttribute(key, value);
    }
    node.append(...children.filter((child) => child !== null));
    return node;
  }

  const inline = (text) =>
    text.split(/`([^`]+)`/).map((part, i) => (i % 2 ? el("code", {}, part) : part));

  function rich(text) {
    return text.split(/^```\w*\n([\s\S]*?)^```[ \t]*$/m).flatMap((part, i) =>
      i % 2
        ? [el("pre", {}, el("code", {}, part.trimEnd()))]
        : part.trim().split(/\n\s*\n/).filter(Boolean).map((p) => (p.startsWith("|") ? table(p) : el("p", {}, ...inline(p)))));
  }

  function table(text) {
    const rows = text.split("\n").map((line) => line.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim()));
    const row = (tag, cells) => el("tr", {}, ...cells.map((cell) => el(tag, {}, ...inline(cell))));
    return el("div", { className: "scroll" }, el("table", {},
      el("thead", {}, row("th", rows[0])),
      el("tbody", {}, ...rows.slice(2).map((cells) => row("td", cells)))));
  }

  function shuffle(items) {
    const result = [...items];
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }

  // How often each question of a set has been in an exam, so that a new draw starts with fresh ones.
  function seenCounts() {
    try { return JSON.parse(localStorage.getItem(SEEN)) || {}; } catch { return {}; }
  }

  // Draw `count` questions. A day's set keeps its balance between that day and earlier days.
  function draw(set, count) {
    const seen = seenCounts()[set.id] || {};
    const all = set.questions.map((_, i) => i);
    const take = (items, n) => shuffle(items).sort((a, b) => (seen[a] || 0) - (seen[b] || 0)).slice(0, n);
    const today = all.filter((i) => set.day && set.questions[i].day === set.day);
    const earlier = all.filter((i) => !today.includes(i));
    const fromToday = Math.round((count * today.length) / all.length);
    return shuffle([...take(today, fromToday), ...take(earlier, count - fromToday)]);
  }

  function markSeen(set, picks) {
    const counts = seenCounts();
    const seen = (counts[set.id] ||= {});
    for (const i of picks) seen[i] = (seen[i] || 0) + 1;
    try { localStorage.setItem(SEEN, JSON.stringify(counts)); } catch { /* Fresh draws are optional. */ }
  }

  // The fingerprint stops a saved attempt being resumed after its set was edited.
  const fingerprint = (set) => JSON.stringify(set.questions, (key, value) => (key === "explanation_bn" ? undefined : value)).length + ":" + set.questions.length;
  const picked = (i) => state.answers[i] || [];
  const isCorrect = (q, i) => [...picked(i)].sort().join() === q.answer.join();
  const answeredCount = () => exam.questions.filter((_, i) => picked(i).length).length;

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* Resume is optional. */ }
  }

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY));
      const set = saved && data.exams.find((e) => e.id === saved.examId);
      return set && saved.fingerprint === fingerprint(set) ? saved : null;
    } catch { return null; }
  }

  function show(...nodes) {
    app.replaceChildren(...nodes.filter(Boolean));
  }

  function go(next) {
    confirming = false;
    view = next;
    view();
    window.scrollTo(0, 0);
    app.focus({ preventScroll: true });
  }

  function resume(saved) {
    state = saved;
    const set = data.exams.find((e) => e.id === saved.examId);
    // Attempts saved before the number of questions could be chosen have no `picks`: they used the whole set.
    exam = { ...set, questions: saved.picks ? saved.picks.map((i) => set.questions[i]) : set.questions };
    tick();
    go(state.finished ? results : question);
  }

  function start(examId, mode, count, samePicks) {
    const set = data.exams.find((e) => e.id === examId);
    const picks = samePicks || draw(set, count);
    markSeen(set, picks);
    resume({
      examId,
      mode,
      picks,
      fingerprint: fingerprint(set),
      order: picks.map((i) => shuffle(set.questions[i].options.map((o) => o.id))),
      answers: {}, flags: {}, checked: {}, current: 0, finished: false,
      endsAt: mode === "exam" ? Date.now() + picks.length * MS_PER_QUESTION : null,
    });
    save();
  }

  function home() {
    state = exam = null;
    tick();
    const saved = load();
    const linked = location.hash.slice(1); // index.html#day-05 opens the exam for day 5.
    const chosen = data.exams.some((e) => e.id === linked) ? linked : data.selected;
    const group = (label, sets) => sets.length ? [el("optgroup", { label }, ...sets.map((e) =>
      el("option", { value: e.id, selected: e.id === chosen }, e.title)))] : [];
    const setSelect = el("select", { onchange: sizes },
      ...group(t("By day", "দিন অনুযায়ী"), data.exams.filter((e) => e.day)),
      ...group(t("Mixed", "মিশ্র"), data.exams.filter((e) => !e.day)));
    const countSelect = el("select", { onchange: about });
    const note = el("p", { className: "muted" });
    const picked = () => data.exams.find((e) => e.id === setSelect.value);
    function sizes() {
      const total = picked().questions.length;
      const wanted = Math.min(Number(countSelect.value) || total, total);
      countSelect.replaceChildren(...[...SIZES.filter((n) => n < total), total].map((n) =>
        el("option", { value: n, selected: n === wanted }, n === total ? t(`All ${n} questions`, `সব ${n}টি প্রশ্ন`) : t(`${n} questions`, `${n}টি প্রশ্ন`))));
      about();
    }
    function about() {
      const set = picked();
      const count = Number(countSelect.value);
      const today = set.questions.filter((q) => set.day && q.day === set.day).length;
      const mix = !set.day || set.day === 1 ? ""
        : today ? t(`About ${Math.round((count * today) / set.questions.length)} of them are about day ${set.day}, the rest about earlier days. `, `এর মধ্যে প্রায় ${Math.round((count * today) / set.questions.length)}টি দিন ${set.day}-এর, বাকিগুলো আগের দিনগুলোর। `)
        : t("They cover the days before it. ", "প্রশ্নগুলো আগের দিনগুলো থেকে। ");
      note.textContent = mix + t(`In exam mode you have ${count * 2} minutes.`, `পরীক্ষায় সময় ${count * 2} মিনিট।`);
    }
    sizes();
    const modeSelect = el("select", {},
      el("option", { value: "exam" }, t("Exam: timed, answers at the end", "পরীক্ষা: সময় ধরে, শেষে উত্তর")),
      el("option", { value: "practice" }, t("Practice: untimed, check each answer", "অনুশীলন: সময়সীমা নেই, প্রতিটি উত্তর যাচাই")));
    show(
      el("p", { className: "eyebrow" }, t("DVA-C03 · Mock exam", "DVA-C03 · মক পরীক্ষা")),
      el("h1", {}, t("Choose a mock exam", "একটি মক পরীক্ষা বেছে নিন")),
      saved && el("div", { className: "card row" },
        el("span", {}, saved.finished ? t("Your last attempt is saved.", "আপনার শেষ পরীক্ষাটি সংরক্ষিত আছে।") : t("You have an unfinished attempt. Starting a new one replaces it.", "আপনার একটি অসমাপ্ত পরীক্ষা আছে। নতুন শুরু করলে সেটি মুছে যাবে।")),
        el("button", { onclick: () => resume(saved) }, saved.finished ? t("View results", "ফলাফল দেখুন") : t("Resume", "আবার শুরু করুন"))),
      el("div", { className: "card" },
        el("label", { className: "field" }, t("Exam", "পরীক্ষা"), setSelect),
        el("label", { className: "field" }, t("Number of questions", "কয়টি প্রশ্ন"), countSelect),
        el("label", { className: "field" }, t("Mode", "ধরন"), modeSelect),
        el("button", { className: "primary", onclick: () => start(setSelect.value, modeSelect.value, Number(countSelect.value)) }, t("Start", "শুরু করুন")),
        note),
      el("p", { className: "muted" }, t("Exam mode allows two minutes a question, the same pace as the real exam.", "পরীক্ষায় প্রতি প্রশ্নে দুই মিনিট, আসল পরীক্ষার মতোই। প্রশ্নগুলো ইংরেজিতে থাকে, ব্যাখ্যা বাংলায়।") + " " + t("If you choose fewer questions than the exam has, each new attempt starts with the ones you haven't seen yet.", "সব প্রশ্ন না নিলে প্রতিবার আগে না দেখা প্রশ্নগুলো আগে আসে।")));
  }

  function optionList(q, i, reveal) {
    const multiple = q.answer.length > 1;
    return state.order[i].map((id, position) => {
      const option = q.options.find((o) => o.id === id);
      const chosen = picked(i).includes(id);
      const correct = q.answer.includes(id);
      const tag = [chosen && t("Your answer", "আপনার উত্তর"), correct && t("Correct", "সঠিক")].filter(Boolean).join(" · ");
      return el("label", { className: "option" + (reveal && correct ? " correct" : reveal && chosen ? " wrong" : "") },
        el("input", {
          type: multiple ? "checkbox" : "radio", name: `q${i}`, value: id, checked: chosen, disabled: reveal,
          onchange: (event) => choose(q, i, id, event.target),
        }),
        el("span", {}, `${"ABCDEF"[position]}. `, ...inline(option.text)),
        reveal && tag ? el("span", { className: "tag " + (correct ? "good" : "bad") }, tag) : null);
    });
  }

  function choose(q, i, id, input) {
    const current = picked(i);
    if (q.answer.length === 1) state.answers[i] = [id];
    else if (!input.checked) state.answers[i] = current.filter((x) => x !== id);
    else if (current.length < q.answer.length) state.answers[i] = [...current, id];
    else { input.checked = false; return; } // Already at the limit: deselect one first.
    save();
    const check = document.getElementById("check");
    if (check) check.disabled = picked(i).length !== q.answer.length;
    document.getElementById("nav").replaceWith(navigator());
  }

  function navigator() {
    return el("nav", { id: "nav", className: "nav", "aria-label": t("Questions", "প্রশ্নসমূহ") },
      ...exam.questions.map((_, i) => {
        const status = [picked(i).length && "answered", state.flags[i] && "flagged"].filter(Boolean);
        const button = el("button", {
          className: status.join(" "),
          "aria-label": [t(`Question ${i + 1}`, `প্রশ্ন ${i + 1}`), picked(i).length && t("answered", "উত্তর দেওয়া"), state.flags[i] && t("flagged", "চিহ্নিত")].filter(Boolean).join(", "),
          onclick: () => move(i),
        }, String(i + 1));
        if (i === state.current) button.setAttribute("aria-current", "true");
        return button;
      }));
  }

  function move(i) {
    state.current = i;
    save();
    go(question);
  }

  function explanation(q, i) {
    const right = isCorrect(q, i);
    return el("div", {},
      el("p", { className: right ? "good" : "bad" },
        el("strong", {}, right ? t("Correct", "সঠিক") : picked(i).length ? t("Incorrect", "ভুল") : t("Not answered", "উত্তর দেওয়া হয়নি"))),
      ...rich(t(q.explanation, q.explanation_bn || q.explanation)));
  }

  function question() {
    const i = state.current;
    const q = exam.questions[i];
    const reveal = Boolean(state.checked[i]);
    const practice = state.mode === "practice";
    const last = i === exam.questions.length - 1;
    const left = exam.questions.length - answeredCount();
    show(
      el("div", { className: "card" },
        el("p", { className: "muted" }, t(`Question ${i + 1} of ${exam.questions.length}`, `প্রশ্ন ${i + 1} / ${exam.questions.length}`) + (practice ? ` · ${q.domain}` : "")),
        ...rich(q.stem),
        ...optionList(q, i, reveal),
        reveal ? explanation(q, i) : null),
      el("div", { className: "row" },
        el("button", { disabled: i === 0, onclick: () => move(i - 1) }, t("Previous", "আগের")),
        practice && !reveal ? el("button", {
          id: "check", disabled: picked(i).length !== q.answer.length,
          onclick: () => { state.checked[i] = true; save(); question(); },
        }, t("Check answer", "উত্তর যাচাই করুন")) : null,
        el("button", { className: "primary", disabled: last, onclick: () => move(i + 1) }, t("Next", "পরের")),
        el("button", {
          "aria-pressed": String(Boolean(state.flags[i])),
          onclick: () => { state.flags[i] = !state.flags[i]; save(); question(); },
        }, state.flags[i] ? t("Remove flag", "চিহ্ন সরান") : t("Flag for review", "পরে দেখার জন্য চিহ্ন দিন")),
        el("button", { onclick: () => { confirming = true; question(); } }, t("Finish", "শেষ করুন"))),
      confirming && el("div", { className: "card row", role: "alert", style: "margin-top:16px" },
        el("span", {}, left ? t(`${left} unanswered. Finish anyway?`, `${left}টি প্রশ্নের উত্তর দেওয়া হয়নি। তবু শেষ করবেন?`) : t("Finish and see your results?", "শেষ করে ফলাফল দেখবেন?")),
        el("button", { className: "primary", onclick: finish }, t("Finish exam", "পরীক্ষা শেষ করুন")),
        el("button", { onclick: () => { confirming = false; question(); } }, t("Keep going", "চালিয়ে যান"))),
      navigator());
  }

  function finish() {
    state.finished = true;
    save();
    tick();
    go(results);
  }

  function results() {
    const total = exam.questions.length;
    const score = exam.questions.filter(isCorrect).length;
    const percent = Math.round((score / total) * 100);
    const domains = {};
    exam.questions.forEach((q, i) => {
      const d = (domains[q.domain] ||= { right: 0, total: 0 });
      d.total++;
      if (isCorrect(q, i)) d.right++;
    });
    const review = el("div");
    const missedOnly = el("input", { type: "checkbox", checked: score < total, onchange: draw });
    function draw() {
      review.replaceChildren(...exam.questions.flatMap((q, i) =>
        missedOnly.checked && isCorrect(q, i) ? [] : [el("div", { className: "card" },
          el("p", { className: "muted" }, `${t("Question", "প্রশ্ন")} ${i + 1} · ${q.domain} · ${q.topic}`),
          ...rich(q.stem), ...optionList(q, i, true), explanation(q, i))]));
    }
    draw();
    show(
      el("p", { className: "eyebrow" }, t("DVA-C03 · Mock exam", "DVA-C03 · মক পরীক্ষা")),
      el("h1", {}, `${exam.title}: ${t("results", "ফলাফল")}`),
      el("div", { className: "card" },
        el("p", { className: "score" }, `${percent}%`),
        el("p", {}, t(`${score} of ${total} correct. `, `${total}টির মধ্যে ${score}টি সঠিক। `) + (percent >= TARGET ? t(`You reached the ${TARGET}% practice target.`, `আপনি অনুশীলনের লক্ষ্য ${TARGET}% ছুঁয়েছেন।`) : t(`The practice target is ${TARGET}%.`, `অনুশীলনের লক্ষ্য ${TARGET}%।`))),
        el("p", { className: "muted" }, t("This is a raw percentage. AWS reports a scaled score from 100 to 1,000, so the two aren't directly comparable.", "এটি সরাসরি শতাংশ। AWS 100 থেকে 1,000-এর মধ্যে scaled score দেয়, তাই দুটি সরাসরি তুলনা করা যায় না।")),
        el("table", {},
          el("thead", {}, el("tr", {}, el("th", {}, t("Domain", "বিষয়ক্ষেত্র")), el("th", {}, t("Correct", "সঠিক")), el("th", {}, t("Score", "স্কোর")))),
          el("tbody", {}, ...Object.entries(domains).map(([name, d]) => el("tr", {},
            el("td", {}, name), el("td", {}, `${d.right}/${d.total}`), el("td", {}, `${Math.round((d.right / d.total) * 100)}%`)))))),
      el("div", { className: "row" },
        el("button", { className: "primary", onclick: () => start(state.examId, state.mode, total, exam.questions.map((_, i) => (state.picks ? state.picks[i] : i))) }, t("Retake these questions", "এই প্রশ্নগুলোই আবার দিন")),
        total < data.exams.find((e) => e.id === state.examId).questions.length
          ? el("button", { onclick: () => start(state.examId, state.mode, total) }, t(`Another ${total} questions`, `আরও ${total}টি প্রশ্ন`)) : null,
        el("button", { onclick: () => go(home) }, t("Choose another exam", "অন্য পরীক্ষা বেছে নিন"))),
      el("h2", {}, t("Review", "পর্যালোচনা")),
      el("label", {}, missedOnly, t(" Show missed questions only", " শুধু ভুল হওয়া প্রশ্ন দেখান")),
      review);
  }

  function tick() {
    if (!state || state.finished || !state.endsAt) {
      timer.textContent = "";
      return;
    }
    const seconds = Math.max(0, Math.ceil((state.endsAt - Date.now()) / 1000));
    const pad = (n) => String(n).padStart(2, "0");
    timer.textContent = `${Math.floor(seconds / 3600)}:${pad(Math.floor(seconds / 60) % 60)}:${pad(seconds % 60)} ${t("left", "বাকি")}`;
    timer.className = seconds < 300 ? "low" : "";
    if (seconds === 0) finish();
  }

  if (!data) {
    show(el("p", {}, "No questions found. Run "), el("code", {}, "python3 mock-exams/build.py"));
    return;
  }
  setInterval(tick, 1000);
  window.addEventListener("languagechange-site", () => { tick(); view(); });
  home();
})();
