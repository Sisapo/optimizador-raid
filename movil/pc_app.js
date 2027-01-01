// Optimizador RAID · escritorio — pestañas que solo existen en el PC (Analizar, Metas, Limpieza).
// En la web del móvil no hace nada: window.RAID_PC solo lo define la app de escritorio.
"use strict";
(() => {
  if (!window.RAID_PC) return;
  const get = (u) => fetch(u).then((r) => r.json());
  const post = (u, d) => fetch(u, { method: "POST", body: JSON.stringify(d || {}) }).then((r) => r.json());
  document.querySelectorAll(".solo-pc").forEach((b) => b.hidden = false);
  document.title = "Optimizador RAID";
  document.querySelectorAll("header h1, header .t, header .titulo").forEach((h) => h.innerHTML = h.innerHTML.replace("móvil", "escritorio"));
  // En el PC los datos vienen del último análisis, no de un zip elegido a mano
  const zipIn = $("#zip"); if (zipIn) { zipIn.hidden = true; const l = document.querySelector('label[for="zip"]'); if (l) l.hidden = true; }
  const iosAv = $("#aviso-ios"); if (iosAv) iosAv.hidden = true;
  const inst = $("#instalar"); if (inst) inst.remove();
  document.querySelectorAll("#inicio .card.sub").forEach((c) => c.innerHTML =
    "<h2 style='color:var(--txt)'>Versión de escritorio</h2><p>Analiza tu cuenta en la pestaña <b>Analizar</b>. El resto de pestañas usan el último análisis. " +
    "En <b>Metas</b> pones un objetivo y la app sigue tus intentos hasta conseguirlo; en <b>Limpieza</b> apruebas lo que se vende.</p>" +
    "<p>La app no juega, no equipa y no vende sin tu SI. Para repetir batallas usa la Multi-Battle del propio juego.</p>");
  const recargar = () => cargar(new ArrayBuffer(8), false).then(() => {
    llenarModos();
    if (!R) document.querySelector('#tabs button[data-t="analizar"]').click();  // sin análisis todavía: empieza aquí
  });
  recargar();
  // Latido: mientras la ventana esté abierta la app sigue en marcha; al cerrarla, se cierra sola
  const latir = () => fetch("/pc/latido").catch(() => {});
  latir(); setInterval(latir, 10000);
  document.querySelectorAll("[data-abrir]").forEach((b) => b.onclick = async () => {
    const r = await post("/pc/abrir", { que: b.dataset.abrir });
    if (!r.ok) b.textContent = "No existe todavía";
  });

  // ------------------------------------------------------------ estado y análisis
  async function estado() {
    try {
      const e = await get("/pc/estado");
      $("#pc-estado").innerHTML = `Versión ${ESC(e.version)} · último análisis: <b>${ESC(e.zip || "ninguno")}</b> · RSL Helper en vivo: ` +
        (e.rsl_vivo ? `<span class="si">conectado (puerto ${e.rsl_puerto})</span>` : "<span class='nc'>no (se usa su base de datos)</span>");
      $("#pc-analizar").disabled = e.analizando;
      return e;
    } catch (x) { $("#pc-estado").textContent = "La app de escritorio no responde: ¿cerraste su ventana negra?"; }
  }
  estado(); setInterval(estado, 15000);
  let visto = 0, sondeo = null;
  async function seguir() {
    const a = await get("/pc/analisis?desde=" + visto);
    if (a.lineas.length) {
      const pre = $("#pc-log");
      pre.textContent += a.lineas.join("\n") + "\n";
      pre.scrollTop = pre.scrollHeight;
      visto += a.lineas.length;
    }
    if (a.fin) {
      clearInterval(sondeo); sondeo = null;
      $("#pc-analizar").disabled = false;
      $("#pc-log").textContent += a.codigo === 0 ? "\n✔ Análisis terminado. Datos actualizados en todas las pestañas.\n" : `\n✘ El análisis terminó con error (${a.codigo}). Mira las líneas de arriba.\n`;
      if (a.codigo === 0) recargar();
      estado();
    }
  }
  $("#pc-analizar").onclick = async () => {
    const r = await post("/pc/analizar", { fuente: $("#pc-fuente").value });
    if (!r.ok) { $("#pc-log").textContent = r.error; return; }
    $("#pc-log").textContent = ""; visto = 0;
    $("#pc-analizar").disabled = true;
    sondeo = setInterval(seguir, 1000);
  };

  // ------------------------------------------------------------ Actualizar ahora (como actualizar.bat)
  $("#pc-actualizar").onclick = async () => {
    const b = $("#pc-actualizar"), est = $("#pc-act-est");
    b.disabled = true; est.textContent = "Buscando versión nueva en GitHub…";
    try {
      const antes = (await get("/pc/estado")).version;
      const r = await post("/pc/actualizar");
      if (!r.ok) { est.textContent = r.error; b.disabled = false; return; }
      est.textContent = r.salida;
      if (!r.actualizado) { b.disabled = false; return; }
      est.textContent = r.salida + " · Reiniciando la app…";
      for (let i = 0; i < 60; i++) {   // espera a que vuelva con la versión nueva y recarga la ventana
        await new Promise((ok) => setTimeout(ok, 1000));
        try { const e = await get("/pc/estado"); if (e.version !== antes) { location.reload(); return; } } catch (x) {}
      }
      est.textContent = "Actualizada. Cierra y vuelve a abrir la app si no se recarga sola.";
    } catch (x) { est.textContent = "No se pudo comprobar: " + x.message; }
    b.disabled = false;
  };

  // ------------------------------------------------------------ Archivo de Gestal / Xtender / RaidExtractor
  function pintarImport(r) {
    const el = $("#pc-json-est");
    if (!r || !r.archivo) { el.textContent = "No hay ningún archivo importado."; return; }
    if (r.error) { el.innerHTML = `<span class="no">✘ ${ESC(r.archivo)}: ${ESC(r.error)}</span><br>Si es de Gestal o Xtender, usa «Reportar un fallo» con este mensaje.`; return; }
    el.innerHTML = `<span class="si">✔ ${ESC(r.archivo)}</span> (${ESC(r.fecha || "")}) · formato: ${ESC(r.formato)}<br>` +
      `${FMT(r.campeones)} campeones · ${FMT(r.artefactos)} artefactos · ${FMT(r.piezas_equipadas)} piezas equipadas en ${FMT(r.con_equipo)} campeones` +
      (r.avisos && r.avisos.length ? `<br><span class="no">${r.avisos.map(ESC).join("<br>")}</span>` : "") +
      `<br>Para usarlo: elige «Solo el archivo importado» (o Automático si no tienes RSL Helper) y pulsa Analizar.`;
  }
  get("/pc/importar").then(pintarImport).catch(() => {});
  $("#pc-json").onchange = (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    $("#pc-json-est").textContent = "Comprobando " + f.name + "…";
    const lector = new FileReader();
    lector.onload = async () => pintarImport(await post("/pc/importar", { nombre: f.name, datos: lector.result }));
    lector.readAsDataURL(f);
  };

  // ------------------------------------------------------------ Construir: enseñar cada pieza en RSL Helper
  const verPiezas = () => {
    document.querySelectorAll("#c-res tr[data-id], #sd-res tr[data-id]").forEach((tr) => {
      if (tr.dataset.hecho || !tr.dataset.id || tr.dataset.origen === "ya la lleva") return;
      tr.dataset.hecho = 1;
      const b = document.createElement("button");
      b.className = "s"; b.textContent = "Ver en RSL Helper";
      b.onclick = async () => {
        const r = await post("/pc/ver_pieza", { id: +tr.dataset.id });
        b.textContent = r.ok ? "Mostrada en RSL Helper ✔" : "RSL Helper no responde";
      };
      tr.lastElementChild.appendChild(document.createElement("br"));
      tr.lastElementChild.appendChild(b);
    });
  };
  ["#c-res", "#sd-res"].forEach((sel) => new MutationObserver(verPiezas).observe($(sel), { childList: true, subtree: true }));

  // ------------------------------------------------------------ Metas
  function llenarModos() {
    if (!R) return;
    const sel = $("#m-modo"); const antes = sel.value;
    sel.innerHTML = R.modos.map((m) => `<option value="${ESC(m.codigo)}">${ESC(m.nombre)}</option>`).join("");
    if (antes) sel.value = antes;
    metas();
  }
  const valorNum = (t) => {
    t = String(t || "").trim().toUpperCase().replace(/\s/g, "");
    const m = t.match(/^([\d.,]+)([KMB])?$/);
    if (!m) return NaN;
    const n = parseFloat(m[1].replace(/\./g, "").replace(",", "."));
    return n * ({ K: 1e3, M: 1e6, B: 1e9 }[m[2]] || 1);
  };
  const M = (x) => x >= 1e9 ? (x / 1e9).toFixed(2) + " B" : x >= 1e6 ? (x / 1e6).toFixed(1) + " M" : FMT(x);
  $("#m-crear").onclick = async () => {
    const tipo = $("#m-tipo").value, sel = $("#m-modo");
    let valor = null;
    if (tipo === "maximo") {
      valor = $("#m-valor").value.trim() ? valorNum($("#m-valor").value) : 0;
      if (!(valor >= 0)) { $("#m-est").textContent = "Valor no válido: déjalo vacío para usar tu récord."; return; }
    } else if (tipo !== "victoria") {
      valor = valorNum($("#m-valor").value);
      if (!(valor > 0)) { $("#m-est").textContent = "Pon un valor: por ejemplo 5000M de daño o 20 turnos."; return; }
    }
    const r = await post("/pc/meta", { modo: sel.value, tipo, valor, nombre_modo: sel.options[sel.selectedIndex].text });
    $("#m-est").textContent = r.ok ? "Meta creada. Juega un intento y vuelve aquí (se actualiza sola)." : r.error;
    metas();
  };
  async function metas() {
    const d = await get("/pc/metas");
    let h = d.aviso ? `<div class="card sub">${ESC(d.aviso)}</div>` : "";
    if (!d.metas.length) h += `<div class="card sub">No tienes metas. Crea una arriba.</div>`;
    d.metas.slice().reverse().forEach((m) => {
      const meta = m.tipo === "maximo" ? "máximo daño (récord " + M(m.valor) + ")" : m.tipo === "danio" ? "daño ≥ " + M(m.valor) : m.tipo === "turnos" ? "ganar en ≤ " + m.valor + " turnos" : "ganar";
      const ok = !!m.conseguida || (m.tipo === "maximo" && m.ultimos && m.ultimos.length && m.ultimos[0].cumple);
      const fijo = R && R.fijos.find((f) => f.codigo === m.modo);
      h += `<div class="card"><h2>${ESC(m.nombre_modo)} · ${ESC(meta)}</h2>`;
      h += `<div class="${ok ? "si" : "no"}">${ESC(m.estado)}</div>`;
      if (!ok && fijo) h += `<div class="sub">Equipo preparado: ${ESC(fijo.equipo.join(", "))}. Para repetir, usa la Multi-Battle del juego y vuelve aquí.</div>`;
      if (m.records && m.records.length) h += `<div class="sub">Récords: ${m.records.map((r) => `${ESC(r.fecha)} ${M(r.nuevo)}`).join(" · ")}</div>`;
      if (m.ritmo && m.ritmo.puntos && m.ritmo.puntos.length) {
        h += `<div class="sub">Ritmo por turno (el contador de turnos del juego). Referencia: ${ESC(m.ritmo.referencia)}.` +
          (m.ritmo.record_sin_curva ? " Tu récord está anotado a mano y no tiene curva: la referencia mejorará cuando RSL Helper grabe una batalla mejor." : "") + `</div>`;
        h += `<table><tr><th class="num">Turno</th><th class="num">Referencia</th><th class="num">Último intento</th></tr>`;
        m.ritmo.puntos.forEach((p) => h += `<tr><td class="num">${p.turno}</td><td class="num">${M(p.record)}</td><td class="num">${p.ultimo == null ? "" : (p.ultimo >= p.record ? "<span class='si'>" : "<span class='no'>") + M(p.ultimo) + "</span>"}</td></tr>`);
        h += `</table>`;
      }
      if (m.motivos && m.motivos.length) h += `<ul>${m.motivos.map((x) => `<li>${ESC(x)}</li>`).join("")}</ul>`;
      if (m.ultimos && m.ultimos.length) {
        h += `<table><tr><th>Intento</th><th>Resultado</th><th class="num">Daño</th><th class="num">Turnos</th></tr>`;
        m.ultimos.forEach((f) => {
          h += `<tr><td>${ESC(f.fecha)}</td><td>${f.cumple ? "<span class='si'>✔ " : ""}${ESC(f.resultado)}${f.cumple ? "</span>" : ""}</td><td class="num">${M(f.danio)}</td><td class="num">${f.turnos ?? ""}</td></tr>`;
          h += `<tr><td colspan="4" class="sub">${f.equipo.map((e) => `${ESC(e.nombre)}${e.muerto ? " ✝" : ""} ${e.parte}%`).join(" · ")}</td></tr>`;
        });
        h += `</table>`;
      }
      h += `<button class="s" data-borrar="${m.id}">Borrar meta</button></div>`;
    });
    $("#m-res").innerHTML = h;
    document.querySelectorAll("#m-res [data-borrar]").forEach((b) => b.onclick = async () => { await post("/pc/meta", { borrar: +b.dataset.borrar }); metas(); });
  }
  setInterval(() => { if ($("#metas").classList.contains("on")) metas(); }, 20000);
  document.querySelector('#tabs button[data-t="metas"]').addEventListener("click", metas);

  // ------------------------------------------------------------ Limpieza
  let L = [], cambios = {};
  async function limpieza() {
    const d = await get("/pc/limpieza");
    L = d.filas; cambios = {};
    $("#l-est").textContent = d.aviso || `${L.length} propuestas · ${L.filter((f) => f.aprobar === "SI").length} aprobadas`;
    pintar();
  }
  function pintar() {
    const q = $("#l-txt").value.trim().toLowerCase();
    const ver = L.filter((f) => !q || [f.elemento, f.donde, f.motivo, f.tipo].join(" ").toLowerCase().includes(q)).slice(0, 300);
    let h = `<div class="card"><table><tr><th>Elemento</th><th>Motivo</th><th class="num">Plata</th><th>Aprobar</th></tr>`;
    ver.forEach((f) => {
      const v = cambios[f.fila] ?? f.aprobar;
      h += `<tr><td>${ESC(f.elemento)}<div class="sub">${ESC(f.donde)}</div></td><td class="sub">${ESC(f.motivo)}</td><td class="num">${FMT(f.plata)}</td>` +
        `<td><select data-fila="${f.fila}"><option value=""${!v ? " selected" : ""}>—</option><option${v === "SI" ? " selected" : ""}>SI</option><option${v === "NO" ? " selected" : ""}>NO</option></select></td></tr>`;
    });
    h += `</table>${L.length > ver.length ? `<div class="sub">Se muestran ${ver.length} de ${L.length}: usa el filtro.</div>` : ""}</div>`;
    $("#l-res").innerHTML = h;
    document.querySelectorAll("#l-res select").forEach((s) => s.onchange = () => { cambios[s.dataset.fila] = s.value; $("#l-est").textContent = "Cambios sin guardar: " + Object.keys(cambios).length; });
  }
  $("#l-txt").oninput = pintar;
  $("#l-guardar").onclick = async () => {
    const r = await post("/pc/limpieza", { cambios });
    $("#l-est").textContent = r.ok ? "Guardado en limpieza.xlsx." : r.error;
    if (r.ok) limpieza();
  };
  $("#l-enviar").onclick = async () => {
    if (Object.keys(cambios).length) { $("#l-est").textContent = "Guarda primero las aprobaciones."; return; }
    $("#l-est").textContent = "Enviando lo aprobado a RSL Helper…";
    const r = await post("/pc/vender");
    $("#l-est").textContent = (r.ok ? "Enviado: confirma la venta dentro de RSL Helper. " : "No se pudo enviar. ") + (r.salida || r.error || "").split("\n").slice(-3).join(" ");
  };
  document.querySelector('#tabs button[data-t="limpieza"]').addEventListener("click", limpieza);
})();
