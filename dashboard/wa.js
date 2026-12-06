// Simulador de WhatsApp: dos celulares (camionero y proveedor) que hablan con el mismo bot del servidor.
// Los chats de números reales (WhatsApp por Twilio) también aparecen y se pueden elegir en cada celular.
const $ = (s, el = document) => el.querySelector(s);
const st = { usuarios: [], pedidos: [], chats: [], demo: {}, modos: {}, kpis: {}, ver: { chofer: null, proveedor: null } };

const CHIPS = {
  chofer: ["Hola, soy camionero",
    "Mi camión es una rampla de 13,6 de largo, 2,5 de ancho y 2,7 de alto, llevo 28 toneladas, es seco",
    "Estoy en Chillán y vuelvo a Santiago", "todas", "¿Cuántos pedidos tengo?", "sí, sigue buscando", "no"],
  proveedor: ["Hola, necesito mandar una carga",
    "¿Quién me puede llevar 5 toneladas de fertilizante de Rancagua a San Antonio hoy? 14 pallets",
    "la 1", "busca más", "¿Cómo van mis cargas?", "Mi RUT es 77.654.321-7"],
};

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const wa = s => esc(s).replace(/\*([^*\n]+)\*/g, "<b>$1</b>");
const clp = n => "$" + Math.round(n || 0).toLocaleString("es-CL");
const hora = ts => new Date(ts * 1000).toLocaleTimeString("es-CL", { hour: "2-digit", minute: "2-digit" });
const usuario = tel => st.usuarios.find(u => u.telefono === tel);

async function api(url, opts = {}) {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

// ---------- celulares ----------
function opcionesTel(rol) {
  const demo = rol === "chofer" ? st.demo.chofer : st.demo.proveedor;
  const reales = st.usuarios.filter(u => !u.simulado && u.telefono !== st.demo.chofer && u.telefono !== st.demo.proveedor
    && (u.rol === rol || u.rol === null));
  return [{ telefono: demo, nombre: "Demo" }, ...reales];
}

function pintarSelect(rol) {
  const sel = $(`.scr[data-rol="${rol}"] select`);
  const ops = opcionesTel(rol);
  if (!st.ver[rol]) st.ver[rol] = ops[0].telefono;
  const html = ops.map(u => `<option value="${esc(u.telefono)}" ${u.telefono === st.ver[rol] ? "selected" : ""}>${esc(u.nombre)} · ${esc(u.telefono)}${u.telefono.startsWith("+569000") || u.telefono === st.demo.chofer || u.telefono === st.demo.proveedor ? "" : " (WhatsApp real)"}</option>`).join("");
  if (sel.dataset.html !== html) { sel.innerHTML = html; sel.dataset.html = html; }
}

function burbuja(m) {
  const yo = m.dir === "in";
  const audio = m.audio ? `<audio controls preload="none" src="${esc(m.audio)}"></audio>` : "";
  const nota = yo && m.es_audio ? `<div class="nota">🎤 nota de voz transcrita</div>` : "";
  return `<div class="burb ${yo ? "yo" : "bot"}">${nota}${wa(m.texto)}${audio}<time>${hora(m.ts)}</time></div>`;
}

function pintarChat(rol) {
  const box = $(`.scr[data-rol="${rol}"] .ph-chat`);
  const tel = st.ver[rol];
  const msgs = st.chats.filter(m => m.tel === tel);
  const abajo = box.dataset.tel !== tel || box.scrollHeight - box.scrollTop - box.clientHeight < 80;
  box.innerHTML = msgs.length ? msgs.map(burbuja).join("")
    : `<div class="vacio">Escribe o graba una nota de voz.<br>Abajo tienes mensajes de ejemplo.</div>`;
  box.dataset.tel = tel;
  if (abajo) box.scrollTop = box.scrollHeight;
}

function pintarChips(rol) {
  const box = $(`.scr[data-rol="${rol}"] .chips`);
  if (box.childElementCount) return;
  box.innerHTML = CHIPS[rol].map(t => `<button type="button" class="chip" title="${esc(t)}">${esc(t)}</button>`).join("");
  box.querySelectorAll(".chip").forEach(b => b.onclick = () => enviar(rol, b.title));
}

async function enviar(rol, texto) {
  texto = texto.trim();
  if (!texto) return;
  const nombre = rol === "chofer" ? "Álvaro" : "Distribuidora Demo";
  try { await api("/api/wa/mensaje", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tel: st.ver[rol], texto, nombre }) }); }
  catch (e) { alert("No se pudo enviar: " + e.message); }
}

function conectarCelular(rol) {
  const scr = $(`.scr[data-rol="${rol}"]`);
  $("form", scr).onsubmit = e => { e.preventDefault(); const i = $("input", scr); enviar(rol, i.value); i.value = ""; };
  $("select", scr).onchange = e => { st.ver[rol] = e.target.value; pintarChat(rol); };
  const mic = $(".mic", scr);
  let rec = null, partes = [];
  const parar = () => { if (rec && rec.state === "recording") rec.stop(); };
  mic.onpointerdown = async e => {
    e.preventDefault();
    if (!st.modos.stt) { alert("La voz está en modo simulado. Configura ELEVENLABS_API_KEY y MOCK_VOICE=false, o usa los mensajes de ejemplo."); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      rec = new MediaRecorder(stream); partes = [];
      rec.ondataavailable = ev => partes.push(ev.data);
      rec.onstop = async () => {
        stream.getTracks().forEach(t => t.stop()); mic.classList.remove("on");
        const fd = new FormData();
        fd.append("tel", st.ver[rol]); fd.append("nombre", rol === "chofer" ? "Álvaro" : "Distribuidora Demo");
        fd.append("audio", new Blob(partes, { type: rec.mimeType }), "nota.webm");
        try { await api("/api/wa/audio", { method: "POST", body: fd }); } catch (err) { alert(err.message); }
      };
      rec.start(); mic.classList.add("on");
    } catch (err) { alert("No hay acceso al micrófono: " + err.message); }
  };
  mic.onpointerup = parar; mic.onpointerleave = parar;
}

// ---------- panel ----------
function pintarModos() {
  const m = st.modos;
  $("#modos").innerHTML = [["WhatsApp real", m.whatsapp], ["Voz a texto", m.stt], ["Respuesta con voz", m.tts], ["LLM", m.llm]]
    .map(([n, on]) => `<span class="${on ? "real" : ""}">${n}: ${on ? "activo" : "simulado"}</span>`).join("");
}

function pintarKpis() {
  const k = st.kpis || {};
  $("#k-ped").textContent = k.asignadas ?? 0;
  $("#k-t").textContent = k.primera_oferta_s != null ? `${Math.round(k.primera_oferta_s)} s` : "–";
  $("#k-km").textContent = Math.round(k.km_evitados || 0).toLocaleString("es-CL");
  $("#k-plata").textContent = clp(k.plata);
}

function pintarFeed() {
  const ult = st.chats.slice(-60).reverse();
  $("#feed").innerHTML = ult.map(m => {
    const u = usuario(m.tel);
    const quien = esc(u ? u.nombre : m.tel);
    const rol = u && u.rol ? (u.rol === "chofer" ? "camionero" : "proveedor") : "";
    const txt = esc(m.texto.split("\n")[0]).slice(0, 140);
    return m.dir === "in"
      ? `<div class="ev in"><b>${quien}</b> <small>${rol} · ${hora(m.ts)}${m.es_audio ? " · 🎤" : ""}</small><br>${txt}</div>`
      : `<div class="ev out"><b>Bot → ${quien}</b> <small>${hora(m.ts)}</small><br>${txt}</div>`;
  }).join("") || `<p class="muted">Todavía no hay mensajes.</p>`;
}

function pintarCamiones() {
  const ch = st.usuarios.filter(u => u.rol === "chofer" && u.camion).sort((a, b) => a.simulado - b.simulado);
  $("#camiones").innerHTML = ch.map(u => {
    const c = u.camion;
    const vol = c.volumen_m3 || (c.largo_m ? c.largo_m * (c.ancho_m || 2.5) * (c.alto_m || 2.6) : 0);
    const mios = st.pedidos.filter(p => p.estado === "asignado" && p.chofer_tel === u.telefono);
    const kg = mios.reduce((s, p) => s + p.peso_kg, 0), m3 = mios.reduce((s, p) => s + (p.volumen_m3 || 0), 0);
    const pct = Math.round(100 * Math.max(c.capacidad_kg ? kg / c.capacidad_kg : 0, vol ? m3 / vol : 0));
    const ruta = u.ubicacion ? `${esc(u.ubicacion)}${u.destino ? " → " + esc(u.destino) : ""}` : "sin ubicación";
    return `<div class="cam ${u.simulado ? "" : "real"}"><b>${esc(u.nombre)}</b><span>${pct}%</span>
      <div class="bar"><i class="${pct >= 85 ? "lleno" : ""}" style="width:${Math.min(100, pct)}%"></i></div>
      <small>${ruta} · ${mios.length} pedido${mios.length === 1 ? "" : "s"} · ${kg.toLocaleString("es-CL")} de ${(c.capacidad_kg || 0).toLocaleString("es-CL")} kg</small></div>`;
  }).join("") || `<p class="muted">Sin camiones registrados.</p>`;
}

function pintarTodo() {
  ["chofer", "proveedor"].forEach(r => { pintarSelect(r); pintarChips(r); pintarChat(r); });
  pintarModos(); pintarKpis(); pintarFeed(); pintarCamiones();
}

// ---------- datos en vivo ----------
async function cargar() {
  const d = await api("/api/wa/estado");
  Object.assign(st, { usuarios: d.usuarios, pedidos: d.pedidos, chats: d.chats, demo: d.demo, modos: d.modos, kpis: d.kpis });
  pintarTodo();
}

function escuchar() {
  const es = new EventSource("/api/eventos");
  es.onmessage = ev => {
    const e = JSON.parse(ev.data);
    if (e.tipo === "wa_msg") {
      st.chats.push(e.data);
      ["chofer", "proveedor"].forEach(r => { if (st.ver[r] === e.data.tel) pintarChat(r); });
      if (!usuario(e.data.tel)) cargar(); else pintarFeed();
    } else if (e.tipo === "wa_estado") {
      st.usuarios = e.data.usuarios; st.pedidos = e.data.pedidos; st.kpis = e.data.kpis;
      ["chofer", "proveedor"].forEach(pintarSelect); pintarKpis(); pintarCamiones(); pintarFeed();
    } else if (e.tipo === "wa_reinicio") {
      st.ver = { chofer: null, proveedor: null }; cargar();
    }
  };
  es.onerror = () => setTimeout(() => { if (es.readyState === 2) escuchar(); }, 3000);
}

$("#b-reset").onclick = async () => {
  if (!confirm("¿Reiniciar la demo? Se borran los chats y vuelven las cargas de ejemplo.")) return;
  await api("/api/wa/reiniciar", { method: "POST" });
};
["chofer", "proveedor"].forEach(conectarCelular);
cargar().then(escuchar);
