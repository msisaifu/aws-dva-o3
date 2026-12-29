(() => {
  const KEY = "dva-mock-exam";
  const MS_PER_QUESTION = 2 * 60 * 1000; // The real exam allows 130 minutes for 65 questions.
  const TARGET = 75;
  const data = window.EXAM_DATA;
  const app = document.getElementById("app");
  const timer = document.getElementById("timer");
  let state = null;
  let exam = null;
  let confirming = false;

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
        : part.trim().split(/\n\s*\n/).filter(Boolean).map((p) => el("p", {}, ...inline(p))));
  }

  function shuffle(items) {
    const result = [...items];
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }

  // The fingerprint stops a saved attempt being resumed after its set was edited.
  const fingerprint = (set) => JSON.stringify(set.questions).length + ":" + set.questions.length;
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

  function go(view) {
    confirming = false;
    view();
    window.scrollTo(0, 0);
    app.focus({ preventScroll: true });
  }

  function resume(saved) {
    state = saved;
    exam = data.exams.find((e) => e.id === saved.examId);
    tick();
    go(state.finished ? results : question);
  }

  function start(examId, mode) {
    const set = data.exams.find((e) => e.id === examId);
    resume({
      examId,
      mode,
      fingerprint: fingerprint(set),
      order: set.questions.map((q) => shuffle(q.options.map((o) => o.id))),
      answers: {}, flags: {}, checked: {}, current: 0, finished: false,
      endsAt: mode === "exam" ? Date.now() + set.questions.length * MS_PER_QUESTION : null,
    });
    save();
  }

  function home() {
    state = exam = null;
    tick();
    const saved = load();
    const setSelect = el("select", {}, ...data.exams.map((e) =>
      el("option", { value: e.id, selected: e.id === data.selected }, `${e.title} (${e.questions.length} questions)`)));
    const modeSelect = el("select", {},
      el("option", { value: "exam" }, "Exam: timed, answers at the end"),
      el("option", { value: "practice" }, "Practice: untimed, check each answer"));
    show(
      el("h1", {}, "Choose a mock exam"),
      saved && el("div", { className: "card row" },
        el("span", {}, saved.finished ? "Your last attempt is saved." : "You have an unfinished attempt. Starting a new one replaces it."),
        el("button", { onclick: () => resume(saved) }, saved.finished ? "View results" : "Resume")),
      el("div", { className: "card" },
        el("label", { className: "field" }, "Question set", setSelect),
        el("label", { className: "field" }, "Mode", modeSelect),
        el("button", { className: "primary", onclick: () => start(setSelect.value, modeSelect.value) }, "Start")),
      el("p", { className: "muted" }, "Exam mode allows two minutes a question, the same pace as the real exam."));
  }

  function optionList(q, i, reveal) {
    const multiple = q.answer.length > 1;
    return state.order[i].map((id, position) => {
      const option = q.options.find((o) => o.id === id);
      const chosen = picked(i).includes(id);
      const correct = q.answer.includes(id);
      const tag = [chosen && "Your answer", correct && "Correct"].filter(Boolean).join(" · ");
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
    return el("nav", { id: "nav", className: "nav", "aria-label": "Questions" },
      ...exam.questions.map((_, i) => {
        const status = [picked(i).length && "answered", state.flags[i] && "flagged"].filter(Boolean);
        const button = el("button", {
          className: status.join(" "),
          "aria-label": [`Question ${i + 1}`, ...status].join(", "),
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
        el("strong", {}, right ? "Correct" : picked(i).length ? "Incorrect" : "Not answered")),
      ...rich(q.explanation));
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
        el("p", { className: "muted" }, `Question ${i + 1} of ${exam.questions.length}` + (practice ? ` · ${q.domain}` : "")),
        ...rich(q.stem),
        ...optionList(q, i, reveal),
        reveal ? explanation(q, i) : null),
      el("div", { className: "row" },
        el("button", { disabled: i === 0, onclick: () => move(i - 1) }, "Previous"),
        practice && !reveal ? el("button", {
          id: "check", disabled: picked(i).length !== q.answer.length,
          onclick: () => { state.checked[i] = true; save(); question(); },
        }, "Check answer") : null,
        el("button", { className: "primary", disabled: last, onclick: () => move(i + 1) }, "Next"),
        el("button", {
          "aria-pressed": String(Boolean(state.flags[i])),
          onclick: () => { state.flags[i] = !state.flags[i]; save(); question(); },
        }, state.flags[i] ? "Remove flag" : "Flag for review"),
        el("button", { onclick: () => { confirming = true; question(); } }, "Finish")),
      confirming && el("div", { className: "card row", role: "alert", style: "margin-top:16px" },
        el("span", {}, left ? `${left} unanswered. Finish anyway?` : "Finish and see your results?"),
        el("button", { className: "primary", onclick: finish }, "Finish exam"),
        el("button", { onclick: () => { confirming = false; question(); } }, "Keep going")),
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
          el("p", { className: "muted" }, `Question ${i + 1} · ${q.domain} · ${q.topic}`),
          ...rich(q.stem), ...optionList(q, i, true), explanation(q, i))]));
    }
    draw();
    show(
      el("h1", {}, `${exam.title}: results`),
      el("div", { className: "card" },
        el("p", { className: "score" }, `${percent}%`),
        el("p", {}, `${score} of ${total} correct. ` + (percent >= TARGET ? `You reached the ${TARGET}% practice target.` : `The practice target is ${TARGET}%.`)),
        el("p", { className: "muted" }, "This is a raw percentage. AWS reports a scaled score from 100 to 1,000, so the two aren't directly comparable."),
        el("table", {},
          el("thead", {}, el("tr", {}, el("th", {}, "Domain"), el("th", {}, "Correct"), el("th", {}, "Score"))),
          el("tbody", {}, ...Object.entries(domains).map(([name, d]) => el("tr", {},
            el("td", {}, name), el("td", {}, `${d.right}/${d.total}`), el("td", {}, `${Math.round((d.right / d.total) * 100)}%`)))))),
      el("div", { className: "row" },
        el("button", { className: "primary", onclick: () => start(state.examId, state.mode) }, "Retake"),
        el("button", { onclick: () => go(home) }, "Choose another exam")),
      el("h2", {}, "Review"),
      el("label", {}, missedOnly, " Show missed questions only"),
      review);
  }

  function tick() {
    if (!state || state.finished || !state.endsAt) {
      timer.textContent = "";
      return;
    }
    const seconds = Math.max(0, Math.ceil((state.endsAt - Date.now()) / 1000));
    const pad = (n) => String(n).padStart(2, "0");
    timer.textContent = `${Math.floor(seconds / 3600)}:${pad(Math.floor(seconds / 60) % 60)}:${pad(seconds % 60)} left`;
    timer.className = seconds < 300 ? "low" : "";
    if (seconds === 0) finish();
  }

  if (!data) {
    show(el("p", {}, "No questions found. Run "), el("code", {}, "python3 mock-exams/build.py"));
    return;
  }
  setInterval(tick, 1000);
  home();
})();
