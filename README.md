# Radar de Góndola

Precios de la competencia para almacenes, mini súper y kioscos de AMBA.

Muestra, para la dirección de un comercio, los precios de las sucursales de cadenas cercanas
(DIA, Carrefour, Disco, Jumbo, Vea, ChangoMás y otras), con buscador de más de 60.000 productos,
semáforo de "caro / en precio" y alertas de bajas y subas del día.

## Cómo funciona

- `site/` — la página: `index.html` (presentación) y `panel.html` (panel del comercio).
- `pipeline/fetch.py` — baja los dos últimos días de la base SEPA (Precios Claros).
- `pipeline/build.py` — arma `data/`: índice de productos, precios por sucursal en 1.000 paquetes,
  cambios contra el día anterior y estadísticas.
- `.github/workflows/actualizar.yml` — corre todos los días a las 15:40 (hora argentina) y publica en GitHub Pages.

## Fuentes

- Precios: SEPA – Subsecretaría de Defensa del Consumidor y Lealtad Comercial (CC BY 4.0).
  Respaldo cuando el portal oficial no responde: copia pública del proyecto abierto
  [preciazo](https://github.com/catdevnull/preciazo).
- Direcciones: Servicio Georef – argentina.gob.ar/georef.
- Mapa: Instituto Geográfico Nacional (Argenmap); respaldo CARTO / OpenStreetMap.

Coto no informa al SEPA. Los precios no incluyen descuentos bancarios.
