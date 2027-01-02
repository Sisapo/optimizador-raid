// Optimizador RAID · móvil — cargar raid_movil.zip directamente de Google Drive.
// La primera vez: «Conectar con Google Drive» → eliges tu cuenta → eliges raid_movil.zip en el selector de Google.
// Después: «Actualizar desde Drive» descarga la última versión de ESE archivo (el PC lo sobrescribe en cada análisis).
// Permiso drive.file: la app solo puede leer el archivo que elegiste; nada más de tu Drive.
"use strict";
(() => {
  const C = window.RAID_DRIVE || {};
  if (window.RAID_PC || !C.clientId || !C.apiKey) return;
  const SCOPE = "https://www.googleapis.com/auth/drive.file";
  const caja = document.createElement("div");
  caja.innerHTML = `<button class="p" id="d-conectar">Conectar con Google Drive</button>
    <button class="p" id="d-actualizar" hidden>Actualizar desde Drive</button>
    <div class="sub" id="d-est"></div>`;
  const ref = $("#est-carga");
  ref.parentNode.insertBefore(caja, ref);
  const est = (t) => $("#d-est").textContent = t;
  const guardado = () => { try { return JSON.parse(localStorage.getItem("raid_drive") || "null"); } catch (e) { return null; } };
  const guardar = (o) => { try { localStorage.setItem("raid_drive", JSON.stringify(o)); } catch (e) {} };
  const cargarScript = (src) => new Promise((ok, mal) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = mal; document.head.appendChild(s); });
  let cliente = null, token = null, caduca = 0;

  async function pedirToken(prompt) {
    if (token && Date.now() < caduca - 60000) return token;
    if (!window.google || !google.accounts) await cargarScript("https://accounts.google.com/gsi/client");
    return new Promise((ok, mal) => {
      cliente = google.accounts.oauth2.initTokenClient({
        client_id: C.clientId, scope: SCOPE, hint: (guardado() || {}).email || "",
        callback: (r) => { if (r.error) return mal(new Error(r.error)); token = r.access_token; caduca = Date.now() + (r.expires_in || 3600) * 1000; ok(token); },
        error_callback: (e) => mal(new Error(e.type || "cancelado")),
      });
      cliente.requestAccessToken({ prompt });
    });
  }
  async function elegirArchivo(tok) {
    if (!window.gapi) await cargarScript("https://apis.google.com/js/api.js");
    await new Promise((ok) => gapi.load("picker", ok));
    return new Promise((ok, mal) => {
      const vista = new google.picker.DocsView(google.picker.ViewId.DOCS).setQuery("raid_movil").setMode(google.picker.DocsViewMode.LIST);
      new google.picker.PickerBuilder().addView(vista).setOAuthToken(tok).setDeveloperKey(C.apiKey).setAppId(C.appId)
        .setTitle("Elige raid_movil.zip").setCallback((d) => {
          if (d.action === google.picker.Action.PICKED) ok(d.docs[0]);
          else if (d.action === google.picker.Action.CANCEL) mal(new Error("cancelado"));
        }).build().setVisible(true);
    });
  }
  async function descargar(id, tok) {
    const info = await fetch(`https://www.googleapis.com/drive/v3/files/${id}?fields=name,modifiedTime,size`, { headers: { Authorization: "Bearer " + tok } });
    if (info.status === 404 || info.status === 403) throw new Error("sin acceso al archivo: vuelve a elegirlo");
    const meta = await info.json();
    const r = await fetch(`https://www.googleapis.com/drive/v3/files/${id}?alt=media`, { headers: { Authorization: "Bearer " + tok } });
    if (!r.ok) throw new Error("Drive respondió " + r.status);
    return { buf: await r.arrayBuffer(), meta };
  }
  async function actualizar(elegir) {
    try {
      est("Conectando con Google…");
      const g = guardado();
      const tok = await pedirToken(g && !elegir ? "" : "consent");
      let id = g && g.id;
      if (!id || elegir) {
        const doc = await elegirArchivo(tok);
        id = doc.id;
      }
      est("Descargando de Drive…");
      const { buf, meta } = await descargar(id, tok);
      guardar({ id, nombre: meta.name, fecha: meta.modifiedTime });
      await cargar(buf, true);
      try { const n = JSON.parse(localStorage.getItem("raid_mercy_movil") || "null"); if (n && n.eventos && n.eventos.length) await subir("mercy_movil.json", n); } catch (e) {}
      est(`Drive: ${meta.name} · modificado ${new Date(meta.modifiedTime).toLocaleString("es-ES")}`);
      pintar();
    } catch (e) {
      est("Drive: " + e.message);
      if (/vuelve a elegirlo/.test(e.message)) { guardar(null); pintar(); }
    }
  }
  function pintar() {
    const g = guardado();
    $("#d-conectar").textContent = g ? "Elegir otro archivo de Drive" : "Conectar con Google Drive";
    $("#d-conectar").className = g ? "s" : "p";
    $("#d-actualizar").hidden = !g;
    if (g && !$("#d-est").textContent) est(`Drive: ${g.nombre || "raid_movil.zip"} · pulsa «Actualizar desde Drive» tras cada análisis en el PC`);
  }
  // Subir un JSON del móvil (p. ej. mercy_movil.json) a la misma carpeta de Drive que raid_movil.zip, para que el PC
  // lo lea en el próximo análisis. Con drive.file solo puede tocar los archivos que crea la propia app.
  async function subir(nombre, datos) {
    const g = guardado();
    if (!g || !g.id) return;
    try {
      const tok = await pedirToken("");
      const h = { Authorization: "Bearer " + tok };
      const ids = JSON.parse(localStorage.getItem("raid_drive_subidos") || "{}");
      let fid = ids[nombre];
      const cuerpo = new Blob([JSON.stringify(datos)], { type: "application/json" });
      if (fid) {
        const r = await fetch(`https://www.googleapis.com/upload/drive/v3/files/${fid}?uploadType=media`, { method: "PATCH", headers: h, body: cuerpo });
        if (r.ok) return;
        fid = null;   // borrado o sin acceso: se crea de nuevo
      }
      const info = await (await fetch(`https://www.googleapis.com/drive/v3/files/${g.id}?fields=parents`, { headers: h })).json();
      const meta = { name: nombre, mimeType: "application/json", parents: (info.parents || []).slice(0, 1) };
      const form = new FormData();
      form.append("metadata", new Blob([JSON.stringify(meta)], { type: "application/json" }));
      form.append("file", cuerpo);
      const r = await fetch("https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id", { method: "POST", headers: h, body: form });
      if (r.ok) { ids[nombre] = (await r.json()).id; localStorage.setItem("raid_drive_subidos", JSON.stringify(ids)); }
      else est("Drive: no se pudo guardar " + nombre + " (" + r.status + ")");
    } catch (e) { est("Drive: anotación guardada en el teléfono; se subirá al conectar (" + e.message + ")"); }
  }
  window.RAID_DRIVE_SUBIR = subir;
  $("#d-conectar").onclick = () => actualizar(true);
  $("#d-actualizar").onclick = () => actualizar(false);
  pintar();
})();
