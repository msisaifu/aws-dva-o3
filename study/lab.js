// Labs: choose the programming language on top of any code block, and copy code.
(() => {
  // The page header takes two lines on a phone, and the contents stay below it.
  const header = document.querySelector("header");
  new ResizeObserver(() => document.documentElement.style.setProperty("--header", `${header.offsetHeight}px`)).observe(header);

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

  // Language tabs on every code block that has other languages, and above a part with text only.
  // One choice applies to the whole page and to every lab. Without JavaScript, and in the PDF, all languages show.
  const KEY = "dva-code";
  const NAMES = { python: "Python", node: "Node.js", rust: "Rust" };
  const parts = [...document.querySelectorAll(".code-part")];
  const known = Object.keys(NAMES).filter((code) => parts.some((part) => part.dataset.code === code));
  if (!known.length) return;

  function pick(code) {
    document.body.dataset.pick = code;
    for (const button of document.querySelectorAll("[data-pick] button[data-code]")) button.setAttribute("aria-pressed", String(button.dataset.code === code));
  }

  // The same part in another language: they follow each other in the page.
  function other(part, code) {
    let first = part;
    while (first.previousElementSibling?.matches(".code-part")) first = first.previousElementSibling;
    for (let next = first; next?.matches(".code-part"); next = next.nextElementSibling) if (next.dataset.code === code) return next;
    return part;
  }

  function choose(button) {
    const part = button.closest(".code-part");
    const place = [...part.querySelectorAll(".code-tabs")].indexOf(button.parentElement);
    const before = button.getBoundingClientRect().top;
    pick(button.dataset.code);
    try { localStorage.setItem(KEY, button.dataset.code); } catch { /* It still works on this page. */ }
    // Keep the tabs under the pointer: parts in other languages have different heights.
    const tabs = [...other(part, button.dataset.code).querySelectorAll(".code-tabs")];
    const same = tabs[Math.min(place, tabs.length - 1)].querySelector(`[data-code="${button.dataset.code}"]`);
    window.scrollBy({ top: same.getBoundingClientRect().top - before, behavior: "instant" });
    same.focus({ preventScroll: true });
  }

  function tabs() {
    const row = document.createElement("div");
    row.className = "code-tabs";
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", document.documentElement.lang === "bn" ? "Code-এর ভাষা" : "Code language");
    for (const code of known) {
      const button = Object.assign(document.createElement("button"), { type: "button", textContent: NAMES[code] });
      button.dataset.code = code;
      button.addEventListener("click", () => choose(button));
      row.append(button);
    }
    return row;
  }
  for (const part of parts) {
    const boxes = part.querySelectorAll(".copy-box");
    if (boxes.length) boxes.forEach((box) => box.prepend(tabs()));
    else part.prepend(tabs());
  }
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch { /* As above. */ }
  pick(known.includes(saved) ? saved : known[0]);
})();
