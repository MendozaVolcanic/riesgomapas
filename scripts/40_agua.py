"""Mar, lagos y ríos anchos, para reconocer cuándo alguien tocó el agua y no un terreno.

Por qué existe. Tocar el mar respondía «No sabemos si acá se inunda», que se lee como una
duda sobre un terreno. Con este contorno el visor dice que el punto cayó en el agua.

Qué es. El agua de OpenStreetMap que ya trae el fondo de mapa propio. No es una capa de
evidencia: no habla de inundación y no se dibuja. Se achica hacia adentro (`ORILLA_M`) para que una casa de
la orilla no se tome por agua: el error del contorno no está declarado por la fuente.

Requiere: 27 (fondo de mapa de la región)
Salida: web/data/<region>/territorio/agua.geojson
"""
from __future__ import annotations

import json

from comun import REGION, WEB_DATA, cargar_config, escribir_geojson, log, procedencia

EPSG = 32718
ORILLA_M = 20
MAR_ABIERTO_M = 400        # el fondo a grandes rasgos dibuja la costa con menos detalle
SIMPLIFICAR_M = 15         # menos que ORILLA_M: el contorno no vuelve a tocar tierra
MINIMO_M2 = 50_000         # 5 ha: bajo eso es una poza, un tranque chico o una piscina
MAR = {"ocean"}
DULCE = {"lake", "river", "basin"}


def leer(patron: str):
    import geopandas as gpd
    import pyogrio
    f = next((WEB_DATA / "fondo").glob(patron))
    g = pyogrio.read_dataframe(f, layer="water", columns=["kind", "kind_detail"])
    return gpd.GeoDataFrame(g[g.geom_type.str.contains("Polygon")]).to_crs(EPSG)


def junta(g, orilla: float):
    """Une las teselas (se montan un poco) y achica el contorno hacia adentro."""
    import shapely
    u = shapely.union_all(shapely.make_valid(g.geometry.values)).buffer(1).buffer(-1 - orilla)
    partes = shapely.get_parts(u.simplify(SIMPLIFICAR_M))
    return shapely.union_all(partes[shapely.area(partes) > MINIMO_M2])


def main() -> None:
    import geopandas as gpd
    from shapely import box, make_valid, set_precision
    from shapely.geometry import mapping
    recuadro = box(*cargar_config()["region"]["bbox"])      # más allá el visor ya responde que queda fuera
    fondo = json.loads((WEB_DATA / "fondo/indice.json").read_text(encoding="utf-8"))
    fino, grueso = leer("detalle-*.pmtiles"), leer("base-*.pmtiles")
    mar = junta(fino[fino.kind.isin(MAR)], ORILLA_M).union(junta(grueso[grueso.kind.isin(MAR)], MAR_ABIERTO_M))
    dulce = junta(fino[fino.kind_detail.isin(DULCE) | fino.kind.isin(DULCE)], ORILLA_M).difference(mar)
    feats = []
    for tipo, g in (("mar", mar), ("río o lago", dulce)):
        g4 = set_precision(gpd.GeoSeries([g], crs=EPSG).to_crs(4326).iloc[0], 1e-5)
        g4 = make_valid(g4).intersection(recuadro)
        for p in getattr(g4, "geoms", [g4]):
            if p.geom_type == "Polygon":
                feats.append({"type": "Feature", "geometry": mapping(p), "properties": {"tipo": tipo}})
        log(f"  {REGION}, {tipo}: {g.area / 1e4:.0f} ha")
    meta = procedencia(
        fuente="© colaboradores de OpenStreetMap, vía Protomaps", url="https://www.openstreetmap.org/copyright",
        capa_evidencia="inventario",
        metodo=f"Agua del fondo de mapa, achicada {ORILLA_M} m hacia adentro y simplificada con {SIMPLIFICAR_M} m de tolerancia.",
        incertidumbre="La fuente no declara el error del contorno. Ríos y playas cambian de lugar. Sólo sirve para avisar que un punto cayó en el agua.",
        fecha_dato=fondo["procedencia"]["fecha_dato"])
    escribir_geojson(feats, WEB_DATA / "territorio/agua.geojson", meta)


if __name__ == "__main__":
    main()
