(() => {
  const tabs = [...document.querySelectorAll('[role="tab"]')];

  function select(tab) {
    for (const t of tabs) {
      const on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    }
  }

  // The address (#gemini, #manus, #videos) picks the tab, so links and the back button work.
  const fromAddress = () => select(document.getElementById("tab-" + location.hash.slice(1)) || tabs[0]);

  function choose(tab) {
    history.replaceState(null, "", "#" + tab.id.replace("tab-", ""));
    select(tab);
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => choose(tab));
    tab.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!step) return;
      const next = tabs[(i + step + tabs.length) % tabs.length];
      choose(next);
      next.focus();
    });
  });
  window.addEventListener("hashchange", fromAddress);
  fromAddress();
})();
