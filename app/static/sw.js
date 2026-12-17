/* Service worker: permite usar as listas guardadas sem ligação ao PC. */
const SHELL = "tabvault-app-v4";
const FICHEIROS = "tablaturas-ficheiros-v1";
const SHELL_URLS = ["/", "/index.html", "/app.js", "/style.css", "/manifest.webmanifest", "/icon.svg", "/icon-32.png", "/icon-180.png", "/icon-192.png", "/icon-512.png", "/icones/palco.svg", "/icones/madeira.svg", "/icones/estudio.svg"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => c.addAll(SHELL_URLS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

function comTempo(promise, ms) {
  return Promise.race([promise, new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), ms))]);
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin) return;

  // ficheiros de músicas: primeiro a cópia guardada no telemóvel (rápido em palco)
  if (/^\/api\/(ficheiro|texto|info)\/[0-9a-f]{16}$/.test(url.pathname)) {
    if (req.cache === "no-store") return; // pedido explícito de atualização
    e.respondWith(caches.open(FICHEIROS).then(async (c) => (await c.match(req)) || fetch(req)));
    return;
  }
  if (url.pathname.startsWith("/api/")) {
    // resto da API: só rede, desiste depressa quando o PC não está acessível
    e.respondWith(comTempo(fetch(req), 5000).catch(() => Response.error()));
    return;
  }
  // app em si: rede primeiro (para receber atualizações), cópia local se falhar
  e.respondWith((async () => {
    const cache = await caches.open(SHELL);
    try {
      const r = await comTempo(fetch(req), 4000);
      if (r.ok) cache.put(req, r.clone());
      return r;
    } catch {
      return (await cache.match(req)) || (await cache.match("/index.html")) || Response.error();
    }
  })());
});
