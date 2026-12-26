"""Descarga los dos últimos días de SEPA minoristas y los deja descomprimidos.

Uso: python pipeline/fetch.py CARPETA_DESTINO
Crea CARPETA_DESTINO/hoy/AAAA-MM-DD/... y CARPETA_DESTINO/ayer/AAAA-MM-DD/...

1) Fuente oficial: datos.produccion.gob.ar (API CKAN del dataset sepa-precios).
2) Respaldo: copia pública del proyecto abierto preciazo (catdevnull/sepa-precios-metadata),
   mismo archivo oficial recomprimido. Se usa solo si la oficial no responde.
"""
import io, json, os, re, shutil, sys, tarfile, urllib.request, zipfile

OFICIAL = 'https://datos.produccion.gob.ar/api/3/action/package_show?id=sepa-precios'
ESPEJO = 'https://raw.githubusercontent.com/catdevnull/sepa-precios-metadata/main/index.json'
UA = {'User-Agent': 'radar-de-gondola/1.0 (+https://github.com/matii832/radar-de-gondola)'}


def get(url, timeout=120, intentos=6):
    import time
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout)
        except Exception as e:
            if i == intentos - 1:
                raise
            espera = 20 * (i + 1)
            print(f'  reintento {i + 1} en {espera}s ({e})', flush=True)
            time.sleep(espera)


def bajar(url, destino):
    with get(url, timeout=900) as r, open(destino, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 20)
    return destino


def extraer_zip_anidado(zpath, carpeta):
    """El zip oficial trae un zip por comercio; los abre todos."""
    os.makedirs(carpeta, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            if n.endswith('/'):
                continue
            datos = z.read(n)
            if n.lower().endswith('.zip'):
                sub = os.path.join(carpeta, os.path.splitext(os.path.basename(n))[0])
                os.makedirs(sub, exist_ok=True)
                with zipfile.ZipFile(io.BytesIO(datos)) as z2:
                    for m in z2.namelist():
                        if m.endswith('.csv'):
                            with open(os.path.join(sub, os.path.basename(m)), 'wb') as f:
                                f.write(z2.read(m))
            elif n.endswith('.csv'):
                sub = os.path.join(carpeta, os.path.dirname(n) or 'raiz')
                os.makedirs(sub, exist_ok=True)
                with open(os.path.join(sub, os.path.basename(n)), 'wb') as f:
                    f.write(datos)


def extraer_tar_zst(path, carpeta):
    import zstandard
    os.makedirs(carpeta, exist_ok=True)
    with open(path, 'rb') as f:
        t = tarfile.open(fileobj=zstandard.ZstdDecompressor().stream_reader(f), mode='r|')
        for m in t:
            if m.isfile() or m.isdir():
                t.extract(m, carpeta, filter='data')


def desde_oficial(dest):
    with get(OFICIAL, timeout=60, intentos=2) as r:
        pkg = json.load(r)['result']
    dias = []
    for res in pkg['resources']:
        m = re.search(r'(\d{4}-\d{2}-\d{2})', res.get('description') or '')
        if m and res.get('url', '').endswith('.zip'):
            dias.append((m.group(1), res['url']))
    dias.sort(reverse=True)
    if len(dias) < 2:
        raise RuntimeError('la fuente oficial no lista dos días')
    for etiqueta, (fecha, url) in zip(('hoy', 'ayer'), dias[:2]):
        print('oficial', etiqueta, fecha, url, flush=True)
        z = bajar(url, os.path.join(dest, etiqueta + '.zip'))
        extraer_zip_anidado(z, os.path.join(dest, etiqueta, fecha))
        os.remove(z)


def desde_espejo(dest):
    with get(ESPEJO) as r:
        idx = json.load(r)
    fechas = sorted(k for k, v in idx.items() if v)
    for etiqueta, fecha in zip(('hoy', 'ayer'), fechas[::-1][:2]):
        item = idx[fecha][-1]
        print('espejo', etiqueta, fecha, item['link'], flush=True)
        p = bajar(item['link'], os.path.join(dest, etiqueta + '.tar.zst'))
        extraer_tar_zst(p, os.path.join(dest, etiqueta))
        os.remove(p)


def main(dest):
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    try:
        desde_oficial(dest)
    except Exception as e:
        print('fuente oficial no disponible:', e, '→ uso el respaldo', flush=True)
        shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(dest)
        desde_espejo(dest)
    for etiqueta in ('hoy', 'ayer'):
        sub = [d for d in os.listdir(os.path.join(dest, etiqueta)) if re.match(r'\d{4}-\d{2}-\d{2}', d)]
        print(etiqueta, '→', os.path.join(dest, etiqueta, sorted(sub)[-1]))
        with open(os.path.join(dest, etiqueta + '.txt'), 'w') as f:
            f.write(os.path.join(dest, etiqueta, sorted(sub)[-1]))


if __name__ == '__main__':
    main(sys.argv[1])
