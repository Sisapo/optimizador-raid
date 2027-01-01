// Claves públicas de la app en Google Cloud (proyecto de Optimizador RAID). No son secretas: solo permiten que
// la página pida a cada jugador acceso a SU archivo raid_movil.zip (permiso drive.file: únicamente los archivos
// que él elige con el selector de Google). Vacías = el botón de Drive no aparece.
window.RAID_DRIVE = {
  clientId: "224248192317-3r3bpqqvb3i4b2idgor3phf33n36bvaj.apps.googleusercontent.com",   // ID de cliente OAuth (tipo «Aplicación web», origen https://sisapo.github.io)
  apiKey: "AIzaSyCNPakxMVSPZNP9YT94h4jrhsZCJqkBev4",     // clave de API (restringida a Google Picker API y al sitio sisapo.github.io)
  appId: "224248192317"       // número del proyecto
};
