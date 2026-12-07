"use strict";
/* Automatización de Autos – pantallas. Todo corre en este equipo (127.0.0.1). */

const $ = (sel, raiz = document) => raiz.querySelector(sel);
const $$ = (sel, raiz = document) => [...raiz.querySelectorAll(sel)];
const E = { esquema: null, hojas: {}, listas: {}, estado: null, filtroAutos: "Pendiente", buscar: "", auto: null };

const ROLES_NOMBRE = {
  P: "Párrafo", O: "Ordinal del resuelve", N: "Negrilla", C: "Centrado", I: "Izquierda",
  Q: "Cita", L: "Lista", T: "Título", E: "Renglón vacío",
};

// Campos de la hoja Autos que se muestran según el tipo (los demás quedan en «Mostrar todos»).
const CAMPOS_BASE = ["id", "estado", "radicado", "tipo", "fecha_auto", "sustanciador", "fecha_informe", "informe_texto",
  "motivacion", "ordenes", "recordatorio", "cierre", "prefijo", "observaciones"];
const CAMPOS_TIPO = {
  "Admite demanda": ["antecedente", "origen", "providencia_origen", "fecha_inadmisorio", "fecha_estado_inadmisorio",
    "vencimiento", "fecha_escrito", "ubicacion", "notificacion_a_cargo", "andje", "advertir_documentos", "oficio_reparto"],
  "Inadmite demanda": ["antecedente", "origen", "providencia_origen"],
  "Rechaza demanda": ["causal", "fecha_inadmisorio", "fecha_estado_inadmisorio", "vencimiento", "fecha_escrito",
    "ubicacion", "falencias_persisten", "factor", "remitir_a", "siguiente_paso"],
  "Contestación de la demanda": ["reforma", "fecha_reforma", "ubicacion_reforma", "nuevos_demandados", "vencimiento",
    "siguiente_paso", "fecha_audiencia", "hora_audiencia", "audiencia_continuacion", "audiencia_cancelada",
    "motivo_cancelacion"],
  "Admite tutela": [],
  "Inadmite tutela": [],
  "Rechaza tutela": ["causal", "fecha_inadmisorio", "fecha_estado_inadmisorio", "vencimiento", "fecha_escrito",
    "falencias_persisten", "factor", "remitir_a"],
};
// Columnas que se ven en las tablas de cada hoja.
const COLS_RESUMEN = {
  Autos: ["id", "estado", "radicado", "tipo", "fecha_auto", "sustanciador"],
  Expedientes: ["radicado", "clase", "fecha_radicacion", "regimen"],
  Partes: ["radicado", "rol", "nombre", "tipo_persona", "genero", "documento", "correo"],
  Apoderados: ["id_auto", "nombre", "calidad", "representa", "cedula", "tp"],
  Contestaciones: ["id_auto", "demandado", "forma_notificacion", "fecha_acuse", "fecha_contestacion", "resultado"],
  Falencias: ["id_auto", "codigo", "detalle"],
  Tutela: ["id_auto", "calidad", "origen", "derechos", "medida"],
  "Control_Términos": ["id_auto", "radicado", "tipo", "parte", "fecha_estado", "vencimiento", "estado"],
  Historial: ["fecha_hora", "id_auto", "radicado", "tipo", "archivo"],
  Sustanciadores: ["iniciales", "nombre", "activo"],
  "Catálogo": ["codigo", "aplica_a", "nombre", "norma_anterior", "norma_nueva"],
  Festivos: ["fecha", "descripcion"],
  Calendario: ["anio", "confirmados", "vacancia_inicio", "vacancia_fin"],
  Cierres: ["desde", "hasta", "motivo"],
  Despacho: ["campo", "valor"],
};

// ============================================================================ utilidades

function esc(t) {
  return String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function h(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}
function aISO(v) { // dd/mm/aaaa → aaaa-mm-dd (para <input type=date>)
  const m = String(v || "").match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/);
  return m ? `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}` : "";
}
function deISO(v) {
  const m = String(v || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : v;
}
function aHora(v) {
  const m = String(v || "").match(/^(\d{1,2}):(\d{2})/);
  return m ? `${m[1].padStart(2, "0")}:${m[2]}` : "";
}

async function api(url, opciones = {}) {
  const o = { headers: {}, ...opciones };
  if (o.json !== undefined) {
    o.method = o.method || "POST";
    o.headers["Content-Type"] = "application/json";
    o.body = JSON.stringify(o.json);
    delete o.json;
  }
  let r;
  try { r = await fetch(url, o); } catch (e) {
    throw new Error("No hay conexión con la app. ¿Se cerró la ventana del programa? Vuelva a abrirla con «Iniciar Autos».");
  }
  let datos = null;
  try { datos = await r.json(); } catch (e) { /* sin cuerpo */ }
  if (!r.ok) {
    let msg = datos && datos.detail;
    if (Array.isArray(msg)) msg = msg.map(x => x.msg).join("; ");
    const err = new Error(msg || `Error ${r.status}`);
    err.estado = r.status;
    err.datos = datos;
    throw err;
  }
  return datos;
}

let _toast;
function toast(msg, error = false, ms = 4500) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = error ? "error" : "";
  clearTimeout(_toast);
  _toast = setTimeout(() => t.classList.add("oculto"), ms);
}
async function intentar(fn) {
  try { return await fn(); } catch (e) {
    toast(e.message, true, 9000);
    if (e.estado === 409) cargarEstado();
    return undefined;
  }
}

// ---------------------------------------------------------------------------- modal
function abrirModal(titulo, cuerpo, botones = []) {
  $("#modal").classList.remove("ancho");
  $("#modal-titulo").textContent = titulo;
  const c = $("#modal-cuerpo");
  c.innerHTML = "";
  if (typeof cuerpo === "string") c.innerHTML = cuerpo; else c.append(cuerpo);
  const pie = $("#modal-pie");
  pie.innerHTML = "";
  for (const b of botones) {
    const el = h(`<button class="boton ${b.clase || ""}">${esc(b.texto)}</button>`);
    el.onclick = b.accion;
    pie.append(el);
  }
  $("#modal").classList.remove("oculto");
  const primero = c.querySelector("input, select, textarea");
  if (primero) setTimeout(() => primero.focus(), 30);
}
function cerrarModal() { $("#modal").classList.add("oculto"); $("#modal").classList.remove("ancho"); }
$("#modal-cerrar").onclick = cerrarModal;
document.addEventListener("keydown", e => { if (e.key === "Escape") cerrarModal(); });

function confirmar(titulo, mensaje, textoSi = "Sí, continuar", clase = "primario") {
  return new Promise(res => {
    abrirModal(titulo, `<div>${mensaje}</div>`, [
      { texto: "Cancelar", accion: () => { cerrarModal(); res(false); } },
      { texto: textoSi, clase, accion: () => { cerrarModal(); res(true); } },
    ]);
  });
}
function pedirFecha(titulo, etiqueta, valor = "") {
  return new Promise(res => {
    const cuerpo = h(`<div class="campo"><label>${esc(etiqueta)}</label><input type="date" value="${aISO(valor)}"></div>`);
    abrirModal(titulo, cuerpo, [
      { texto: "Cancelar", accion: () => { cerrarModal(); res(null); } },
      { texto: "Aceptar", clase: "primario", accion: () => {
        const v = $("input", cuerpo).value;
        if (!v) { toast("Escriba la fecha.", true); return; }
        cerrarModal(); res(deISO(v));
      } },
    ]);
  });
}

function abrirEnWindows(que, ruta = "") {
  return intentar(() => api("/api/abrir", { json: { que, ruta } }));
}

// ============================================================================ arranque y navegación

async function cargarEstado() {
  const est = await api("/api/estado");
  E.estado = est;
  $("#juzgado").textContent = est.juzgado;
  const av = $("#avisos-globales");
  av.innerHTML = "";
  document.body.classList.toggle("practica", !!est.practica);
  if (est.practica && !document.title.startsWith("PRÁCTICA")) document.title = "PRÁCTICA – " + document.title;
  if (est.practica) {
    const el = h(`<div class="aviso practica"><b>Modo práctica.</b> Los expedientes son ficticios y lo que genere
      queda en la carpeta «practica», con «PRÁCTICA» al inicio del nombre. Los datos reales del despacho no se tocan.
      <button class="boton">Restablecer los datos de práctica</button></div>`);
    $("button", el).onclick = async () => {
      const ok = await confirmar("Restablecer práctica",
        "Se borran los cambios hechos en los expedientes ficticios y vuelven a quedar como venían. ¿Continuar?",
        "Sí, restablecer");
      if (!ok) return;
      const r = await intentar(() => api("/api/practica/restablecer", { method: "POST" }));
      if (r) { toast(r.mensaje); await cargarEsquema(); await cargarEstado(); seguirDireccion(); }
    };
    av.append(el);
  } else if (est.modo_prueba) {
    av.append(h(`<div class="aviso info">Modo de prueba: se usan los datos de ${esc(est.expedientes)}.</div>`));
  }
  if (est.despacho_pendiente && est.despacho_pendiente.length) {
    const el = h(`<div class="aviso ambar"><b>Faltan los datos del despacho</b> (${esc(est.despacho_pendiente.join(", "))}).
      Mientras no se escriban, los autos salen con marcadores «…» en su lugar.
      <button class="boton">Escribirlos ahora</button></div>`);
    $("button", el).onclick = () => ir("configuracion");
    av.append(el);
  }
  for (const anio of est.anios_pendientes) {
    const el = h(`<div class="aviso ambar"><b>Faltan los festivos de ${anio}.</b> Sin ellos la app no puede contar términos que lleguen a ese año.
      <button class="boton">Registrarlos ahora</button></div>`);
    $("button", el).onclick = () => ir("calendario", anio);
    av.append(el);
  }
  for (const p of est.problemas_plantillas) {
    av.append(h(`<div class="aviso error">${esc(p)} Vaya a Configuración → Restaurar plantillas de fábrica.</div>`));
  }
  pintarContadorTerminos(est.terminos_alerta);
}

// Número en la pestaña Términos: inadmisorios vencidos (o que vencen hoy) sin auto siguiente preparado.
function pintarContadorTerminos(alerta) {
  const b = $('#menu button[data-vista="terminos"]');
  if (!b || !alerta) return;
  $(".contador", b)?.remove();
  const n = alerta.vencidos + alerta.hoy;
  if (!n) { b.title = ""; return; }
  const partes = [];
  if (alerta.vencidos) partes.push(`${alerta.vencidos} vencido${alerta.vencidos > 1 ? "s" : ""}`);
  if (alerta.hoy) partes.push(`${alerta.hoy} vence${alerta.hoy > 1 ? "n" : ""} hoy`);
  b.title = `${partes.join(" y ")}, sin auto siguiente preparado`;
  b.append(h(`<span class="contador ${alerta.vencidos ? "" : "ambar"}">${n}</span>`));
}

function contarAlertas(filas) {
  const p = filas.filter(f => f.estado === "En término" && !f.auto_siguiente);
  return { vencidos: p.filter(f => f.situacion === "Vencido").length, hoy: p.filter(f => f.situacion === "Vence hoy").length };
}

function refrescarContador() {
  return api("/api/terminos").then(f => pintarContadorTerminos(contarAlertas(f))).catch(() => {});
}

// La app puede quedar abierta todo el día: el número se refresca cada 30 minutos.
setInterval(refrescarContador, 30 * 60 * 1000);

async function cargarEsquema() {
  E.esquema = await api("/api/esquema");
  E.hojas = Object.fromEntries(E.esquema.hojas.map(x => [x.nombre, x]));
  E.listas = E.esquema.listas;
}

const VISTAS = {
  autos: vistaAutos, terminos: vistaTerminos, datos: vistaDatos, calendario: vistaCalendario,
  historial: vistaHistorial, configuracion: vistaConfiguracion,
};

function ir(vista, ...args) {
  $$("#menu button").forEach(b => b.classList.toggle("activo", b.dataset.vista === vista));
  if (!args.length) history.replaceState(null, "", `#${vista}`);
  const m = $("#principal");
  m.innerHTML = "";
  window.scrollTo(0, 0);
  VISTAS[vista](m, ...args);
}
$$("#menu button").forEach(b => { b.onclick = () => ir(b.dataset.vista); });

function seguirDireccion() {
  const hash = decodeURIComponent(location.hash.slice(1));
  if (hash.startsWith("auto/")) abrirAuto(hash.slice(5));
  else if (VISTAS[hash]) ir(hash);
  else ir("autos");
}

async function iniciar() {
  try {
    await Promise.all([cargarEstado(), cargarEsquema()]);
  } catch (e) {
    $("#principal").innerHTML = `<div class="aviso error">${esc(e.message)}</div>`;
    return;
  }
  window.addEventListener("hashchange", seguirDireccion);
  seguirDireccion();
}

// ============================================================================ AUTOS: lista

async function vistaAutos(m) {
  m.innerHTML = `
    <div class="barra">
      <h1 style="margin:0">Autos</h1><span class="separador"></span>
      <select id="f-estado" title="Filtrar por estado">
        <option value="Pendiente">Pendientes</option><option value="Generado">Generados</option>
        <option value="Anulado">Anulados</option><option value="">Todos</option>
      </select>
      <input type="search" id="f-buscar" placeholder="Buscar radicado, tipo o ID">
      <button class="boton" id="b-nuevo">+ Nuevo auto</button>
      <button class="boton primario" id="b-lote" disabled>Generar seleccionados</button>
      <button class="boton" id="b-excel" title="Abrir expedientes.xlsx en Excel">Abrir Excel</button>
      <button class="boton" id="b-salida">Carpeta de salida</button>
      <button class="boton" id="b-act">Actualizar</button>
    </div>
    <p class="suave pequeno" style="margin-top:-4px">Llene el Excel (o use «+ Nuevo auto»), revise la vista previa y genere el Word. Si tiene el Excel abierto, guárdelo y pulse «Actualizar»; ciérrelo antes de generar.</p>
    <div id="lista" class="tabla-envoltura"><div class="vacio">Revisando los autos…</div></div>`;
  $("#f-estado").value = E.filtroAutos;
  $("#f-buscar").value = E.buscar;
  $("#f-estado").onchange = e => { E.filtroAutos = e.target.value; pintar(); };
  $("#f-buscar").oninput = e => { E.buscar = e.target.value; pintar(); };
  $("#b-nuevo").onclick = nuevoAuto;
  $("#b-excel").onclick = () => abrirEnWindows("expedientes");
  $("#b-salida").onclick = () => abrirEnWindows("salida");
  $("#b-act").onclick = () => ir("autos");
  $("#b-lote").onclick = () => generarLote(seleccion());

  const contenedor = $("#lista");
  let autos = [];
  try { autos = await api("/api/autos"); } catch (e) {
    contenedor.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`;
    return;
  }
  if (!contenedor.isConnected) return; // el usuario cambió de pantalla mientras cargaba

  function seleccion() { return $$("#lista input.sel:checked").map(c => c.value); }
  function actualizarBoton() {
    const n = seleccion().length;
    $("#b-lote").disabled = !n;
    $("#b-lote").textContent = n ? `Generar seleccionados (${n})` : "Generar seleccionados";
  }

  function pintar() {
    const q = E.buscar.trim().toLowerCase();
    const qd = q.replace(/\D/g, "");
    const filas = autos.filter(a => (!E.filtroAutos || a.estado === E.filtroAutos) &&
      (!q || String(a.id) === q || a.tipo.toLowerCase().includes(q) ||
        (qd && String(a.radicado).replace(/\D/g, "").includes(qd))));
    if (!filas.length) {
      $("#lista").innerHTML = `<div class="vacio">No hay autos ${E.filtroAutos ? "en estado «" + esc(E.filtroAutos) + "»" : ""}. ${autos.length ? "" : "Agregue filas en la hoja Autos del Excel o use «+ Nuevo auto»."}</div>`;
      actualizarBoton();
      return;
    }
    const t = h(`<table class="tabla"><thead><tr>
      <th style="width:28px"><input type="checkbox" id="sel-todo" title="Seleccionar todos los pendientes"></th>
      <th>ID</th><th>Radicado</th><th>Tipo</th><th>Fecha</th><th>Sust.</th><th>Estado</th><th>Revisión</th></tr></thead><tbody></tbody></table>`);
    const tb = $("tbody", t);
    for (const a of filas) {
      let revision;
      if (a.estado !== "Pendiente") revision = `<span class="suave pequeno">${esc(a.archivo || "")}</span>`;
      else if (a.errores.length) revision = `<span class="insignia rojo" title="${esc(a.errores.join("\n"))}">${a.errores.length} error${a.errores.length > 1 ? "es" : ""}</span>`;
      else if (a.avisos.length) revision = `<span class="insignia ambar" title="${esc(a.avisos.join("\n"))}">Listo · ${a.avisos.length} aviso${a.avisos.length > 1 ? "s" : ""}</span>`;
      else revision = `<span class="insignia verde">Listo</span>`;
      const claseEstado = { Pendiente: "azul", Generado: "verde", Anulado: "gris" }[a.estado] || "gris";
      const tr = h(`<table><tr class="clic" data-id="${esc(a.id)}">
        <td>${a.estado === "Pendiente" ? `<input type="checkbox" class="sel" value="${esc(a.id)}">` : ""}</td>
        <td>${esc(a.id)}</td><td>${esc(a.rad_corto || a.radicado)}</td><td>${esc(a.tipo)}</td>
        <td>${esc(a.fecha_auto)}</td><td>${esc(a.sustanciador)}</td>
        <td><span class="insignia ${claseEstado}">${esc(a.estado)}</span></td><td>${revision}</td></tr></table>`).querySelector("tr");
      tr.onclick = e => { if (e.target.tagName !== "INPUT") abrirAuto(a.id); };
      tb.append(tr);
    }
    $("#lista").innerHTML = "";
    $("#lista").append(t);
    $("#sel-todo").onchange = e => { $$("#lista input.sel").forEach(c => { c.checked = e.target.checked; }); actualizarBoton(); };
    $$("#lista input.sel").forEach(c => { c.onchange = actualizarBoton; });
    actualizarBoton();
  }
  pintar();
}

async function nuevoAuto() {
  const hoja = E.hojas.Autos;
  const cols = hoja.columnas.filter(c => ["radicado", "tipo", "fecha_auto", "sustanciador"].includes(c.clave));
  const form = formulario(cols, { fecha_auto: deISO(new Date().toISOString().slice(0, 10)) });
  abrirModal("Nuevo auto", form, [
    { texto: "Cancelar", accion: cerrarModal },
    { texto: "Crear y completar datos", clase: "primario", accion: () => intentar(async () => {
      const valores = leerFormulario(form);
      const r = await api("/api/hojas/expedientes/Autos", { json: { valores: { ...valores, estado: "Pendiente" } } });
      cerrarModal();
      toast(`Auto ${r.id} creado.`);
      abrirAuto(r.id, "datos");
    }) },
  ]);
}

async function generarLote(ids) {
  if (!ids.length) return;
  const ok = await confirmar("Generar en lote",
    `Se generarán <b>${ids.length}</b> autos. Los que tengan errores se omitirán (ábralos para revisarlos).<br><br>Antes de seguir, cierre el Excel de expedientes si lo tiene abierto.`,
    "Generar");
  if (!ok) return;
  toast("Generando…", false, 60000);
  const res = await intentar(() => api("/api/lote", { json: { ids, forzar: false } }));
  if (!res) return;
  refrescarContador();
  const generados = res.filter(r => r.ok);
  const cuerpo = h(`<div></div>`);
  cuerpo.append(h(`<div class="aviso ${generados.length === res.length ? "ok" : "ambar"}">Se generaron ${generados.length} de ${res.length} autos.</div>`));
  const t = h(`<table class="tabla"><thead><tr><th>ID</th><th>Resultado</th><th></th></tr></thead><tbody></tbody></table>`);
  for (const r of res) {
    const tr = h(`<table><tr><td>${esc(r.id)}</td><td>${r.ok ? esc(r.archivo) : `<span style="color:var(--rojo)">${esc((r.errores || []).join(" · ") || r.mensaje || "")}</span>`}</td><td class="acciones"></td></tr></table>`).querySelector("tr");
    if (r.ok) {
      const b = h(`<button class="boton">Abrir</button>`);
      b.onclick = () => abrirEnWindows("archivo", r.ruta);
      $(".acciones", tr).append(b);
    } else {
      const b = h(`<button class="boton">Revisar</button>`);
      b.onclick = () => { cerrarModal(); abrirAuto(r.id); };
      $(".acciones", tr).append(b);
    }
    $("tbody", t).append(tr);
  }
  cuerpo.append(t);
  $("#toast").classList.add("oculto");
  abrirModal("Resultado del lote", cuerpo, [
    { texto: "Abrir carpeta de salida", accion: () => abrirEnWindows("salida") },
    { texto: "Cerrar", clase: "primario", accion: () => { cerrarModal(); ir("autos"); } },
  ]);
}

// ============================================================================ AUTOS: detalle

async function abrirAuto(id, pestana = "vista") {
  $$("#menu button").forEach(b => b.classList.toggle("activo", b.dataset.vista === "autos"));
  history.replaceState(null, "", `#auto/${encodeURIComponent(id)}`);
  const m = $("#principal");
  m.innerHTML = `<div class="vacio">Armando el auto ${esc(id)}…</div>`;
  const marca = m.firstElementChild;
  let r;
  try { r = await api(`/api/autos/${encodeURIComponent(id)}`); } catch (e) {
    m.innerHTML = `<div class="aviso error">${esc(e.message)}</div><button class="boton" onclick="ir('autos')">← Lista de autos</button>`;
    return;
  }
  if (!marca.isConnected) return;
  E.auto = r;
  m.innerHTML = `
    <div class="detalle-cab">
      <div>
        <button class="boton" id="volver">← Lista de autos</button>
        <h1 style="margin:10px 0 0">Auto ${esc(r.id)} · ${esc(r.tipo || "")}</h1>
        <div class="datos">
          <span>Radicado: <b>${esc(r.radicado || "")}</b></span>
          ${r.clase ? `<span>${esc(r.clase)}</span>` : ""}
          ${r.regimen ? `<span>Régimen: ${esc(r.regimen)}</span>` : ""}
          ${r.nombre_archivo ? `<span>Archivo: ${esc(r.nombre_archivo)}</span>` : ""}
        </div>
      </div>
      <div class="barra">
        <button class="boton" id="b-copiar" title="Crea un auto nuevo con los mismos datos">Duplicar</button>
        <button class="boton" id="b-anular">Anular</button>
        <button class="boton" id="b-word" title="Muestra el Word tal como quedará (con lo editado), sin guardarlo">Ver como Word</button>
        <button class="boton primario" id="b-generar">Generar Word</button>
      </div>
    </div>
    <div class="pestanas"><button data-p="vista">Vista previa</button><button data-p="datos">Datos del auto</button></div>
    <div id="pestana"></div>`;
  $("#volver").onclick = () => ir("autos");
  $("#b-generar").onclick = () => generarAuto(r);
  $("#b-word").onclick = () => verComoWord(r);
  $("#b-copiar").onclick = () => intentar(async () => {
    const x = await api(`/api/autos/${encodeURIComponent(r.id)}/copiar`, { json: {} });
    toast(`Se creó el auto ${x.id} (copia del ${r.id}).`);
    abrirAuto(x.id, "datos");
  });
  $("#b-anular").onclick = async () => {
    if (!await confirmar("Anular auto", `El auto ${esc(r.id)} quedará como «Anulado» y no se generará. Puede volver a ponerlo en «Pendiente» desde «Datos del auto».`, "Anular", "peligro")) return;
    await intentar(async () => {
      await api(`/api/autos/${encodeURIComponent(r.id)}/estado`, { json: { estado: "Anulado" } });
      ir("autos");
    });
  };
  const pestanas = { vista: pestanaVista, datos: pestanaDatos };
  const mostrar = p => {
    $$(".pestanas button", m).forEach(b => b.classList.toggle("activo", b.dataset.p === p));
    $("#b-generar").style.display = p === "vista" ? "" : "none";
    $("#b-word").style.display = p === "vista" ? "" : "none";
    const c = $("#pestana");
    c.innerHTML = "";
    pestanas[p](c, r);
  };
  $$(".pestanas button", m).forEach(b => { b.onclick = () => mostrar(b.dataset.p); });
  mostrar(pestana);
}

// ---------------------------------------------------------------------------- vista previa editable

function md2html(t) { return esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>"); }

function html2md(el) {
  let salida = "";
  const recorrer = (nodo, negrilla) => {
    for (const n of nodo.childNodes) {
      if (n.nodeType === Node.TEXT_NODE) {
        salida += negrilla ? `\u0001${n.textContent}\u0002` : n.textContent;
      } else if (n.nodeType === Node.ELEMENT_NODE) {
        if (n.tagName === "BR") { salida += " "; continue; }
        const b = negrilla || ["B", "STRONG"].includes(n.tagName) || /bold|[6-9]00/.test(n.style.fontWeight || "");
        recorrer(n, b);
      }
    }
  };
  recorrer(el, false);
  return salida.replace(/\u0002\u0001/g, "").replace(/\u0001(\s*)\u0002/g, "$1")
    .replace(/\u0001/g, "**").replace(/\u0002/g, "**").replace(/ /g, " ").replace(/\s+/g, " ").trim();
}

function parrafoEl(rol, texto) {
  const el = h(`<div class="par r-${rol}" contenteditable="true" spellcheck="true" data-rol="${rol}"></div>`);
  el.innerHTML = md2html(texto);
  return el;
}

function leerZona(zona) { return $$(".par", zona).map(p => ({ rol: p.dataset.rol, texto: html2md(p) })); }

function pestanaVista(c, r) {
  const fecha = r.campos_base.FECHA_AUTO || "";
  c.append(h(`<div class="columnas">
    <div>
      <div class="editor-barra">
        <button class="boton" id="e-neg" title="Negrilla (Ctrl+B)"><b>N</b></button>
        <select id="e-rol" title="Tipo de párrafo">${Object.entries(ROLES_NOMBRE).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>
        <button class="boton" id="e-mas" title="Agrega un párrafo debajo del actual">+ Párrafo</button>
        <button class="boton" id="e-sub" title="Subir párrafo">↑</button>
        <button class="boton" id="e-baj" title="Bajar párrafo">↓</button>
        <button class="boton peligro" id="e-del">Eliminar párrafo</button>
        <button class="boton" id="e-num" title="Vuelve a numerar PRIMERO, SEGUNDO… en los ordinales">Renumerar ordinales</button>
        <span class="separador" style="flex:1"></span>
        <span id="e-estado" class="insignia gris">Sin cambios</span>
        <button class="boton" id="e-reset" title="Descarta lo editado y vuelve a armar el auto con los datos del Excel">Descartar cambios</button>
      </div>
      <div class="hoja" id="hoja">
        <div class="membrete">
          <img src="/api/imagenes/logo" alt="" style="max-height:60px;max-width:260px" onerror="this.remove()">
          <div>${esc(r.campos_base.JUZGADO || "")}</div>
          <div class="linea">${esc(r.campos_base.DIRECCION || "")}</div>
        </div>
        <div class="zona-informe" id="z-informe"></div>
        <div class="separador-auto">
          <div>REPÚBLICA DE COLOMBIA</div><div>RAMA JUDICIAL</div><div>${esc(r.campos_base.JUZGADO || "")}</div>
          <div style="margin-top:10px">AUTO</div>
          <div style="font-weight:normal">${esc(r.campos_base.CIUDAD || "")}, ${esc(fecha)}.</div>
        </div>
        <div id="z-contenido"></div>
        <div class="constancia">Constancia de notificación por estado: la completa la Secretaría en el Word.</div>
      </div>
    </div>
    <div class="lateral" id="lateral"></div>
  </div>`));

  // Panel lateral: errores, avisos y términos
  const lat = $("#lateral", c);
  if (r.errores.length) lat.append(h(`<div class="aviso error"><b>Errores (${r.errores.length})</b><ul>${r.errores.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`));
  if (r.falta_anio) {
    const b = h(`<div class="aviso ambar">Registre los festivos de ${r.falta_anio} para calcular este término. <button class="boton">Ir al calendario</button></div>`);
    $("button", b).onclick = () => ir("calendario", r.falta_anio);
    lat.append(b);
  }
  if (r.avisos.length) lat.append(h(`<div class="aviso ambar"><b>Revise (${r.avisos.length})</b><ul>${r.avisos.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`));
  if (!r.errores.length && !r.avisos.length) lat.append(h(`<div class="aviso ok">Sin errores ni avisos.</div>`));
  if (r.terminos.length) {
    lat.append(h(`<h3>Términos calculados</h3>`));
    for (const t of r.terminos) {
      lat.append(h(`<details class="termino"><summary>${esc(t.titulo)}: ${esc(t.fecha || "—")}</summary><pre>${esc(t.pasos.join("\n"))}</pre></details>`));
    }
  }
  lat.append(h(`<p class="suave pequeno">Los cambios que haga en la hoja solo afectan este Word. Para que queden en el Excel, corríjalos en «Datos del auto».<br>Las palabras entre «¿ ?» o «comillas» indican datos que faltan.</p>`));

  const zi = $("#z-informe", c), zc = $("#z-contenido", c);
  r.informe.forEach(p => zi.append(parrafoEl(p.rol, p.texto)));
  r.contenido.forEach(p => zc.append(parrafoEl(p.rol, p.texto)));
  $$(".par", c).forEach(p => { if (/«[^»]*»|¿[^?]*\?/.test(p.textContent)) p.innerHTML = p.innerHTML.replace(/(«[^»]*»|¿[^?]*\?)/g, '<span class="marca-dato">$1</span>'); });

  const hoja = $("#hoja", c);
  let actual = null;
  const marcarEditado = () => { const e = $("#e-estado", c); e.textContent = "Editado"; e.className = "insignia ambar"; };
  hoja.addEventListener("focusin", e => {
    if (!e.target.classList.contains("par")) return;
    if (actual) actual.classList.remove("sel");
    actual = e.target;
    actual.classList.add("sel");
    $("#e-rol", c).value = actual.dataset.rol;
  });
  hoja.addEventListener("input", marcarEditado);
  hoja.addEventListener("paste", e => { // pega solo texto
    e.preventDefault();
    const texto = (e.clipboardData || window.clipboardData).getData("text/plain").replace(/\s*\n\s*/g, " ");
    document.execCommand("insertText", false, texto);
  });
  hoja.addEventListener("keydown", e => {
    if (e.key !== "Enter" || !e.target.classList.contains("par")) return;
    e.preventDefault(); // Enter parte el párrafo en dos
    const p = e.target;
    const sel = getSelection();
    if (!sel.rangeCount) return;
    const rango = sel.getRangeAt(0);
    rango.deleteContents();
    const resto = document.createRange();
    resto.selectNodeContents(p);
    resto.setStart(rango.endContainer, rango.endOffset);
    const nuevo = parrafoEl(p.dataset.rol === "O" ? "P" : p.dataset.rol, "");
    nuevo.append(resto.extractContents());
    p.after(nuevo);
    nuevo.focus();
    const ini = document.createRange();
    ini.setStart(nuevo, 0);
    ini.collapse(true);
    sel.removeAllRanges();
    sel.addRange(ini);
    marcarEditado();
  });
  const exigir = () => { if (!actual || !hoja.contains(actual)) { toast("Primero haga clic en un párrafo."); return false; } return true; };
  $("#e-neg", c).onmousedown = e => { e.preventDefault(); document.execCommand("bold"); marcarEditado(); };
  $("#e-rol", c).onchange = e => {
    if (!exigir()) return;
    actual.dataset.rol = e.target.value;
    actual.className = `par r-${e.target.value} sel`;
    marcarEditado();
  };
  $("#e-mas", c).onclick = () => {
    if (!exigir()) return;
    const n = parrafoEl("P", "");
    actual.after(n);
    n.focus();
    marcarEditado();
  };
  $("#e-del", c).onclick = () => {
    if (!exigir()) return;
    const sig = actual.nextElementSibling || actual.previousElementSibling;
    actual.remove();
    actual = null;
    if (sig && sig.classList.contains("par")) sig.focus();
    marcarEditado();
  };
  $("#e-sub", c).onclick = () => {
    if (!exigir()) return;
    const prev = actual.previousElementSibling;
    if (prev && prev.classList.contains("par")) { prev.before(actual); actual.focus(); marcarEditado(); }
  };
  $("#e-baj", c).onclick = () => {
    if (!exigir()) return;
    const sig = actual.nextElementSibling;
    if (sig && sig.classList.contains("par")) { sig.after(actual); actual.focus(); marcarEditado(); }
  };
  $("#e-num", c).onclick = () => {
    const ords = E.esquema.ordinales;
    const patron = new RegExp(`^(\\s*(?:<b>)?\\s*)(${[...ords].sort((a, b) => b.length - a.length).map(o => o.replace(/ /g, "\\s+")).join("|")})(\\s*(?:</b>)?\\s*:)`);
    let n = 0;
    for (const p of $$(".par", zc)) {
      if (patron.test(p.innerHTML)) { p.innerHTML = p.innerHTML.replace(patron, (_, a, __, c2) => `${a}${ords[n++] || ""}${c2}`); }
    }
    toast(`Se numeraron ${n} ordinales.`);
    marcarEditado();
  };
  $("#e-reset", c).onclick = async () => {
    if (await confirmar("Descartar cambios", "Se perderá lo que editó en la vista previa y el auto se volverá a armar con los datos del Excel.", "Descartar", "peligro")) abrirAuto(r.id);
  };
}

// ---------------------------------------------------------------------------- ver como Word
// docx-preview (app/web/vendor, local) dibuja el .docx en la página: márgenes, membrete, fuentes y saltos de
// página como en Word. Se carga solo la primera vez que se usa.

function cargarScript(src) {
  return new Promise((ok, mal) => {
    if ($(`script[src="${src}"]`)) { ok(); return; }
    const s = document.createElement("script");
    s.src = src;
    s.onload = ok;
    s.onerror = () => mal(new Error(`No se pudo cargar ${src}. Reinstale la app con «actualizar_autos».`));
    document.head.append(s);
  });
}

async function verComoWord(r) {
  const zi = $("#z-informe"), zc = $("#z-contenido");
  const cuerpo = h(`<div class="vista-word"><div class="vacio">Armando el Word…</div></div>`);
  abrirModal(`Así quedará el Word · Auto ${r.id}`, cuerpo, [
    { texto: "Cerrar", accion: cerrarModal },
    { texto: "Generar Word", clase: "primario", accion: () => { cerrarModal(); generarAuto(r); } },
  ]);
  $("#modal").classList.add("ancho");
  try {
    await cargarScript("/web/vendor/jszip.min.js");
    await cargarScript("/web/vendor/docx-preview.min.js");
    const resp = await fetch(`/api/autos/${encodeURIComponent(r.id)}/docx`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ informe: zi ? leerZona(zi) : null, contenido: zc ? leerZona(zc) : null }),
    });
    if (!resp.ok) {
      let msg = `Error ${resp.status}`;
      try { msg = (await resp.json()).detail || msg; } catch (e) { /* sin cuerpo */ }
      throw new Error(msg);
    }
    const blob = await resp.blob();
    if (!cuerpo.isConnected) return;
    cuerpo.innerHTML = "";
    await window.docx.renderAsync(blob, cuerpo, null, {
      className: "docx", inWrapper: true, breakPages: true, ignoreLastRenderedPageBreak: true,
      renderHeaders: true, renderFooters: true, useBase64URL: true,
    });
  } catch (e) {
    cuerpo.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`;
  }
}

async function generarAuto(r) {
  const zi = $("#z-informe"), zc = $("#z-contenido");
  const informe = zi ? leerZona(zi) : null, contenido = zc ? leerZona(zc) : null;
  let forzar = false;
  if (r.errores.length) {
    forzar = await confirmar("El auto tiene errores",
      `<ul>${r.errores.map(x => `<li>${esc(x)}</li>`).join("")}</ul>¿Quiere generar el Word de todos modos? Podrá corregirlo después en Word.`,
      "Generar de todos modos", "peligro");
    if (!forzar) return;
  }
  const b = $("#b-generar");
  b.disabled = true;
  const res = await intentar(() => api(`/api/autos/${encodeURIComponent(r.id)}/generar`, { json: { informe, contenido, forzar } }));
  b.disabled = false;
  if (!res) return;
  refrescarContador();
  if (!res.ok) { toast((res.errores || []).join(" · ") || res.mensaje, true, 9000); return; }
  const extra = [];
  if (res.registrados) extra.push("Se anotó el término en el control de términos.");
  if (res.resueltos) extra.push("Se cerró el registro del inadmisorio en el control de términos.");
  abrirModal("Auto generado", `<div class="aviso ok">Se guardó <b>${esc(res.archivo)}</b></div>
    <p class="suave">${esc(res.carpeta)}</p>${extra.map(x => `<p>${esc(x)}</p>`).join("")}`, [
    { texto: "Abrir carpeta", accion: () => abrirEnWindows("carpeta", res.ruta) },
    { texto: "Volver a la lista", accion: () => { cerrarModal(); ir("autos"); } },
    { texto: "Abrir el Word", clase: "primario", accion: () => { abrirEnWindows("archivo", res.ruta); cerrarModal(); ir("autos"); } },
  ]);
}

// ---------------------------------------------------------------------------- datos del auto

async function pestanaDatos(c, r) {
  c.innerHTML = `<div class="vacio">Cargando datos…</div>`;
  const marca = c.firstElementChild;
  let filas;
  try { filas = await api("/api/hojas/expedientes/Autos"); } catch (e) { c.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`; return; }
  if (!marca.isConnected) return;
  const fila = filas.find(a => String(a.id) === String(r.id));
  if (!fila) { c.innerHTML = `<div class="aviso error">No se encontró el auto ${esc(r.id)} en la hoja Autos.</div>`; return; }
  c.innerHTML = "";
  const tipo = fila.tipo;
  const visibles = new Set([...CAMPOS_BASE, ...(CAMPOS_TIPO[tipo] || [])]);
  const hoja = E.hojas.Autos;
  const tarjeta = h(`<div class="tarjeta"><div class="barra"><h2>Datos del auto (hoja Autos)</h2><span class="separador"></span>
    <label class="pequeno"><input type="checkbox" id="todos"> Mostrar todos los campos</label>
    <button class="boton primario" id="guardar-auto">Guardar y ver vista previa</button></div></div>`);
  const pintarForm = todos => {
    const viejo = $(".formulario", tarjeta);
    if (viejo) viejo.remove();
    const cols = hoja.columnas.filter(col => !col.solo_app && (todos || visibles.has(col.clave)));
    tarjeta.append(formulario(cols, fila));
  };
  pintarForm(false);
  $("#todos", tarjeta).onchange = e => pintarForm(e.target.checked);
  $("#guardar-auto", tarjeta).onclick = () => intentar(async () => {
    const valores = leerFormulario($(".formulario", tarjeta));
    await api("/api/hojas/expedientes/Autos", { json: { valores, fila: fila._fila } });
    toast("Guardado.");
    abrirAuto(valores.id || r.id, "vista");
  });
  c.append(tarjeta);

  const rad = fila.radicado;
  const idAuto = String(fila.id);
  const secciones = [
    { titulo: "Expediente", hoja: "Expedientes", filtro: { radicado: rad }, nuevos: { radicado: rad },
      ayuda: "Clase de proceso y fecha de radicación (define si aplica la Ley 2452 de 2025)." },
    { titulo: "Partes del proceso", hoja: "Partes", filtro: { radicado: rad }, nuevos: { radicado: rad },
      ayuda: "Demandantes, demandados, accionantes… Sirven para todos los autos de este radicado." },
    { titulo: "Apoderados a los que se reconoce personería en este auto", hoja: "Apoderados", filtro: { id_auto: idAuto },
      nuevos: { radicado: rad, id_auto: idAuto } },
  ];
  if (tipo === "Inadmite demanda" || tipo === "Inadmite tutela") {
    secciones.push({ titulo: tipo === "Inadmite tutela" ? "Requerimientos (códigos T…)" : "Falencias de la demanda (códigos D…)",
      hoja: "Falencias", filtro: { id_auto: idAuto }, nuevos: { id_auto: idAuto } });
  }
  if (tipo === "Contestación de la demanda") {
    secciones.push({ titulo: "Contestaciones (una fila por demandado)", hoja: "Contestaciones", filtro: { id_auto: idAuto },
      nuevos: { id_auto: idAuto }, ayuda: "Defectos: escriba los códigos C01, C02… separados por coma." });
  }
  if (tipo && tipo.endsWith("tutela")) {
    secciones.push({ titulo: "Datos de la tutela", hoja: "Tutela", filtro: { id_auto: idAuto }, nuevos: { id_auto: idAuto } });
  }
  for (const s of secciones) {
    const cont = h(`<div class="tarjeta"></div>`);
    c.append(cont);
    tablaHoja(cont, { libro: "expedientes", ...s });
  }
}

// ============================================================================ formularios genéricos

function campoEl(col, valor) {
  const id = `c-${col.clave}-${Math.random().toString(36).slice(2, 7)}`;
  const ancho = col.tipo === "largo" ? " ancho" : "";
  const el = h(`<div class="campo${ancho}" data-clave="${col.clave}" data-tipo="${col.tipo}">
    <label for="${id}">${esc(col.titulo)}${col.obligatorio ? ' <span class="ob">*</span>' : ""}</label></div>`);
  let input;
  const v = valor ?? "";
  if (col.tipo === "largo") {
    input = h(`<textarea id="${id}"></textarea>`);
    input.value = v;
  } else if (col.tipo === "fecha") {
    input = h(`<input type="date" id="${id}">`);
    input.value = aISO(v);
  } else if (col.tipo === "hora") {
    input = h(`<input type="time" id="${id}">`);
    input.value = aHora(v);
  } else if (col.tipo === "numero") {
    input = h(`<input type="number" step="any" id="${id}">`);
    input.value = v;
  } else if (col.lista) {
    const opciones = [...(E.listas[col.lista] || [])];
    if (v !== "" && !opciones.includes(String(v))) opciones.unshift(String(v));
    input = h(`<select id="${id}"><option value=""></option>${opciones.map(o => `<option>${esc(o)}</option>`).join("")}</select>`);
    input.value = String(v);
  } else {
    input = h(`<input type="text" id="${id}">`);
    input.value = v;
  }
  input.addEventListener("input", () => el.classList.add("cambiado"));
  el.append(input);
  if (col.ayuda) el.append(h(`<span class="ayuda">${esc(col.ayuda)}</span>`));
  return el;
}

function formulario(columnas, valores = {}) {
  const f = h(`<div class="formulario"></div>`);
  for (const col of columnas) {
    let v = valores[col.clave];
    if ((v === undefined || v === "") && valores._fila === undefined && col.por_defecto != null) v = col.por_defecto;
    f.append(campoEl(col, v));
  }
  return f;
}

function leerFormulario(f) {
  const valores = {};
  for (const campo of $$(".campo", f)) {
    const input = $("input, select, textarea", campo);
    let v = input.value;
    if (campo.dataset.tipo === "fecha") v = v ? deISO(v) : "";
    valores[campo.dataset.clave] = typeof v === "string" ? v.trim() : v;
  }
  return valores;
}

function editarFila(libro, nombreHoja, fila, alGuardar, prefijado = {}) {
  const hoja = E.hojas[nombreHoja];
  const cols = hoja.columnas.filter(c => !c.solo_app || libro === "despacho");
  const valores = fila ? fila : { ...prefijado };
  const form = formulario(cols, valores);
  const botones = [{ texto: "Cancelar", accion: cerrarModal }];
  if (fila) {
    botones.unshift({ texto: "Eliminar", clase: "peligro", accion: async () => {
      if (!await confirmar("Eliminar fila", "¿Eliminar esta fila del Excel? (Se guarda una copia diaria del libro en datos/copias.)", "Eliminar", "peligro")) return;
      await intentar(async () => {
        await api(`/api/hojas/${libro}/${encodeURIComponent(nombreHoja)}/${fila._fila}`, { method: "DELETE" });
        toast("Fila eliminada.");
        alGuardar && alGuardar();
      });
    } });
  }
  botones.push({ texto: "Guardar", clase: "primario", accion: () => intentar(async () => {
    const v = leerFormulario(form);
    const res = await api(`/api/hojas/${libro}/${encodeURIComponent(nombreHoja)}`, { json: { valores: v, fila: fila ? fila._fila : null } });
    cerrarModal();
    toast(res.aviso || "Guardado.", false, res.aviso ? 8000 : 3000);
    alGuardar && alGuardar(res);
  }) });
  abrirModal(`${fila ? "Editar" : "Agregar"} – ${nombreHoja}`, h(`<div><p class="suave pequeno" style="margin-top:0">${esc(hoja.descripcion)}</p></div>`), botones);
  $("#modal-cuerpo").append(form);
}

async function tablaHoja(cont, opc) {
  const { libro, hoja: nombreHoja, titulo, filtro = {}, nuevos = {}, ayuda, soloLectura } = opc;
  const hoja = E.hojas[nombreHoja];
  const recargar = () => tablaHoja(cont, opc);
  const qs = new URLSearchParams(filtro).toString();
  let filas;
  try { filas = await api(`/api/hojas/${libro}/${encodeURIComponent(nombreHoja)}${qs ? "?" + qs : ""}`); } catch (e) {
    cont.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`;
    return;
  }
  if (opc.filtrar) filas = filas.filter(opc.filtrar);
  const claves = (COLS_RESUMEN[nombreHoja] || hoja.columnas.slice(0, 6).map(c => c.clave))
    .filter(k => !(k in filtro) || k === "radicado" && !filtro.radicado);
  const cols = claves.map(k => hoja.columnas.find(c => c.clave === k)).filter(Boolean);
  cont.innerHTML = "";
  const cab = h(`<div class="barra"><h2>${esc(titulo || nombreHoja)}</h2><span class="suave pequeno">${filas.length} fila${filas.length === 1 ? "" : "s"}</span><span class="separador"></span></div>`);
  if (!soloLectura && !hoja.solo_app) {
    const b = h(`<button class="boton">+ Agregar</button>`);
    b.onclick = () => editarFila(libro, nombreHoja, null, recargar, nuevos);
    cab.append(b);
  }
  cont.append(cab);
  if (ayuda) cont.append(h(`<p class="suave pequeno" style="margin-top:-6px">${esc(ayuda)}</p>`));
  if (!filas.length) { cont.append(h(`<div class="vacio">Sin filas.</div>`)); return; }
  const t = h(`<div class="tabla-envoltura"><table class="tabla"><thead><tr>${cols.map(c => `<th>${esc(c.titulo)}</th>`).join("")}</tr></thead><tbody></tbody></table></div>`);
  for (const f of filas) {
    const tr = h(`<table><tr class="${soloLectura ? "" : "clic"}">${cols.map(c => `<td>${esc(f[c.clave])}</td>`).join("")}</tr></table>`).querySelector("tr");
    if (!soloLectura) tr.onclick = () => editarFila(libro, nombreHoja, f, recargar);
    $("tbody", t).append(tr);
  }
  cont.append(t);
}

// ============================================================================ TÉRMINOS

async function vistaTerminos(m) {
  m.innerHTML = `<div class="barra"><h1 style="margin:0">Control de términos</h1><span class="separador"></span>
    <label class="pequeno"><input type="checkbox" id="ver-resueltos"> Ver también los resueltos</label>
    <button class="boton" id="act">Actualizar</button></div>
    <p class="suave pequeno" style="margin-top:-4px">Cada auto inadmisorio generado queda aquí con su término. La fecha del estado se propone para el día hábil siguiente al auto: corríjala si el estado salió otro día.</p>
    <div id="t-lista" class="tabla-envoltura"><div class="vacio">Cargando…</div></div>`;
  $("#act").onclick = () => ir("terminos");
  let filas;
  const cont = $("#t-lista");
  try { filas = await api("/api/terminos"); } catch (e) { cont.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`; return; }
  pintarContadorTerminos(contarAlertas(filas));
  if (!cont.isConnected) return;
  const pintar = () => {
    const todos = $("#ver-resueltos").checked;
    const vis = filas.filter(f => todos || f.estado !== "Resuelto");
    if (!vis.length) { $("#t-lista").innerHTML = `<div class="vacio">No hay términos pendientes.</div>`; return; }
    const t = h(`<table class="tabla"><thead><tr><th>Radicado</th><th>Qué se inadmitió</th><th>Parte</th><th>Auto</th><th>Estado / comunicación</th><th>Días</th><th>Vence</th><th>Situación</th><th>Subsanó</th><th></th></tr></thead><tbody></tbody></table>`);
    for (const f of vis) {
      const clase = { Vencido: "rojo", "Vence hoy": "ambar", "En término": "azul", Subsanado: "verde", Resuelto: "gris", "Vencido sin subsanar": "rojo" }[f.situacion] || "gris";
      const tr = h(`<table><tr>
        <td>${esc(f.radicado)}</td><td>${esc(f.tipo)}</td><td>${esc(f.parte)}</td>
        <td>${esc(f.fecha_auto)} <span class="suave pequeno">(ID ${esc(f.id_auto)})</span></td>
        <td>${esc(f.fecha_estado)}</td><td>${esc(f.dias)}</td><td><b>${esc(f.vencimiento)}</b></td>
        <td><span class="insignia ${clase}">${esc(f.situacion)}</span>${f.auto_siguiente ? `<div class="pequeno suave">Auto siguiente: ${esc(f.auto_siguiente)}</div>` : ""}</td>
        <td>${esc(f.fecha_subsanacion)}</td><td class="acciones"></td></tr></table>`).querySelector("tr");
      const acc = $(".acciones", tr);
      const boton = (texto, fn, clase2 = "") => { const b = h(`<button class="boton ${clase2}">${texto}</button>`); b.onclick = fn; acc.append(b, " "); };
      if (f.estado !== "Resuelto") {
        boton("Fecha del estado", async () => {
          const v = await pedirFecha("Fecha del estado", "¿Qué día se notificó por estado (o se comunicó) el auto?", f.fecha_estado);
          if (v) await intentar(async () => { await api(`/api/terminos/${f._fila}`, { json: { fecha_estado: v } }); toast("Término recalculado."); ir("terminos"); });
        });
        boton("Subsanó", async () => {
          const v = await pedirFecha("Escrito de subsanación", "¿Qué día se presentó la subsanación o corrección?", f.fecha_subsanacion);
          if (!v) return;
          await intentar(async () => {
            await api(`/api/terminos/${f._fila}`, { json: { estado: "Subsanado", fecha_subsanacion: v } });
            const venc = aISO(f.vencimiento), sub = aISO(v);
            const tarde = venc && sub > venc;
            if (await confirmar("Preparar el auto siguiente", tarde
              ? `La subsanación (${esc(v)}) es posterior al vencimiento (${esc(f.vencimiento)}). ¿Preparar el auto de rechazo?`
              : "¿Preparar ahora el auto que sigue (admisión)? Quedará en la lista de autos para revisar.", "Preparar")) {
              const x = await api(`/api/terminos/${f._fila}/siguiente`, { json: { como: tarde ? "Vencido" : "Subsanado" } });
              refrescarContador();
              if (tarde) toast("Recuerde escoger la causal «Subsanó por fuera del término».", false, 8000);
              abrirAuto(x.id, "datos");
            } else ir("terminos");
          });
        });
        if (["Vencido", "Vence hoy"].includes(f.situacion) && !f.auto_siguiente) {
          boton("Preparar rechazo", () => intentar(async () => {
            const x = await api(`/api/terminos/${f._fila}/siguiente`, { json: { como: "Vencido" } });
            refrescarContador();
            toast(`Se creó el auto ${x.id} (${x.tipo}).`);
            abrirAuto(x.id);
          }), "primario");
        }
        boton("Resuelto", () => intentar(async () => {
          await api(`/api/terminos/${f._fila}`, { json: { estado: "Resuelto" } });
          ir("terminos");
        }));
      }
      $("tbody", t).append(tr);
    }
    $("#t-lista").innerHTML = "";
    $("#t-lista").append(t);
  };
  $("#ver-resueltos").onchange = pintar;
  pintar();
}

// ============================================================================ EXPEDIENTES Y DATOS

function vistaDatos(m, hojaInicial) {
  const exp = E.esquema.hojas.filter(x => x.libro === "expedientes");
  const des = E.esquema.hojas.filter(x => x.libro === "despacho" && !["Despacho", "Festivos", "Calendario"].includes(x.nombre));
  m.innerHTML = `<div class="barra"><h1 style="margin:0">Expedientes y datos</h1><span class="separador"></span>
    <select id="d-hoja">
      <optgroup label="Expedientes (expedientes.xlsx)">${exp.map(x => `<option value="expedientes|${esc(x.nombre)}">${esc(x.nombre)}</option>`).join("")}</optgroup>
      <optgroup label="Despacho (despacho.xlsx)">${des.map(x => `<option value="despacho|${esc(x.nombre)}">${esc(x.nombre)}</option>`).join("")}</optgroup>
    </select>
    <input type="search" id="d-buscar" placeholder="Filtrar por radicado">
    <button class="boton" id="d-excel">Abrir en Excel</button></div>
    <p id="d-desc" class="suave pequeno" style="margin-top:-4px"></p>
    <div id="d-tabla" class="tarjeta"></div>`;
  const sel = $("#d-hoja");
  if (hojaInicial) sel.value = hojaInicial;
  const pintar = () => {
    const [libro, nombre] = sel.value.split("|");
    $("#d-desc").textContent = E.hojas[nombre].descripcion;
    const q = $("#d-buscar").value.replace(/\D/g, "");
    const tieneRad = E.hojas[nombre].columnas.some(c => c.clave === "radicado");
    $("#d-buscar").style.display = tieneRad ? "" : "none";
    tablaHoja($("#d-tabla"), { libro, hoja: nombre, filtro: tieneRad && q ? { radicado: q } : {}, soloLectura: E.hojas[nombre].solo_app && libro === "expedientes" });
  };
  sel.onchange = pintar;
  let espera;
  $("#d-buscar").oninput = () => { clearTimeout(espera); espera = setTimeout(pintar, 300); };
  $("#d-excel").onclick = () => abrirEnWindows(sel.value.split("|")[0]);
  pintar();
}

// ============================================================================ CALENDARIO

async function vistaCalendario(m, anioEditar) {
  m.innerHTML = `<div class="barra"><h1 style="margin:0">Calendario judicial</h1></div>
    <p class="suave">Días inhábiles: sábados, domingos, festivos confirmados, vacancia judicial, Semana Santa (lunes a domingo) y cierres extraordinarios. Cada año la app pide confirmar los festivos antes de contar términos.</p>
    <div id="c-pend"></div><div class="anios" id="c-anios"></div>
    <div class="tarjeta" style="margin-top:16px" id="c-cierres"></div>`;
  let cal;
  const anios = $("#c-anios");
  try { cal = await api("/api/calendario"); } catch (e) { m.append(h(`<div class="aviso error">${esc(e.message)}</div>`)); return; }
  if (!anios.isConnected) return;
  for (const anio of cal.pendientes) {
    const el = h(`<div class="aviso ambar"><b>${anio}:</b> festivos sin confirmar. <button class="boton primario">Registrar festivos de ${anio}</button></div>`);
    $("button", el).onclick = () => editarAnio(anio, true);
    $("#c-pend").append(el);
  }
  for (const a of cal.anios) {
    const el = h(`<div class="anio"><h3>${a.anio} ${a.confirmado ? '<span class="insignia verde">Confirmado</span>' : '<span class="insignia ambar">Sin confirmar</span>'}</h3>
      <div class="pequeno">${a.festivos.length} festivos</div>
      <div class="pequeno suave">Semana Santa: ${esc(a.santa[0])} – ${esc(a.santa[1])}</div>
      <div class="pequeno suave">Vacancia: ${esc(a.vacancia[0])} – ${esc(a.vacancia[1])}</div>
      <button class="boton" style="margin-top:8px">${a.confirmado ? "Ver / corregir" : "Registrar"}</button></div>`);
    $("button", el).onclick = () => editarAnio(a.anio, !a.confirmado, a);
    $("#c-anios").append(el);
  }
  const otro = h(`<div class="anio"><h3>Otro año</h3><input type="number" min="2020" max="2100" value="${new Date().getFullYear() + 1}" style="width:100px"> <button class="boton">Registrar</button></div>`);
  $("button", otro).onclick = () => editarAnio(parseInt($("input", otro).value, 10), true);
  $("#c-anios").append(otro);
  tablaHoja($("#c-cierres"), { libro: "despacho", hoja: "Cierres", titulo: "Cierres extraordinarios del despacho",
    ayuda: "Días en que no corren términos por cierre del despacho (traslados, inventarios, paro, etc.)." });
  if (anioEditar) {
    const a = cal.anios.find(x => x.anio === anioEditar);
    editarAnio(anioEditar, !(a && a.confirmado), a);
  }
}

async function editarAnio(anio, sugerir, actual) {
  let datos = actual;
  if (sugerir || !datos) datos = await intentar(() => api(`/api/calendario/${anio}/sugerencia`));
  if (!datos) return;
  const cuerpo = h(`<div>
    ${sugerir ? `<div class="aviso ambar">Lista calculada por la app (fechas fijas, Ley Emiliani y fiestas que dependen de la Pascua). <b>Verifíquela con el calendario oficial</b> antes de confirmar.</div>` : ""}
    <table class="tabla festivos-tabla"><thead><tr><th>Fecha</th><th>Festivo</th><th></th></tr></thead><tbody></tbody></table>
    <button class="boton" id="f-mas" style="margin:8px 0">+ Agregar festivo</button>
    <div class="formulario">
      <div class="campo"><label>Inicio vacancia judicial (fin de ${anio})</label><input type="date" id="v-ini" value="${aISO(datos.vacancia[0])}"></div>
      <div class="campo"><label>Fin vacancia judicial</label><input type="date" id="v-fin" value="${aISO(datos.vacancia[1])}"></div>
      <div class="campo"><label>Semana Santa: lunes</label><input type="date" id="s-ini" value="${aISO(datos.santa[0])}"></div>
      <div class="campo"><label>Semana Santa: domingo</label><input type="date" id="s-fin" value="${aISO(datos.santa[1])}"></div>
    </div></div>`);
  const tb = $("tbody", cuerpo);
  const fila = (f = { fecha: "", nombre: "" }) => {
    const tr = h(`<table><tr><td><input type="date" value="${aISO(f.fecha)}"></td><td><input type="text" value="${esc(f.nombre)}" style="width:100%"></td><td><button class="boton-icono" title="Quitar">×</button></td></tr></table>`).querySelector("tr");
    $("button", tr).onclick = () => tr.remove();
    tb.append(tr);
  };
  datos.festivos.forEach(fila);
  $("#f-mas", cuerpo).onclick = () => fila();
  abrirModal(`Festivos y vacancia de ${anio}`, cuerpo, [
    { texto: "Cancelar", accion: cerrarModal },
    { texto: "Guardar y confirmar el año", clase: "primario", accion: () => intentar(async () => {
      const festivos = $$("tr", tb).map(tr => ({ fecha: deISO($$("input", tr)[0].value), nombre: $$("input", tr)[1].value }))
        .filter(f => f.fecha);
      const par = (a, b) => [deISO($(a, cuerpo).value), deISO($(b, cuerpo).value)];
      await api(`/api/calendario/${anio}`, { json: { festivos, vacancia: par("#v-ini", "#v-fin"), santa: par("#s-ini", "#s-fin") } });
      cerrarModal();
      toast(`Año ${anio} confirmado con ${festivos.length} festivos.`);
      await cargarEstado();
      ir("calendario");
    }) },
  ]);
}

// ============================================================================ HISTORIAL

async function vistaHistorial(m) {
  m.innerHTML = `<div class="barra"><h1 style="margin:0">Historial de autos generados</h1><span class="separador"></span>
    <button class="boton" id="h-salida">Carpeta de salida</button></div><div id="h-lista" class="tabla-envoltura"><div class="vacio">Cargando…</div></div>`;
  $("#h-salida").onclick = () => abrirEnWindows("salida");
  let filas;
  const cont = $("#h-lista");
  try { filas = await api("/api/historial"); } catch (e) { cont.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`; return; }
  if (!cont.isConnected) return;
  if (!filas.length) { $("#h-lista").innerHTML = `<div class="vacio">Todavía no se ha generado ningún auto.</div>`; return; }
  const t = h(`<table class="tabla"><thead><tr><th>Fecha y hora</th><th>ID</th><th>Radicado</th><th>Tipo</th><th>Archivo</th><th>Editado</th><th>Usuario</th><th></th></tr></thead><tbody></tbody></table>`);
  for (const f of filas) {
    const nombre = String(f.archivo || "").split(/[\\/]/).pop();
    const tr = h(`<table><tr><td>${esc(f.fecha_hora)}</td><td>${esc(f.id_auto)}</td><td>${esc(f.radicado)}</td><td>${esc(f.tipo)}</td>
      <td>${esc(nombre)}</td><td>${esc(f.editado)}</td><td>${esc(f.usuario)}</td><td class="acciones"></td></tr></table>`).querySelector("tr");
    if (f.existe) {
      const b = h(`<button class="boton">Abrir</button>`);
      b.onclick = () => abrirEnWindows("archivo", f.archivo);
      $(".acciones", tr).append(b);
    } else $(".acciones", tr).append(h(`<span class="suave pequeno">movido o borrado</span>`));
    $("tbody", t).append(tr);
  }
  $("#h-lista").innerHTML = "";
  $("#h-lista").append(t);
}

// ============================================================================ CONFIGURACIÓN

async function vistaConfiguracion(m) {
  m.innerHTML = `<h1>Configuración</h1>
    <div class="tarjeta" id="cf-despacho"><h2>Datos del despacho</h2><div class="vacio">Cargando…</div></div>
    <div class="tarjeta"><h2>Plantillas de Word</h2>
      <p class="suave">Puede cambiar los textos de los autos en <b>bloques.docx</b> y el membrete, márgenes o constancia en las plantillas base. Respete las llaves {{ }} y los marcadores [[INFORME]] y [[CONTENIDO]]. Guarde y cierre Word antes de generar.</p>
      <div class="barra">
        <button class="boton" data-abrir="bloques">Abrir textos de los autos (bloques.docx)</button>
        <button class="boton" data-abrir="base_auto">Abrir plantilla base de autos</button>
        <button class="boton" data-abrir="base_tutela">Abrir plantilla base de tutela</button>
        <button class="boton" data-abrir="plantillas">Abrir carpeta de plantillas</button>
        <button class="boton peligro" id="cf-restaurar">Restaurar plantillas de fábrica</button>
      </div>
      <h3>Imágenes del membrete</h3>
      <p class="suave pequeno">Al cambiar una imagen se regeneran las dos plantillas base (la versión anterior queda en plantillas/copias). No use imágenes de firmas.</p>
      <div class="imagenes">
        <figure><img id="img-logo" alt="Sin logo"><figcaption>Logo del membrete</figcaption><input type="file" accept="image/png,image/jpeg" data-img="logo"></figure>
        <figure><img id="img-escudo" alt="Sin escudo"><figcaption>Escudo</figcaption><input type="file" accept="image/png,image/jpeg" data-img="escudo"></figure>
      </div>
    </div>
    <div class="tarjeta" id="cf-sust"></div>
    <div class="tarjeta" id="cf-cat"></div>
    <div class="tarjeta"><h2>Carpetas y archivos</h2>
      <div class="barra">
        <button class="boton" data-abrir="datos">Carpeta de datos (Excel)</button>
        <button class="boton" data-abrir="expedientes">Excel de expedientes</button>
        <button class="boton" data-abrir="despacho">Excel del despacho</button>
        <button class="boton" data-abrir="salida">Carpeta de salida</button>
      </div>
      <p class="suave pequeno" id="cf-info"></p>
    </div>`;
  $$("[data-abrir]", m).forEach(b => { b.onclick = () => abrirEnWindows(b.dataset.abrir); });
  const est = E.estado;
  $("#cf-info").innerHTML = `Versión ${esc(est.version)} · Datos: ${esc(est.expedientes)} · Salida: ${esc(est.salida)}<br>La app funciona solo en este equipo (127.0.0.1): no envía información a internet.`;
  const verImg = () => { $("#img-logo").src = `/api/imagenes/logo?${Date.now()}`; $("#img-escudo").src = `/api/imagenes/escudo?${Date.now()}`; };
  verImg();
  $$("input[data-img]", m).forEach(inp => {
    inp.onchange = () => intentar(async () => {
      if (!inp.files.length) return;
      const fd = new FormData();
      fd.append("archivo", inp.files[0]);
      const r = await api(`/api/imagenes/${inp.dataset.img}`, { method: "POST", body: fd });
      toast(r.mensaje, false, 7000);
      verImg();
    });
  });
  $("#cf-restaurar").onclick = async () => {
    if (!await confirmar("Restaurar plantillas", "Se reemplazarán bloques.docx y las dos plantillas base por las de fábrica. Las actuales se guardan en plantillas/copias. ¿Continuar?", "Restaurar", "peligro")) return;
    await intentar(async () => { const r = await api("/api/plantillas/restaurar", { json: {} }); toast(r.mensaje, false, 7000); cargarEstado(); });
  };
  tablaHoja($("#cf-sust"), { libro: "despacho", hoja: "Sustanciadores", titulo: "Sustanciadores (iniciales al pie del auto)" })
    .then(() => {});
  tablaHoja($("#cf-cat"), { libro: "despacho", hoja: "Catálogo", titulo: "Catálogo de falencias y requerimientos",
    ayuda: "D = demanda, C = contestación, T = tutela. En el texto, {detalle} es donde va lo que escriba en la hoja Falencias." });

  // Datos del despacho
  let campos;
  try { campos = await api("/api/despacho"); } catch (e) { $("#cf-despacho").innerHTML = `<div class="aviso error">${esc(e.message)}</div>`; return; }
  const cont = $("#cf-despacho");
  cont.innerHTML = `<div class="barra"><h2>Datos del despacho</h2><span class="separador"></span><button class="boton primario" id="cf-guardar">Guardar cambios</button></div>
    <p class="suave pequeno" style="margin-top:-6px">Para usar la app en otro despacho basta con cambiar estos datos, el logo y, si hace falta, los textos de bloques.docx.</p>`;
  const nombres = { juzgado: "Nombre del juzgado (mayúsculas)", juzgado_corto: "Nombre corto", ciudad: "Ciudad", direccion: "Dirección y teléfono",
    linea_estados: "Línea de estados electrónicos", correo: "Correo del despacho", juez: "Nombre del juez", juez_genero: "Género del juez",
    cargo_juez: "Cargo del juez", secretario: "Secretario(a)", cargo_secretario: "Cargo del secretario(a)",
    inicio_ley_2452: "Inicio Ley 2452 de 2025", cierre_ordinario: "Cierre autos de proceso", cierre_tutela: "Cierre autos de tutela",
    carpeta_salida: "Carpeta donde se guardan los Word" };
  const f = h(`<div class="formulario"></div>`);
  for (const c of campos) {
    const col = { clave: c.clave, titulo: nombres[c.clave] || c.clave, tipo: c.clave === "inicio_ley_2452" ? "fecha" : "texto",
      lista: c.clave === "juez_genero" ? "GENEROS" : null, ayuda: c.ayuda };
    f.append(campoEl(col, c.valor));
  }
  cont.append(f);
  $("#cf-guardar").onclick = () => intentar(async () => {
    const cambiados = $$(".campo.cambiado", f);
    if (!cambiados.length) { toast("No hay cambios."); return; }
    for (const campo of cambiados) {
      const input = $("input, select, textarea", campo);
      let v = input.value;
      if (campo.dataset.tipo === "fecha") v = deISO(v);
      await api("/api/despacho", { json: { clave: campo.dataset.clave, valor: v } });
      campo.classList.remove("cambiado");
    }
    toast("Datos del despacho guardados.");
    cargarEstado();
  });
}

iniciar();
