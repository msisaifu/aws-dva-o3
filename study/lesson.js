(() => {
  const text = document.documentElement.lang === "bn" ? {
    tasks: (done, all) => `${all}টির মধ্যে ${done}টি কাজ শেষ`,
    correct: "সঠিক",
    incorrect: (answer) => `ভুল। সঠিক উত্তর: ${answer.join(" ও ")}।`,
    score: (right, answered, left) => `${answered}টির মধ্যে ${right}টি সঠিক` + (left ? `, আরও ${left}টি বাকি।` : "।"),
  } : {
    tasks: (done, all) => `${done} of ${all} tasks done`,
    correct: "Correct",
    incorrect: (answer) => `Incorrect. The answer is ${answer.join(" and ")}.`,
    score: (right, answered, left) => `${right} of ${answered} correct` + (left ? `, ${left} to go.` : "."),
  };
  const KEY = "dva-study/" + document.body.dataset.lesson;
  // Ticks are stored by the item's text, so editing or reordering a lesson can't tick the wrong item.
  let done = {};
  try { done = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* Progress is optional. */ }

  const tasks = [...document.querySelectorAll(".task input")];
  const progress = document.getElementById("progress");
  const showProgress = () => {
    if (tasks.length) progress.textContent = text.tasks(tasks.filter((t) => t.checked).length, tasks.length);
  };
  for (const task of tasks) {
    const label = task.dataset.key || task.nextElementSibling.textContent;
    task.checked = Boolean(done[label]);
    task.addEventListener("change", () => {
      if (task.checked) done[label] = true;
      else delete done[label];
      try { localStorage.setItem(KEY, JSON.stringify(done)); } catch { /* As above. */ }
      showProgress();
    });
  }
  showProgress();

  for (const card of document.querySelectorAll(".flashcard")) {
    card.addEventListener("click", () =>
      card.setAttribute("aria-expanded", String(card.getAttribute("aria-expanded") !== "true")));
  }

  // Mark the current part in the contents, and keep it in view there.
  const contents = document.querySelector(".layout > nav");
  if (contents) {
    const links = [...contents.querySelectorAll('a[href^="#"]')];
    const parts = links.map((link) => document.getElementById(link.hash.slice(1)));
    let current = null;
    const mark = () => {
      const limit = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + 40;
      const atEnd = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
      const link = links[atEnd ? links.length - 1 : parts.findLastIndex((part) => part.getBoundingClientRect().top <= limit)] || null;
      if (link === current) return;
      current?.removeAttribute("aria-current");
      current = link;
      if (!link) return;
      link.setAttribute("aria-current", "true");
      const box = contents.getBoundingClientRect();
      const place = link.getBoundingClientRect();
      if (place.top < box.top + 30 || place.bottom > box.bottom - 30) contents.scrollTop += place.top - box.top - box.height / 2;
    };
    let waiting = false;
    addEventListener("scroll", () => {
      if (waiting) return;
      waiting = true;
      requestAnimationFrame(() => { waiting = false; mark(); });
    }, { passive: true });
    mark();
  }

  const questions = [...document.querySelectorAll(".question")];
  let answered = 0;
  let right = 0;
  for (const question of questions) {
    const answer = question.dataset.answer.split(",");
    const inputs = [...question.querySelectorAll("input")];
    const check = question.querySelector(".check");
    const chosen = () => inputs.filter((i) => i.checked).map((i) => i.value);
    for (const input of inputs) {
      input.checked = false; // Firefox restores old choices on reload.
      input.addEventListener("change", () => {
        if (chosen().length > answer.length) input.checked = false;
        check.disabled = chosen().length !== answer.length;
      });
    }
    check.addEventListener("click", () => {
      const correct = chosen().join() === answer.join();
      for (const input of inputs) {
        input.disabled = true;
        if (answer.includes(input.value)) input.parentElement.classList.add("correct");
        else if (input.checked) input.parentElement.classList.add("wrong");
      }
      const verdict = question.querySelector(".verdict");
      question.querySelector(".explanation").hidden = false;
      verdict.textContent = correct ? text.correct : text.incorrect(answer);
      verdict.classList.add(correct ? "good" : "bad");
      check.hidden = true;
      answered++;
      if (correct) right++;
      document.getElementById("quiz-score").textContent = text.score(right, answered, questions.length - answered);
    });
  }
})();
