// Console labs: copy a name or a value from a step with one click. Only the pages in COPY_VALUES (study.py) get this.
(() => {
  const bangla = document.documentElement.lang === "bn";
  const words = bangla ? ["কপি করুন", "কপি হয়েছে", "কপি হয়নি"] : ["Copy", "Copied", "Couldn't copy"];
  const icon = (path) => `<svg viewBox="0 0 16 16" aria-hidden="true">${path}</svg>`;
  const COPY = icon('<rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M10.5 3.5v-.3c0-.7-.5-1.2-1.2-1.2H3.7C3 2 2.5 2.5 2.5 3.2v5.6c0 .7.5 1.2 1.2 1.2H4"/>');
  const DONE = icon('<path d="m3 8.5 3.3 3.3L13 5"/>');
  const FAILED = icon('<path d="m4 4 8 8M12 4l-8 8"/>');

  const said = Object.assign(document.createElement("span"), { className: "value-said" });
  said.setAttribute("role", "status");
  document.body.append(said);

  function add(code) {
    const text = code.textContent;
    const value = Object.assign(document.createElement("span"), { className: text.length > 26 ? "value" : "value short" });
    const button = Object.assign(document.createElement("button"), { type: "button", title: words[0], innerHTML: COPY });
    button.setAttribute("aria-label", `${words[0]}: ${text}`);
    code.before(value);
    value.append(code, button);
    let timer;
    // The value itself can be clicked too, but selecting part of it by hand still works.
    value.addEventListener("click", async (event) => {
      if (!button.contains(event.target) && !getSelection().isCollapsed) return;
      let copied = true;
      try { await navigator.clipboard.writeText(text); } catch { copied = false; }
      value.dataset.copied = copied ? "yes" : "no";
      button.innerHTML = copied ? DONE : FAILED;
      button.title = said.textContent = copied ? words[1] : words[2];
      clearTimeout(timer);
      timer = setTimeout(() => {
        delete value.dataset.copied;
        button.innerHTML = COPY;
        button.title = words[0];
        said.textContent = "";
      }, 1500);
    });
  }

  // Numbered steps, and the text under a "Step 1.2" heading. Explanations, tables and questions stay plain.
  for (const section of document.querySelectorAll(".text .part")) {
    let step = false;
    for (const node of section.querySelectorAll("h3, p code, ol code")) {
      if (node.matches("h3")) step = /^(Step|ধাপ)\s/.test(node.textContent);
      else if ((step || node.closest("ol")) && !node.closest("a") && node.textContent.length > 1) add(node);
    }
  }
})();
