"""Elige el juego de datos más reciente entre varios candidatos y lo copia al sitio.

Uso: python pipeline/elegir.py DESTINO CANDIDATO1 [CANDIDATO2 ...]
Cada candidato es una carpeta que contiene data/meta.json.
"""
import json, os, shutil, sys


def fecha(c):
    try:
        f = json.load(open(os.path.join(c, 'data', 'meta.json')))['fecha']
        d, m, a = f.split('/')
        return f'{a}-{m}-{d}'
    except Exception:
        return ''


destino, cands = sys.argv[1], sys.argv[2:]
cands = [c for c in cands if fecha(c)]
if not cands:
    sys.exit('No hay datos disponibles en ninguna fuente')
mejor = max(cands, key=fecha)
print('candidatos:', {c: fecha(c) for c in cands}, '→ uso', mejor)
shutil.rmtree(os.path.join(destino, 'data'), ignore_errors=True)
shutil.copytree(os.path.join(mejor, 'data'), os.path.join(destino, 'data'))
