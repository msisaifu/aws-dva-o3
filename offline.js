// Offline reading: starts sw.js, and runs the buttons that save PDFs and videos.
// Does nothing on pages opened straight from disk, which are offline already.
(() => {
  const ROOT = new URL("./", document.currentScript.src).href;
  if (!location.protocol.startsWith("http")) return;

  const add = (tag, attributes) => document.head.append(Object.assign(document.createElement(tag), attributes));
  add("link", { rel: "manifest", href: ROOT + "manifest.webmanifest" });
  add("link", { rel: "apple-touch-icon", href: ROOT + "icons/icon-180.png" });
  if (!("serviceWorker" in navigator) || !("caches" in window)) return;

  // Every message is written in both languages. The page's language decides which one shows.
  function say(node, en, bn) {
    node.replaceChildren(...[["en", en], ["bn", bn]].map(([lang, text]) => {
      const span = document.createElement("span");
      span.dataset.l = lang;
      if (lang === "bn") span.lang = "bn";
      span.textContent = text;
      return span;
    }));
  }

  const status = document.getElementById("offline-status");
  const ready = navigator.serviceWorker.register(ROOT + "sw.js", { updateViaCache: "none" }).then((registration) => {
    if (registration.active) return;
    const worker = registration.installing || registration.waiting;
    return new Promise((resolve, reject) => worker.addEventListener("statechange", () => {
      if (worker.state === "activated") resolve();
      if (worker.state === "redundant") reject(new Error("not installed"));
    }));
  });
  if (status) {
    document.getElementById("offline").hidden = false;
    say(status, "Saving the lessons and mock exams on this device…", "পাঠ ও মক পরীক্ষা এই ডিভাইসে সেভ হচ্ছে…");
  }
  ready.then(
    () => status && say(status, "Ready: the lessons and mock exams now work without internet on this device.",
      "প্রস্তুত: পাঠ ও মক পরীক্ষা এখন এই ডিভাইসে ইন্টারনেট ছাড়াই চলবে।"),
    () => status && say(status, "The lessons couldn't be saved. Check your connection and free space, then reload this page.",
      "পাঠগুলো সেভ করা যায়নি। ইন্টারনেট সংযোগ ও খালি জায়গা দেখে পেজটি আবার লোড করুন।"));

  // ---------- Installing as an app ----------
  const install = document.getElementById("install");
  if (install) {
    let prompt = null;
    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      prompt = event;
      install.hidden = false;
    });
    install.addEventListener("click", () => { prompt.prompt(); install.hidden = true; });
    window.addEventListener("appinstalled", () => { install.hidden = true; });
  }

  // ---------- A video that isn't saved ----------
  const video = document.getElementById("video");
  if (video) {
    const explain = () => {
      if (navigator.onLine || document.getElementById("video-offline")) return;
      const note = Object.assign(document.createElement("p"), { id: "video-offline" });
      note.setAttribute("role", "status");
      say(note, "You're offline, and this video isn't saved on this device. Connect, then save it from the Videos tab. The transcript below still works.",
        "আপনি অফলাইনে আছেন, আর এই ভিডিওটি সেভ করা নেই। ইন্টারনেটে যুক্ত হয়ে ভিডিও ট্যাব থেকে সেভ করুন। নিচের transcript এখনো পড়া যাবে।");
      video.after(note);
    };
    video.addEventListener("error", explain, true);
    if (video.error || video.networkState === HTMLMediaElement.NETWORK_NO_SOURCE) explain();
  }

  // ---------- Save and remove buttons ----------
  // data-save is a file's path, or an ending such as ".pdf" for every file of that kind.
  const buttons = [...document.querySelectorAll("[data-save]")];
  if (!buttons.length) return;
  const list = document.createElement("script");
  list.src = ROOT + "offline-files.js";
  list.onload = () => buttons.forEach(setUp);
  document.head.append(list);

  function setUp(button) {
    const { media, sizes } = window.OFFLINE;
    const paths = Object.keys(media).filter((path) => path.endsWith(button.dataset.save));
    const total = paths.reduce((sum, path) => sum + sizes[path], 0);
    const size = `${Math.max(1, Math.round(total / 1e6))} MB`;
    const key = (path) => `${ROOT}${path}?v=${media[path]}`;
    const missing = async (cache) => {
      const saved = await Promise.all(paths.map((path) => cache.match(key(path))));
      return paths.filter((_, i) => !saved[i]);
    };
    let stop = null;

    async function refresh() {
      if (stop) return;
      const left = await missing(await caches.open("dva-media"));
      button.dataset.state = left.length ? "save" : "remove";
      if (left.length) say(button, `Save offline (${size})`, `অফলাইনে সেভ করুন (${size})`);
      else say(button, "✓ Saved. Remove", "✓ সেভ আছে। মুছুন");
      button.hidden = false;
    }

    async function save() {
      stop = new AbortController();
      const cache = await caches.open("dva-media");
      const left = await missing(cache);
      const goal = left.reduce((sum, path) => sum + sizes[path], 0);
      let done = 0;
      const show = () => {
        const percent = Math.min(99, Math.floor(done / goal * 100));
        say(button, `Saving ${percent}%. Cancel`, `সেভ হচ্ছে ${percent}%। বাতিল`);
      };
      show();
      try {
        navigator.storage?.persist?.(); // Asks the browser not to clear saved files when space is short.
        for (const path of left) {
          const response = await fetch(ROOT + path, { signal: stop.signal, cache: "no-cache" });
          if (!response.ok) throw new Error(`${path}: ${response.status}`);
          const chunks = [];
          const reader = response.body.getReader();
          for (let read; !(read = await reader.read()).done;) {
            chunks.push(read.value);
            done += read.value.length;
            show();
          }
          const type = response.headers.get("Content-Type");
          await cache.delete(ROOT + path, { ignoreSearch: true }); // An older version, if there is one.
          await cache.put(key(path), new Response(new Blob(chunks, { type }), { headers: { "Content-Type": type } }));
        }
        stop = null;
      } catch (error) {
        const cancelled = stop.signal.aborted;
        stop = null;
        if (!cancelled) {
          button.dataset.state = "save";
          return say(button, "Couldn't save. Try again", "সেভ হয়নি। আবার চেষ্টা করুন");
        }
      }
      window.dispatchEvent(new Event("dva-saved"));
    }

    button.addEventListener("click", async () => {
      if (stop) return stop.abort();
      if (button.dataset.state === "save") return save();
      const cache = await caches.open("dva-media");
      await Promise.all(paths.map((path) => cache.delete(ROOT + path, { ignoreSearch: true })));
      window.dispatchEvent(new Event("dva-saved"));
    });
    window.addEventListener("dva-saved", refresh);
    refresh();
  }
})();
