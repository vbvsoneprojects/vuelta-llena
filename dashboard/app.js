// Dashboard Vuelta Llena: escucha /api/eventos (SSE) y pinta las 3 columnas.
{
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clp = (n) => "$" + Math.round(n || 0).toLocaleString("es-CL");
// ?admin=CLAVE en la URL habilita los controles de la demo en este navegador (se guarda en localStorage)
const _q = new URLSearchParams(location.search).get("admin");
if (_q) { localStorage.setItem("vl_admin", _q); history.replaceState(null, "", location.pathname); }
const ADMIN = localStorage.getItem("vl_admin") || "";
const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-Admin-Token": ADMIN }, body: body ? JSON.stringify(body) : undefined });

const S = { mensajes: new Map(), cargas: new Map(), coords: {}, perfil: null, ranking: [], negCargaId: null, reproductor: {}, contadores: {} };

// ---------- mapa ----------
let map = null, capa = null;
try {
  map = L.map("map", { zoomControl: false, attributionControl: true }).setView([-33.55, -71.1], 8);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap", maxZoom: 14,
  }).addTo(map);
  capa = L.layerGroup().addTo(map);
} catch (e) { $("map").innerHTML = '<p class="empty">Mapa no disponible sin internet.</p>'; }

const pin = (ll, txt, cls) => L.marker(ll, { icon: L.divIcon({ className: "", html: `<div class="pin ${cls}">${esc(txt)}</div>`, iconSize: [26, 26], iconAnchor: [13, 13] }) });

function dibujarMapa() {
  if (!map) return;
  capa.clearLayers();
  const p = S.perfil, C = S.coords, pts = [];
  if (p && C[p.origen] && C[p.destino]) {
    L.polyline([C[p.origen], C[p.destino]], { color: "#93a39c", weight: 3, dashArray: "6 8" }).addTo(capa);
    pin(C[p.origen], "C", "me").bindTooltip("Chofer: " + p.origen).addTo(capa);
    pin(C[p.destino], "⌂", "home").bindTooltip("Vuelta: " + p.destino).addTo(capa);
    pts.push(C[p.origen], C[p.destino]);
  }
  const validas = S.ranking.filter((m) => !m.descartada).slice(0, 6);
  validas.forEach((m, i) => {
    const c = m.carga, a = C[c.origen], b = C[c.destino];
    if (!a || !b) return;
    const sel = c.id === S.negCargaId;
    if (sel && p && C[p.origen]) {
      L.polyline([C[p.origen], a, b], { color: "#ff5a1f", weight: 6, opacity: .95 }).addTo(capa);
    } else {
      L.polyline([a, b], { color: "#ff8a5c", weight: 2, opacity: .5 }).addTo(capa);
    }
    pin(a, i + 1, "").bindTooltip(`${i + 1}. ${c.tipo_carga} · ${c.origen} → ${c.destino}`).addTo(capa);
    pts.push(a, b);
  });
  if (!p) {  // sin chofer: muestra los orígenes de las cargas detectadas
    for (const c of S.cargas.values()) {
      if (c.duplicada_de || !C[c.origen]) continue;
      L.circleMarker(C[c.origen], { radius: 5, color: "#ff5a1f", weight: 1, fillOpacity: .6 }).addTo(capa);
      pts.push(C[c.origen]);
    }
  }
  if (pts.length > 1) map.fitBounds(pts, { padding: [30, 30], maxZoom: 10 });
}

// ---------- grupo ----------
function resumenCarga(c) {
  const vol = c.pallets ? `${c.pallets} pallets` : c.toneladas ? `${c.toneladas} ton` : "";
  return [c.tipo_carga, `${c.origen ?? "?"} → ${c.destino ?? "?"}`, vol, c.hora, c.precio ? clp(c.precio) : "sin precio"].filter(Boolean).join(" · ");
}

function htmlMensaje(it) {
  const m = it.mensaje, c = it.carga_id ? S.cargas.get(it.carga_id) : null;
  const tipo = it.duplicada ? "dup" : it.tipo;
  let tags = "";
  if (it.tipo === "pendiente") tags = '<span class="tag">leyendo…</span>';
  else if (it.duplicada) tags = '<span class="tag">duplicado</span>';
  else if (it.tipo === "incompleta") tags = '<span class="tag inc">faltan datos · el agente los pidió</span>';
  else if (it.tipo === "carga") tags = '<span class="tag c">carga detectada</span>' + (c?.requiere_frio ? '<span class="tag f">frío</span>' : "") + (c?.requiere_cama_baja ? '<span class="tag">cama baja</span>' : "");
  else tags = `<span class="tag">${esc(it.tipo)}</span>`;
  if (m.es_audio) tags += '<span class="tag">audio</span>';
  if (m.fuente === "web") tags = '<span class="tag w">web</span>' + tags;
  if (m.ref) tags = '<span class="tag tg">Telegram real</span>' + tags;
  return `<div class="msg ${esc(tipo)} ${m.fuente === "web" ? "web" : ""}" id="m-${esc(m.id)}">
    <div class="a">${esc(m.autor)}<i>${esc(m.hora)}</i></div>
    <div class="t">${esc(m.texto)}</div>
    <div class="tags">${tags}</div>
    ${c && !it.duplicada ? `<div class="ext">${esc(resumenCarga(c))}</div>` : ""}
  </div>`;
}

function pintarMensaje(it, nuevo) {
  S.mensajes.set(it.mensaje.id, it);
  const prev = document.getElementById("m-" + it.mensaje.id);
  if (prev) prev.outerHTML = htmlMensaje(it);
  else $("feed").insertAdjacentHTML("beforeend", htmlMensaje(it));
  if (nuevo) $("feed").scrollTop = $("feed").scrollHeight;
  statsGrupo();
}

function statsGrupo() {
  let cargas = 0, ruido = 0, dup = 0;
  for (const it of S.mensajes.values()) {
    if (it.duplicada) dup++; else if (it.tipo === "carga") cargas++; else if (it.tipo !== "pendiente") ruido++;
  }
  const r = S.reproductor;
  $("g-stats").textContent = `${S.mensajes.size}${r.total ? "/" + r.total : ""} mensajes · ${cargas} cargas · ${dup} dup · ${ruido} ruido`;
}

// ---------- ranking ----------
function pintarRanking() {
  const v = S.ranking.filter((m) => !m.descartada), x = S.ranking.filter((m) => m.descartada);
  $("r-stats").textContent = S.ranking.length ? `${v.length} calzan · ${x.length} descartadas` : "";
  if (!S.ranking.length) return;
  const badge = (m) => {
    const v = m.verificacion;
    if (!v || v.estado === "sin_datos") return "";
    const sim = v.fuente === "simulado" ? " (dato simulado)" : "";
    return v.estado === "verificado"
      ? `<span class="vf ok">✓ ${esc(m.carga.contacto)}: ${esc(v.detalle)}${sim}</span>`
      : `<span class="vf warn">⚠ ${esc(m.carga.contacto)}: ${esc(v.detalle)}${sim}</span>`;
  };
  const fila = (m, i) => `<div class="rk ${m.carga.id === S.negCargaId ? "sel" : ""}">
      <span class="n">${i + 1}</span><span class="t">${esc(m.carga.tipo_carga)} · ${esc(m.carga.origen)} → ${esc(m.carga.destino)}${m.carga.fuente === "web" ? ' <i class="tag w">web</i>' : ""}</span>
      <span class="sc">${m.puntaje}</span><span class="m"><b style="width:${m.puntaje}%"></b></span>
      <span class="e">${esc(m.explicacion.filter((e) => !e.startsWith("ojo:") && !e.startsWith("dueño ")).join(", "))}${m.carga.precio ? " · ofrece " + clp(m.carga.precio) : ""}</span>${badge(m)}</div>`;
  const desc = (m) => `<div class="rk x"><span class="n">–</span><span class="t">${esc(m.carga.tipo_carga)} · ${esc(m.carga.origen)} → ${esc(m.carga.destino)}</span><span class="e">Descartada: ${esc(m.motivo)}</span></div>`;
  $("rank").innerHTML = (v.length ? v.map(fila).join("") : '<p class="empty">Ninguna carga calza todavía.</p>')
    + (x.length ? `<details class="desc"><summary>Ver ${x.length} descartadas y por qué</summary>${x.map(desc).join("")}</details>` : "");
}

// ---------- agente ----------
// estado del agente -> paso de la franja (1 chofer habla … 5 chofer confirma)
const PASO = { escuchando: 0, leyendo: 1, buscando_web: 1, matching: 2, esperando_cargas: 2, llamando: 3, negociando: 3, esperando_confirmacion: 4, confirmando_cliente: 4, confirmado: 5 };
const ESTADO_TEL = {
  idle: "tu despachador · en línea", escuchando: "escuchando tu audio…", leyendo: "revisando el grupo de cargas…", buscando_web: "buscando avisos en la web…",
  matching: "buscando la mejor carga…", esperando_cargas: "atento a nuevas cargas…", llamando: "llamando al dueño de la carga…",
  negociando: "negociando el precio…", esperando_confirmacion: "esperando tu respuesta", confirmando_cliente: "confirmando con el cliente…", confirmado: "carga confirmada",
};
function pintarEstado(estado, detalle) {
  const idx = PASO[estado] ?? -1;
  [...$("steps").children].forEach((li, i) => { li.className = i < idx ? "done" : i === idx ? "now" : ""; });
  $("detalle").textContent = estado === "llamando" || estado === "negociando" ? "en curso…" : "";
  $("ph-st").textContent = estado === "error" ? "error: revisa el servidor" : ESTADO_TEL[estado] || "";
  $("yn").hidden = estado !== "esperando_confirmacion";
}

function burbuja(item) {
  $("chat").querySelector(".hint")?.remove();
  const seg = Math.max(2, Math.round((item.texto || "").length / 14));
  const audio = item.audio ? `<audio controls src="${esc(item.audio)}"></audio>` : "";
  $("chat").insertAdjacentHTML("beforeend", `<div class="vn ${esc(item.rol)}">
    <div class="w"><span class="pl"></span><span class="bars"></span><span class="d">0:${String(seg).padStart(2, "0")}</span></div>
    ${audio}<div class="tx">${esc(item.texto)}</div></div>`);
  $("chat").scrollTop = $("chat").scrollHeight;
  if (item.audio && item.rol === "agente") { try { new Audio(item.audio).play().catch(() => {}); } catch (e) {} }
}

function lineaNeg(l) {
  const quien = l.rol === "agente" ? "Agente Vuelta Llena" : "Dueño de la carga";
  const neg = $("neg");
  neg.querySelector(".empty")?.remove();
  neg.insertAdjacentHTML("beforeend", `<div class="b ${esc(l.rol)}"><small>${quien}</small>${esc(l.texto)}</div>`);
  neg.scrollTop = neg.scrollHeight;
}

function resultadoNeg(r) {
  if (!r) return;
  const html = r.acuerdo
    ? `<div class="res">Acuerdo: ${clp(r.precio_final)} · carga ${esc(r.hora_carga)} · ${esc(r.direccion)}</div>`
    : '<div class="res no">Sin acuerdo: busco la siguiente carga</div>';
  $("neg").insertAdjacentHTML("beforeend", html);
  $("neg").scrollTop = $("neg").scrollHeight;
}

function pintarComprobante(c) {
  $("neg").insertAdjacentHTML("beforeend", `<div class="comp">
    <div class="comp-h"><b>Comprobante de tarifa pactada</b><span>${esc(c.folio)} · ${esc(c.emitido)}</span></div>
    <dl>
      <dt>Carga</dt><dd>${esc(c.carga)}</dd><dt>Ruta</dt><dd>${esc(c.ruta)}</dd>
      <dt>Retiro</dt><dd>${esc(c.retiro)}</dd><dt>Dueño</dt><dd>${esc(c.dueno_carga)}</dd>
      <dt>Tarifa</dt><dd class="pz">${clp(c.tarifa_pactada)}</dd><dt>Pago</dt><dd>${esc(c.plazo_pago)}</dd>
      <dt>Espera</dt><dd>${esc(c.espera_incluida)}</dd>
    </dl><small>Enviado al chofer y al dueño de la carga</small></div>`);
  $("neg").scrollTop = $("neg").scrollHeight;
}
function pintarWa() {
  $("wa").textContent = S.wa || "";
  $("wa").hidden = !S.wa;
}

// ---------- contadores ----------
const animar = (el, hasta, fmt) => {
  const desde = +(el.dataset.v || 0), t0 = performance.now();
  el.dataset.v = hasta;
  const paso = (t) => { const p = Math.min(1, (t - t0) / 1200), e = 1 - (1 - p) ** 3; el.textContent = fmt(desde + (hasta - desde) * e); if (p < 1) requestAnimationFrame(paso); };
  requestAnimationFrame(paso);
};
function pintarContadores(c) {
  S.contadores = c;
  animar($("k-km"), c.km_evitados || 0, (v) => Math.round(v).toLocaleString("es-CL"));
  animar($("k-plata"), c.plata || 0, clp);
  animar($("k-co2"), c.co2_kg || 0, (v) => Math.round(v) + " kg");
}

function pintarSupuestos(a) {
  const el = $("supuestos");
  if (!a || !el) return;
  const n = (v) => Math.round(v).toLocaleString("es-CL");
  el.innerHTML = `<b>Supuestos (estimados, no medidos):</b> diésel $${n(a.diesel_clp_litro)}/L (${a.diesel_fuente}) · ` +
    `${a.rendimiento_km_l} km/L · ${a.co2_kg_por_km} kg CO₂ por km · ` +
    `<b>cargas, personas, precios pactados y teléfonos del demo son ficticios</b>`;
}

function pintarReproductor(r) {
  S.reproductor = r;
  $("b-play").textContent = r.corriendo ? "Pausar grupo" : r.pos >= r.total ? "Grupo leído" : r.pos ? "Seguir grupo" : "Iniciar grupo";
  statsGrupo();
}

// ---------- snapshot y eventos ----------
function pintarModo() {
  $("b-modo").textContent = S.modoReal ? "Modo: grupo real" : "Modo: simulado";
  $("b-modo").classList.toggle("real", !!S.modoReal);
  $("b-play").hidden = !!S.modoReal; $("s-vel").hidden = !!S.modoReal;
}
function snapshot(s) {
  S.modoReal = !!s.modo_real; pintarModo();
  S.mensajes.clear(); S.cargas.clear();
  S.coords = s.coords || {}; S.perfil = s.perfil; S.ranking = s.ranking || [];
  S.negCargaId = s.negociacion?.carga_id || null;
  for (const c of s.cargas || []) S.cargas.set(c.id, c);
  $("feed").innerHTML = ""; $("chat").innerHTML = '<p class="hint">El chofer manda un audio diciendo dónde descarga, qué camión tiene y adónde quiere volver. El agente hace el resto y le responde por voz.</p>'; $("neg-h").textContent = "Llamada del agente";
  $("neg").innerHTML = '<p class="empty">El agente llama al dueño de la mejor carga y negocia. Nunca baja del mínimo del chofer.</p>';
  $("rank").innerHTML = '<p class="empty">Cuando el chofer hable, aquí aparecen las cargas ordenadas para su vuelta.</p>';
  for (const it of s.mensajes || []) pintarMensaje(it, false);
  $("feed").scrollTop = $("feed").scrollHeight;
  for (const it of s.chat_chofer || []) burbuja({ ...it, audio: null });
  for (const l of s.negociacion?.transcript || []) lineaNeg(l);
  resultadoNeg(s.negociacion?.resultado);
  if (s.comprobante) pintarComprobante(s.comprobante);
  S.wa = s.whatsapp; pintarWa();
  pintarSupuestos(s.supuestos);
  pintarRanking(); pintarEstado(s.estado); pintarContadores(s.contadores || {}); pintarReproductor(s.reproductor || {});
  const md = s.modos || {};
  $("modos").innerHTML = [["llm", "IA"], ["voz", "Voz"], ["llamadas", "Llamadas"], ["whatsapp", "WhatsApp"], ["telegram", "Telegram"], ["croma", "Croma"], ["web", "Web"]]
    .map(([k, n]) => `<span class="${md[k] ? "real" : ""}">${n}: ${md[k] ? "real" : "simulado"}</span>`).join("");
  dibujarMapa();
}

const H = {
  snapshot,
  mensaje: (d) => pintarMensaje(d, true),
  clasificacion: (d) => {
    if (d.carga) S.cargas.set(d.carga.id, d.carga);
    if (d.coords) Object.assign(S.coords, d.coords);
    pintarMensaje(d, false);
    if (!S.perfil && d.carga) dibujarMapa();
  },
  reproductor: pintarReproductor,
  estado: (d) => pintarEstado(d.estado, d.detalle),
  perfil: (d) => { S.perfil = d.perfil; Object.assign(S.coords, d.coords || {}); S.negCargaId = null; $("neg").innerHTML = ""; dibujarMapa(); },
  ranking: (d) => { S.ranking = d; pintarRanking(); dibujarMapa(); },
  chat_chofer: burbuja,
  negociacion_inicio: (d) => { S.negCargaId = d.carga_id; $("neg").innerHTML = ""; $("neg-h").textContent = (d.canal === "telegram" ? "Negociando por Telegram con " : "Llamada (simulada) con ") + d.contacto; pintarRanking(); dibujarMapa(); },
  transcript: lineaNeg,
  negociacion_fin: resultadoNeg,
  comprobante: pintarComprobante,
  whatsapp: (d) => { S.wa = d.numero; pintarWa(); },
  web: (d) => {
    const txt = d.fuente === "simulado"
      ? `Web (simulada): ${d.cargas} avisos de carga`
      : `Web vía Firecrawl: ${d.consultas} búsquedas, ${d.paginas} páginas revisadas → ${d.cargas} cargas para tu ruta`;
    $("feed").insertAdjacentHTML("beforeend", `<div class="msg web nota"><span class="tag w">web</span> ${esc(txt)}</div>`); $("feed").scrollTop = $("feed").scrollHeight;
  },
  confirmado: (d) => pintarContadores(d.contadores),
};

function conectar() {
  const es = new EventSource("/api/eventos");
  es.onmessage = (e) => { const ev = JSON.parse(e.data); try { H[ev.tipo]?.(ev.data); } catch (err) { console.error(ev.tipo, err); } };
  es.onerror = () => { $("ph-st").textContent = "reconectando con el servidor…"; };
}
conectar();

// ---------- controles ----------
$("b-play").addEventListener("click", () => post(S.reproductor.corriendo ? "/api/simulador/pausar" : "/api/simulador/iniciar"));
$("s-vel").addEventListener("change", (e) => post("/api/simulador/velocidad", { intervalo: +e.target.value }));
$("b-reset").addEventListener("click", () => post("/api/simulador/reiniciar"));
$("b-modo").addEventListener("click", () => post("/api/modo", { real: !S.modoReal }));
$("f-inject").addEventListener("submit", (e) => {
  e.preventDefault();
  const t = $("i-inject").value.trim();
  if (t) { post("/api/grupo/mensaje", { autor: "Jurado", texto: t }); $("i-inject").value = ""; }
});
const enviarChofer = (texto) => post("/api/chofer/texto", { texto });
$("f-chofer").addEventListener("submit", (e) => { e.preventDefault(); const t = $("i-chofer").value.trim(); if (t) enviarChofer(t); });
$("yn").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) enviarChofer(b.dataset.r); });

// Botón grande: graba con el micrófono y manda a /api/chofer/audio. Si la voz está en mock, usa el texto del campo.
let rec = null, trozos = [];
$("b-rec").addEventListener("click", async () => {
  const btn = $("b-rec"), label = $("rec-l");
  if (rec && rec.state === "recording") { rec.stop(); return; }
  const cfg = await fetch("/api/config").then((r) => r.json()).catch(() => ({}));
  if (!cfg.stt_activo || !navigator.mediaDevices) {
    btn.classList.add("on"); label.textContent = "Grabando audio…";
    setTimeout(() => {
      btn.classList.remove("on"); label.textContent = "Toca el micrófono para hablar";
      const respuesta = $("yn").hidden ? $("i-chofer").value : "Sí, dale";
      enviarChofer(respuesta);
    }, 1800);
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    rec = new MediaRecorder(stream); trozos = [];
    rec.ondataavailable = (e) => trozos.push(e.data);
    rec.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      btn.classList.remove("on"); label.textContent = "Transcribiendo…";
      const fd = new FormData(); fd.append("audio", new Blob(trozos, { type: rec.mimeType }), "chofer.webm");
      const r = await fetch("/api/chofer/audio", { method: "POST", body: fd, headers: { "X-Admin-Token": ADMIN } });
      label.textContent = r.ok ? "Toca el micrófono para hablar" : "No se pudo transcribir";
      setTimeout(() => (label.textContent = "Toca el micrófono para hablar"), 2500);
    };
    rec.start(); btn.classList.add("on"); label.textContent = "Grabando… toca para terminar";
  } catch (e) { label.textContent = "Sin acceso al micrófono"; }
});

// Vista pública: sin clave se ocultan los controles; si hay bot, se muestra el QR para hablarle desde el celular
fetch("/api/config").then((r) => r.json()).then((cfg) => {
  if (cfg.admin_requerido && !ADMIN) document.body.classList.add("publico");
  if (cfg.bot) {
    $("qr").hidden = false;
    $("qr-link").href = "https://t.me/" + cfg.bot;
    $("qr-link").textContent = "t.me/" + cfg.bot;
  }
}).catch(() => {});
}
