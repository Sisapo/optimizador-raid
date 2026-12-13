#!/bin/bash
# Banco de pruebas de rendimiento. Uso: APP=/ruta/copia_de_la_app herramientas/banco/banco.sh [ref]
# Copia el código del repo a APP, ejecuta la app, mide el tiempo y compara el informe con la referencia
# (con "ref" guarda la salida actual como referencia). Un cambio solo se acepta si sale IDENTICO y más rápido.
set -e
APP="${APP:?Pon en APP la carpeta de una copia de la app con datos/ y cuentas/}"
DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$DIR/../.." && pwd)"
cp -r "$REPO/raidopt" "$REPO/optimizador.py" "$APP/"
cd "$APP"
S=$(date +%s.%N)
timeout 900 python3 optimizador.py todo --sin-asistente </dev/null > /tmp/bench_run.log 2>&1
E=$(date +%s.%N)
python3 "$DIR/comparar.py" "$1"
echo "TIEMPO $(python3 -c "print(round($E-$S,1))") s"
