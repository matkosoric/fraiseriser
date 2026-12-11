/* Service worker: lets the app open offline and be installed on a phone's home screen.
   Online, every request goes to the network first, so new words and app changes show up
   at once; the copy kept here is used only when the network fails or is too slow. */
"use strict";

const CACHE = "fraiserizer";
const FILES = [
  "./", "index.html", "style.css", "app.js", "manifest.webmanifest",
  "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png",
  "../data/words.json", "../data/croatian.json", "../data/phrases.json", "../data/foreign.json", "../data/culture.json",
];
const SLOW_MS = 6000; // on a weak signal, fall back to the saved copy after this long

// Cache entries are stored without the query string, so "app.js?v=12" and "app.js" share one entry.
const keyFor = (url) => { const u = new URL(url); u.search = ""; return u.href; };

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await Promise.all(FILES.map(async (f) => {
      const url = new URL(f, self.location).href;
      try {
        const res = await fetch(url, { cache: "no-cache" });
        if (res.ok) await cache.put(keyFor(url), res);
      } catch (_) { /* offline during install: filled in on the next visit */ }
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const key = keyFor(req.url);
    const network = fetch(req).then(async (res) => {
      if (res.ok) await cache.put(key, res.clone());
      return res;
    });
    const saved = await cache.match(key);
    if (!saved) return network;
    // Network first, but don't keep a phone on a weak signal waiting.
    const slow = new Promise((resolve) => setTimeout(() => resolve(saved), SLOW_MS));
    return Promise.race([network.catch(() => saved), slow]);
  })());
});
