"""Contorno de lagos y embalses, para que la huella del satélite no los cuente.

Por qué existe. Un embalse que se llena entre dos pasadas se ve igual que una inundación:
donde había orilla seca aparece agua lisa. En el Biobío, 495 de las 914 ha detectadas en
junio de 2023 eran el embalse Ralco (medido el 26-dic-2026). El río no se saca: que salga
de su cauce es justo lo que se busca.

Requiere: conexión la primera vez (Overpass, OpenStreetMap)
Salida: data/processed/<region>/lagos_embalses.geojson
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

from comun import DATA_PROC, DATA_RAW, REGION, UA, cargar_config, escribir_geojson, log, procedencia, sello
from shapely.geometry import LineString, mapping
from shapely.ops import polygonize, unary_union

URL = "https://overpass-api.de/api/interpreter"
TIPOS = {"lake", "reservoir", "lagoon", "pond", "basin"}
AREA_MIN_HA = 5          # bajo eso no caben cinco píxeles del radar


def bajar(destino) -> None:
    o, s, e, n = cargar_config()["region"]["bbox"]
    caja = f"({s},{o},{n},{e})"
    q = ('[out:json][timeout:80];(way["natural"="water"]%s;relation["natural"="water"]%s;'
         'way["landuse"="reservoir"]%s;);out geom;' % (caja, caja, caja))
    pedido = urllib.request.Request(URL, data=urllib.parse.urlencode({"data": q}).encode(),
                                    headers={"User-Agent": UA})
    datos = urllib.request.urlopen(pedido, timeout=120).read()
    json.loads(datos)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)


def forma(elemento: dict):
    def armar(lineas):
        return unary_union(list(polygonize(unary_union([LineString(x) for x in lineas if len(x) > 1])))
                           if lineas else [])
    if elemento["type"] == "way":
        return armar([[(p["lon"], p["lat"]) for p in elemento["geometry"]]])
    por = {True: [], False: []}
    for m in elemento["members"]:
        if m["type"] == "way" and m.get("geometry"):
            por[m["role"] == "inner"].append([(p["lon"], p["lat"]) for p in m["geometry"]])
    return armar(por[False]).difference(armar(por[True]))


def main() -> None:
    import geopandas as gpd

    crudos = sorted((DATA_RAW / "osm").glob(f"{REGION}_agua_*.json"))
    if not crudos:
        from datetime import date
        crudos = [DATA_RAW / "osm" / f"{REGION}_agua_{date.today():%Y-%m-%d}.json"]
        bajar(crudos[0])
    fecha = crudos[-1].stem[-10:]
    filas = []
    for e in json.loads(crudos[-1].read_text(encoding="utf-8"))["elements"]:
        t = e.get("tags", {})
        tipo = t.get("water") or t.get("landuse")
        if tipo in TIPOS and not (g := forma(e)).is_empty:
            filas.append({"osm": f"{e['type']}/{e['id']}", "nombre": t.get("name"), "tipo": tipo, "geometry": g})
    g = gpd.GeoDataFrame(filas, crs=4326)
    g = g[g.to_crs(32718).area / 1e4 >= AREA_MIN_HA]
    feats = [{"type": "Feature", "geometry": mapping(r.geometry.simplify(0.0001)),
              "properties": {"osm": r.osm, "nombre": r.nombre if isinstance(r.nombre, str) else None, "tipo": r.tipo,
                             **sello("OpenStreetMap", fecha[:4])}} for r in g.itertuples()]
    escribir_geojson(feats, DATA_PROC / "lagos_embalses.geojson", procedencia(
        fuente="Colaboradores de OpenStreetMap (ODbL)", url="https://www.openstreetmap.org/copyright",
        metodo=f"Cuerpos de agua de tipo {', '.join(sorted(TIPOS))} de {AREA_MIN_HA} ha o más, bajados por Overpass.",
        capa_evidencia="inventario",
        incertidumbre="Contorno dibujado por voluntarios, sin error declarado. Sólo se usa para no contar "
                      "como inundación el agua de un lago o embalse.", fecha_dato=fecha))
    log("  " + ", ".join(sorted({f["properties"]["nombre"] for f in feats if f["properties"]["nombre"]})[:20]))


if __name__ == "__main__":
    main()
