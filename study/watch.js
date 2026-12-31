// Lessons with a video: the Lesson and Video tabs. The player is a page of its own, shown in a frame.
(() => {
  const layout = document.querySelector(".layout");
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const player = document.getElementById("player");
  const buttons = [...document.querySelectorAll("[data-video]")];
  const frames = new Map();
  let place = 0; // Where the reader was in the lesson.
  let watching = false;

  const pause = (except) => frames.forEach((frame, name) => {
    if (name !== except) frame.contentWindow.postMessage("dva-pause", "*");
  });

  // A player is loaded when it is first opened, and then kept, so a video continues where it stopped.
  function show(button) {
    const name = button.dataset.video;
    if (!frames.size) player.replaceChildren(); // The links are for readers without JavaScript.
    if (!frames.has(name)) {
      const frame = Object.assign(document.createElement("iframe"), {
        src: `../video/${name}.html#embed`, title: button.textContent, allow: "fullscreen; picture-in-picture; autoplay",
      });
      frame.addEventListener("load", () => frame.contentWindow.postMessage("dva-height", "*"));
      frames.set(name, frame);
      player.append(frame);
    }
    pause(name);
    frames.forEach((frame, key) => { frame.hidden = key !== name; });
    frames.get(name).contentWindow.postMessage("dva-height", "*"); // The window may have changed size since it was last open.
    for (const b of buttons) b.setAttribute("aria-pressed", String(b === button));
  }

  addEventListener("message", (event) => {
    const height = Number(event.data?.dvaHeight);
    if (!height) return;
    for (const frame of frames.values()) if (frame.contentWindow === event.source) frame.style.height = `${height}px`;
  });

  // The address is #video, or #video/name if the lesson has more than one.
  function open() {
    const [part, name] = location.hash.slice(1).split("/");
    const video = part === "video";
    if (video && !watching) place = scrollY;
    for (const tab of tabs) {
      const on = (tab.id === "tab-video") === video;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
      document.getElementById(tab.getAttribute("aria-controls")).hidden = !on;
    }
    layout.classList.toggle("watching", video);
    if (video) show(buttons.find((b) => b.dataset.video === name) || buttons.find((b) => b.getAttribute("aria-pressed") === "true") || buttons[0]);
    else pause();
    if (video !== watching) scrollTo(0, video ? 0 : place);
    watching = video;
    // The other language opens on the same tab.
    for (const link of document.querySelectorAll(".lang a")) link.hash = video ? location.hash : "";
  }

  function go(hash) {
    history.replaceState(null, "", hash || location.pathname + location.search);
    open();
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => go(tab.id === "tab-video" ? "#video" : ""));
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      tabs[1 - i].click();
      tabs[1 - i].focus();
    });
  });
  for (const button of buttons) button.addEventListener("click", () => go(`#video/${button.dataset.video}`));
  // A link to a part of the lesson is followed by the browser. Only a change of tab matters here.
  addEventListener("hashchange", () => { if (location.hash.startsWith("#video") || watching) open(); });
  if (location.hash.startsWith("#video")) open();
})();
