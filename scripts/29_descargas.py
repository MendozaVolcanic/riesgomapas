"""Archivos para usar los polígonos en otros programas: QGIS, ArcGIS y Google Earth.

El visor lee GeoJSON, que Google Earth no abre y ArcGIS abre mal. Aquí se escribe un
GeoPackage con todas las capas y un KML por capa. Van separadas, con su procedencia:
en el mapa de otra persona ya no está el visor para explicar qué es cada cosa.

No va la capa regional del Gobierno Regional (2016): se publica sin licencia declarada,
así que se mira en el visor pero no se redistribuye como archivo. Tampoco la del JRC, que
se baja mejor desde su origen.

Requiere: 01, 06, 14, 19 (los GeoJSON de web/data/<region>/)
Salida: web/descargas/riesgomapas-la-araucania.gpkg, web/descargas/<capa>.kml,
        web/descargas/indice.json. Las otras regiones, en web/descargas/<region>/
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import RAIZ, REGION, WEB_DATA, cargar_config, log, slug  # noqa: E402

# La Araucanía se publicó primero y sus enlaces ya circulan: conserva su dirección.
CARPETA = "descargas" if REGION == "araucania" else f"descargas/{REGION}"
SALIDA = RAIZ / "web" / CARPETA
GPKG = f"riesgomapas-{slug(cargar_config()['region']['titulo'])}.gpkg"
# capa: (archivo, título, tipo de evidencia)
CAPAS = {
    "a_plan_regulador": ("areas-riesgo-inundacion.geojson", "Áreas de riesgo de los planes reguladores",
                         "A, normativo"),
    "a_trazado_nuestro": ("laminas/vectorizadas.geojson", "Zonas que dibujamos nosotros desde láminas impresas",
                          "A, derivado"),
    "a_plan_propuesto_no_rige": ("propuestas/zonas-agua.geojson", "Zonas de agua en planes propuestos (no rigen)",
                                 "A, propuesta sin efecto legal"),
    "b_huella_satelite": ("sar/huella-observada.geojson", "Agua vista por satélite",
                          "B, observado"),
    "d_puntos_criticos": ("puntos-criticos-inundacion.geojson", "Puntos críticos de desborde de SENAPRED",
                          "D, operacional"),
    "d_calles_que_se_anegan": ("calles-anegadas.geojson", "Calles que se anegan con la lluvia, según SENAPRED",
                               "D, operacional; no es desborde de un río"),
}
# Los mismos colores del visor. Sin estilo, Google Earth pinta de blanco opaco y tapa la foto.
ROJO, PARDO, OCRE, NARANJO, VERDE_AGUA, MAGENTA, CAFE, MORADO = (
    "#c8322f", "#85705f", "#c98a1e", "#d9541e", "#0d8f7f", "#c9268f", "#c4500a", "#6b46a8")
FENOMENO = {"fluvial": "inundación", "anegamiento": "anegamiento", "napa_freatica": "napa alta",
            "litoral": "inundación desde el mar"}


def rotulo(capa: str, p: dict) -> tuple[str, str]:
    """Nombre en palabras y color de un elemento, como los muestra Google Earth."""
    lugar = str(p.get("comuna") or "").title() if str(p.get("comuna") or "").isupper() else p.get("comuna")
    if capa == "a_plan_regulador":
        if p.get("amenaza_declarada") is False:
            return f"Zona restringida, el plan no dice de qué es el riesgo ({lugar})", PARDO
        return f"Área de riesgo por {FENOMENO.get(p.get('tipo_hidrico'), 'inundación')} ({lugar})", ROJO
    if capa == "a_trazado_nuestro":
        que = "Área de riesgo del plan" if p.get("efecto_legal") else "Zona de un estudio de riesgo"
        return f"{que}, dibujada desde papel ({lugar})", OCRE
    if capa == "a_plan_propuesto_no_rige":
        riesgo = p.get("clase") == "riesgo"
        return (f"{'Área de riesgo propuesta' if riesgo else 'Protección propuesta'}, no rige ({lugar})",
                NARANJO if riesgo else VERDE_AGUA)
    if capa == "b_huella_satelite":
        return f"Agua que vio el satélite el {'-'.join(reversed(str(p.get('fecha_observacion')).split('-')))}", MAGENTA
    nivel = str(p.get("nivel") or "riesgo no declarado")
    nivel = "solucionado" if nivel.lower().startswith("solucionado") else f"riesgo {nivel.lower()}"
    if capa == "d_calles_que_se_anegan":
        return f"Calle que se anega: {p.get('sector') or lugar} ({nivel})", MORADO
    return f"Desborde: {p.get('sector') or lugar} ({nivel})", CAFE


def pintar_kml(ruta: Path, titulo: str, colores: list[str]) -> None:
    """Le pone color a cada elemento y nombre en palabras a la carpeta. GDAL no lo hace."""
    kml = ruta.read_text(encoding="utf-8")
    estilos = ""
    for c in sorted(set(colores)):
        bgr = c[5:7] + c[3:5] + c[1:3]      # KML escribe alfa, azul, verde, rojo
        estilos += (f'<Style id="c{c[1:]}"><IconStyle><color>ff{bgr}</color><scale>0.8</scale><Icon><href>'
                    'http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle>'
                    f'<LabelStyle><scale>0</scale></LabelStyle><LineStyle><color>ff{bgr}</color><width>2</width>'
                    f'</LineStyle><PolyStyle><color>59{bgr}</color></PolyStyle></Style>')
    kml, n = re.subn(r"(<Document id=\"root_doc\">)", rf"\1<name>{escape(titulo)}</name>{estilos}", kml, count=1)
    kml = re.sub(rf"(<name>){re.escape(ruta.stem)}(</name>)", rf"\g<1>{escape(titulo)}\g<2>", kml, count=1)
    # Lo que ya traiga GDAL se saca: manda el color de la capa.
    kml = re.sub(r"\s*<Style>.*?</Style>", "", kml, flags=re.S)
    it = iter(colores)
    kml, m = re.subn(r"</description>", lambda _: f'</description><styleUrl>#c{next(it)[1:]}</styleUrl>', kml)
    if n != 1 or m != len(colores):
        raise SystemExit(f"{ruta.name}: se pintaron {m} de {len(colores)} elementos")
    ruta.write_text(kml, encoding="utf-8")


def leer(archivo: str) -> tuple[gpd.GeoDataFrame, dict]:
    fc = json.loads((WEB_DATA / archivo).read_text(encoding="utf-8"))
    for f in fc["features"]:            # una lista no cabe en una columna
        f["properties"] = {k: ", ".join(map(str, v)) if isinstance(v, list) else v
                           for k, v in f["properties"].items()}
    g = gpd.GeoDataFrame.from_features(fc["features"], crs=4326)
    # El radar entrega bordes que se tocan en un vértice; algunos programas los rechazan.
    malas = ~g.geometry.is_valid
    g.loc[malas, "geometry"] = g.loc[malas, "geometry"].make_valid()
    return g, fc.get("procedencia") or {}


def dias_de_satelite() -> str:
    """Las fechas de las pasadas, desde el dato: cada región tiene sus crecidas."""
    fs = json.loads((WEB_DATA / "sar/huella-observada.geojson").read_text(encoding="utf-8"))["features"]
    dias = sorted({f["properties"]["fecha_observacion"] for f in fs})
    return ", ".join("-".join(reversed(d.split("-"))) for d in dias)


def ficha(titulo: str, evidencia: str, incertidumbre: str, campos: dict) -> str:
    lineas = [f"{titulo} (evidencia {evidencia})"]
    lineas += [f"{c}: {v}" for c, v in campos.items() if v not in (None, "") and v == v]
    return "\n".join([*lineas, f"Límites del dato: {incertidumbre}"])


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / GPKG).unlink(missing_ok=True)
    procedencias, indice = [], []
    for capa, (archivo, titulo, evidencia) in CAPAS.items():
        if not (WEB_DATA / archivo).exists():
            log(f"  {capa}: la región no tiene esta capa")
            continue
        if capa == "b_huella_satelite":
            titulo = f"{titulo}: {dias_de_satelite()}"
        g, p = leer(archivo)
        fila = {"capa": capa, "titulo": titulo, "evidencia": evidencia,
                **{k: p.get(k) for k in ("fuente", "url", "metodo", "incertidumbre", "fecha_dato")}}
        if not fila["fuente"] or not fila["incertidumbre"]:
            raise SystemExit(f"{archivo} no declara fuente o incertidumbre: no se entrega")
        g.to_file(SALIDA / GPKG, layer=capa, driver="GPKG", mode="a" if procedencias else "w")
        registros = [{c: None if v != v else v for c, v in r.items()}
                     for r in g.drop(columns="geometry").to_dict("records")]
        rotulos = [rotulo(capa, r) for r in registros]
        # Sólo nombre y descripción: con más columnas el escritor de KML corre los valores
        # de lugar sin fallar. La ficha completa va como texto, que es lo que Earth muestra.
        k = gpd.GeoDataFrame({
            "Name": [n for n, _ in rotulos],
            "Description": [ficha(titulo, evidencia, fila["incertidumbre"], r) for r in registros]},
            geometry=g.geometry, crs=4326)
        # Sobre un archivo que ya existe, GDAL lo actualiza con otro controlador y pierde el estilo.
        (SALIDA / f"{capa}.kml").unlink(missing_ok=True)
        k.to_file(SALIDA / f"{capa}.kml", driver="KML")
        pintar_kml(SALIDA / f"{capa}.kml", titulo, [c for _, c in rotulos])
        procedencias.append(fila)
        indice.append({"capa": capa, "titulo": titulo, "evidencia": evidencia, "elementos": len(g),
                       "geojson": f"data/{REGION}/{archivo}", "kml": f"{CARPETA}/{capa}.kml",
                       "kml_kb": round((SALIDA / f"{capa}.kml").stat().st_size / 1024)})
    tabla = gpd.GeoDataFrame(pd.DataFrame(procedencias), geometry=[None] * len(procedencias), crs=4326)
    tabla.to_file(SALIDA / GPKG, layer="leeme_procedencia", driver="GPKG", mode="a")
    datos = (SALIDA / GPKG).read_bytes()
    (SALIDA / "indice.json").write_text(json.dumps({
        "gpkg": f"{CARPETA}/{GPKG}", "gpkg_kb": round(len(datos) / 1024),
        "sha256": hashlib.sha256(datos).hexdigest(), "capas": indice}, ensure_ascii=False, indent=1), encoding="utf-8")
    for x in indice:
        log(f"  {x['capa']}: {x['elementos']} elementos, KML {x['kml_kb']} KB")
    log(f"  {GPKG}: {len(datos) // 1024} KB")


if __name__ == "__main__":
    main()
