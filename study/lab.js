// Labs: choose the programming language, and copy code.
(() => {
  // The page header takes two lines on a phone, and the language buttons stay below it.
  const header = document.querySelector("header");
  new ResizeObserver(() => document.documentElement.style.setProperty("--header", `${header.offsetHeight}px`)).observe(header);

  // The choice applies to every lab. Without JavaScript, and in the PDF, all three languages show.
  const KEY = "dva-code";
  const buttons = [...document.querySelectorAll("[data-pick]")];
  const known = buttons.map((button) => button.dataset.pick);
  function pick(code) {
    document.body.dataset.pick = code;
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.pick === code));
  }
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch { /* The switch still works on this page. */ }
  pick(known.includes(saved) ? saved : known[0]);
  for (const button of buttons) {
    button.addEventListener("click", () => {
      // Keep the reader's place: parts for other languages have different heights.
      const mark = [...document.querySelectorAll("main h2, main h3")].findLast((h) => h.offsetParent && h.getBoundingClientRect().top < header.offsetHeight + 90);
      const before = mark?.getBoundingClientRect().top;
      pick(button.dataset.pick);
      if (mark) window.scrollBy(0, mark.getBoundingClientRect().top - before);
      try { localStorage.setItem(KEY, button.dataset.pick); } catch { /* As above. */ }
    });
  }

  // A Copy button for each code block, except sample output.
  const words = document.documentElement.lang === "bn" ? ["কপি করুন", "কপি হয়েছে", "কপি হয়নি"] : ["Copy", "Copied", "Couldn't copy"];
  for (const pre of document.querySelectorAll("pre:not(.output)")) {
    const button = Object.assign(document.createElement("button"), { type: "button", className: "copy", textContent: words[0] });
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async () => {
      let copied = true;
      try { await navigator.clipboard.writeText(pre.textContent); } catch { copied = false; }
      button.textContent = copied ? words[1] : words[2];
      setTimeout(() => { button.textContent = words[0]; }, 1500);
    });
    const box = document.createElement("div");
    box.className = "copy-box";
    pre.before(box);
    box.append(button, pre);
  }
})();
