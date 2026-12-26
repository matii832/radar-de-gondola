"""Arma los datos del sitio a partir de dos días de SEPA ya descomprimidos.

Uso: python pipeline/build.py CARPETA_HOY CARPETA_AYER CARPETA_SALIDA

Cada carpeta contiene subcarpetas por comercio con comercio.csv, sucursales.csv y productos.csv.
Salida (CARPETA_SALIDA/data):
  meta.json        fecha, estadísticas de la portada
  sucursales.json  [bandera, dirección, barrio/localidad, lat, lon, es_caba] de AMBA
  productos.json   [[nombre, marca, ean], ...] índice para el buscador
  p/NNN.json       (NNN = (ean // 10) % 1000) precios por producto: {ean: {"s":[deltas de sucursal], "v":[precios], "pr":{j:[promo, leyenda]}, "c":{j:precio_ayer}}}
  cambios_top.json mayores bajas y subas del día en AMBA (para "todos los productos")
"""
import glob, io, json, os, re, sys
import pandas as pd

AMBA_LAT = (-35.2, -34.2)
AMBA_LON = (-59.2, -57.8)
COLS = ['id_comercio', 'id_bandera', 'id_sucursal', 'id_producto', 'productos_ean', 'productos_descripcion',
        'productos_marca', 'productos_precio_lista', 'productos_precio_unitario_promo1', 'productos_leyenda_promo1']
BANDERAS = {'Hipermercado Carrefour': 'Carrefour Hiper', 'Express': 'Carrefour Express', 'Maxi': 'Carrefour Maxi',
            'Market': 'Carrefour Market', 'Supermercados DIA': 'DIA', 'DEHEZA S.A.I.C.F. e I.': 'Deheza',
            'FARMACITY': 'Farmacity', 'SIMPLICITY': 'Simplicity', 'ESTACION LIMA S.A.': 'Estación Lima'}


def leer_tabla(path):
    """Lee un csv SEPA tolerando la línea final 'Última actualización'."""
    txt = open(path, encoding='utf-8-sig', errors='replace').read()
    lineas = [l for l in txt.splitlines() if l.count('|') >= 3]
    return pd.read_csv(io.StringIO('\n'.join(lineas)), sep='|', dtype=str)


def sucursales_amba(base):
    com, suc = [], []
    for d in sorted(glob.glob(os.path.join(base, '**', 'comercio.csv'), recursive=True)):
        carpeta = os.path.dirname(d)
        try:
            com.append(leer_tabla(d))
            suc.append(leer_tabla(os.path.join(carpeta, 'sucursales.csv')))
        except Exception as e:  # un comercio con archivos rotos no frena todo
            print('aviso: no se pudo leer', carpeta, e)
    C = pd.concat(com)
    S = pd.concat(suc)
    S['lat'] = pd.to_numeric(S['sucursales_latitud'], errors='coerce')
    S['lon'] = pd.to_numeric(S['sucursales_longitud'], errors='coerce')
    S = S[S.lat.between(*AMBA_LAT) & S.lon.between(*AMBA_LON)].copy()
    bn = C[['id_comercio', 'id_bandera', 'comercio_bandera_nombre']].drop_duplicates(['id_comercio', 'id_bandera'])
    S = S.merge(bn, on=['id_comercio', 'id_bandera'], how='left')
    S['key'] = S.id_comercio + '-' + S.id_bandera + '-' + S.id_sucursal
    S = S.drop_duplicates('key').reset_index(drop=True)
    return S


def leer_precios(base, kidx, con_nombres=True):
    """Devuelve un DataFrame compacto (ean, j, p, promo, ley) y, si se pide, los nombres por EAN."""
    prio = {'10': 0, '9': 1, '15': 2}
    nombres = {}
    partes = []
    for f in glob.glob(os.path.join(base, '**', 'productos.csv'), recursive=True):
        try:
            for ch in pd.read_csv(f, sep='|', dtype=str, chunksize=300000, on_bad_lines='skip',
                                  encoding='utf-8-sig', usecols=lambda c: c in COLS):
                ch = ch.dropna(subset=['id_producto'])
                if 'productos_ean' in ch:
                    ch = ch[ch.productos_ean == '1']
                key = ch.id_comercio + '-' + ch.id_bandera + '-' + ch.id_sucursal
                j = key.map(kidx)
                ch = ch[j.notna()]
                if not len(ch):
                    continue
                ean = ch.id_producto.str.strip().str.lstrip('0')
                ok = ean.str.fullmatch(r'\d{7,14}')
                ch, ean = ch[ok], ean[ok]
                p = pd.to_numeric(ch.productos_precio_lista, errors='coerce')
                promo = pd.to_numeric(ch.get('productos_precio_unitario_promo1'), errors='coerce')
                ley = ch.get('productos_leyenda_promo1')
                df = pd.DataFrame({'ean': ean.astype('int64').values, 'j': j[ch.index].astype('int32').values,
                                   'p': p.astype('float32').values, 'promo': promo.astype('float32').values})
                tiene = (df.promo > 0) & (df.promo < df.p)
                df['ley'] = None
                if ley is not None:
                    df.loc[tiene.values, 'ley'] = ley[tiene.values].str.slice(0, 50).values
                df.loc[~tiene.values, 'promo'] = float('nan')
                df = df[(df.p > 0) & (df.p < 1e8)]
                partes.append(df)
                if con_nombres:
                    pr = prio.get(str(ch.id_comercio.iloc[0]), 9)
                    sub = pd.DataFrame({'ean': ean.values, 'd': ch.productos_descripcion.values,
                                        'm': ch.get('productos_marca', pd.Series([''] * len(ch))).values}).drop_duplicates('ean')
                    for e, d, m in sub.itertuples(index=False):
                        old = nombres.get(e)
                        if old is None or old[0] > pr:
                            nombres[e] = (pr, d, m)
        except Exception as e:
            print('aviso: no se pudo leer', f, e)
    P = pd.concat(partes, ignore_index=True).drop_duplicates(['ean', 'j'])
    return P, nombres


def nombre_lindo(d):
    d = re.sub(r'\s+[A-Z]{3}-[\d.,]+-[a-zA-Z.]+\.?$', '', str(d).strip()).strip(' .')
    d = re.sub(r'\s+', ' ', d)
    w = [x if (len(x) <= 3 and any(c.isdigit() for c in x)) else x.capitalize() for x in d.lower().split(' ')]
    out = ' '.join(w)
    return out[:1].upper() + out[1:]


def fmt_loc(r):
    loc = r.sucursales_barrio if isinstance(r.sucursales_barrio, str) and r.sucursales_barrio.strip() else r.sucursales_localidad
    loc = str(loc).strip()
    if loc.lower() in ('ciudad autónoma de buenos aires', 'ciudad autonoma de buenos aires', 'capital federal', 'caba', 'nan'):
        return 'CABA' if r.sucursales_provincia == 'AR-C' else ''
    return loc.title()


def fecha_de(base):
    m = re.search(r'(\d{4})-(\d{2})-(\d{2})', base)
    if m:
        return f'{m.group(3)}/{m.group(2)}/{m.group(1)}'
    for d in glob.glob(os.path.join(base, '*')):
        m = re.search(r'(\d{4})-(\d{2})-(\d{2})', d)
        if m:
            return f'{m.group(3)}/{m.group(2)}/{m.group(1)}'
    return ''


def variacion(P, S, bandera):
    caba = set(S.index[(S.sucursales_provincia == 'AR-C') & (S.comercio_bandera_nombre.str.strip() == bandera)])
    g = P[P.j.isin(caba)].groupby('ean').p.agg(['size', 'min', 'max'])
    g = g[g['size'] >= 5]
    if not len(g):
        return None
    dif = (g['max'] / g['min'] - 1) * 100
    distintos = dif > 0.5
    return {'pct': round(float(distintos.mean() * 100), 1), 'dif': round(float(dif[distintos].median()), 1)}


def main(hoy, ayer, out):
    S = sucursales_amba(hoy)
    kidx = {k: i for i, k in enumerate(S.key)}
    P, nombres = leer_precios(hoy, kidx)
    # descartar precios absurdos (errores de carga): fuera de 0,3x a 3x la mediana del producto
    med = P.groupby('ean').p.transform('median')
    malos = (P.p < med * 0.3) | (P.p > med * 3)
    print('precios AMBA:', len(P), '· descartados por absurdos:', int(malos.sum()))
    P = P[~malos]
    P.loc[P.promo < P.p * 0.3, 'promo'] = float('nan')
    # reindexar sucursales a las que tienen precios
    usadas = sorted(P.j.unique())
    S = S.iloc[usadas].reset_index(drop=True)
    remap = {old: new for new, old in enumerate(usadas)}
    P['j'] = P.j.map(remap).astype('int32')
    kidx = {k: i for i, k in enumerate(S.key)}

    if ayer and os.path.isdir(ayer):
        A, _ = leer_precios(ayer, kidx, con_nombres=False)
        P = P.merge(A[['ean', 'j', 'p']].rename(columns={'p': 'ant'}), on=['ean', 'j'], how='left')
        del A
    else:
        P['ant'] = float('nan')
    cambio = P.ant.notna() & (P.ant.round() != P.p.round()) & ((P.p / P.ant - 1).abs() < 0.6)
    P.loc[~cambio, 'ant'] = float('nan')

    os.makedirs(os.path.join(out, 'data', 'p'), exist_ok=True)
    P = P.sort_values(['ean', 'j'])
    P['shard'] = (P.ean // 10) % 1000
    cob = P.groupby('ean').size()
    for sh, G in P.groupby('shard'):
        obj = {}
        for ean, g in G.groupby('ean'):
            js = g.j.tolist()
            rec = {'s': [js[0]] + [b - a for a, b in zip(js, js[1:])], 'v': [int(round(x)) for x in g.p]}
            pm = g[g.promo.notna()]
            if len(pm):
                rec['pr'] = {str(j): [int(round(x)), str(l) if l else 'Promo'] for j, x, l in zip(pm.j, pm.promo, pm.ley)}
            cm = g[g.ant.notna()]
            if len(cm):
                rec['c'] = {str(j): int(round(x)) for j, x in zip(cm.j, cm.ant)}
            obj[str(ean)] = rec
        with open(os.path.join(out, 'data', 'p', '%03d.json' % sh), 'w') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

    suc = [[BANDERAS.get(str(r.comercio_bandera_nombre).strip(), str(r.comercio_bandera_nombre).strip()),
            f"{str(r.sucursales_calle).title()} {'' if str(r.sucursales_numero) in ('0', 'nan') else r.sucursales_numero}".strip(),
            fmt_loc(r), round(float(r.lat), 5), round(float(r.lon), 5), 1 if r.sucursales_provincia == 'AR-C' else 0]
           for r in S.itertuples()]
    prod = []
    for ean, n in cob.sort_values(ascending=False).items():
        pr, d, m = nombres.get(str(ean), (9, str(ean), ''))
        prod.append([nombre_lindo(d), str(m).strip().title() if isinstance(m, str) else '', str(ean)])

    C = P[P.ant.notna()].copy()
    C['r'] = C.p / C.ant - 1
    C = C.sort_values('r')
    top = pd.concat([C.head(1500), C.tail(500)])
    top = [[str(e), int(j), int(round(a)), int(round(p))] for e, j, a, p in zip(top.ean, top.j, top.ant, top.p)]

    stats = {'suc_amba': len(S), 'suc_caba': int((S.sucursales_provincia == 'AR-C').sum()),
             'productos': len(prod), 'precios': int(len(P)),
             'bajas': int((C.r < 0).sum()), 'subas': int((C.r > 0).sum())}
    stats['suc_gba'] = stats['suc_amba'] - stats['suc_caba']
    for clave, b in (('express', 'Express'), ('dia', 'Supermercados DIA')):
        v = variacion(P, S, b)
        if v:
            stats[clave] = v
    dia = set(S.index[S.id_comercio == '15'])
    D = P[P.j.isin(dia)]
    if len(D):
        stats['dia_promo'] = round(float(D.promo.notna().mean() * 100), 1)

    meta = {'fecha': fecha_de(hoy), 'fecha_ant': fecha_de(ayer) if ayer else '', 'stats': stats}
    for nombre, obj in (('meta', meta), ('sucursales', suc), ('productos', prod), ('cambios_top', top)):
        with open(os.path.join(out, 'data', nombre + '.json'), 'w') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 3 else None, sys.argv[-1])
