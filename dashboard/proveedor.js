// Plataforma del proveedor: solicitud de transporte profesional, camioneros recomendados con tarifa desglosada
// en vivo (se recalcula mientras llenas el formulario), reserva directa y seguimiento de "Mis cargas".
const $ = s => document.querySelector(s);
const form = $("#form");
const st = { usuarios: [], pedidos: [], demo: {}, prov: null, recs: [] };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clp = n => "$" + Math.round(n || 0).toLocaleString("es-CL");
const num = (n, d = 0) => Number(n || 0).toLocaleString("es-CL", { maximumFractionDigits: d });
const ESTADO = { buscando: "Buscando camión", con_ofertas: "Con tarifas", asignado: "Asignada", cancelado: "Cancelada" };
const TIPO = { seco: "seco", refrigerado: "refrigerado", cama_baja: "cama baja" };
const SEM = { verde: "🟢", amarillo: "🟡", rojo: "🔴" };

async function api(url, opts = {}) {
  const r = await fetch(url, opts);
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof d.detail === "string" ? d.detail : "Revisa los campos marcados");
  return d;
}
const post = (url, body) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
function aviso(texto, ok = false) { $("#msg").innerHTML = texto ? `<div class="aviso ${ok ? "ok" : ""}">${esc(texto)}</div>` : ""; }

// ---------- formulario ----------
const DETALLE = ["direccion_retiro", "direccion_entrega", "fecha_retiro", "hora_desde", "hora_hasta", "fecha_entrega", "embalaje",
  "apilable", "fragil", "peligrosa", "clase_onu", "temperatura", "carga_descarga", "forma_pago", "valor_declarado", "seguro",
  "factura", "empresa", "rut", "contacto_nombre", "contacto_tel", "notas"];

function valor(name) {
  const el = form.elements[name];
  if (!el) return undefined;
  if (el.type === "checkbox") return el.checked;
  if (el.type === "number") return el.value === "" ? null : Number(el.value);
  return el.value.trim();
}

function solicitud(extra = {}) {
  const detalle = {};
  DETALLE.forEach(k => { detalle[k] = valor(k); });
  if (detalle.valor_declarado === null) delete detalle.valor_declarado;
  return {
    proveedor_tel: st.prov, origen: valor("origen"), destino: valor("destino"), peso_kg: valor("peso_kg"),
    volumen_m3: valor("volumen_m3"), pallets: valor("pallets"), descripcion: valor("descripcion") || "carga general",
    precio: valor("precio") || null, tipo_camion_req: valor("tipo_camion_req"), exclusivo: valor("exclusivo"),
    requiere_frio: valor("requiere_frio"), detalle, ...extra,
  };
}

function listoParaCotizar() { return valor("origen") && valor("destino") && valor("peso_kg") > 0; }

function condicionales() {
  form.querySelectorAll("[data-si]").forEach(el => { el.hidden = !form.elements[el.dataset.si].checked; });
}

function llenar(datos) {
  const set = (k, v) => { if (v != null && form.elements[k]) form.elements[k].value = v; };
  set("origen", datos.origen); set("destino", datos.destino); set("peso_kg", datos.peso_kg);
  set("pallets", datos.pallets); set("volumen_m3", datos.volumen_m3); set("precio", datos.precio);
  set("descripcion", datos.descripcion);
  if (datos.requiere_frio) form.elements.requiere_frio.checked = true;
  if (datos.pallets) form.elements.embalaje.value = "Pallets";
  if (datos.fecha) form.elements.fecha_retiro.value = fechaISO(datos.fecha === "mañana" ? 1 : datos.fecha === "pasado mañana" ? 2 : 0);
  condicionales();
}

function fechaISO(dias = 0) {
  const d = new Date(); d.setDate(d.getDate() + dias);
  return d.toLocaleDateString("sv-SE");
}

// ---------- recomendados ----------
let tCotizar = null, seqCotizar = 0;
function programarCotizacion() {
  clearTimeout(tCotizar);
  tCotizar = setTimeout(cotizar, 350);
}

async function cotizar() {
  if (!listoParaCotizar()) {
    st.recs = [];
    $("#rec-info").textContent = "Completa comuna de retiro, de entrega y peso para ver tarifas";
    $("#recomendados").innerHTML = "";
    return;
  }
  const mio = ++seqCotizar;
  try {
    const d = await post("/api/cotizar", solicitud());
    if (mio !== seqCotizar) return;
    st.recs = d.recomendados;
    const enRuta = d.recomendados.filter(r => r.en_ruta).length;
    $("#rec-info").textContent = `${num(d.km)} km · ${num(d.volumen_m3, 1)} m³ · ${enRuta} en tu ruta, ${d.recomendados.length - enRuta} más lejos · ` +
      `flete dedicado ~${clp(d.dedicado)} · diésel ref. ${clp(d.referencias.diesel_clp_litro)}/L`;
    pintarRecs();
  } catch (e) {
    if (mio !== seqCotizar) return;
    $("#rec-info").textContent = e.message;
    $("#recomendados").innerHTML = "";
  }
}

function desglose(q) {
  const fila = (a, b, cls = "") => `<tr class="${cls}"><td>${a}</td><td>${b}</td></tr>`;
  return `<table class="desg">
    ${fila(`Viaje: ${num(q.km_a_retiro)} km hasta el retiro + ${num(q.km_con_carga)} km con tu carga`, `${num(q.km_total)} km`)}
    ${fila(`Diésel: ${num(q.litros, 1)} L (rinde ${num(q.rendimiento_km_l, 1)} km/L) × ${clp(q.diesel_clp_litro)}`, clp(q.diesel))}
    ${fila("Peajes del tramo con carga", clp(q.peajes))}
    ${fila("Operación: neumáticos, mantención, seguro y sueldo", clp(q.operacion))}
    ${fila("Costo del tramo (camión completo)", clp(q.costo_tramo))}
    ${fila(`Tu carga usa el ${q.uso_pct}% del camión → pagas el ${q.parte_pct}%`, clp(q.costo_tramo * q.parte_pct / 100))}
    ${fila(`Ganancia del camionero (${num(q.margen_pct)}%)`, clp(q.ganancia))}
    ${fila("Precio final" + (q.precio === q.minimo ? " (su mínimo por viaje)" : ""), clp(q.precio), "total")}
  </table>`;
}

function pintarRecs() {
  if (!st.recs.length) {
    $("#recomendados").innerHTML = `<p class="muted">No hay camioneros con espacio para esta carga en esa ruta. Publica la solicitud y les avisamos
      a los que vayan quedando disponibles.</p>`;
    return;
  }
  $("#recomendados").innerHTML = st.recs.map((r, i) => {
    const c = r.chofer, q = r.cotizacion;
    const dist = q.km_a_retiro < 3 ? "en tu misma comuna" : `a ${num(q.km_a_retiro)} km del retiro`;
    const ruta = c.ubicacion ? `${esc(c.ubicacion)}${c.destino ? " → " + esc(c.destino) : ""}` : "";
    return `<article class="rec ${i === 0 ? "top1" : ""}">
      <div class="quien"><b>${esc(c.nombre)}</b> ${SEM[c.ficha.nivel] || ""}
        <span class="etq ${r.en_ruta ? "" : "lejos"}">${r.en_ruta ? "en tu ruta" : "más lejos"}</span>
        <small>Camión ${TIPO[c.tipo] || c.tipo} · ${num(c.capacidad_kg)} kg · ${num(c.volumen_m3, 1)} m³${c.patente ? " · " + esc(c.patente) : ""}</small>
        <small>${dist} · va ${ruta} · retira ~${esc(q.retira_aprox)}</small>
        <small>${esc(c.ficha.frase)}</small></div>
      <div class="valor"><b>${clp(q.precio)}</b><small>${q.por_km ? clp(q.por_km) + "/km con carga" : ""}</small>
        ${q.ahorro ? `<div class="ahorro">ahorras ${clp(q.ahorro)} vs. flete dedicado</div>` : ""}</div>
      <details ${i === 0 ? "open" : ""}><summary>¿De dónde sale el precio?</summary>${desglose(q)}</details>
      <div class="acc"><button class="btn ${i === 0 ? "ok" : ""}" data-reservar="${esc(c.tel)}">Reservar con ${esc(c.nombre.split(" ")[0])}</button>
        ${c.real ? `<span class="muted">camionero real: confirma por WhatsApp</span>` : ""}</div>
    </article>`;
  }).join("");
}

// ---------- mis cargas ----------
function chofer(tel) { return st.usuarios.find(u => u.telefono === tel); }

function tarjeta(p) {
  const ofertas = [...p.ofertas].sort((a, b) => a.precio - b.precio).map(o => {
    const btn = o.estado === "pendiente" && p.estado !== "asignado"
      ? `<button class="btn ok" data-aceptar="${esc(p.id)}" data-tel="${esc(o.chofer_tel)}">Aceptar</button>`
      : `<span class="muted">${o.estado === "aceptada" ? "✅ aceptada" : "—"}</span>`;
    const q = o.desglose;
    const sub = q ? `${num(q.km_total)} km · ${num(q.litros)} L diésel · usa ${q.parte_pct}% · retira ~${esc(q.retira_aprox)}` : "";
    return `<div class="of ${o.estado}"><div><b>${esc(o.chofer_nombre)}</b><small>${sub}</small></div>
      <span class="precio">${clp(o.precio)}</span>${btn}</div>`;
  }).join("");
  const d = p.detalle || {};
  const extras = [d.direccion_retiro && `Retiro: ${esc(d.direccion_retiro)}`, d.hora_desde && `${esc(d.hora_desde)}–${esc(d.hora_hasta)}`,
    d.embalaje && esc(d.embalaje), p.tipo_camion_req && `camión ${TIPO[p.tipo_camion_req]}`, p.exclusivo && "exclusivo",
    d.seguro && "con seguro", d.forma_pago && esc(d.forma_pago)].filter(Boolean).join(" · ");
  const ch = chofer(p.chofer_tel);
  const asig = p.estado === "asignado" ? `<p class="muted">La lleva <b>${esc(ch ? ch.nombre : p.chofer_tel)}</b> por <b>${clp(p.precio_final)}</b> · WhatsApp ${esc(p.chofer_tel)}</p>` : "";
  const mas = p.estado === "asignado" ? "" : `<div class="acciones"><button class="btn" data-mas="${esc(p.id)}">🔎 Buscar más camioneros</button></div>`;
  return `<article class="ped">
    <div class="ped-top"><b>${esc(p.id)} · ${esc(p.descripcion)}</b><span class="estado ${p.estado}">${ESTADO[p.estado]}</span><span class="muted">${esc(p.fuente)}</span></div>
    <div class="datos"><span><strong>${esc(p.origen)} → ${esc(p.destino)}</strong></span><span>${num(p.peso_kg)} kg${p.volumen_m3 ? " · " + num(p.volumen_m3, 1) + " m³" : ""}</span>
      <span>${p.precio ? clp(p.precio) : "pide tarifas"}</span><span>${esc(p.fecha)}</span></div>
    ${extras ? `<div class="datos">${extras}</div>` : ""}${asig}${ofertas}${mas}</article>`;
}

function pintarPedidos() {
  const mios = st.pedidos.filter(p => p.proveedor_tel === st.prov).reverse();
  $("#pedidos").innerHTML = mios.map(tarjeta).join("") || `<p class="muted">Todavía no tienes cargas. Llena la solicitud o escríbele al bot por WhatsApp.</p>`;
  const abiertas = mios.filter(p => p.estado !== "asignado").length, asig = mios.length - abiertas;
  $("#kpis-prov").textContent = mios.length ? `${abiertas} buscando · ${asig} asignada${asig === 1 ? "" : "s"}` : "";
}

function pintarSelect() {
  const provs = st.usuarios.filter(u => u.rol === "proveedor");
  if (!st.prov) st.prov = st.demo.proveedor;
  if (!provs.some(u => u.telefono === st.prov)) provs.unshift({ telefono: st.prov, nombre: "Distribuidora Demo" });
  const html = provs.map(u => `<option value="${esc(u.telefono)}" ${u.telefono === st.prov ? "selected" : ""}>${esc(u.nombre)}</option>`).join("");
  if ($("#s-prov").dataset.html !== html) { $("#s-prov").innerHTML = html; $("#s-prov").dataset.html = html; }
}

// ---------- acciones ----------
async function reservar(tel) {
  if (!form.elements.fecha_retiro.value) form.elements.fecha_retiro.value = fechaISO();
  const r = await post("/api/solicitudes", solicitud({ chofer_tel: tel }));
  const nom = (st.recs.find(x => x.chofer.tel === tel) || {}).chofer?.nombre || "el camionero";
  const msgs = { asignado: [`Reservado con ${nom}: ${r.pedido.id} por ${clp(r.pedido.precio_final)}. Le avisamos por WhatsApp.`, true],
    esperando_camionero: [`Solicitud ${r.pedido.id} enviada. ${nom} confirma por WhatsApp.`, true],
    sin_espacio: [`${nom} ya no tiene espacio. Publicamos ${r.pedido.id} y verás otras tarifas en Mis cargas.`, false],
    camionero_no_disponible: [`${nom} ya no está disponible. Publicamos ${r.pedido.id} para los demás.`, false] };
  aviso(...(msgs[r.estado] || [`Publicada ${r.pedido.id}.`, true]));
  cotizar();
}

$("#recomendados").onclick = async e => {
  const b = e.target.closest("[data-reservar]");
  if (!b) return;
  b.disabled = true;
  try { await reservar(b.dataset.reservar); } catch (err) { aviso(err.message); b.disabled = false; }
};

$("#pedidos").onclick = async e => {
  const b = e.target.closest("button");
  if (!b) return;
  b.disabled = true;
  try {
    if (b.dataset.aceptar) {
      await post(`/api/pedidos/${b.dataset.aceptar}/aceptar`, { chofer_tel: b.dataset.tel });
      aviso("Listo: le avisamos al camionero por WhatsApp.", true);
    } else if (b.dataset.mas) {
      const r = await post(`/api/pedidos/${b.dataset.mas}/buscar-mas`, {});
      aviso(r.avisados ? `Consultamos a ${r.avisados} camionero${r.avisados === 1 ? "" : "s"} más.` : "Ya consultamos a todos los que pasan por esa ruta.", r.avisados > 0);
    }
  } catch (err) { aviso(err.message); b.disabled = false; }
};

form.onsubmit = async e => {
  e.preventDefault();
  form.querySelectorAll("[required]").forEach(el => el.classList.add("tocado"));
  if (!form.elements.fecha_retiro.value) form.elements.fecha_retiro.value = fechaISO();
  if (!listoParaCotizar()) return aviso("Faltan datos obligatorios: comuna de retiro, comuna de entrega y peso.");
  try {
    const r = await post("/api/solicitudes", solicitud());
    const n = r.pedido.ofertas.filter(o => o.estado === "pendiente").length;
    aviso(`Publicada ${r.pedido.id}: ${n} tarifa${n === 1 ? "" : "s"} recibida${n === 1 ? "" : "s"} al tiro. Elige en Mis cargas.`, true);
  } catch (err) { aviso(err.message); }
};

$("#b-rapido").onclick = async () => {
  const texto = $("#t-rapido").value.trim();
  if (!texto) return;
  try {
    const d = await post("/api/interpretar", { texto });
    llenar(d);
    const falta = ["origen", "destino", "peso_kg"].filter(k => !d[k]).map(k => ({ origen: "comuna de retiro", destino: "comuna de entrega", peso_kg: "peso" }[k]));
    aviso(falta.length ? `Completé lo que entendí. Falta: ${falta.join(", ")}.` : "Formulario completado. Revisa y ajusta lo que quieras.", !falta.length);
    cotizar();
  } catch (err) { aviso(err.message); }
};
$("#t-rapido").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); $("#b-rapido").click(); } };

form.addEventListener("input", e => { condicionales(); if (e.target.name !== "notas") programarCotizacion(); });
form.addEventListener("change", () => { condicionales(); programarCotizacion(); });
$("#s-prov").onchange = e => { st.prov = e.target.value; pintarPedidos(); };

// ---------- datos en vivo ----------
async function cargar() {
  const [d, lugares] = await Promise.all([api("/api/wa/estado"), api("/api/lugares")]);
  Object.assign(st, { usuarios: d.usuarios, pedidos: d.pedidos, demo: d.demo });
  $("#l-lugares").innerHTML = lugares.map(l => `<option value="${esc(l)}">`).join("");
  pintarSelect(); pintarPedidos();
}

function escuchar() {
  const es = new EventSource("/api/eventos");
  es.onmessage = ev => {
    const e = JSON.parse(ev.data);
    if (e.tipo === "wa_estado") { st.usuarios = e.data.usuarios; st.pedidos = e.data.pedidos; pintarSelect(); pintarPedidos(); }
    else if (e.tipo === "wa_reinicio") { cargar(); cotizar(); }
  };
}

form.elements.fecha_retiro.value = fechaISO();
form.elements.fecha_retiro.min = fechaISO();
condicionales();
cargar().then(() => {
  escuchar();
  if (location.hash === "#ejemplo") {      // atajo para la demo
    llenar({ origen: "Rancagua", destino: "San Antonio", peso_kg: 5000, pallets: 14, descripcion: "fertilizante" });
    form.elements.direccion_retiro.value = "Av. Industrial 1450, bodega 3";
    form.elements.direccion_entrega.value = "Puerto San Antonio, acceso norte";
    form.elements.empresa.value = "Distribuidora Demo"; form.elements.rut.value = "77.654.321-7";
    cotizar();
  }
});
