/* TabVault — app web (PC e Android). Sem dependências externas. */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const app = $("#app");
const OFFLINE_CACHE = "tablaturas-ficheiros-v1";
const TIPOS = { "": "Todos", texto: "Texto", chordpro: "ChordPro", guitarpro: "Guitar Pro", pdf: "PDF", musicxml: "MusicXML", imagem: "Imagem" };
const TEXTO_EXTS = ["texto", "chordpro"];

// ------------------------------------------------------------------ ícones (SVG próprios, herdam a cor do texto)
const ICONES = {
  pesquisar: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/>',
  explorar: '<path d="M6 3v18M6 8h5M6 16h5"/><rect x="11" y="5" width="9" height="6" rx="1.5"/><rect x="11" y="13" width="9" height="6" rx="1.5"/>',
  listas: '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
  enviar: '<path d="M12 20V9M7 14l5-5 5 5M5 4h14"/>',
  definicoes: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
  mais: '<path d="M12 5v14M5 12h14"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  pasta: '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2h7.5A2.5 2.5 0 0 1 21 9.5v7a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5z"/>',
  virtual: '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2h7.5A2.5 2.5 0 0 1 21 9.5v7a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5z" stroke-dasharray="3 2.4"/><path d="M12 10.5l.9 1.8 2 .3-1.45 1.4.35 2-1.8-.95-1.8.95.35-2-1.45-1.4 2-.3z" fill="currentColor" stroke="none"/>',
  tag: '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
  historico: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
  telemovel: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18h2"/>',
  atualizar: '<path d="M20 12a8 8 0 1 1-2.3-5.7L20 8.6"/><path d="M20 3v5.6h-5.6"/>',
  descarregar: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
  editar: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
  desfazer: '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
  play: '<path d="M7 4.5l12 7.5-12 7.5z" fill="currentColor"/>',
  pausa: '<path d="M8 5v14M16 5v14"/>',
  parar: '<rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/>',
  selecionar: '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M8.5 12.5l2.5 2.5 4.5-5.5"/>',
  expandir: '<path d="M7 9l5 5 5-5"/><path d="M7 4h10M7 20h10"/>',
  colapsar: '<path d="M7 15l5-5 5 5"/><path d="M7 4h10M7 20h10"/>',
  ficheiro: '<path d="M14 3H6.5A2.5 2.5 0 0 0 4 5.5v13A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V9z"/><path d="M14 3v6h6"/>',
  abrir: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
  tema: '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18z" fill="currentColor"/>',
  rolar: '<path d="M12 4v16M7 15l5 5 5-5"/>',
  mover: '<path d="M5 12h14M14 7l5 5-5 5"/>',
  arrastar: '<path d="M12 5v14M8 9l4-4 4 4M8 15l4 4 4-4"/>',
  palheta: '<path d="M12 2.5c-5 0-8.5 2-8.5 5.2 0 4.6 4.6 10.6 7.2 13.2a1.8 1.8 0 0 0 2.6 0c2.6-2.6 7.2-8.6 7.2-13.2 0-3.2-3.5-5.2-8.5-5.2z" fill="currentColor" stroke="none"/><path d="M8 8.2h8M8.6 11.2h6.8M9.6 14.2h4.8" stroke="var(--logo-linhas, #0008)" stroke-width="1.4"/>',
};
const I = new Proxy({}, {
  get: (_, nome) => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[nome] || ""}</svg>`,
});
function preencherIcones(raiz = document) {
  raiz.querySelectorAll("[data-icon]").forEach(el => { if (!el.firstChild) el.innerHTML = I[el.dataset.icon]; });
}

// ------------------------------------------------------------------ utilitários
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function h(html) { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content; }
function tamanho(n) { if (n == null) return ""; if (n < 1024) return n + " B"; if (n < 1048576) return (n / 1024).toFixed(0) + " KB"; return (n / 1048576).toFixed(1) + " MB"; }
function rotulo(f) { return f.artist ? `${f.artist} — ${f.title}` : f.title; }

const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem("tab." + k)) ?? d; } catch { return d; } },
  set(k, v) { localStorage.setItem("tab." + k, JSON.stringify(v)); },
};
const TEMAS = {
  palco: { nome: "Palco", desc: "Escuro, com âmbar de luz de palco. Cansa menos a vista à noite e em palco." },
  madeira: { nome: "Madeira", desc: "Claro e quente, papel creme e pau-rosa, como um caderno de música." },
  estudio: { nome: "Estúdio", desc: "Claro e moderno, branco limpo com violeta. Muito legível de dia." },
};
const prefs = Object.assign({ tamanho: 16, tema: "palco" }, store.get("prefs", {}));
if (!TEMAS[prefs.tema]) prefs.tema = "palco";
function guardarPrefs() { store.set("prefs", prefs); aplicarPrefs(); }
function aplicarPrefs() {
  document.documentElement.dataset.tema = prefs.tema;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", { palco: "#0f1115", madeira: "#2a1c13", estudio: "#ffffff" }[prefs.tema]);
  document.documentElement.style.setProperty("--font-size", prefs.tamanho + "px");
  const ic = `/icones/${prefs.tema}.svg`;
  const logo = document.getElementById("logo"); if (logo) logo.src = ic;
  const fav = document.getElementById("favicon"); if (fav) fav.href = ic;
}
aplicarPrefs();

let online = true;
function aviso(msg, ok = false) {
  const el = $("#aviso");
  el.hidden = !msg; el.textContent = msg || ""; el.classList.toggle("ok", ok);
}
function marcarOnline(v) {
  if (online === v) return;
  online = v;
  aviso(v ? "" : "Sem ligação ao PC — a mostrar só as listas guardadas no telemóvel.");
  if (v) enviarPendentes();
}

async function api(path, opts = {}) {
  let r;
  try {
    r = await fetch(path, opts);
  } catch (e) {
    marcarOnline(false);
    throw Object.assign(new Error("offline"), { offline: true });
  }
  marcarOnline(true);
  const ct = r.headers.get("content-type") || "";
  const body = ct.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error(body?.erro || `Erro ${r.status}`);
  return body;
}
const post = (p, obj, method = "POST") => api(p, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(obj || {}) });

// ------------------------------------------------------------------ armazenamento offline (telemóvel)
const podeOffline = "caches" in window && window.isSecureContext;
function listasOffline() { return store.get("offline", {}); }

async function guardarListaOffline(id, progresso) {
  const lista = await api(`/api/listas/${id}`);
  const cache = await caches.open(OFFLINE_CACHE);
  const itens = lista.itens.filter(i => i.disponivel);
  let feitos = 0;
  for (const it of itens) {
    const urls = [`/api/ficheiro/${it.key}`, `/api/info/${it.key}`];
    if (TEXTO_EXTS.includes(it.kind)) urls.push(`/api/texto/${it.key}`);
    for (const u of urls) {
      const r = await fetch(u, { cache: "no-store" });
      if (r.ok) await cache.put(u, r);
    }
    progresso?.(++feitos, itens.length);
  }
  if (itens.some(i => ["guitarpro", "musicxml"].includes(i.kind))) {
    // leitor de Guitar Pro também tem de ficar no telemóvel
    const at = "/vendor/alphatab/";
    await Promise.all([at + "alphaTab.min.js", at + "font/Bravura.woff2", at + "font/Bravura.woff", at + "soundfont/sonivox.sf2"]
      .map(u => fetch(u).catch(() => null)));
  }
  const todas = listasOffline();
  todas[id] = { ...lista, guardada: Date.now() };
  store.set("offline", todas);
  await limparCache();
  return lista;
}
async function removerListaOffline(id) {
  const todas = listasOffline(); delete todas[id]; store.set("offline", todas);
  await limparCache();
}
async function limparCache() {
  // apaga do telemóvel ficheiros que já não pertencem a nenhuma lista guardada
  if (!podeOffline) return;
  const precisos = new Set();
  for (const l of Object.values(listasOffline())) for (const i of l.itens) precisos.add(i.key);
  const cache = await caches.open(OFFLINE_CACHE);
  for (const req of await cache.keys()) {
    const m = new URL(req.url).pathname.match(/\/api\/\w+\/([0-9a-f]{16})$/);
    if (m && !precisos.has(m[1])) await cache.delete(req);
  }
}
async function atualizarTodasOffline() {
  for (const id of Object.keys(listasOffline())) {
    try { await guardarListaOffline(id); } catch (e) { if (e.offline) return; }
  }
}
function infoOffline(key) {
  for (const l of Object.values(listasOffline())) {
    const it = l.itens.find(i => i.key === key);
    if (it) return { ...it, filename: it.filename || it.label + it.ext };
  }
  return null;
}

// Cópias editadas no telemóvel sem ligação: ficam em fila e seguem para o PC depois.
async function enviarFicheiro(nome, dados) {
  return api("/api/enviar", { method: "POST", headers: { "X-Nome": encodeURIComponent(nome) }, body: dados });
}
async function enviarPendentes() {
  const fila = store.get("pendentes", []);
  if (!fila.length) return;
  const resto = [];
  for (const p of fila) {
    try { await enviarFicheiro(p.nome, new Blob([p.texto], { type: "text/plain" })); }
    catch { resto.push(p); }
  }
  store.set("pendentes", resto);
  if (resto.length < fila.length) aviso(`${fila.length - resto.length} cópia(s) editada(s) enviada(s) para o PC.`, true);
}

// ------------------------------------------------------------------ acordes / transposição
const NOTAS_S = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const NOTAS_B = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];
const IDX = { C: 0, "B#": 0, "C#": 1, Db: 1, D: 2, "D#": 3, Eb: 3, E: 4, Fb: 4, "E#": 5, F: 5, "F#": 6, Gb: 6, G: 7, "G#": 8, Ab: 8, A: 9, "A#": 10, Bb: 10, B: 11, Cb: 11 };
const RE_ACORDE = /^[A-G][#b]?(?:m|min|maj|M|dim|aug|sus|add|º|°|\+|-)?[0-9]*(?:\([^)]*\))?(?:(?:sus|add|maj|M|b|#|\+|-)?[0-9]+)*(?:\/[A-G][#b]?)?$/;
const OUTROS_TOKENS = /^(?:\||\|\||x\d+|\d+x|N\.?C\.?|-+|\(|\)|%|\.{2,}|\/)$/i;

function transporNota(n, semi, bemois) {
  const i = IDX[n]; if (i == null) return n;
  return (bemois ? NOTAS_B : NOTAS_S)[(i + semi + 120) % 12];
}
function transporAcorde(ac, semi) {
  if (!semi) return ac;
  return ac.replace(/^([A-G][#b]?)/, (m) => transporNota(m, semi, m.includes("b")))
           .replace(/\/([A-G][#b]?)/, (m, n) => "/" + transporNota(n, semi, n.includes("b")));
}
function linhaDeAcordes(linha) {
  const tokens = linha.trim().split(/\s+/).filter(Boolean);
  if (!tokens.length) return false;
  let acordes = 0;
  for (const t of tokens) {
    if (RE_ACORDE.test(t)) acordes++;
    else if (!OUTROS_TOKENS.test(t)) return false;
  }
  return acordes > 0;
}
function transporLinha(linha, semi) {
  // mantém as colunas o mais possível alinhadas com a letra
  let out = "", divida = 0;
  for (const parte of linha.split(/(\s+)/)) {
    if (/^\s+$/.test(parte)) {
      const n = Math.max(1, parte.length - divida); divida = Math.max(0, divida - (parte.length - 1));
      out += " ".repeat(n);
    } else if (parte) {
      const novo = RE_ACORDE.test(parte) ? transporAcorde(parte, semi) : parte;
      divida += novo.length - parte.length;
      out += `\u0000${novo}\u0001`;
    }
  }
  return esc(out).replace(/\u0000([^\u0001]*)\u0001/g, (m, a) => RE_ACORDE.test(a) ? `<span class="ac">${a}</span>` : a);
}
function renderTexto(texto, semi) {
  return texto.split(/\r?\n/).map(l => linhaDeAcordes(l) ? transporLinha(l, semi) : esc(l)).join("\n");
}
function renderChordPro(texto, semi) {
  let html = "", emRefrao = false, emTab = false;
  for (const linha of texto.split(/\r?\n/)) {
    const d = linha.match(/^\s*\{\s*([\w_]+)\s*(?:[:\s]\s*(.*?))?\s*\}\s*$/);
    if (d) {
      const k = d[1].toLowerCase(), v = d[2] || "";
      if (["soc", "start_of_chorus"].includes(k)) { html += `<div class="refrao">`; emRefrao = true; }
      else if (["eoc", "end_of_chorus"].includes(k) && emRefrao) { html += `</div>`; emRefrao = false; }
      else if (["sot", "start_of_tab"].includes(k)) { html += `<pre>`; emTab = true; }
      else if (["eot", "end_of_tab"].includes(k)) { html += `</pre>`; emTab = false; }
      else if (["c", "comment", "ci", "comment_italic", "cb", "comment_box", "chorus"].includes(k)) html += `<div><span class="coment">${esc(v || "Refrão")}</span></div>`;
      else if (["capo"].includes(k)) html += `<div><span class="coment">Capo ${esc(v)}</span></div>`;
      continue; // title/artist/etc. já aparecem no cabeçalho
    }
    if (emTab) { html += esc(linha) + "\n"; continue; }
    if (!linha.trim()) { html += `<div class="vazia"></div>`; continue; }
    if (!linha.includes("[")) { html += `<div class="l"><span class="s"><span>${esc(linha)}</span></span></div>`; continue; }
    const partes = linha.split(/\[([^\]]*)\]/);
    let seg = `<span class="s"><span class="c"></span><span>${esc(partes[0])}</span></span>`;
    if (!partes[0]) seg = "";
    for (let i = 1; i < partes.length; i += 2) {
      const ac = transporAcorde(partes[i], semi), txt = partes[i + 1] || "";
      seg += `<span class="s"><span class="c">${esc(ac)}</span><span>${esc(txt) || " "}</span></span>`;
    }
    html += `<div class="l">${seg}</div>`;
  }
  if (emRefrao) html += "</div>";
  return html;
}

// ------------------------------------------------------------------ diálogo "adicionar à lista"
async function dialogoLista(itens) {
  const dlg = $("#dlg-lista");
  let listas;
  try { listas = await api("/api/listas"); } catch (e) { alert("Só é possível mudar listas com ligação ao PC."); return; }
  $(".dlg-nome", dlg).textContent = itens.length === 1 ? rotulo(itens[0]) : `${itens.length} ficheiros`;
  const box = $(".dlg-listas", dlg);
  box.innerHTML = listas.length ? "" : `<p class="muted peq">Ainda não há listas. Cria uma abaixo.</p>`;
  for (const l of listas) {
    const b = h(`<button type="button" class="sec">${esc(l.name)} <span class="muted">${l.n}</span></button>`).firstChild;
    b.onclick = async () => { await post(`/api/listas/${l.id}/itens`, { chaves: itens.map(i => i.key) }); dlg.close(); aviso(`Adicionado a «${l.name}».`, true); setTimeout(() => aviso(""), 2500); };
    box.append(b);
  }
  const form = $("form", dlg); form.reset();
  form.onsubmit = async (ev) => {
    if (ev.submitter?.value !== "nova") return;
    ev.preventDefault();
    const nome = form.nova.value.trim(); if (!nome) return;
    const { id } = await post("/api/listas", { nome });
    await post(`/api/listas/${id}/itens`, { chaves: itens.map(i => i.key) });
    dlg.close(); aviso(`Criada a lista «${nome}».`, true); setTimeout(() => aviso(""), 2500);
  };
  dlg.showModal();
}

function itemFicheiro(f, extra = "") {
  const sub = [f.artist, f.album, f.genre, f.source === "recebidos" ? "cópia recebida do telemóvel" : "", f.relpath].filter(Boolean).join(" · ");
  const li = h(`<li>
    <span class="tipo ${esc(f.kind)}">${esc(f.ext.replace(".", ""))}</span>
    <a class="principal" href="#/ver/${f.key}${extra}">
      <div class="titulo">${esc(f.title)}</div>
      <div class="sub">${esc(sub)}</div>
      ${f.trecho ? `<div class="trecho">${esc(f.trecho).replace(/«/g, "<b>").replace(/»/g, "</b>")}</div>` : ""}
    </a>
    <button class="sec peq" title="Adicionar a uma lista">${I.mais} Lista</button></li>`).firstChild;
  li.querySelector("button").onclick = () => dialogoLista([f]);
  return li;
}

// ------------------------------------------------------------------ vistas
const vistas = {};

vistas.pesquisa = async (params) => {
  const q = params.get("q") || "", tipo = params.get("tipo") || "";
  app.innerHTML = `
    <form class="pesquisa"><input type="search" name="q" placeholder="Música, artista ou letra…" value="${esc(q)}" autocomplete="off" autofocus>
      <button>Pesquisar</button></form>
    <div class="chips">${Object.entries(TIPOS).map(([k, v]) => `<button type="button" class="chip ${k === tipo ? "ativo" : ""}" data-tipo="${k}">${v}</button>`).join("")}</div>
    <div id="res"><p class="muted">A carregar…</p></div>`;
  const form = $("form", app);
  const ir = (t = tipo) => { location.hash = `#/?q=${encodeURIComponent(form.q.value)}&tipo=${t}`; };
  form.onsubmit = (e) => { e.preventDefault(); ir(); };
  let t; form.q.oninput = () => { clearTimeout(t); t = setTimeout(() => buscar(form.q.value), 250); };
  app.querySelectorAll(".chip").forEach(b => b.onclick = () => ir(b.dataset.tipo));
  const res = $("#res");
  async function buscar(texto) {
    try {
      const r = await api(`/api/pesquisa?q=${encodeURIComponent(texto)}&tipo=${tipo}`);
      if (!r.length) { res.innerHTML = `<div class="vazio">${texto ? "Nada encontrado." : "O índice está vazio. Confirma a pasta do arquivo em Definições."}</div>`; return; }
      const ul = h(`<ul class="lista"></ul>`).firstChild;
      r.forEach(f => ul.append(itemFicheiro(f)));
      res.innerHTML = `<p class="muted peq">${r.length === 200 ? "Primeiros 200 resultados" : r.length + " resultado(s)"}</p>`;
      res.append(ul);
    } catch (e) {
      if (e.offline) return vistas.listas(params);
      res.innerHTML = `<p class="erro-txt">${esc(e.message)}</p>`;
    }
  }
  buscar(q);
};

// ------------------------------------------------------------------ escolher (diálogo genérico)
function escolher({ titulo, texto = "", opcoes, criar = null, placeholderCriar = "Criar nova…" }) {
  const dlg = $("#dlg-escolher"), form = $("form", dlg);
  form.reset();
  $(".dlg-titulo", dlg).textContent = titulo;
  $(".dlg-texto", dlg).textContent = texto;
  $(".dlg-criar", dlg).hidden = !criar;
  form.novo.placeholder = placeholderCriar;
  form.filtro.hidden = opcoes.length < 8;
  const box = $(".dlg-opcoes", dlg);
  return new Promise((resolve) => {
    let feito = false;
    const fim = (v) => { if (feito) return; feito = true; dlg.close(); resolve(v); };
    const desenhar = () => {
      const f = form.filtro.value.toLowerCase();
      box.innerHTML = "";
      const vis = opcoes.filter(o => !f || o.rotulo.toLowerCase().includes(f));
      if (!vis.length) box.innerHTML = `<p class="muted peq">Nada para escolher.</p>`;
      for (const o of vis.slice(0, 300)) {
        const b = h(`<button type="button" class="sec">${esc(o.rotulo)}</button>`).firstChild;
        b.onclick = () => fim(o.valor);
        box.append(b);
      }
    };
    form.filtro.oninput = desenhar;
    desenhar();
    form.onsubmit = async (ev) => {
      if (ev.submitter?.value !== "criar") return;
      ev.preventDefault();
      const nome = form.novo.value.trim(); if (!nome) return;
      try { fim(await criar(nome)); } catch (e) { alert(e.message); }
    };
    dlg.onclose = () => fim(null);
    dlg.showModal();
  });
}

let estadoCache = null;
async function estado() { return estadoCache ??= await api("/api/estado"); }
const juntar = (a, b) => (a ? `${a}/${b}` : b);
const paiDe = (p) => p.includes("/") ? p.slice(0, p.lastIndexOf("/")) : "";
const nomeDe = (p) => p.split("/").pop();

async function escolherPastaVirtual(titulo) {
  const todas = await api("/api/virtuais");
  return escolher({
    titulo, opcoes: todas.map(v => ({ valor: v.id, rotulo: v.caminho })), placeholderCriar: "Nova pasta virtual (na raiz)…",
    criar: async (nome) => (await post("/api/virtuais", { nome })).id,
  });
}
async function escolherPastaDisco(titulo, texto) {
  const todas = await api("/api/disco/pastas");
  return escolher({
    titulo, texto, opcoes: todas.map(p => ({ valor: p, rotulo: p ? p.replaceAll("/", " › ") : "(pasta principal do arquivo)" })),
  });
}
async function moverNoDisco(caminhos, destino) {
  const r = await post("/api/disco/mover", { caminhos, destino });
  if (r.erros.length) alert("Não foi possível mover:\n" + r.erros.map(e => `• ${e.caminho}: ${e.erro}`).join("\n"));
  return r;
}
function chips(fonte) {
  const c = (id, rot, href) => `<a class="chip ${fonte === id ? "ativo" : ""}" href="${href}">${rot}</a>`;
  return `<div class="chips">${c("arvore", I.explorar + " Árvore", "#/arvore")}${c("arquivo", I.pasta + " Arquivo", "#/pastas")}${c("virtuais", I.virtual + " Pastas virtuais", "#/virtuais")}${c("tags", I.tag + " Tags", "#/tags")}${c("recebidos", I.telemovel + " Recebidos", "#/pastas?fonte=recebidos")}${c("historico", I.historico + " Histórico", "#/historico")}</div>`;
}
const aviso2 = (m) => { aviso(m, true); setTimeout(() => aviso(""), 2500); };

let selecionar = false;
vistas.pastas = async (params) => {
  const fonte = params.get("fonte") || "arquivo", pasta = params.get("pasta") || "";
  const [r, st] = await Promise.all([api(`/api/pastas?fonte=${fonte}&pasta=${encodeURIComponent(pasta)}`), estado()]);
  const podeDisco = fonte === "arquivo" && st.organizar_disco;
  const partes = pasta ? pasta.split("/") : [];
  const nomeRaiz = fonte === "arquivo" ? "Arquivo" : "Recebidos do telemóvel";
  const urlPasta = (p) => `#/pastas?fonte=${fonte}&pasta=${encodeURIComponent(p)}`;
  let mig = `<a href="#/pastas?fonte=${fonte}">${nomeRaiz}</a>`;
  partes.forEach((p, i) => { mig += ` / <a href="${urlPasta(partes.slice(0, i + 1).join("/"))}">${esc(p)}</a>`; });
  app.innerHTML = `${chips(fonte)}
    <div class="migalhas">${mig}</div>
    ${fonte === "arquivo" ? `<div class="barra-acoes">
      <button class="sec peq" id="sel">${I.selecionar} ${selecionar ? "Terminar seleção" : "Selecionar"}</button>
      ${podeDisco ? `<button class="sec peq" id="mk">${I.mais} Nova pasta no disco</button>
        ${pasta ? `<button class="sec peq" id="ren">Mudar nome desta pasta</button><button class="sec peq" id="mv">Mover esta pasta…</button>` : ""}` : ""}
    </div>` : ""}
    <div id="conteudo"></div>`;
  const c = $("#conteudo");
  if (!r.pastas.length && !r.ficheiros.length) c.innerHTML = `<div class="vazio">Pasta vazia.</div>`;
  else {
    const ul = h(`<ul class="lista"></ul>`).firstChild;
    for (const p of r.pastas) {
      const caminho = juntar(pasta, p.nome);
      ul.append(h(`<li>${selecionar ? `<input type="checkbox" data-pasta="${esc(caminho)}">` : ""}<span class="ico-caixa">${I.pasta}</span><a class="principal" href="${urlPasta(caminho)}">
        <div class="titulo">${esc(p.nome)}</div><div class="sub">${p.n ? p.n + " ficheiro(s)" : "sem tablaturas"}</div></a></li>`));
    }
    for (const f of r.ficheiros) {
      const li = itemFicheiro(f);
      if (selecionar) li.prepend(h(`<input type="checkbox" data-key="${f.key}" data-rel="${esc(f.relpath)}">`));
      ul.append(li);
    }
    c.append(ul);
  }
  if (selecionar) {
    const barra = h(`<div class="selecao"><span id="nsel">0 selecionados</span><span class="espaco"></span>
      ${podeDisco ? `<button id="s-mv">${I.mover} Mover no disco…</button>` : ""}
      <button id="s-vf">${I.virtual} Pasta virtual</button><button id="s-tag">${I.tag} Tag</button><button id="s-gen">Género…</button><button id="s-lista">${I.mais} Lista</button></div>`);
    c.append(barra);
    const marcados = () => [...app.querySelectorAll("input[type=checkbox]:checked")];
    const chaves = () => marcados().filter(x => x.dataset.key).map(x => ({ key: x.dataset.key }));
    app.querySelectorAll("input[type=checkbox]").forEach(x => x.onchange = () => { $("#nsel").textContent = `${marcados().length} selecionados`; });
    const precisa = (lista) => { if (!lista.length) { alert("Seleciona primeiro um ou mais ficheiros."); return false; } return true; };
    const mvB = $("#s-mv");
    if (mvB) mvB.onclick = async () => {
      const caminhos = marcados().map(x => x.dataset.rel || x.dataset.pasta);
      if (!precisa(caminhos)) return;
      const destino = await escolherPastaDisco(`Mover ${caminhos.length} item(s) para…`, "Os ficheiros são movidos no disco. Nada é apagado nem substituído, e podes desfazer no Histórico.");
      if (destino == null) return;
      const res = await moverNoDisco(caminhos, destino);
      if (res.feitos.length) aviso2(`${res.feitos.length} item(s) movido(s).`);
      route();
    };
    $("#s-vf").onclick = async () => {
      const ks = chaves(); if (!precisa(ks)) return;
      const id = await escolherPastaVirtual(`Pôr ${ks.length} ficheiro(s) na pasta virtual…`); if (id == null) return;
      await post(`/api/virtuais/${id}/itens`, { chaves: ks.map(k => k.key) }); aviso2("Adicionado à pasta virtual.");
    };
    $("#s-tag").onclick = async () => {
      const ks = chaves(); if (!precisa(ks)) return;
      const tags = await api("/api/tags");
      const tag = await escolher({ titulo: `Tag para ${ks.length} ficheiro(s)`, opcoes: tags.map(t => ({ valor: t.tag, rotulo: t.tag })), placeholderCriar: "Nova tag (ex.: Drop D)…", criar: async (n) => n });
      if (!tag) return;
      await post("/api/tags", { chaves: ks.map(k => k.key), tag }); aviso2(`Tag «${tag}» adicionada.`);
    };
    $("#s-gen").onclick = async () => {
      const ks = chaves(); if (!precisa(ks)) return;
      const gen = await api("/api/generos");
      const g = await escolher({ titulo: `Género para ${ks.length} ficheiro(s)`, texto: "Fica só na app; os ficheiros não são alterados.", opcoes: gen.map(x => ({ valor: x, rotulo: x })), placeholderCriar: "Novo género…", criar: async (n) => n });
      if (!g) return;
      await post("/api/dados-musica", { chaves: ks.map(k => k.key), valores: { genre: g } }); aviso2(`Género «${g}» aplicado.`);
    };
    $("#s-lista").onclick = () => { const ks = chaves(); if (precisa(ks)) dialogoLista(ks.map(k => r.ficheiros.find(f => f.key === k.key))); };
  } else if (r.ficheiros.length > 1) {
    const b = h(`<p><button class="sec">${I.mais} Adicionar os ${r.ficheiros.length} ficheiros desta pasta a uma lista</button></p>`);
    b.querySelector("button").onclick = () => dialogoLista(r.ficheiros);
    c.append(b);
  }
  const sel = $("#sel"); if (sel) sel.onclick = () => { selecionar = !selecionar; route(); };
  const mk = $("#mk");
  if (mk) mk.onclick = async () => {
    const nome = prompt(`Nome da nova pasta${pasta ? ` dentro de «${nomeDe(pasta)}»` : ""}:`); if (!nome) return;
    try { await post("/api/disco/criar-pasta", { pasta, nome }); route(); } catch (e) { alert(e.message); }
  };
  const ren = $("#ren");
  if (ren) ren.onclick = async () => {
    const nome = prompt("Novo nome da pasta:", nomeDe(pasta)); if (!nome || nome === nomeDe(pasta)) return;
    try { const x = await post("/api/disco/mudar-nome", { caminho: pasta, nome }); location.hash = urlPasta(x.caminho); } catch (e) { alert(e.message); }
  };
  const mv = $("#mv");
  if (mv) mv.onclick = async () => {
    const destino = await escolherPastaDisco(`Mover a pasta «${nomeDe(pasta)}» para…`, "Nada é apagado nem substituído, e podes desfazer no Histórico.");
    if (destino == null) return;
    const res = await moverNoDisco([pasta], destino);
    if (res.feitos.length) location.hash = urlPasta(res.feitos[0].para);
  };
};

// ------------------------------------------------------------------ árvore (vistas: artista, género, álbum, …)
const VISTAS = { artista: "Artista", genero: "Género", album: "Artista › Álbum", alfabetica: "A–Z", pastas: "Pastas do disco", virtuais: "Pastas virtuais" };
const semAcentos = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

function filtrarArvore(n, q) {
  if (!q) return n;
  const ok = (f) => semAcentos([f.title, f.artist, f.album, f.genre, f.filename].join(" ")).includes(q);
  const filhos = n.filhos.map(c => semAcentos(c.nome).includes(q) ? c : filtrarArvore(c, q)).filter(c => c && c.n);
  const ficheiros = n.ficheiros.filter(ok);
  const total = ficheiros.length + filhos.reduce((a, c) => a + c.n, 0);
  return { ...n, filhos, ficheiros, n: total };
}

vistas.arvore = async (params) => {
  const vista = params.get("vista") || store.get("vista", "artista");
  store.set("vista", vista);
  const arv = await api(`/api/arvore?vista=${vista}`);
  app.innerHTML = `${chips("arvore")}
    <div class="linha" style="margin-bottom:.6em">
      <select id="vista" style="width:auto">${Object.entries(VISTAS).map(([k, v]) => `<option value="${k}" ${k === vista ? "selected" : ""}>Ver por: ${v}</option>`).join("")}</select>
      <input type="search" id="filtro" placeholder="Filtrar…" style="flex:1;min-width:8em" autocomplete="off">
    </div>
    <div class="barra-acoes"><button class="sec peq" id="abrir">${I.expandir} Expandir tudo</button><button class="sec peq" id="fechar">${I.colapsar} Colapsar tudo</button>
      <span class="muted peq" id="total"></span></div>
    <div id="arvore" class="arvore"></div>`;
  $("#vista").onchange = (e) => { location.hash = `#/arvore?vista=${e.target.value}`; };
  const box = $("#arvore");

  const rotuloFicheiro = (f) => {
    if (vista === "alfabetica" || vista === "virtuais" || vista === "pastas") return [f.title, f.artist];
    return [f.title, vista === "genero" || vista === "artista" ? f.album : ""];
  };
  function ramo(n, abrirTudo) {
    const d = h(`<details><summary><span class="pasta-nome">${esc(n.nome)}</span> <span class="muted peq">${n.n}</span></summary><div class="ramo"></div></details>`).firstChild;
    let feito = false;
    const encher = () => {
      if (feito) return; feito = true;
      const r = d.querySelector(".ramo");
      n.filhos.forEach(c => r.append(ramo(c, abrirTudo)));
      if (n.ficheiros.length) {
        const ul = h(`<ul class="folhas"></ul>`).firstChild;
        for (const f of n.ficheiros) {
          const [a, b] = rotuloFicheiro(f);
          ul.append(h(`<li><span class="tipo ${esc(f.kind)}">${esc(f.ext.replace(".", ""))}</span>
            <a href="#/ver/${f.key}">${esc(a)}${b ? ` <span class="muted">· ${esc(b)}</span>` : ""}</a></li>`));
        }
        r.append(ul);
      }
    };
    d.addEventListener("toggle", () => { if (d.open) encher(); });
    if (abrirTudo) { d.open = true; encher(); }
    return d;
  }
  function desenhar(abrirTudo = false) {
    const q = semAcentos($("#filtro").value.trim());
    const n = filtrarArvore(arv, q);
    box.innerHTML = "";
    $("#total").textContent = `${n.n} ficheiro(s)`;
    if (!n.n) { box.innerHTML = `<div class="vazio">${q ? "Nada encontrado." : vista === "virtuais" ? "Ainda não há pastas virtuais." : "Sem ficheiros."}</div>`; return; }
    const abrir = abrirTudo || (q && n.n <= 300);   // ao filtrar, abre os resultados
    n.filhos.forEach(c => box.append(ramo(c, abrir)));
    if (n.ficheiros.length) box.append(ramo({ nome: vista === "pastas" ? "(pasta principal)" : "(outros)", filhos: [], ficheiros: n.ficheiros, n: n.ficheiros.length }, abrir));
  }
  let t; $("#filtro").oninput = () => { clearTimeout(t); t = setTimeout(() => desenhar(), 200); };
  $("#abrir").onclick = () => { if (arv.n > 3000 && !confirm(`Expandir ${arv.n} ficheiros pode ficar lento. Continuar?`)) return; desenhar(true); };
  $("#fechar").onclick = () => box.querySelectorAll("details").forEach(d => { d.open = false; });
  desenhar();
};


vistas.virtuais = async (params, id) => {
  id = +id || 0;
  const r = id ? await api(`/api/virtuais/${id}`) : { id: 0, trilho: [], pastas: (await api("/api/virtuais")).filter(v => !v.parent_id), ficheiros: [] };
  let mig = `<a href="#/virtuais">Pastas virtuais</a>`;
  r.trilho.forEach(t => { mig += ` / <a href="#/virtuais/${t.id}">${esc(t.name)}</a>`; });
  app.innerHTML = `${chips("virtuais")}
    <div class="migalhas">${mig}</div>
    <p class="muted peq">${id ? "" : "As pastas virtuais só existem na app: organizam as tuas tablaturas de outra maneira (ex.: Rock › Anos 80) sem mexer no disco. Um ficheiro pode estar em várias."}</p>
    <div class="barra-acoes"><button class="sec peq" id="nova">${I.mais} ${id ? "Subpasta" : "Pasta virtual"}</button>
      ${id ? `<button class="sec peq" id="ren">Mudar nome</button><button class="sec peq" id="mv">Mover…</button><button class="sec peq" id="del">Apagar pasta virtual</button>` : ""}</div>
    <div id="conteudo"></div>`;
  const c = $("#conteudo");
  if (!r.pastas.length && !r.ficheiros.length) c.innerHTML = `<div class="vazio">${id ? "Vazia. Junta ficheiros com «Organizar» ao abrir uma música, ou com «Selecionar» nas pastas do arquivo." : "Ainda não há pastas virtuais."}</div>`;
  else {
    const ul = h(`<ul class="lista"></ul>`).firstChild;
    for (const p of r.pastas) ul.append(h(`<li><span class="ico-caixa vf">${I.virtual}</span><a class="principal" href="#/virtuais/${p.id}"><div class="titulo">${esc(p.name)}</div><div class="sub">${p.n} ficheiro(s)</div></a></li>`));
    for (const f of r.ficheiros) {
      let li;
      if (f.disponivel) li = itemFicheiro(f);
      else li = h(`<li><span class="tipo">?</span><span class="principal"><div class="titulo muted">Ficheiro não encontrado</div><div class="sub">Pode ter sido apagado ou o disco está desligado</div></span></li>`).firstChild;
      const b = h(`<button class="sec peq" title="Tirar desta pasta virtual">${I.x}</button>`).firstChild;
      b.onclick = async () => { await api(`/api/virtuais/${id}/itens/${f.key}`, { method: "DELETE" }); route(); };
      li.append(b); ul.append(li);
    }
    c.append(ul);
  }
  $("#nova").onclick = async () => { const nome = prompt("Nome da pasta virtual:"); if (!nome) return; const x = await post("/api/virtuais", { nome, pai: id || null }); location.hash = `#/virtuais/${x.id}`; };
  if (!id) return;
  const atual = r.trilho[r.trilho.length - 1];
  $("#ren").onclick = async () => { const nome = prompt("Novo nome:", atual.name); if (nome) { await post(`/api/virtuais/${id}`, { nome }, "PUT"); route(); } };
  $("#mv").onclick = async () => {
    const todas = await api("/api/virtuais");
    const pai = await escolher({ titulo: `Mover «${atual.name}» para dentro de…`, opcoes: [{ valor: 0, rotulo: "(raiz)" }, ...todas.filter(v => v.id !== id).map(v => ({ valor: v.id, rotulo: v.caminho }))] });
    if (pai == null) return;
    try { await post(`/api/virtuais/${id}`, { pai: pai || null }, "PUT"); route(); } catch (e) { alert(e.message); }
  };
  $("#del").onclick = async () => {
    if (!confirm(`Apagar a pasta virtual «${atual.name}» e as subpastas virtuais?\n\nOs ficheiros NÃO são apagados: só deixam de estar nesta pasta virtual.`)) return;
    await api(`/api/virtuais/${id}`, { method: "DELETE" });
    location.hash = r.trilho.length > 1 ? `#/virtuais/${r.trilho[r.trilho.length - 2].id}` : "#/virtuais";
  };
};

vistas.tags = async (params) => {
  const tag = params.get("tag");
  if (!tag) {
    const tags = await api("/api/tags");
    app.innerHTML = `${chips("tags")}
      <p class="muted peq">Tags são etiquetas livres (ex.: afinação, dificuldade, «para aprender»). Adicionas ao abrir uma música, em «Organizar». Também contam na pesquisa.</p>
      ${tags.length ? `<div class="nuvem">${tags.map(t => `<a class="etiqueta" style="padding-right:.7em" href="#/tags?tag=${encodeURIComponent(t.tag)}">${esc(t.tag)} <span class="muted">${t.n}</span></a>`).join("")}</div>` : `<div class="vazio">Ainda não há tags.</div>`}`;
    return;
  }
  const fs = await api(`/api/tags/ficheiros?tag=${encodeURIComponent(tag)}`);
  app.innerHTML = `${chips("tags")}<div class="migalhas"><a href="#/tags">Tags</a> / ${esc(tag)}</div><div id="c"></div>`;
  const ul = h(`<ul class="lista"></ul>`).firstChild;
  fs.forEach(f => ul.append(itemFicheiro(f)));
  $("#c").append(fs.length ? ul : h(`<div class="vazio">Nenhum ficheiro com esta tag.</div>`));
};

vistas.historico = async () => {
  const ops = await api("/api/historico");
  const nomes = { criar_pasta: "Criar pasta", mover: "Mover", mudar_nome: "Mudar nome", desfazer: "Desfazer" };
  app.innerHTML = `${chips("historico")}
    <p class="muted peq">Tudo o que a app mudou no disco. Nada é apagado nem substituído. «Desfazer» volta a pôr o ficheiro ou a pasta onde estava. Este registo também fica em <code>dados\\historico.txt</code>.</p>
    <div id="c"></div>`;
  if (!ops.length) { $("#c").innerHTML = `<div class="vazio">Ainda não houve alterações no disco.</div>`; return; }
  const ul = h(`<ul class="lista hist"></ul>`).firstChild;
  for (const o of ops) {
    const quando = new Date(o.time * 1000).toLocaleString("pt-PT");
    const desc = o.op === "criar_pasta" ? esc(o.destino) : `${esc(o.origem)}<br>→ ${esc(o.destino)}`;
    const li = h(`<li><div class="principal ${o.desfeita_por ? "desfeita" : ""}"><div class="titulo">${nomes[o.op] || o.op} ${o.tipo === "pasta" ? "(pasta)" : ""}</div>
      <div class="sub caminho" style="white-space:normal">${desc}</div><div class="sub">${quando}${o.desfaz ? ` · desfez a operação nº ${o.desfaz}` : ""}${o.desfeita_por ? " · desfeita" : ""}</div></div>
      ${!o.desfeita_por && o.op !== "criar_pasta" ? `<button class="sec peq">${I.desfazer} Desfazer</button>` : ""}</li>`).firstChild;
    const b = li.querySelector("button");
    if (b) b.onclick = async () => { try { await post(`/api/historico/${o.id}/desfazer`); aviso2("Desfeito."); route(); } catch (e) { alert(e.message); } };
    ul.append(li);
  }
  $("#c").append(ul);
};

async function painelOrganizar(f, el) {
  const st = await estado();
  const [tags, todasTags] = [f.tags || [], await api("/api/tags").catch(() => [])];
  const generos = await api("/api/generos").catch(() => []);
  const ed = f.editado || {};
  const campo = (k, rot) => `<label class="campo"><span class="peq muted">${rot}${k in ed ? " ✎" : ""}</span>
    <input type="text" name="${k}" value="${esc(f[k] || "")}" ${k === "genre" ? `list="o-gen" placeholder="ex.: Rock, Fado, Blues"` : ""}></label>`;
  el.innerHTML = `<div class="cartao"><h2>Organizar</h2>
    <form id="o-dados"><div class="peq muted">Dados da música <span title="Ficam só na app. O ficheiro não é alterado.">(só na app, o ficheiro não muda)</span></div>
      <div class="campos">${campo("artist", "Artista")}${campo("title", "Título")}${campo("album", "Álbum")}${campo("genre", "Género")}</div>
      <datalist id="o-gen">${generos.map(x => `<option value="${esc(x)}">`).join("")}</datalist>
      <div class="linha" style="margin:.4em 0 .9em"><button class="sec peq">Guardar dados</button>
        <span class="muted peq">Deixar artista ou título vazio volta ao valor automático. ✎ = editado na app.</span></div></form>
    <div class="peq muted">Tags</div>
    <div class="etiquetas" id="o-tags">${tags.map(t => `<span class="etiqueta">${esc(t)}<button data-t="${esc(t)}" title="Tirar">${I.x}</button></span>`).join("")}
      <form id="o-tagf" class="linha" style="flex:1;min-width:12em"><input type="text" name="t" list="o-dl" placeholder="Nova tag (ex.: Drop D)"><button class="sec peq" aria-label="Adicionar tag">${I.mais}</button></form>
      <datalist id="o-dl">${todasTags.map(t => `<option value="${esc(t.tag)}">`).join("")}</datalist></div>
    <div class="peq muted">Pastas virtuais</div>
    <div class="etiquetas">${(f.pastas_virtuais || []).map(v => `<span class="etiqueta vf"><a href="#/virtuais/${v.id}" style="text-decoration:none">${esc(v.caminho)}</a><button data-vf="${v.id}" title="Tirar">${I.x}</button></span>`).join("")}
      <button class="sec peq" id="o-vf">${I.virtual} Pasta virtual</button></div>
    ${f.source === "arquivo" && st.organizar_disco ? `<div class="peq muted">No disco</div>
      <div class="etiquetas"><button class="sec peq" id="o-ren">${I.editar} Mudar nome do ficheiro</button><button class="sec peq" id="o-mv">${I.mover} Mover para outra pasta…</button></div>` : ""}
  </div>`;
  const recarregar = () => route();
  $("#o-dados").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target), valores = {};
    for (const k of ["artist", "title", "album", "genre"]) if ((fd.get(k) || "") !== (f[k] || "")) valores[k] = fd.get(k);
    if (!Object.keys(valores).length) return;
    await post("/api/dados-musica", { chaves: [f.key], valores }); aviso2("Dados guardados."); recarregar();
  };
  el.querySelectorAll("[data-t]").forEach(b => b.onclick = async () => { await post("/api/tags/remover", { chave: f.key, tag: b.dataset.t }); recarregar(); });
  el.querySelectorAll("[data-vf]").forEach(b => b.onclick = async () => { await api(`/api/virtuais/${b.dataset.vf}/itens/${f.key}`, { method: "DELETE" }); recarregar(); });
  $("#o-tagf").onsubmit = async (e) => { e.preventDefault(); const t = e.target.t.value.trim(); if (!t) return; await post("/api/tags", { chaves: [f.key], tag: t }); recarregar(); };
  $("#o-vf").onclick = async () => { const id = await escolherPastaVirtual("Pôr na pasta virtual…"); if (id == null) return; await post(`/api/virtuais/${id}/itens`, { chaves: [f.key] }); recarregar(); };
  const irPara = (chave) => { const q = location.hash.split("?")[1]; location.hash = `#/ver/${chave}${q ? "?" + q : ""}`; };
  const ren = $("#o-ren");
  if (ren) ren.onclick = async () => {
    const nome = prompt("Novo nome do ficheiro:", f.filename); if (!nome || nome === f.filename) return;
    try { const x = await post("/api/disco/mudar-nome", { caminho: f.relpath, nome }); aviso2("Nome mudado."); irPara(x.chave); } catch (e) { alert(e.message); }
  };
  const mv = $("#o-mv");
  if (mv) mv.onclick = async () => {
    const destino = await escolherPastaDisco(`Mover «${f.filename}» para…`, "O ficheiro é movido no disco. Nada é apagado nem substituído, e podes desfazer no Histórico.");
    if (destino == null) return;
    const res = await moverNoDisco([f.relpath], destino);
    if (res.feitos.length) { aviso2("Ficheiro movido."); irPara(res.feitos[0].chave); }
  };
}

vistas.listas = async () => {
  let listas = null;
  try { listas = await api("/api/listas"); } catch (e) { if (!e.offline) throw e; }
  const off = listasOffline();
  app.innerHTML = `<h1>Listas</h1>
    ${listas ? `<form class="linha" id="nova"><input type="text" name="nome" placeholder="Nome da nova lista (ex.: Ensaio sábado)"><button>Criar</button></form><br>` : ""}
    <div id="ls"></div>
    <div class="cartao peq" style="margin-top:1.2em">
      <h2>${I.telemovel} No telemóvel</h2>
      ${podeOffline
        ? `<p>As listas marcadas com «Guardar no telemóvel» ficam disponíveis sem ligação ao PC. Quando voltares a casa, carrega em «Atualizar listas guardadas» para receber as alterações (sentido único: PC → telemóvel).</p>
           ${Object.keys(off).length && listas ? `<button class="sec" id="atualizar">${I.atualizar} Atualizar listas guardadas</button> <span id="atu-msg" class="muted"></span>` : ""}`
        : `<p>O modo offline não está ativo neste endereço (o browser só o permite em <code>https</code> ou com uma opção do Chrome — vê o LEIA-ME, secção «Modo offline no Android»). Entretanto podes usar «Descarregar ZIP» em cada lista.</p>`}
    </div>`;
  const ls = $("#ls");
  const fonte = listas || Object.values(off).map(l => ({ id: l.id, name: l.name, n: l.itens.length }));
  if (!fonte.length) ls.innerHTML = `<div class="vazio">${listas ? "Ainda não tens listas. Cria uma acima, ou usa «${I.mais} Lista» na pesquisa." : "Sem ligação ao PC e sem listas guardadas no telemóvel."}</div>`;
  else {
    const ul = h(`<ul class="lista"></ul>`).firstChild;
    for (const l of fonte) {
      const g = off[l.id];
      ul.append(h(`<li><span class="ico-caixa">${I.listas}</span><a class="principal" href="#/lista/${l.id}"><div class="titulo">${esc(l.name)}</div>
        <div class="sub">${l.n} música(s)${g ? ` · no telemóvel desde ${new Date(g.guardada).toLocaleDateString("pt-PT")}` : ""}</div></a></li>`));
    }
    ls.append(ul);
  }
  const f = $("#nova");
  if (f) f.onsubmit = async (e) => { e.preventDefault(); const { id } = await post("/api/listas", { nome: f.nome.value }); location.hash = `#/lista/${id}`; };
  const b = $("#atualizar");
  if (b) b.onclick = async () => { b.disabled = true; $("#atu-msg").textContent = "A atualizar…"; await atualizarTodasOffline(); $("#atu-msg").textContent = "Atualizadas."; b.disabled = false; };
};

vistas.lista = async (params, id) => {
  let lista, isOffline = false;
  try { lista = await api(`/api/listas/${id}`); }
  catch (e) { if (!e.offline || !listasOffline()[id]) throw e; lista = listasOffline()[id]; isOffline = true; }
  const guardada = !!listasOffline()[id];
  app.innerHTML = `
    <div class="migalhas"><a href="#/listas">← Listas</a></div>
    <div class="linha"><h1 style="margin:0">${esc(lista.name)}</h1><span class="espaco"></span>
      ${isOffline ? `<span class="muted peq">${I.telemovel} cópia no telemóvel</span>` : `<button class="sec peq" id="ren">Mudar nome</button><button class="sec peq" id="del">Apagar lista</button>`}</div>
    ${isOffline ? "" : `<div class="linha" style="margin:.8em 0">
      ${podeOffline ? `<button id="off">${guardada ? I.atualizar + " Atualizar no telemóvel" : I.telemovel + " Guardar no telemóvel"}</button>${guardada ? `<button class="sec" id="unoff">Tirar do telemóvel</button>` : ""}` : ""}
      <a class="btn sec" href="/api/listas/${id}/zip">${I.descarregar} Descarregar ZIP</a></div>
      <div class="barra-progresso" hidden><div></div></div>`}
    <div id="itens"></div>`;
  const box = $("#itens");
  if (!lista.itens.length) box.innerHTML = `<div class="vazio">Lista vazia. Usa «${I.mais} Lista» na pesquisa ou nas pastas.</div>`;
  else {
    const ul = h(`<ul class="lista"></ul>`).firstChild;
    lista.itens.forEach((it, i) => {
      const li = h(`<li><span class="muted">${i + 1}.</span>
        ${it.disponivel ? `<span class="tipo ${esc(it.kind)}">${esc((it.ext || "").replace(".", ""))}</span>` : `<span class="tipo">?</span>`}
        <a class="principal" href="${it.disponivel ? `#/ver/${it.key}?lista=${id}` : "javascript:void 0"}">
          <div class="titulo">${esc(it.label)}</div>
          <div class="sub">${it.disponivel ? esc(it.relpath) : "Ficheiro já não está no arquivo (ou o disco está desligado)"}</div></a>
        ${isOffline ? "" : `<button class="sec peq" data-a="up" title="Subir" aria-label="Subir">↑</button><button class="sec peq" data-a="down" title="Descer">↓</button><button class="sec peq" data-a="rm" title="Tirar da lista">${I.x}</button>`}</li>`).firstChild;
      li.querySelectorAll("button").forEach(b => b.onclick = async () => {
        const ordem = lista.itens.map(x => x.key);
        if (b.dataset.a === "rm") await api(`/api/listas/${id}/itens/${it.key}`, { method: "DELETE" });
        else {
          const j = b.dataset.a === "up" ? i - 1 : i + 1;
          if (j < 0 || j >= ordem.length) return;
          [ordem[i], ordem[j]] = [ordem[j], ordem[i]];
          await post(`/api/listas/${id}`, { ordem }, "PUT");
        }
        route();
      });
      ul.append(li);
    });
    box.append(ul);
  }
  if (isOffline) return;
  $("#ren").onclick = async () => { const n = prompt("Novo nome:", lista.name); if (n) { await post(`/api/listas/${id}`, { nome: n }, "PUT"); route(); } };
  $("#del").onclick = async () => {
    if (!confirm(`Apagar a lista «${lista.name}»? (Os ficheiros do arquivo não são tocados.)`)) return;
    await api(`/api/listas/${id}`, { method: "DELETE" }); if (podeOffline) await removerListaOffline(id); location.hash = "#/listas";
  };
  const off = $("#off");
  if (off) off.onclick = async () => {
    off.disabled = true; const barra = $(".barra-progresso"); barra.hidden = false;
    try {
      await guardarListaOffline(id, (a, t) => { barra.firstChild.style.width = `${(100 * a / t).toFixed(0)}%`; });
      aviso(`«${lista.name}» guardada no telemóvel.`, true); setTimeout(() => aviso(""), 2500);
    } catch (e) { alert("Falhou: " + e.message); }
    route();
  };
  const un = $("#unoff");
  if (un) un.onclick = async () => { await removerListaOffline(id); route(); };
};

let atApi = null, rolagem = null;
function pararExtras() {
  if (atApi) { try { atApi.destroy(); } catch { } atApi = null; }
  if (rolagem) { clearInterval(rolagem); rolagem = null; }
}

vistas.ver = async (params, key) => {
  let f, isOffline = false;
  try { f = await api(`/api/info/${key}`); }
  catch (e) {
    if (!e.offline) throw e;
    // sem ligação: tenta a cópia guardada no telemóvel
    try { const r = await fetch(`/api/info/${key}`); if (r.ok) f = await r.json(); } catch { }
    f = f || infoOffline(key); isOffline = true;
    if (!f) { app.innerHTML = `<div class="vazio">Esta música não está guardada no telemóvel.</div>`; return; }
  }
  const listaId = params.get("lista");
  let navLista = "";
  const lista = listaId ? (listasOffline()[listaId] || await api(`/api/listas/${listaId}`).catch(() => null)) : null;
  if (lista) {
    const disp = lista.itens.filter(i => i.disponivel);
    const i = disp.findIndex(x => x.key === key);
    const ant = disp[i - 1], seg = disp[i + 1];
    navLista = `<div class="nav-lista">
      ${ant ? `<a class="btn sec" href="#/ver/${ant.key}?lista=${listaId}">← ${esc(ant.label)}</a>` : "<span></span>"}
      <a class="btn sec" href="#/lista/${listaId}">${esc(lista.name)} (${i + 1}/${disp.length})</a>
      ${seg ? `<a class="btn sec" href="#/ver/${seg.key}?lista=${listaId}">${esc(seg.label)} →</a>` : "<span></span>"}</div>`;
  }
  const ficheiroUrl = `/api/ficheiro/${key}`;
  app.innerHTML = `
    <div class="ver-topo"><div><h1>${esc(f.title)}</h1><div class="muted">${esc([f.artist, f.album].filter(Boolean).join(" · "))}</div>
      <div class="muted peq caminho">${esc(f.relpath || "")}</div></div></div>
    <div class="ferramentas" id="ferr"></div>
    <div id="corpo"><p class="muted">A carregar…</p></div>
    ${navLista}
    <div id="organizar"></div>`;
  const ferr = $("#ferr"), corpo = $("#corpo");
  if (!isOffline && f.tags) painelOrganizar(f, $("#organizar")).catch(() => { });
  const botoesComuns = `<span class="espaco"></span>
    ${isOffline ? "" : `<button class="sec peq" id="addl">${I.mais} Lista</button>`}
    <a class="btn sec peq" href="${ficheiroUrl}" target="_blank" rel="noopener">${I.abrir} Original</a>`;

  if (TEXTO_EXTS.includes(f.kind)) {
    let semi = 0;
    const texto = await (await fetch(`/api/texto/${key}`)).text();
    ferr.innerHTML = `
      <span class="grupo"><button data-a="f-">A−</button><span id="fs">${prefs.tamanho}</span><button data-a="f+">A+</button></span>
      <span class="grupo" title="Transpor"><button data-a="t-">♭</button><span id="ts">0</span><button data-a="t+">♯</button></span>
      <span class="grupo" title="Rolagem automática"><button data-a="r">${I.rolar} Rolar</button><button data-a="r-">−</button><span id="rs">3</span><button data-a="r+">+</button></span>
      <button class="sec peq" data-a="edit">${I.editar} Editar cópia</button>${botoesComuns}`;
    let vel = 3;
    const desenhar = () => {
      corpo.innerHTML = f.kind === "chordpro" ? `<div class="cp">${renderChordPro(texto, semi)}</div>` : `<div class="tab-texto">${renderTexto(texto, semi)}</div>`;
    };
    desenhar();
    ferr.onclick = (ev) => {
      const a = ev.target.closest("[data-a]")?.dataset.a; if (!a) return;
      if (a === "f+" || a === "f-") { prefs.tamanho = Math.min(40, Math.max(10, prefs.tamanho + (a === "f+" ? 1 : -1))); guardarPrefs(); $("#fs").textContent = prefs.tamanho; }
      if (a === "t+" || a === "t-") { semi = (semi + (a === "t+" ? 1 : -1) + 12) % 12; const s = semi > 6 ? semi - 12 : semi; $("#ts").textContent = s > 0 ? "+" + s : s; semi = s; desenhar(); }
      if (a === "r") {
        if (rolagem) { clearInterval(rolagem); rolagem = null; ev.target.closest("button").innerHTML = `${I.rolar} Rolar`; }
        else { rolagem = setInterval(() => window.scrollBy(0, 1), 140 - vel * 12); ev.target.closest("button").innerHTML = `${I.pausa} Parar`; }
      }
      if (a === "r+" || a === "r-") {
        vel = Math.min(10, Math.max(1, vel + (a === "r+" ? 1 : -1))); $("#rs").textContent = vel;
        if (rolagem) { clearInterval(rolagem); rolagem = setInterval(() => window.scrollBy(0, 1), 140 - vel * 12); }
      }
      if (a === "edit") editarCopia(f, texto);
    };
  } else if (f.kind === "imagem") {
    ferr.innerHTML = botoesComuns;
    corpo.innerHTML = `<img class="imagem-tab" src="${ficheiroUrl}" alt="${esc(f.title)}">`;
  } else if (f.kind === "pdf") {
    ferr.innerHTML = botoesComuns;
    const movel = /Android|iPhone|iPad/i.test(navigator.userAgent);
    corpo.innerHTML = movel
      ? `<div class="cartao"><p>No Android o PDF abre no leitor de PDF do telemóvel.</p><a class="btn" href="${ficheiroUrl}" target="_blank" rel="noopener">${I.ficheiro} Abrir PDF</a></div>`
      : `<iframe class="pdf" src="${ficheiroUrl}"></iframe>`;
  } else if (f.kind === "guitarpro" || f.kind === "musicxml") {
    ferr.innerHTML = `
      <select id="pista" style="width:auto"></select>
      <select id="perfil" style="width:auto"><option value="Tab">Só tablatura</option><option value="ScoreTab">Pauta + tablatura</option><option value="Score">Só pauta</option><option value="Default">Como no ficheiro</option></select>
      <span class="grupo"><button id="play" disabled>${I.play} Ouvir</button><button id="stop" aria-label="Parar">${I.parar}</button></span>${botoesComuns}`;
    corpo.innerHTML = `<p class="muted peq" id="at-msg">A desenhar a partitura…</p><div id="at-wrap"><div id="at"></div></div>`;
    await carregarAlphaTab();
    const buf = await (await fetch(ficheiroUrl)).arrayBuffer();
    const el = $("#at");
    // MusicXML costuma ter só pauta (sem tablatura): mostrar como está no ficheiro
    const perfilInicial = f.kind === "musicxml" ? "Default" : "Tab";
    $("#perfil").value = perfilInicial;
    atApi = new alphaTab.AlphaTabApi(el, {
      core: { fontDirectory: "/vendor/alphatab/font/", useWorkers: false },
      display: { staveProfile: perfilInicial, scale: window.innerWidth < 600 ? 0.8 : 1.0 },
      player: {
        playerMode: 2, soundFont: "/vendor/alphatab/soundfont/sonivox.sf2", scrollOffsetY: -margemTopo(), scrollMode: 0,
        outputMode: window.isSecureContext ? 0 : 1,
      },
    });
    atApi.scoreLoaded.on(score => {
      const temTab = score.tracks.some(t => t.staves.some(st => st.showTablature && st.tuning && st.tuning.length));
      if (!temTab && atApi.settings.display.staveProfile === alphaTab.StaveProfile.Tab) {
        atApi.settings.display.staveProfile = alphaTab.StaveProfile.Default; atApi.updateSettings();
        $("#perfil").value = "Default";
      }
      const sel = $("#pista");
      sel.innerHTML = score.tracks.map((t, i) => `<option value="${i}">${esc(t.name || "Pista " + (i + 1))}</option>`).join("");
      sel.onchange = () => atApi.renderTracks([score.tracks[+sel.value]]);
      if (score.title && !f.title) $("h1").textContent = score.title;
    });
    atApi.renderFinished.on(() => { const m = $("#at-msg"); if (m) { m.remove(); window.scrollTo(0, 0); } });
    atApi.error.on(e => { const m = $("#at-msg"); if (m) m.innerHTML = `Não foi possível desenhar este ficheiro (${esc(e?.message || e)}). Usa «Abrir original».`; });
    atApi.playerReady.on(() => { $("#play").disabled = false; });
    atApi.playerStateChanged.on(e => {
      // só acompanha a partitura com a página enquanto está a tocar, e deixa o compasso
      // atual logo abaixo do topo e da barra de ferramentas (que ficam fixos no ecrã)
      const modo = e.state === 1 ? 1 : 0, margem = -margemTopo();
      if (atApi.settings.player.scrollMode !== modo || atApi.settings.player.scrollOffsetY !== margem) {
        atApi.settings.player.scrollMode = modo; atApi.settings.player.scrollOffsetY = margem; atApi.updateSettings();
      } $("#play").innerHTML = e.state === 1 ? `${I.pausa} Pausa` : `${I.play} Ouvir`; });
    $("#play").onclick = () => atApi.playPause();
    $("#stop").onclick = () => atApi.stop();
    $("#perfil").onchange = (e) => { atApi.settings.display.staveProfile = alphaTab.StaveProfile[e.target.value]; atApi.updateSettings(); atApi.render(); };
    atApi.load(buf);
  } else {
    ferr.innerHTML = botoesComuns;
    corpo.innerHTML = `<div class="vazio">Formato sem pré-visualização. Usa «Abrir original».</div>`;
  }
  const addl = $("#addl"); if (addl) addl.onclick = () => dialogoLista([f]);
};

function margemTopo() {
  // altura ocupada no topo do ecrã pelo cabeçalho e pela barra de ferramentas fixa
  const t = document.querySelector("#topo"), f = document.querySelector("#ferr");
  return Math.round((t ? t.offsetHeight : 56) + (f ? f.offsetHeight : 0) + 16);
}

let alphaTabPromise = null;
function carregarAlphaTab() {
  if (window.alphaTab) return Promise.resolve();
  return alphaTabPromise ??= new Promise((ok, falha) => {
    const s = document.createElement("script"); s.src = "/vendor/alphatab/alphaTab.min.js"; s.onload = ok; s.onerror = falha;
    document.head.append(s);
  });
}

function editarCopia(f, texto) {
  pararExtras();
  const base = (f.artist ? `${f.artist} - ${f.title}` : f.title).replace(/[\\/:*?"<>|]/g, "_");
  const ext = f.ext || ".txt";
  app.innerHTML = `
    <h1>Editar cópia</h1>
    <p class="muted peq">O original no arquivo <b>não é alterado</b>. Ao guardar, é criada uma <b>cópia nova</b> na pasta «Recebidos do telemóvel» do PC.</p>
    <p><input type="text" id="nome" value="${esc(base)} (editado)${esc(ext)}"></p>
    <textarea class="editor" id="txt">${esc(texto)}</textarea>
    <div class="linha" style="margin-top:.6em"><button id="gravar">Guardar como cópia nova</button><button class="sec" id="cancelar">Cancelar</button><span id="msg"></span></div>`;
  $("#cancelar").onclick = () => history.back();
  $("#gravar").onclick = async () => {
    const nome = $("#nome").value.trim(), conteudo = $("#txt").value;
    try {
      const r = await enviarFicheiro(nome, new Blob([conteudo], { type: "text/plain" }));
      $("#msg").innerHTML = `<span class="ok-txt">Guardado no PC como <code>recebidos/${esc(r.guardado_como)}</code></span>`;
    } catch (e) {
      if (!e.offline) { $("#msg").innerHTML = `<span class="erro-txt">${esc(e.message)}</span>`; return; }
      const fila = store.get("pendentes", []); fila.push({ nome, texto: conteudo }); store.set("pendentes", fila);
      $("#msg").innerHTML = `<span class="ok-txt">Sem ligação: fica guardado no telemóvel e segue para o PC quando houver ligação.</span>`;
    }
  };
}

vistas.enviar = async () => {
  const pend = store.get("pendentes", []);
  app.innerHTML = `<h1>Enviar para o PC</h1>
    <div class="cartao">
      <p>Ficheiros enviados daqui ficam no PC como <b>cópias novas</b>, na pasta <code>dados/recebidos/&lt;data&gt;/</code> da app — <b>nunca</b> dentro do arquivo e nunca por cima de outro ficheiro (se o nome já existir, fica «nome (2)»).</p>
      <p class="muted peq">Depois de veres que estão bem, podes copiá-los tu mesmo para o arquivo no Explorador do Windows.</p>
      <input type="file" id="fx" multiple accept=".txt,.tab,.crd,.cho,.chopro,.chordpro,.pro,.pdf,.gp,.gp3,.gp4,.gp5,.gpx,.musicxml,.xml,.mxl,image/*">
      <div class="linha" style="margin-top:.7em"><button id="go">Enviar</button></div>
      <ul id="estado" class="peq"></ul>
    </div>
    ${pend.length ? `<div class="cartao"><h2>À espera de ligação</h2><p>${pend.length} cópia(s) editada(s) no telemóvel. <button class="sec peq" id="pend">Enviar agora</button></p></div>` : ""}`;
  $("#go").onclick = async () => {
    const fx = $("#fx").files, est = $("#estado");
    if (!fx.length) return;
    est.innerHTML = "";
    for (const file of fx) {
      const li = h(`<li>${esc(file.name)} … </li>`).firstChild; est.append(li);
      try { const r = await enviarFicheiro(file.name, file); li.innerHTML += `<span class="ok-txt">guardado como recebidos/${esc(r.guardado_como)}</span>`; }
      catch (e) { li.innerHTML += `<span class="erro-txt">${e.offline ? "sem ligação ao PC" : esc(e.message)}</span>`; }
    }
  };
  const p = $("#pend"); if (p) p.onclick = async () => { await enviarPendentes(); route(); };
};

vistas.definicoes = async () => {
  const st = estadoCache = await api("/api/estado");
  const cont = {};
  for (const c of st.contagens) cont[c.source] = (cont[c.source] || 0) + c.n;
  const porTipo = st.contagens.filter(c => c.source === "arquivo").map(c => `${TIPOS[c.kind] || c.kind}: ${c.n}`).join(" · ");
  const ix = st.indexacao;
  app.innerHTML = `<h1>Definições</h1>
    <div class="cartao"><h2>Arquivo</h2>
      <p class="caminho">${esc(st.arquivo || "— ainda não escolhido —")} ${st.arquivo ? (st.arquivo_ligado ? `<span class="ok-txt">● ligado</span>` : `<span class="erro-txt">● não encontrado (disco desligado?)</span>`) : ""}</p>
      <p>${cont.arquivo || 0} ficheiros indexados${porTipo ? ` <span class="muted peq">(${porTipo})</span>` : ""}. Recebidos do telemóvel: ${cont.recebidos || 0}.</p>
      <p class="muted peq">${ix.a_indexar ? `A indexar… (${ix.processados} ficheiros vistos)` : esc(ix.mensagem || "")}</p>
      <div class="linha"><button class="sec" id="reind">${I.atualizar} Reindexar agora</button></div>
      ${st.local ? `<hr style="border:0;border-top:1px solid var(--line);margin:1em 0">
        <form class="linha" id="cfg"><input type="text" name="arquivo" placeholder="Ex.: E:\\Tablaturas" value="${esc(st.arquivo)}"><button>Usar esta pasta</button></form>
        <p class="muted peq">Escreve o caminho da pasta do arquivo no disco externo. A app só lê dessa pasta.</p>` : `<p class="muted peq">A pasta do arquivo só pode ser mudada no próprio PC.</p>`}
    </div>
    <div class="cartao"><h2>Abrir no telemóvel</h2>
      <p>Com o telemóvel na mesma rede Wi-Fi, abre no Chrome: <b class="caminho">${esc(st.endereco)}</b></p>
      <p class="muted peq">Depois, no menu ⋮ do Chrome, escolhe «Adicionar ao ecrã principal».</p></div>
    <div class="cartao"><h2>Aspeto</h2>
      <div class="temas">${Object.entries(TEMAS).map(([k, t]) => `
        <button type="button" class="tema-cartao ${k === prefs.tema ? "ativo" : ""}" data-tema-op="${k}">
          <span class="amostra" data-tema="${k}"><i></i><i></i><i></i><b>Am</b></span>
          <span><strong>${t.nome}</strong><br><span class="muted peq">${t.desc}</span></span></button>`).join("")}</div></div>
    ${st.local ? `<div class="cartao" id="cartao-atualizacoes"><h2>Atualizações</h2><p class="muted peq">A verificar…</p></div>
    <div class="cartao"><h2>Os teus dados</h2>
      <p>Listas, tags, pastas virtuais, histórico e definições ficam em <b class="caminho">${esc(st.pasta_utilizador)}</b>. As atualizações da app nunca mexem nesta pasta, e o arquivo de tablaturas nunca é apagado nem alterado.</p>
      <details><summary>Importar dados de uma versão anterior (0.1 a 0.4)</summary>
        <p class="muted peq">Normalmente isto acontece sozinho na primeira vez. Use só se as suas listas não aparecerem. Os dados são <b>copiados</b>: a pasta antiga fica igual.</p>
        <div class="linha"><button type="button" class="sec" id="proc-antiga">Procurar no PC</button></div>
        <div id="antigas"></div>
        <form class="linha" id="imp-antiga"><input type="text" name="pasta" placeholder="Ex.: C:\\Tablaturas-app\\tablaturas"><button>Importar desta pasta</button></form>
      </details>
      ${st.instalada ? `<hr style="border:0;border-top:1px solid var(--line);margin:1em 0">
        <div class="linha"><button type="button" class="sec" id="sair">Fechar o TabVault</button></div>
        <p class="muted peq">Desliga o servidor neste PC (o telemóvel deixa de ligar). Para voltar a abrir, use o atalho TabVault.</p>` : ""}
    </div>` : ""}
    <p class="muted peq">TabVault ${esc(st.versao)} · Modo offline ${podeOffline ? "disponível" : "indisponível neste endereço"}.</p>`;
  if (st.local) {
    cartaoAtualizacoes();
    $("#proc-antiga").onclick = async (e) => {
      e.target.disabled = true; $("#antigas").innerHTML = `<p class="muted peq">A procurar…</p>`;
      const r = await api("/api/versao-antiga");
      $("#antigas").innerHTML = r.length ? r.map(a => `<p class="caminho peq">${esc(a.pasta)} <button type="button" class="sec" data-imp="${esc(a.pasta)}">Importar</button></p>`).join("")
        : `<p class="muted peq">Não encontrei nenhuma. Escreva o caminho da pasta antiga em baixo.</p>`;
      app.querySelectorAll("[data-imp]").forEach(b => b.onclick = () => importarAntiga(b.dataset.imp));
      e.target.disabled = false;
    };
    $("#imp-antiga").onsubmit = (e) => { e.preventDefault(); importarAntiga(e.target.pasta.value); };
    const sair = $("#sair");
    if (sair) sair.onclick = async () => {
      if (!confirm("Fechar o TabVault neste PC?")) return;
      await post("/api/sair");
      app.innerHTML = `<div class="vazio">O TabVault foi fechado. Pode fechar esta janela.</div>`;
    };
  }
  $("#reind").onclick = async () => { await post("/api/reindexar"); setTimeout(route, 800); };
  app.querySelectorAll("[data-tema-op]").forEach(b => b.onclick = () => { prefs.tema = b.dataset.temaOp; guardarPrefs(); route(); });
  const cfg = $("#cfg");
  if (cfg) cfg.onsubmit = async (e) => {
    e.preventDefault();
    try { await post("/api/config", { arquivo: cfg.arquivo.value }); setTimeout(route, 1000); }
    catch (err) { alert(err.message); }
  };
  if (ix.a_indexar) setTimeout(() => { if (location.hash.startsWith("#/definicoes")) route(); }, 1500);
};

async function importarAntiga(pasta) {
  if (!pasta) return;
  if (!confirm(`Copiar as listas, tags e definições de:\n${pasta}\n\nA pasta antiga não é alterada. A app reinicia a seguir.`)) return;
  try {
    const r = await post("/api/versao-antiga/importar", { pasta });
    aviso(r.mensagem, true);
    setTimeout(() => location.reload(), 5000);
  } catch (err) { alert(err.message); }
}

const LINK_CHAVE = "https://github.com/settings/personal-access-tokens/new?name=TabVault%20atualiza%C3%A7%C3%B5es&description=Deixa%20o%20TabVault%20ver%20as%20vers%C3%B5es%20novas&target_name=hugfil&expires_in=none&contents=read";

async function cartaoAtualizacoes(forcar = false) {
  const el = $("#cartao-atualizacoes");
  if (!el) return;
  let u;
  try { u = await api("/api/atualizacao" + (forcar ? "?forcar=1" : "")); }
  catch (e) { el.innerHTML = `<h2>Atualizações</h2><p class="erro-txt">${esc(e.message)}</p>`; return; }
  const est = u.estado || {};
  let corpo;
  if (est.a_instalar) {
    corpo = `<p>${esc(est.mensagem)} ${est.progresso ? `(${est.progresso}%)` : ""}</p><progress max="100" value="${est.progresso || 0}"></progress>`;
    setTimeout(() => cartaoAtualizacoes(), 1000);
  } else if (u.ha_nova) {
    corpo = `<p><b>Há uma versão nova: ${esc(u.nova)}</b> (tem a ${esc(u.atual)}).</p>
      ${u.notas ? `<details><summary>O que mudou</summary><pre class="peq" style="white-space:pre-wrap">${esc(u.notas)}</pre></details>` : ""}
      ${u.pode_instalar ? `<div class="linha"><button type="button" id="atualizar-ja">${I.atualizar} Atualizar agora</button></div>
        <p class="muted peq">Demora cerca de um minuto. A app fecha, atualiza-se e volta a abrir sozinha. Os seus dados não são tocados.</p>`
        : `<p class="muted peq">Está a correr a partir do código: descarregue o instalador em <a href="${esc(u.pagina)}" target="_blank" rel="noopener">GitHub</a>.</p>`}`;
  } else if (u.precisa_chave) {
    corpo = `<p>${esc(u.erro)}</p>
      <ol class="peq">
        <li>Abra <a href="${LINK_CHAVE}" target="_blank" rel="noopener">esta página do GitHub</a> (já vem preenchida).</li>
        <li>Em <b>Repository access</b>, escolha <b>Only select repositories</b> e selecione o repositório do TabVault.</li>
        <li>Carregue em <b>Generate token</b>, copie a chave (começa por <code>github_pat_</code>) e cole-a aqui.</li>
      </ol>
      <form class="linha" id="form-chave"><input type="password" name="chave" placeholder="github_pat_…" autocomplete="off"><button>Guardar chave</button></form>
      <p class="muted peq">A chave só deixa ler. Fica guardada só neste PC, no config.ini dos seus dados.</p>`;
  } else if (u.erro) {
    corpo = `<p class="muted">Tem a versão ${esc(u.atual)}. ${esc(u.erro)}.</p>`;
  } else if (u.desligado) {
    corpo = `<p class="muted">Tem a versão ${esc(u.atual)}. A procura automática está desligada no config.ini.</p>`;
  } else {
    corpo = `<p><span class="ok-txt">●</span> Tem a versão mais recente (${esc(u.atual)}).</p>`;
  }
  if (!est.a_instalar && est.mensagem) corpo += `<p class="erro-txt peq">${esc(est.mensagem)}</p>`;
  el.innerHTML = `<h2>Atualizações</h2>${corpo}
    ${est.a_instalar ? "" : `<div class="linha"><button type="button" class="sec" id="procurar-atual">Procurar agora</button></div>`}`;
  const b = $("#atualizar-ja");
  if (b) b.onclick = async () => {
    b.disabled = true;
    try { await post("/api/atualizacao/instalar"); cartaoAtualizacoes(); esperarRegresso(); }
    catch (e) { alert(e.message); b.disabled = false; }
  };
  const p = $("#procurar-atual");
  if (p) p.onclick = () => cartaoAtualizacoes(true);
  const f = $("#form-chave");
  if (f) f.onsubmit = async (e) => {
    e.preventDefault();
    try { await post("/api/atualizacao/chave", { chave: f.chave.value }); cartaoAtualizacoes(true); }
    catch (err) { alert(err.message); }
  };
}

function esperarRegresso() {
  // durante a instalação o servidor desliga-se; quando voltar, recarrega a página
  let jaCaiu = false;
  const t = setInterval(async () => {
    try {
      const r = await fetch("/api/estado", { cache: "no-store" });
      if (r.ok && jaCaiu) { clearInterval(t); location.reload(); }
    } catch { jaCaiu = true; aviso("A atualizar o TabVault… a página volta sozinha.", true); }
  }, 2000);
}

async function avisoAtualizacao() {
  // no PC, uma vez por arranque: avisa discretamente se houver versão nova
  try {
    const st = await estado();
    if (!st.local) return;
    const u = await api("/api/atualizacao");
    if (u.ha_nova) {
      aviso(`Há uma versão nova do TabVault (${u.nova}). Veja em Definições → Atualizações.`, true);
      setTimeout(() => aviso(""), 8000);
    }
  } catch { }
}

// ------------------------------------------------------------------ router
async function route() {
  pararExtras();
  const hash = location.hash.slice(1) || "/";
  const [caminho, query] = hash.split("?");
  const params = new URLSearchParams(query || "");
  const partes = caminho.split("/").filter(Boolean);
  const nome = partes[0] || "pesquisa";
  const vista = vistas[nome] || vistas.pesquisa;
  document.querySelectorAll("#topo nav a").forEach(a => a.classList.toggle("ativo", a.dataset.nav === ({ lista: "listas", virtuais: "pastas", tags: "pastas", historico: "pastas", arvore: "pastas" }[nome] || nome)));
  try {
    await vista(params, partes[1]);
    if (!["ver"].includes(nome)) window.scrollTo(0, 0);
  } catch (e) {
    if (e.offline && nome !== "listas") return vistas.listas(params);
    app.innerHTML = `<div class="vazio erro-txt">${esc(e.message)}</div>`;
  }
}
preencherIcones();
$("#tema-rapido").onclick = () => {
  const k = Object.keys(TEMAS); prefs.tema = k[(k.indexOf(prefs.tema) + 1) % k.length]; guardarPrefs();
  aviso(`Tema: ${TEMAS[prefs.tema].nome}`, true); setTimeout(() => aviso(""), 1500);
  if (location.hash.startsWith("#/definicoes")) route();
};
window.addEventListener("hashchange", route);
window.addEventListener("online", () => { api("/api/estado").then(enviarPendentes).catch(() => { }); });
route();
enviarPendentes();
setTimeout(avisoAtualizacao, 3000);

if ("serviceWorker" in navigator && window.isSecureContext) {
  navigator.serviceWorker.register("/sw.js").catch(() => { });
}
