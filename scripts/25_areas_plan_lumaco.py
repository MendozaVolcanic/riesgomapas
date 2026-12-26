"""Áreas de riesgo del Plan Regulador de Lumaco, desde el SIG del propio plan.

Por qué existe. Lumaco no está en GeoIDE ni en los agregados del MINVU, y el visor
decía que no tenía cartografía. La tenía: el Gobierno Regional publica en una
carpeta abierta de Google Drive el expediente entero, con los shapefiles.

Qué es y en qué estado está. El plan fue promulgado por la Resolución 62 del
Gobierno Regional (2-sep-2025) y la Contraloría tomó razón el 20-nov-2025 (leído
en el PDF firmado). No se encontró su publicación en el Diario Oficial, así que se
publica con `estado_plan` y el visor lo dice: no se afirma que ya obligue.

Qué se comprobó antes de usarlo: los vértices de Z-AR2 son los que el plano
rotula (N 5.773.074, E 684.030, N 5.774.508), y las definiciones de zona salen de
la Ordenanza Local. El SIG es de enero de 2024, anterior a la promulgación.

Requiere: los shapefiles en data/raw/gore_drive/lumaco/ (carpeta pública del
Gobierno Regional, ids en docs/INVENTARIO_FUENTES.md §1.2c)
Salida: data/processed/<region>/areas_riesgo_lumaco.geojson, y las agrega a
web/data/<region>/areas-riesgo-inundacion.geojson y a
data/processed/<region>/areas_riesgo_prc.geojson. El script 06 también las lee, para que
regenerar la capa no las pierda.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import solo_para, DATA_PROC, DATA_RAW, WEB_DATA, escribir_geojson, log, procedencia  # noqa: E402

RAIZ_RAW = DATA_RAW / "gore_drive" / "lumaco"
SALIDA = DATA_PROC / "areas_riesgo_lumaco.geojson"
CARPETA = "https://drive.google.com/drive/folders/1eVpc0vrpnMFJjbgHbzgvC-4_V5yrry2Q"
ORIGEN = "SIG PRC Lumaco"

# Definiciones de la Ordenanza Local, Z-AR1 y Z-AR2.
ZONAS = {
    "AR - 1": ("napa_freatica", "Z-AR1", "Zona potencialmente inundable por napa freática"),
    "AR - 2": ("fluvial", "Z-AR2", "Zona inundable por proximidad a ríos y esteros"),
}
# Capa y localidad. AR-3 (avalanchas o rodados) no es hídrica y no entra.
CAPAS = [("05_Propuesta__Lumaco/Riesgos_Inundación_AR2.shp", "Lumaco"),
         ("05_Propuesta__Lumaco/Riesgos_Lumaco.shp", "Lumaco"),
         ("05_Propuesta__Capitán_Pastene/Riesgos_Pastene.shp", "Capitán Pastene")]


def propiedades(leyenda: str, sector: str) -> dict:
    if leyenda not in ZONAS:
        raise SystemExit(f"Zona sin definición en la ordenanza: {leyenda!r}")
    tipo, zona, nombre = ZONAS[leyenda]
    return {
        "comuna": "Lumaco", "sector": sector, "zona": zona, "nombre": nombre,
        "clasificacion": nombre, "usos_prohibidos": None, "usos_permitidos": None,
        "ordenanza_url": CARPETA, "ordenanza_url_vigente": True,
        "es_inundacion": True, "tipo_hidrico": tipo, "tipo_hidrico_segun": "ordenanza",
        "origen_capa": ORIGEN, "instrumento": "Resolución 62 del 02/09/2025, Gobierno Regional",
        "estado_plan": "promulgado en septiembre de 2025, con toma de razón de noviembre de 2025; "
                       "no encontramos su publicación en el Diario Oficial",
        "fuente": "Plan Regulador Comunal de Lumaco, SIG del expediente publicado por el "
                  "Gobierno Regional de La Araucanía",
        "anio": "2025", "anio_fuente": "Resolución 62 de 2025",
    }


def combinar(existentes: list[dict], nuevas: list[dict]) -> list[dict]:
    """Agrega las nuevas sin duplicar si el script se corre dos veces."""
    return [f for f in existentes if f["properties"].get("origen_capa") != ORIGEN] + nuevas


def main() -> None:
    solo_para("araucania")
    import geopandas as gpd
    import shapely

    feats = []
    for ruta, sector in CAPAS:
        p = RAIZ_RAW / ruta
        if not p.exists():
            raise SystemExit(f"Falta {p}: se baja de {CARPETA}")
        g = gpd.read_file(p).to_crs(4326)
        g["geometry"] = shapely.set_precision(g.geometry.make_valid().values, 1e-6)
        for geom, ley in zip(g.geometry, g["N_LEYENDA"]):
            for parte in (geom.geoms if hasattr(geom, "geoms") else [geom]):
                if parte.geom_type == "Polygon" and not parte.is_empty:
                    feats.append({"type": "Feature", "geometry": shapely.geometry.mapping(parte),
                                  "properties": propiedades(ley, sector)})
    escribir_geojson(feats, SALIDA, procedencia(
        fuente="Plan Regulador Comunal de Lumaco (SIG del expediente)", url=CARPETA,
        metodo="Shapefiles «Propuesta» del plan, reproyectados a EPSG:4326, sin tocar la forma.",
        capa_evidencia="A_normativo",
        incertidumbre="Geometría original del plan, enero de 2024, anterior a la promulgación de "
                      "septiembre de 2025: podría diferir del plano aprobado. El plano firmado manda.",
        escala_original="no declarado por la fuente", fecha_dato="2024-01"))

    # Las dos: la que baja el visor y la base de la que salen el paquete y las
    # auditorías. Agregarla sólo a la publicada las dejaba contando distinto.
    for ruta in (WEB_DATA / "areas-riesgo-inundacion.geojson",
                 DATA_PROC / "areas_riesgo_prc.geojson"):
        fc = json.loads(ruta.read_text(encoding="utf-8"))
        antes = len(fc["features"])
        fc["features"] = combinar(fc["features"], feats)
        ruta.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(f"  {ruta.name}: {antes} → {len(fc['features'])} polígonos")


if __name__ == "__main__":
    main()
