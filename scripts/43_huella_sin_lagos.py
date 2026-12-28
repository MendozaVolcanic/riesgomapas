"""Saca de la huella del satélite lo que cae dentro de lagos y embalses, sin volver a procesar el radar.

Por qué existe. Un lago más calmo que en las pasadas de referencia se ve igual que agua nueva. En
La Araucanía, cerca de 550 ha de las publicadas eran los lagos Colico y Villarrica (28-dic-2026). El
14 ya los descarta cuando el 31 corrió antes, y eso sólo se había hecho en Biobío. Repetir el 14
obliga a bajar otra vez las imágenes; esto resta los mismos contornos a lo ya publicado, con un
píxel de margen, como hace el 14. El río no se toca.

Requiere: 14 y 31 de la región. Después, 22 y 29.
Salida: web/data/<region>/sar/huella-observada.geojson e indice.json
"""
from __future__ import annotations

import json

import geopandas as gpd
from shapely.geometry import mapping
from shapely.ops import unary_union

import sar
from comun import DATA_PROC, WEB_DATA, cargar_config, log

FRASE = " Se saca el interior de lagos y embalses (OpenStreetMap), con un píxel de margen."


def partes(g) -> list:
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and not p.is_empty]


def main() -> None:
    cfg = cargar_config()
    base = WEB_DATA / "sar"
    huella = json.loads((base / "huella-observada.geojson").read_text(encoding="utf-8"))
    indice = json.loads((base / "indice.json").read_text(encoding="utf-8"))
    crs = cfg["region"]["utm"]["principal"]
    px = float(indice.get("resolucion_m") or indice["eventos"][0]["resolucion_m"])
    minimo = int(cfg["sar"]["min_pixeles_agrupados"]) * px * px
    lagos = unary_union(gpd.read_file(DATA_PROC / "lagos_embalses.geojson").to_crs(crs).make_valid().buffer(px))
    antes = gpd.GeoDataFrame.from_features(huella["features"], crs=4326).to_crs(crs)
    fuera, quitado = [], 0.0
    for f, g in zip(huella["features"], antes.geometry):
        g = g.buffer(0) if not g.is_valid else g
        if not g.intersects(lagos):
            fuera.append(f)
            continue
        quitado += g.intersection(lagos).area
        for p in partes(g.difference(lagos)):
            if p.area >= minimo:
                geo = gpd.GeoSeries([p], crs=crs).to_crs(4326).set_precision(1e-6).iloc[0]
                fuera.append({"type": "Feature", "geometry": mapping(geo),
                              "properties": {**f["properties"], "hectareas": round(p.area / 1e4, 2)}})
    huella["features"] = fuera
    if FRASE not in huella["procedencia"]["metodo"] and "interior de lagos" not in huella["procedencia"]["metodo"]:
        huella["procedencia"]["metodo"] += FRASE
    # Las cifras por crecida y por pasada salen de lo que quedó.
    for e in [indice, *(indice.get("eventos") or [])]:
        nombre = e["evento"]["nombre"]
        suyas = [f for f in fuera if f["properties"]["evento"] == nombre]
        for t in e["tracks"]:
            de = [f for f in suyas if f["properties"]["track"] == t["track"]]
            t["poligonos"], t["km2"] = len(de), round(sum(f["properties"]["hectareas"] for f in de) / 100, 2)
        # La unión, como en el 14: las órbitas se solapan y sumarlas cuenta dos veces.
        km2 = sar.area_union_km2(suyas)
        e["resumen"].update(poligonos=len(suyas), km2=round(km2, 2), hectareas=round(km2 * 100, 0))
        log(f"  {nombre}: {e['resumen']}")
    for ruta, d in ((base / "huella-observada.geojson", huella), (base / "indice.json", indice)):
        ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"  sacado de los lagos: {quitado / 1e4:.0f} ha; quedan {len(fuera)} manchas de {len(antes)}")


if __name__ == "__main__":
    main()
