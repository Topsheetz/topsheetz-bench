// TopSheetz Bench offline support. Pages load fresh from the web when online and fall back to the
// saved copy when offline or after 3 seconds on a slow connection, so updates show up on the next open. Bump CACHE when files change.
const CACHE = "ts-bench-1.29.0";
const SHELL = ["./","index.html","manifest.webmanifest","logo-192.png","logo-512.png","logo-mask-512.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n !== CACHE).map(n => caches.delete(n)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (u.origin !== location.origin || e.request.method !== "GET") return;   // Google and weather calls go straight to the network
  if (e.request.mode === "navigate" || u.pathname.endsWith("/") || u.pathname.endsWith("index.html")) {
    // Try the web for a newer version, but never wait more than 3 seconds: on weak signal or Wi-Fi with no
    // internet, open the saved copy instead. A late download still saves the update for the next open.
    const net = fetch(e.request, {cache: "no-cache"}).then(r => { if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put("index.html", copy)); } return r; });
    e.waitUntil(net.catch(() => {}));
    e.respondWith(caches.match("index.html").then(saved => {
      if (!saved) return net;                                   // first visit: nothing saved yet, so wait for the web
      const timeout = new Promise(res => setTimeout(() => res(saved), 3000));
      return Promise.race([net.then(r => r.ok ? r : saved).catch(() => saved), timeout]);
    }));
    return;
  }
  e.respondWith(caches.match(e.request, {ignoreSearch:true}).then(r => r || fetch(e.request)));
});
