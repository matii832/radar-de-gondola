#!/usr/bin/env bash
# Sube a la rama "datos" los datos armados localmente (cuando el portal oficial
# solo responde desde una conexión argentina). La rama se pisa cada vez: no acumula historial.
# Uso: pipeline/publicar_desde_compu.sh CARPETA_CON_data/
set -euo pipefail
SRC="$1"
TMP=$(mktemp -d)
cp -r "$SRC/data" "$TMP/data"
cd "$TMP"
git init -q -b datos
git add data
git -c user.name="radar-bot" -c user.email="radar-bot@users.noreply.github.com" commit -q -m "Datos $(python3 -c "import json;print(json.load(open('data/meta.json'))['fecha'])")"
git push -f -q "${REPO_URL:-https://github.com/matii832/radar-de-gondola}" datos
echo "Datos publicados en la rama datos"
