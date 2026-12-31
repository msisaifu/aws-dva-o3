// The index page: a tab for each course, and inside it tabs for lessons, labs and videos.
(() => {
  const lists = [...document.querySelectorAll('[role="tablist"]')];
  const tabsOf = (list) => [...list.querySelectorAll('[role="tab"]')];
  const panel = (tab) => document.getElementById(tab.getAttribute("aria-controls"));
  const [courses, ...inner] = lists;
  const KEY = "dva-course"; // The DVA course that was open last, for links such as #videos that name no course.
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const OLD = { gemini: "dva-v1", manus: "dva-v2", labs: "cli" };

  function select(tab) {
    for (const t of tabsOf(tab.closest('[role="tablist"]'))) {
      t.setAttribute("aria-selected", String(t === tab));
      t.tabIndex = t === tab ? 0 : -1;
      panel(t).hidden = t !== tab;
    }
  }

  // An address is #course, #course/part or #part, for example #dva-v2/videos.
  function open(address) {
    const names = address.split("/").map((name) => OLD[name] || name);
    const all = tabsOf(courses);
    const find = (name) => all.find((tab) => tab.id === `tab-${name}`);
    const course = find(names[0]) || find(read()) || all[0];
    const part = names.at(-1);
    select(course);
    if (course.id.startsWith("tab-dva")) try { localStorage.setItem(KEY, course.id.slice(4)); } catch { /* Only a convenience. */ }
    // Every course shows the same part, if it has it. So Videos stays open when the course changes.
    for (const list of inner) {
      const tabs = tabsOf(list);
      select(tabs.find((tab) => tab.id.endsWith(`-${part}`)) || tabs[0]);
    }
  }

  function choose(tab) {
    const chosen = tab.closest('[role="tablist"]') === courses ? tab : tabsOf(courses).find((t) => panel(t).contains(tab));
    const course = chosen.id.slice(4);
    const open_ = tab === chosen ? document.querySelector('.parts [aria-selected="true"]:not([hidden] *)') : tab;
    const from = tabsOf(courses).find((t) => panel(t).contains(open_)).id.slice(4);
    const part = open_.id.slice(4 + from.length + 1);
    history.replaceState(null, "", part === "lessons" ? `#${course}` : `#${course}/${part}`);
    open(location.hash.slice(1));
  }

  for (const list of lists) {
    const tabs = tabsOf(list);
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
  }
  window.addEventListener("hashchange", () => open(location.hash.slice(1)));
  open(location.hash.slice(1));
})();
