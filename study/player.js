(() => {
  const { cues, checkpoints } = window.LESSON;
  const video = document.getElementById("video");

  // Inside a lesson's Video tab: tell the lesson how tall this page is, open links outside the frame, and stop when the tab closes.
  if (location.hash === "#embed" && parent !== window) {
    document.body.classList.add("embed");
    document.head.append(Object.assign(document.createElement("base"), { target: "_parent" }));
    const tellHeight = () => parent.postMessage({ dvaHeight: Math.ceil(document.body.getBoundingClientRect().height) }, "*");
    new ResizeObserver(tellHeight).observe(document.body);
    // The browser can put off the observer in a new frame, so the lesson also asks. A question or the transcript changes the height too.
    new MutationObserver(tellHeight).observe(document.body, { subtree: true, attributeFilter: ["hidden", "open"] });
    addEventListener("message", (event) => {
      if (event.source !== parent) return;
      if (event.data === "dva-pause") video.pause();
      if (event.data === "dva-height") tellHeight();
    });
  }

  // Subtitles are added here because browsers block separate subtitle files on pages opened from disk.
  const track = video.addTextTrack("captions", "English", "en");
  for (const cue of cues) track.addCue(new VTTCue(cue.start, cue.end, cue.text));
  track.mode = "showing";
  // Safari also finds the subtitles inside the MP4, which would show every line twice.
  const hideOthers = () => [...video.textTracks].forEach((t) => { if (t !== track) t.mode = "disabled"; });
  video.textTracks.addEventListener("addtrack", hideOthers);
  video.addEventListener("loadedmetadata", hideOthers);

  const markers = (selector) => [...document.querySelectorAll(selector)].map((node) => ({ node, time: Number(node.dataset.time) }));
  const lists = [markers(".seek"), markers(".line")];
  for (const { node, time } of lists.flat()) {
    node.addEventListener("click", () => {
      closeCheckpoint();
      video.currentTime = time + 0.01;
      video.play();
    });
  }

  function highlight() {
    for (const list of lists) {
      const active = list.findLast((item) => item.time <= video.currentTime);
      for (const item of list) {
        if (item === active) item.node.setAttribute("aria-current", "true");
        else item.node.removeAttribute("aria-current");
      }
    }
  }

  let open = null;
  let previous = 0;
  const passed = new Set();

  function closeCheckpoint() {
    if (open) open.hidden = true;
    open = null;
  }

  function showCheckpoint(point) {
    passed.add(point);
    video.pause();
    if (document.fullscreenElement) document.exitFullscreen();
    open = document.getElementById(`checkpoint-${point.number}`);
    open.hidden = false;
    open.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function next() {
    const more = checkpoints.find((p) => !passed.has(p) && Math.abs(p.time - video.currentTime) < 1);
    closeCheckpoint();
    if (more) showCheckpoint(more);
    else if (!video.ended) video.play();
  }
  document.querySelectorAll(".continue").forEach((button) => button.addEventListener("click", next));

  video.addEventListener("timeupdate", () => {
    const now = video.currentTime;
    // Only pause when playback reaches a question, not when the viewer skips past it.
    if (!video.seeking && now > previous && now - previous < 2) {
      const point = checkpoints.find((p) => !passed.has(p) && p.time - 0.3 > previous - 0.3 && p.time - 0.3 <= now);
      if (point && point.time > previous) showCheckpoint(point);
    }
    previous = now;
    highlight();
  });
  video.addEventListener("seeked", () => { previous = video.currentTime; highlight(); });
  video.addEventListener("play", closeCheckpoint);
})();
