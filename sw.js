// Keeps the site working without a connection. The file list comes from offline-files.js (made by study/offline.py).
importScripts("offline-files.js");

// Other sites can share this address, so only caches starting with "dva-" are ever touched.
const PAGES = "dva-pages-" + OFFLINE.version;
const MEDIA = "dva-media"; // PDFs and videos that the reader chose to save.
const ROOT = new URL("./", self.location).href;
const keyFor = (path, files) => `${ROOT}${path}?v=${files[path]}`;

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(PAGES);
    await Promise.all(Object.keys(OFFLINE.pages).map(async (path) => {
      const key = keyFor(path, OFFLINE.pages);
      const saved = await caches.match(key); // Unchanged since the last version.
      const response = saved || await fetch(ROOT + path, { cache: "no-cache" });
      if (!response.ok) throw new Error(`${path}: ${response.status}`);
      await cache.put(key, response);
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith("dva-pages-") && name !== PAGES) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== "GET" || !url.href.startsWith(ROOT)) return;
  let path = decodeURIComponent(url.href.slice(ROOT.length).split(/[?#]/)[0]);
  if (path === "" || path.endsWith("/")) path += "index.html";
  if (path in OFFLINE.media) event.respondWith(media(request, path));
  else if (path in OFFLINE.pages) event.respondWith(page(request, path));
  else if (request.mode === "navigate") event.respondWith(fetch(request).catch(notSaved));
});

// Pages: the newest copy when there is a connection, or the saved one if it fails or is very slow.
async function page(request, path) {
  const saved = await caches.match(keyFor(path, OFFLINE.pages));
  if (!saved) return fetch(request);
  const online = fetch(request).then((response) => (response.ok || response.type === "opaqueredirect" ? response : saved.clone()));
  const slow = new Promise((resolve) => setTimeout(() => resolve(saved.clone()), 3000));
  return Promise.race([online, slow]).catch(() => saved);
}

// PDFs and videos: the saved copy if it is current, then the network, then an older saved copy.
async function media(request, path) {
  const cache = await caches.open(MEDIA);
  const current = await cache.match(keyFor(path, OFFLINE.media));
  if (current) return part(request, current);
  try {
    return await fetch(request);
  } catch (error) {
    const older = await cache.match(ROOT + path, { ignoreSearch: true });
    if (older) return part(request, older);
    if (request.mode === "navigate") return notSaved();
    throw error;
  }
}

// Video players ask for parts of a file, and Safari won't play a video without them.
async function part(request, response) {
  const range = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") || "");
  if (!range || (!range[1] && !range[2])) return response;
  const blob = await response.blob();
  const start = range[1] ? Number(range[1]) : Math.max(0, blob.size - Number(range[2]));
  const end = range[1] && range[2] ? Math.min(Number(range[2]), blob.size - 1) : blob.size - 1;
  if (start > end) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${blob.size}` } });
  return new Response(blob.slice(start, end + 1), {
    status: 206,
    headers: {
      "Content-Type": response.headers.get("Content-Type"),
      "Content-Length": String(end - start + 1),
      "Content-Range": `bytes ${start}-${end}/${blob.size}`,
      "Accept-Ranges": "bytes",
    },
  });
}

function notSaved() {
  return new Response(`<!DOCTYPE html><html lang="en-AU"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Not saved for offline use</title>
<style>:root{color-scheme:light dark}body{font:16px/1.6 system-ui,sans-serif;max-width:36rem;margin:3rem auto;padding:0 1rem}</style>
<h1>Not saved on this device</h1>
<p>You're offline, and this file hasn't been saved. Connect to the internet, then save it from the home page.</p>
<p lang="bn">আপনি অফলাইনে আছেন, আর এই ফাইলটি সেভ করা নেই। ইন্টারনেটে যুক্ত হয়ে হোম পেজ থেকে সেভ করুন।</p>
<p><a href="${ROOT}index.html">Home / হোম</a></p></html>`, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } });
}
