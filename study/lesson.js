(() => {
  const KEY = "dva-study/" + document.body.dataset.lesson;
  // Ticks are stored by the item's text, so editing or reordering a lesson can't tick the wrong item.
  let done = {};
  try { done = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* Progress is optional. */ }

  const tasks = [...document.querySelectorAll(".task input")];
  const progress = document.getElementById("progress");
  const showProgress = () => {
    if (tasks.length) progress.textContent = `${tasks.filter((t) => t.checked).length} of ${tasks.length} tasks done`;
  };
  for (const task of tasks) {
    const label = task.nextElementSibling.textContent;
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
      verdict.textContent = correct ? "Correct" : `Incorrect. The answer is ${answer.join(" and ")}.`;
      verdict.classList.add(correct ? "good" : "bad");
      check.hidden = true;
      answered++;
      if (correct) right++;
      document.getElementById("quiz-score").textContent =
        `${right} of ${answered} correct` + (answered < questions.length ? `, ${questions.length - answered} to go.` : ".");
    });
  }
})();
