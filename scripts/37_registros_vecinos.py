"""Los registros de SENAPRED de las otras regiones del visor que quedan junto al límite.

Por qué existe. Cada región se responde con sus propios datos, y el límite suele ser un río: el
Renaico separa Biobío de La Araucanía y el Itata, Ñuble de Biobío. Un vecino de Mulchén leía
«ningún registro a menos de 1,5 km» con uno a 55 metros, porque estaba del lado de Collipulli.

Sólo cubre las regiones que tiene el visor: hacia el Maule, Los Ríos y la cordillera no hay datos.

Requiere: 01 y 34 de todas las regiones, y 24 (límite de las comunas) de ésta.
Salida: web/data/<region>/registros-vecinos.geojson
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import REGION, WEB_DATA, escribir_geojson, log, procedencia  # noqa: E402

RADIO_M = 1500      # el mayor radio que mira el visor (RADIOS.contexto en app.js)
CAPAS = {"rios": "puntos-criticos-inundacion.geojson", "calles": "calles-anegadas.geojson"}


def main() -> None:
    import geopandas as gpd
    from shapely.geometry import shape
    epsg = 32718
    region = gpd.read_file(WEB_DATA / "territorio/comunas.geojson").to_crs(epsg).union_all()
    feats, fuente = [], None
    for otra in sorted(p for p in WEB_DATA.parent.iterdir() if p.is_dir() and p.name != REGION):
        for capa, archivo in CAPAS.items():
            if not (otra / archivo).exists():
                raise SystemExit(f"falta {otra / archivo}: sin él se negarían registros que existen")
            d = json.loads((otra / archivo).read_text(encoding="utf-8"))
            fuente = fuente or d.get("procedencia") or {}
            g = gpd.GeoSeries([shape(f["geometry"]) for f in d["features"]], crs=4326).to_crs(epsg)
            for f, m in zip(d["features"], g.distance(region)):
                if m <= RADIO_M:
                    feats.append({**f, "properties": {**f["properties"], "capa": capa, "de_otra_region": otra.name}})
            log(f"  {otra.name}, {capa}: {sum(f['properties']['capa'] == capa and f['properties']['de_otra_region'] == otra.name for f in feats)}")
    meta = procedencia(
        fuente=fuente.get("fuente", "SENAPRED, Puntos Críticos, Programa Invierno"), url=fuente.get("url", ""),
        capa_evidencia="D_operacional",
        metodo=f"Los mismos registros que publica el visor en las otras regiones, a menos de {RADIO_M} m del límite de ésta. "
               "Se usan para responder y no se suman a los conteos de la región.",
        incertidumbre=fuente.get("incertidumbre", "no declarada por la fuente"), fecha_dato=fuente.get("fecha_dato", ""))
    escribir_geojson(feats, WEB_DATA / "registros-vecinos.geojson", meta)


if __name__ == "__main__":
    main()
