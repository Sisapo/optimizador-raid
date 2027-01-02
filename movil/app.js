// Optimizador RAID · móvil — interfaz. El cálculo lo hace worker.js (Python con Pyodide).
"use strict";
const $ = (s) => document.querySelector(s);
const ESC = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const FMT = (n) => (n === null || n === undefined || n === "") ? "" : Math.round(n).toLocaleString("es-ES");
const STAT_ES = { HP: "VIDA", ATQ: "ATQ", DEF: "DEF", VEL: "VEL", PCRIT: "PCRIT", DCRIT: "DCRIT", RES: "RES", PREC: "PREC" };
const AFIN_ES = { magic: "Magia", force: "Fuerza", spirit: "Espíritu", void: "Vacío" };

// ---------------------------------------------------------------- pestañas
document.querySelectorAll("#tabs button").forEach((b) => b.onclick = () => {
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
  document.querySelectorAll("main section").forEach((s) => s.classList.toggle("on", s.id === b.dataset.t));
  window.scrollTo(0, 0);
});

// ---------------------------------------------------------------- worker
const worker = new Worker("worker.js", { type: "module" });
let sig = 0;
const pend = new Map();
worker.onmessage = (ev) => {
  const p = pend.get(ev.data.id);
  if (!p) return;
  pend.delete(ev.data.id);
  ev.data.ok ? p.ok(ev.data.data) : p.mal(new Error(ev.data.error));
};
function py(cmd, extra, transfer) {
  return new Promise((ok, mal) => {
    const id = ++sig;
    pend.set(id, { ok, mal });
    worker.postMessage(Object.assign({ id, cmd }, extra), transfer || []);
  });
}
const llamar = async (fn, ...args) => JSON.parse(await py("llamar", { fn, args }));

// ---------------------------------------------------------------- guardar el zip en el teléfono (IndexedDB)
function bd() {
  return new Promise((ok, mal) => {
    const r = indexedDB.open("raid_movil", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("f");
    r.onsuccess = () => ok(r.result);
    r.onerror = () => mal(r.error);
  });
}
async function guardarZip(buf) {
  const db = await bd();
  return new Promise((ok, mal) => {
    const t = db.transaction("f", "readwrite");
    t.objectStore("f").put(buf, "zip");
    t.oncomplete = ok; t.onerror = () => mal(t.error);
  });
}
async function leerZip() {
  const db = await bd();
  return new Promise((ok) => {
    const r = db.transaction("f").objectStore("f").get("zip");
    r.onsuccess = () => ok(r.result || null); r.onerror = () => ok(null);
  });
}

// ---------------------------------------------------------------- carga
let R = null; // resumen: campeones, modos, fijos
async function cargar(buf, guardar) {
  const est = $("#est-carga");
  est.textContent = "Preparando Python en el teléfono (la primera vez descarga unos 10 MB)…";
  try {
    const copia = buf.slice(0);
    const d = JSON.parse(await py("cargar", { zip: buf }, [buf]));
    if (guardar) await guardarZip(copia);
    R = d.resumen;
    $("#datos").innerHTML = `Cuenta <b>${ESC(d.meta.cuenta)}</b> · ${d.meta.campeones} campeones<br>` +
      `Datos del PC: <b>${ESC(d.meta.fecha)}</b> · versión ${ESC(d.meta.version)}`;
    $("#ifr").srcdoc = d.informe || "<p style='font-family:sans-serif'>Este archivo no trae informe.</p>";
    prepararFormularios();
    pintarMercy();
    pintarFusion();
    est.textContent = "Listo.";
  } catch (e) {
    est.textContent = "No se pudo cargar: " + e.message.split("\n").slice(-2).join(" ");
  }
}
// ---------------------------------------------------------------- Fusión (lista de RSL Helper)
function pintarFusion() {
  const d = (R && R.fusiones) || {};
  const card = $("#fusion-card");
  if (!card) return;
  const fs = d.fusiones || [];
  card.hidden = !fs.length && !d.aviso;
  let h = d.aviso ? `<div class="sub">${ESC(d.aviso)}</div>` : "";
  fs.forEach((f) => {
    h += `<div><b>${ESC(f.campeon)}</b> · ${ESC(f.tipo)} · ${ESC(f.inicio)} → ${ESC(f.fin)} · <span class="${f.estado === "terminada" ? "nc" : "si"}">${ESC(f.estado)}</span>` +
      (f.ya_lo_tienes ? ` · <span class="sub">ya lo tienes</span>` : "") + `</div>`;
    const ver = f.estado === "terminada" ? [] : f.fuentes.filter((x) => x.estado !== "pasada");
    if (ver.length) {
      h += `<table><tr><th>Fuente</th><th>Fechas</th><th class="num">Da</th><th></th></tr>`;
      ver.forEach((x) => h += `<tr><td>${ESC(x.nombre)}<div class="sub">${ESC(x.tipo)}${x.auto ? " · se puede granjear en auto" : ""}</div></td>` +
        `<td class="sub">${ESC(x.inicio.slice(5))} → ${ESC(x.fin.slice(5))}</td><td class="num">${x.recompensa}</td>` +
        `<td class="${x.estado === "en curso" ? "si" : "nc"}">${ESC(x.estado)}</td></tr>`);
      h += `</table>`;
    }
    if (f.estado !== "terminada") h += `<div class="sub">Quedan ${f.pendientes} fuentes (${f.recompensa_pendiente} de recompensa).</div>`;
  });
  h += `<div class="sub">Datos de la lista de fusiones de RSL Helper${d.fecha_datos ? " (" + ESC(d.fecha_datos) + ")" : ""}. Horas en UTC.</div>`;
  $("#fusion").innerHTML = h;
}

// ---------------------------------------------------------------- Mercy (contadores de RSL Helper)
const FRAG_ES = { Ancient: "Antiguo", Void: "Vacío", Sacred: "Sagrado", Primal: "Primigenio", Prism: "Prisma", Remnant: "Remanente" };
const RAR_ES = { Epic: "Épico", Legendary: "Legendario", Mythic: "Mítico" };
function pintarMercy() {
  const m = (R && R.mercy) || [];
  const card = $("#mercy-card");
  if (!card) return;
  card.hidden = !m.length;
  if (!m.length) return;
  let h = `<table><tr><th>Fragmento</th><th class="num">Tiradas</th><th class="num">Próxima</th><th class="num">Garantizado</th></tr>`;
  m.filter((x) => x.tiradas > 0 || x.garantizado_en).forEach((x) => {
    const sube = x.prob_siguiente != null && x.base != null && x.prob_siguiente > x.base;
    h += `<tr><td>${ESC(FRAG_ES[x.fragmento] || x.fragmento)} · ${ESC(RAR_ES[x.rareza] || x.rareza)}</td><td class="num">${x.tiradas}</td>` +
      `<td class="num">${x.prob_siguiente == null ? "—" : (sube ? "<span class='si'>" : "") + (+x.prob_siguiente).toLocaleString("es-ES", { maximumFractionDigits: 1 }) + " %" + (sube ? "</span>" : "")}</td>` +
      `<td class="num">${x.garantizado_en == null ? "—" : "en " + x.garantizado_en + " (faltan " + x.faltan_garantizado + ")"}</td></tr>`;
  });
  h += `</table><div class="sub">Tiradas desde el último de esa rareza (contadores de RSL Helper${R.mercy_fecha ? ", " + ESC(String(R.mercy_fecha).replace("T", " ")) : ""}). ` +
    `«Próxima»: probabilidad de la siguiente tirada (sube al activarse la mercy). «Garantizado»: tirada en la que llega al 100 %. ` +
    `Reglas de la comunidad (Plarium no las publica); sin regla conocida sale «—». Con invocación x2 la probabilidad base se duplica.</div>`;
  $("#mercy").innerHTML = h;
}
$("#zip").onchange = async (ev) => {
  const f = ev.target.files[0];
  if (f) cargar(await f.arrayBuffer(), true);
};
if (!window.RAID_PC) leerZip().then((b) => b && cargar(b, false));

// ---------------------------------------------------------------- instalar
let aviso = null;
window.addEventListener("beforeinstallprompt", (e) => {   // Android / Chrome
  e.preventDefault();
  aviso = e;
  $("#instalar").hidden = false;
});
$("#instalar").onclick = async () => {
  if (!aviso) return;
  aviso.prompt();
  await aviso.userChoice;
  aviso = null;
  $("#instalar").hidden = true;
};
const esIOS = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
  (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const instalada = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
if (esIOS && !instalada) $("#aviso-ios").hidden = false;

// ---------------------------------------------------------------- formularios
function selectorEquipo(cont, n) {
  cont.innerHTML = Array.from({ length: n }, (_, i) =>
    `<label>Campeón ${i + 1}</label><input list="lista-camps" autocomplete="off" data-i="${i}">`).join("");
}
const equipoDe = (cont) => [...cont.querySelectorAll("input")].map((x) => x.value.trim()).filter(Boolean);
function ponerEquipo(cont, nombres) {
  const ins = [...cont.querySelectorAll("input")];
  ins.forEach((x, i) => x.value = nombres[i] || "");
}
function chipsFijos(cont, destino, filtro, modoSel) {
  cont.innerHTML = "";
  (R.fijos || []).filter(filtro).forEach((f) => {
    const b = document.createElement("button");
    b.className = "s";
    b.textContent = f.modo || f.codigo;
    b.onclick = () => {
      ponerEquipo(destino, f.equipo);
      if (modoSel) modoSel.value = f.codigo;
      if (destino.id === "q-eq") $("#q-dif").value = /ULTRA/.test(f.codigo) ? "6" : /PESADILLA/.test(f.codigo) ? "5" : $("#q-dif").value;
    };
    cont.appendChild(b);
  });
}
function prepararFormularios() {
  $("#lista-camps").innerHTML = R.campeones.map((c) => `<option value="${ESC(c.nombre)}">`).join("");
  selectorEquipo($("#q-eq"), 5);
  selectorEquipo($("#o-eq"), 6);
  chipsFijos($("#q-fijos"), $("#q-eq"), (f) => f.codigo.startsWith("QUIMERA"));
  const opts = R.modos.map((m) => `<option value="${ESC(m.codigo)}">${ESC(m.nombre)}</option>`).join("");
  $("#o-modo").innerHTML = opts;
  $("#c-modo").innerHTML = opts;
  chipsFijos($("#o-fijos"), $("#o-eq"), () => true, $("#o-modo"));
  buscar();
}

// ---------------------------------------------------------------- Quimera
$("#q-ir").onclick = async () => {
  const eq = equipoDe($("#q-eq"));
  if (!R || eq.length < 1) return;
  $("#q-est").textContent = "Calculando…";
  try {
    const d = await llamar("logros", eq, parseInt($("#q-dif").value));
    let h = `<div class="card"><h2>${d.puntos} de 25 logros cubiertos</h2><div class="sub">${ESC(d.dificultad)} · afinidad de la semana: ${ESC(d.afinidad)}<br>${ESC(d.equipo.join(", "))}</div>`;
    d.avisos.forEach((a) => h += `<div class="aviso">${ESC(a)}</div>`);
    h += "</div>";
    for (const forma of ["Carnero", "León", "Víbora"]) {
      h += `<div class="card"><h2>${forma}</h2><table>`;
      d.logros.filter((x) => x.forma === forma).forEach((x) => {
        const est = x.estado === "SI" ? `<span class="si">✔${x.aprox ? " aprox." : ""}</span>` :
          x.estado === "NO" ? `<span class="no">✘</span>` : `<span class="nc">?</span>`;
        const hecho = x.conseguido === true ? ` <span class="si">· conseguido</span>` : x.conseguido === false && x.estado === "SI" ? ` <span class="nc">· no conseguido en tu última partida</span>` : "";
        const caja = window.RAID_PC ? `<br><label class="sub" style="display:inline-flex;gap:4px;align-items:center"><input type="checkbox" class="q-hecho" data-l="${ESC(forma + " " + x.n)}"${x.conseguido ? " checked" : ""} style="width:auto">conseguido</label>` : "";
        h += `<tr><td>${est}${caja}</td><td><b>${ESC(x.juego || "")}</b> ${ESC(x.texto)}${hecho}<div class="sub">${ESC(x.estado === "NO" ? "Falta: " + x.necesita : (x.quien || x.necesita))}</div></td></tr>`;
      });
      h += "</table></div>";
    }
    h += `<div class="sub">«Cubierto» = alguien del equipo tiene lo que pide el logro; si el perjuicio no entra (PREC) o no se usa a tiempo, no se completa. «?» = no se puede comprobar por habilidades. «#1 Fácil»… es como lo llama el juego (Ram Form Trials #1, Easy…).</div>`;
    if (window.RAID_PC) h += `<div class="card"><button class="p" id="q-guardar">Guardar los logros conseguidos en mi última partida</button><div class="sub">Marca los que salen en «Completed Trials» del resultado del juego. La app los compara con lo que predijo.</div><div class="estado" id="q-g-est"></div></div>`;
    $("#q-res").innerHTML = h;
    const g = $("#q-guardar");
    if (g) g.onclick = async () => {
      const logros = [...document.querySelectorAll(".q-hecho:checked")].map((x) => x.dataset.l);
      const r = await fetch("/pc/quimera_conseguidos", { method: "POST", body: JSON.stringify({ dif: parseInt($("#q-dif").value), equipo: d.equipo, logros }) }).then((x) => x.json());
      $("#q-g-est").textContent = r.ok ? `Guardado (${logros.length} logros). Se verá en el próximo análisis.` : r.error;
    };
    $("#q-est").textContent = "";
  } catch (e) { $("#q-est").textContent = "Error: " + e.message.split("\n").pop(); }
};
$("#q-sus").onclick = async () => {
  const eq = equipoDe($("#q-eq"));
  if (!R || eq.length < 2) return;
  $("#q-est").textContent = "Buscando sustitutos en tu cuenta…";
  try {
    const d = await llamar("sustitutos", eq, parseInt($("#q-dif").value));
    let h = `<div class="card"><h2>Sustitutos sin perder logros ni supervivencia</h2><table>`;
    for (const [k, v] of Object.entries(d)) {
      h += `<tr><td><b>${ESC(k)}</b></td><td>${v.length ? v.map((x) => `${ESC(x.nombre)} <span class="sub">(${x.logros} logros${x.afinidad === "debil" ? ", débil" : ""}${x.piezas < 6 ? ", sin equipar" : ""})</span>`).join("<br>") : "<span class='sub'>nadie de tu cuenta</span>"}</td></tr>`;
    }
    $("#q-res").insertAdjacentHTML("afterbegin", h + "</table></div>");
    $("#q-est").textContent = "";
  } catch (e) { $("#q-est").textContent = "Error: " + e.message.split("\n").pop(); }
};

// ---------------------------------------------------------------- Objetivos
$("#o-ir").onclick = async () => {
  const eq = equipoDe($("#o-eq"));
  if (!R || !eq.length) return;
  $("#o-est").textContent = "Calculando…";
  try {
    const d = await llamar("objetivos", eq, $("#o-modo").value);
    const por = {};
    d.forEach((o) => (por[o.campeon] = por[o.campeon] || []).push(o));
    let h = "";
    for (const [c, filas] of Object.entries(por)) {
      h += `<div class="card"><h2>${ESC(c)}</h2><table><tr><th>Stat</th><th>Objetivo</th><th class="num">Ahora</th><th></th></tr>`;
      filas.forEach((o) => {
        const m = o.cumple === true ? "<span class='si'>✔</span>" : o.cumple === false ? "<span class='no'>✘</span>" : "";
        h += `<tr><td>${STAT_ES[o.stat] || o.stat}</td><td>${ESC(o.objetivo)}<div class="sub">${ESC(o.motivo)}</div></td><td class="num">${FMT(o.actual)}</td><td>${m}</td></tr>`;
      });
      h += "</table></div>";
    }
    try {   // lo que pasó de verdad en tu última batalla grabada de este modo
      const a = await llamar("afinado", $("#o-modo").value);
      if (a && a.texto && a.texto.length) {
        h = `<div class="card"><h2>Tu última batalla (${ESC(a.fecha)}): afinado y protección</h2><ul>${a.texto.map((t) => `<li>${ESC(t)}</li>`).join("")}</ul>` +
          `<div class="sub">Datos reales del registro de RSL Helper (las batallas rápidas no se graban). «Turnos por turno del jefe»: cuántas veces actúa cada uno entre dos ataques del jefe. En un equipo inmortal nadie debería recibir daño sin protección.</div></div>` + h;
      }
    } catch (x) {}
    $("#o-res").innerHTML = h;
    $("#o-est").textContent = "";
  } catch (e) { $("#o-est").textContent = "Error: " + e.message.split("\n").pop(); }
};

// ---------------------------------------------------------------- Construir
$("#c-ir").onclick = async () => {
  const nombre = $("#c-camp").value.trim();
  if (!R || !nombre) return;
  $("#c-est").textContent = "Buscando la mejor combinación de piezas (puede tardar un poco)…";
  try {
    const comp = $("#c-comp").value.split(",").map((x) => x.trim()).filter(Boolean);
    const p = await llamar("construir", nombre, $("#c-modo").value, $("#c-min").value, $("#c-obj").value, $("#c-todos").checked, comp, $("#c-vel").checked);
    if (p.error) { $("#c-est").textContent = p.error; return; }
    let h = `<div class="card"><h2>${ESC(p.campeon)} — ${p.cumple ? "<span class='si'>cumple los mínimos</span>" : "<span class='no'>no llega a los mínimos con tus piezas</span>"}</h2>`;
    h += `<table><tr><th>Stat</th><th class="num">Ahora</th><th class="num">Con el plan</th></tr>`;
    Object.keys(p.antes).forEach((s) => h += `<tr><td>${STAT_ES[s] || s}</td><td class="num">${FMT(p.antes[s])}</td><td class="num">${FMT(p.despues[s])}</td></tr>`);
    h += `</table></div><div class="card"><table><tr><th>Pieza</th><th>Set · principal · secundarias</th><th>De dónde</th></tr>`;
    p.piezas.forEach((x) => h += `<tr data-id="${x.id ?? ""}" data-origen="${ESC(x.origen)}"><td>${ESC(x.ranura)}</td><td>${ESC(x.set)} · <b>${ESC(x.principal)}</b><div class="sub">${ESC(x.subs)} · ${ESC(x.rango)}</div></td><td>${x.origen.startsWith("quitar") ? `<span class="no">${ESC(x.origen)}</span>` : ESC(x.origen)}</td></tr>`);
    h += `</table><div class="sub">La app no equipa nada: cambia las piezas tú en el juego. Si quitas piezas a otro, guarda antes su equipo en el juego.</div></div>`;
    $("#c-res").innerHTML = h;
    $("#c-est").textContent = "";
  } catch (e) { $("#c-est").textContent = "Error: " + e.message.split("\n").pop(); }
};

$("#sd-ir").onclick = async () => {
  if (!R) return;
  try {
    const lista = await llamar("subir_danio");
    if (!lista.length) { $("#sd-res").innerHTML = `<div class="card"><div class="sub">Sin planes: analiza tu cuenta con la versión nueva en el PC.</div></div>`; return; }
    const pct = (x) => (x >= 0 ? "+" : "") + Math.round(x * 100) + " %";
    let h = `<div class="card"><h2>Subir el daño</h2><table><tr><th>Modo · campeón</th><th class="num">Daño estimado</th></tr>`;
    lista.forEach((p, i) => h += `<tr><td><a href="#" data-sd="${i}" style="color:var(--txt);font-weight:600;text-decoration:none">${ESC(p.campeon)}</a><div class="sub">${ESC(p.nombre_modo)}${p.parte_real ? " · hace el " + Math.round(p.parte_real * 100) + " % del daño" : ""}</div></td><td class="num">${p.util ? `<span class="si">${pct(p.ganancia)}</span>` : `<span class="nc">${p.peor && p.peor.length ? "no llega" : "ya está bien"}</span>`}</td></tr>`);
    h += `</table><div class="sub">Estimación por stats (stat con la que pega × crítico); no incluye sets de efecto, mejoras ni perjuicios. Compruébalo jugando con Start: la Batalla Rápida no queda grabada.</div></div>`;
    lista.forEach((p, i) => {
      if (!p.util) return;
      h += `<div class="card" id="sd-${i}"><h2>${ESC(p.campeon)} · ${ESC(p.nombre_modo)} <span class="si">${pct(p.ganancia)}</span></h2>`;
      if (p.por_habilidades) h += `<div class="sub">Daño calculado con las fórmulas de sus habilidades${p.escudos ? " y los escudos de su equipo (" + FMT(p.escudos) + "): menos VIDA y más DEF pegan más" : ""}.</div>`;
      if (p.set_conservado) h += `<div class="sub">Conserva su set ${ESC(p.set_conservado)}: solo cambia piezas por otras del mismo set (sus efectos no entran en la estimación).</div>`;
      if (p.senuelo) h += `<div class="aviso">Hydra: su daño crítico se queda por debajo del señuelo, para que las cabezas no se lo traguen.</div>`;
      if (p.otros_modos.length) h += `<div class="sub">También pega en: ${ESC(p.otros_modos.join(", "))}</div>`;
      h += `<table><tr><th>Stat</th><th class="num">Ahora</th><th class="num">Con el plan</th></tr>`;
      ["HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"].forEach((s) => h += `<tr><td>${STAT_ES[s] || s}</td><td class="num">${FMT(p.antes[s])}</td><td class="num">${FMT(p.despues[s])}</td></tr>`);
      h += `</table><table><tr><th>Pieza</th><th>Set · principal · secundarias</th><th>De dónde</th></tr>`;
      p.piezas.forEach((x) => h += `<tr data-id="${x.id ?? ""}" data-origen="${ESC(x.origen)}"><td>${ESC(x.ranura)}</td><td>${ESC(x.set)} · <b>${ESC(x.principal)}</b><div class="sub">${ESC(x.subs)} · ${ESC(x.rango)}</div></td><td>${x.origen.startsWith("quitar") ? `<span class="no">${ESC(x.origen)}</span>` : ESC(x.origen)}</td></tr>`);
      h += `</table></div>`;
    });
    $("#sd-res").innerHTML = h;
    document.querySelectorAll("#sd-res a[data-sd]").forEach((a) => a.onclick = (ev) => {
      ev.preventDefault();
      const t = document.getElementById("sd-" + a.dataset.sd);
      if (t) t.scrollIntoView({ behavior: "smooth" });
    });
  } catch (e) { $("#c-est").textContent = "Error: " + e.message.split("\n").pop(); }
};

// ---------------------------------------------------------------- Campeones
function buscar() {
  if (!R) return;
  const q = $("#b-txt").value.trim().toLowerCase();
  const lista = R.campeones.filter((c) => !q || c.nombre.toLowerCase().includes(q)).slice(0, 60);
  $("#b-res").innerHTML = lista.map((c) => `<div class="card"><h2>${ESC(c.nombre)}</h2><div class="sub">${c.estrellas}★ niv. ${c.nivel} · ${AFIN_ES[c.afinidad] || c.afinidad} · ${c.piezas}/6 piezas</div>` +
    `<table><tr>${Object.keys(c.stats).map((k) => `<th>${STAT_ES[k]}</th>`).join("")}</tr><tr>${Object.values(c.stats).map((v) => `<td>${FMT(v)}</td>`).join("")}</tr></table></div>`).join("");
}
$("#b-txt").oninput = buscar;

// ---------------------------------------------------------------- sin conexión
if (!window.RAID_PC && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
