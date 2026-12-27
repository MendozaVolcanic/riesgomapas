"""Polígonos de río de OpenStreetMap ya bajados en data/raw/osm. Los usan el script 33 y su instrumento."""
from __future__ import annotations

import json

import geopandas as gpd
from comun import DATA_RAW, REGION
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union


def armar(lineas):
    return unary_union(list(polygonize(unary_union([LineString(x) for x in lineas if len(x) > 1])))) if lineas else None


def rios(epsg: int, tipos=("river",), minimo_ha: float = 0) -> gpd.GeoSeries:
    """Unidos, para que la costura entre dos polígonos vecinos no parezca ribera."""
    crudos = sorted((DATA_RAW / "osm").glob(f"{REGION}_agua_*.json"))
    if not crudos:
        raise SystemExit("falta data/raw/osm/<region>_agua_*.json: corre antes 31_lagos_embalses.py")
    fs = []
    for e in json.loads(crudos[-1].read_text(encoding="utf-8"))["elements"]:
        if e.get("tags", {}).get("water") not in tipos:
            continue
        if e["type"] == "way":
            g = armar([[(p["lon"], p["lat"]) for p in e["geometry"]]])
        else:
            por = {True: [], False: []}
            for m in e["members"]:
                if m["type"] == "way" and m.get("geometry"):
                    por[m["role"] == "inner"].append([(p["lon"], p["lat"]) for p in m["geometry"]])
            g, h = armar(por[False]), armar(por[True])
            g = g.difference(h) if g is not None and h is not None else g
        if g is not None and not g.is_empty:
            fs.append(g)
    u = gpd.GeoSeries(fs, crs=4326).to_crs(epsg).buffer(1).union_all().buffer(-1)
    u = gpd.GeoSeries([u], crs=epsg).explode(index_parts=False).reset_index(drop=True)
    return u[u.area / 1e4 >= minimo_ha]
