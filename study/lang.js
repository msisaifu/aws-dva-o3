// The English / Bangla switch. The choice is shared by every page on the site.
(() => {
  const KEY = "dva-lang";
  const root = document.documentElement;
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const save = (lang) => { try { localStorage.setItem(KEY, lang); } catch { /* The switch still works on this page. */ } };
  const links = [...document.querySelectorAll(".lang [data-lang]")];
  const here = links.filter((link) => link.getAttribute("href") === "#");

  // Pages that hold both languages change in place. Lessons have one page for each language.
  function show(lang) {
    root.lang = lang === "bn" ? "bn" : "en-AU";
    for (const link of here) {
      if (link.dataset.lang === lang) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    window.dispatchEvent(new CustomEvent("languagechange-site", { detail: lang }));
  }
  if (here.length) show(read() === "bn" ? "bn" : "en");

  for (const link of links) {
    link.addEventListener("click", (event) => {
      save(link.dataset.lang);
      if (!here.includes(link)) return;
      event.preventDefault();
      show(link.dataset.lang);
    });
  }
})();
