"""Huella del informe (valores y formato de cada celda), del móvil y de la configuración, sin fechas de generación."""
import sys, glob, os, re, json, hashlib
from openpyxl import load_workbook
APP = os.environ['APP']
inf = os.path.join(APP, 'informes')
x = max(glob.glob(inf + '/Informe_RAID_*_2*.xlsx'), key=os.path.getmtime)
m = max(glob.glob(inf + '/Informe_RAID_*_movil.html'), key=os.path.getmtime)
def huella_xlsx(p):
    wb = load_workbook(p)
    out = {}
    for ws in wb.worksheets:
        filas = []
        for fila in ws.iter_rows():
            r = tuple(c.value for c in fila)
            if r and r[0] == 'Informe generado':
                continue
            est = tuple((c.font.b, c.font.i, c.font.name, str(c.font.color.rgb if c.font.color else None),
                         str(c.fill.fgColor.rgb), c.fill.fill_type, c.number_format, c.border.left.style,
                         c.alignment.wrap_text, c.alignment.horizontal) for c in fila)
            filas.append(repr(r) + repr(est))
        out[ws.title] = hashlib.md5("\n".join(filas).encode()).hexdigest()
    return out
def huella_html(p):
    t = open(p, encoding='utf-8').read()
    t = re.sub(r'(20\d\d-\d\d-\d\d|\d\d/\d\d/20\d\d) \d\d:\d\d', '', t)
    return hashlib.md5(t.encode()).hexdigest()
def huella_cfg():
    out = {}
    for f in glob.glob(os.path.join(APP, 'cuentas', '*', '*.xlsx')):
        if 'antes' in f: continue
        out[os.path.basename(f)] = huella_xlsx(f)
    return out
h = {'informe': huella_xlsx(x), 'movil': huella_html(m), 'cuenta': huella_cfg()}
ref = os.path.join(APP, 'banco_referencia.json')
if sys.argv[1:] == ['ref']:
    json.dump(h, open(ref, 'w'), indent=1); print('REFERENCIA guardada', x)
else:
    r = json.load(open(ref))
    dif = [k for k in r['informe'] if r['informe'].get(k) != h['informe'].get(k)] + \
          (['MOVIL'] if r['movil'] != h['movil'] else []) + \
          [f + ':' + k for f in r['cuenta'] for k in r['cuenta'][f] if r['cuenta'][f][k] != h['cuenta'].get(f, {}).get(k)]
    print('IDENTICO' if not dif else 'DIFERENTE: ' + ', '.join(dif))
