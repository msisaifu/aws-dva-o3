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

  // English / Bangla: open the other page at the same place. study.py checks that both have the same headings, code, pictures and tables.
  const PLACE = "dva-place";
  const marks = () => [...document.querySelectorAll("main h2, main h3, main pre, main figure, main table")];
  const line = () => document.querySelector("header").offsetHeight + 24; // Where the reader is reading.
  const shown = (node) => node.getClientRects().length > 0;
  for (const link of document.querySelectorAll(".lang a")) {
    link.addEventListener("click", () => {
      if (scrollY < 40 || location.hash.startsWith("#video")) return;
      const all = marks();
      const at = all.findLastIndex((node) => shown(node) && node.getBoundingClientRect().top <= line());
      if (at < 0) return;
      const top = all[at].getBoundingClientRect().top;
      const next = all.findIndex((node, i) => i > at && shown(node) && node.getBoundingClientRect().top > top);
      const end = next < 0 ? document.body.getBoundingClientRect().bottom : all[next].getBoundingClientRect().top;
      const place = { lesson: document.body.dataset.lesson, at, next, part: (line() - top) / (end - top) };
      try { sessionStorage.setItem(PLACE, JSON.stringify(place)); } catch { /* The page opens at the top. */ }
    });
  }
  let place = null;
  try { place = JSON.parse(sessionStorage.getItem(PLACE)); sessionStorage.removeItem(PLACE); } catch { /* As above. */ }
  if (place?.lesson === document.body.dataset.lesson) {
    const go = () => {
      const all = marks();
      if (!all[place.at]) return;
      const top = all[place.at].getBoundingClientRect().top;
      const end = place.next < 0 ? document.body.getBoundingClientRect().bottom : all[place.next].getBoundingClientRect().top;
      scrollTo({ top: scrollY + top + (end - top) * place.part - line(), behavior: "instant" });
    };
    // Again when the pictures are there, because they move the text. Not after the reader has started to scroll.
    const stop = new AbortController();
    for (const name of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(name, () => stop.abort(), { signal: stop.signal, passive: true });
    addEventListener("DOMContentLoaded", go, { signal: stop.signal });
    addEventListener("load", () => { go(); stop.abort(); }, { signal: stop.signal });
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
