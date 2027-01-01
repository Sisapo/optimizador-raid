// Optimizador RAID · móvil — Python (Pyodide) en segundo plano.
// Recibe el raid_movil.zip que crea la app del PC, lo descomprime y llama a raidopt/movil.py.
import { loadPyodide } from "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs";

let py = null;

async function arrancar() {
  if (!py) {
    py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/" });
  }
  return py;
}

self.onmessage = async (ev) => {
  const { id, cmd, zip, fn, args } = ev.data;
  try {
    const p = await arrancar();
    if (cmd === "cargar") {
      p.FS.writeFile("/tmp/raid_movil.zip", new Uint8Array(zip));
      const res = p.runPython(`
import zipfile, sys, json, shutil, os, importlib
shutil.rmtree('/raid', ignore_errors=True)
zipfile.ZipFile('/tmp/raid_movil.zip').extractall('/raid')
for ruta in ('/raid/lib', '/raid'):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
for m in [m for m in sys.modules if m == 'raidopt' or m.startswith('raidopt.')]:
    del sys.modules[m]
from raidopt import movil as _M
_M.preparar('/raid')
meta = json.load(open('/raid/meta.json', encoding='utf-8'))
informe = open('/raid/informe.html', encoding='utf-8').read() if os.path.exists('/raid/informe.html') else ''
json.dumps({'meta': meta, 'informe': informe, 'resumen': json.loads(_M.resumen())}, ensure_ascii=False)
`);
      self.postMessage({ id, ok: true, data: res });
    } else if (cmd === "llamar") {
      p.globals.set("_args", p.toPy(args || []));
      const res = p.runPython(`_M.${fn}(*_args)`);
      self.postMessage({ id, ok: true, data: res });
    }
  } catch (e) {
    self.postMessage({ id, ok: false, error: String(e && e.message ? e.message : e).slice(-1500) });
  }
};
