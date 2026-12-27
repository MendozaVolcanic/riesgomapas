"""Zonas de riesgo de inundación del Biobío, el Laja y el Carampangue, del estudio SIT 449 de la DGA.

Por qué existe. Santa Juana, Quilaco, San Rosendo y Quilleco no tienen ninguna zona de
inundación en su plan regulador. Este estudio las dibuja, y su anexo 8 trae el SHP.

Qué es. La base la armó el Gobierno Regional para el PROT, y la fuente que declara es
«SUAZO», tipo de estudio «ENCUESTA», período de retorno 0. O sea: no es un modelo hidráulico
ni una medición, es lo que se recogió preguntando. Por eso va como E_documentado, que el
visor no usa para dar respuesta, y no como C_modelado.

Tres advertencias que viajan en el dato. La mancha incluye el cauce normal del río. El borde
se aparta de la ribera hasta 170 m en 9 de cada 10 puntos comparables
(tools/auditoria/dga_corrimiento.py), así que no responde por una casa. Esa cifra es
conservadora: cuenta como error los lugares donde la zona es de verdad más ancha que el río. Y el informe
atribuye la mancha a un estudio de 2013-2014, pero su metadato muestra que ya se procesaba en agosto de 2012.

Qué queda fuera de la misma base, y por qué. «UBB / MODELACION» no declara si es río o tsunami.
Los planes maestros del MOP son aguas lluvias urbanas, otro fenómeno (REGLAS §1.4), y en
Concepción están corridos unos 70 m respecto de las calles.

Requiere: 24 (límite de las comunas), 31 (agua de OpenStreetMap en data/raw/osm),
        tools/auditoria/dga_corrimiento.json y el SHP de
        data/raw/levantamiento_2026-12_puntos-ciegos/biobio/sit449/anexo8_sig/
Salida: web/data/biobio/zonas-dga.geojson
        data/processed/biobio/verificacion/zonas_dga/<comuna>.png con --imagenes
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import (ANIO_NO_DECLARADO, DATA_PROC, DATA_RAW, RAIZ, WEB_DATA, escribir_geojson, log,  # noqa: E402
                   procedencia, slug, solo_para)

SHP = DATA_RAW / ("levantamiento_2026-12_puntos-ciegos/biobio/sit449/anexo8_sig/"
                  "BD_INUNDACION_PROT/AREA_INUNDACION/AREA_INUNDACION.shp")
FICHA = "https://snia.mop.gob.cl/PIA/items/c1d14625-1b52-4ff3-85d9-a43694e5ab19"
RIOS = {"Rio Biobio": "Biobío", "Rio Laja": "Laja, Biobío y afluentes", "Rio Carampangue": "Carampangue"}
EPSG = 32718
SIMPLIFICAR_M = 10


def error_m() -> int:
    """Distancia del borde a la ribera, sin mover nada (p90), redondeada hacia arriba a la decena."""
    s = json.loads((RAIZ / "tools/auditoria/dga_corrimiento.json").read_text(encoding="utf-8"))
    if math.hypot(*s["mover_m"]) > 15:
        raise SystemExit(f"la mancha pide moverse {s['mover_m']} m: revisar el datum antes de publicar")
    return math.ceil(s["distancia_sin_mover_m"]["p90"] / 10) * 10


def zonas(a, comunas, error: float):
    """La mancha partida por comuna. Bota el trozo que en ninguna parte es más ancho que el
    error: no se distingue de una diferencia de dibujo entre la mancha y el límite comunal."""
    import geopandas as gpd
    a = a.copy()
    a["geometry"] = a.make_valid().simplify(SIMPLIFICAR_M).make_valid()
    i = gpd.overlay(comunas[["comuna", "geometry"]], a[["VINCULO", "geometry"]], keep_geom_type=True)
    i = i.explode(index_parts=False)
    ancha = ~i.buffer(-error / 2).is_empty
    fuera = i[~ancha].dissolve("comuna").area / 1e4
    return i[ancha].dissolve(["comuna", "VINCULO"]).reset_index(), fuera


def main() -> None:
    solo_para("biobio")
    import geopandas as gpd
    from riberas_osm import rios
    from shapely import set_precision
    from shapely.geometry import mapping

    a = gpd.read_file(SHP)
    a = a[(a["FUENTE"] == "SUAZO") & a["VINCULO"].isin(RIOS)]
    if len(a) != 3 or set(a["TIPO_ESTUD"]) != {"ENCUESTA"} or set(a["TIEMPO_RET"].astype(str)) != {"0"}:
        raise SystemExit("la base de la DGA no trae lo que este script describe: revisar antes de publicar")
    comunas = gpd.read_file(WEB_DATA / "territorio/comunas.geojson").to_crs(EPSG)
    err = error_m()
    corrido = math.hypot(*json.loads((RAIZ / "tools/auditoria/dga_corrimiento.json").read_text(encoding="utf-8"))["mover_m"])
    z, fuera = zonas(a.to_crs(EPSG), comunas, err)
    cauce = rios(EPSG, ("river", "oxbow", "stream")).union_all()
    z["ha"] = z.area / 1e4
    z["pct"] = 100 * z.geometry.intersection(cauce).area / z.area
    feats = []
    for r, g in zip(z.itertuples(), set_precision(z.to_crs(4326).geometry.values, 1e-5)):
        feats.append({"type": "Feature", "geometry": mapping(g), "properties": {
            "comuna": r.comuna, "rio": RIOS[r.VINCULO], "zona": "Zona de riesgo de inundación", "tipo_hidrico": "fluvial",
            "fuente": "DGA, SIT 449 (2019), con la base del Gobierno Regional del Biobío. Fuente original declarada: «SUAZO»",
            "anio": ANIO_NO_DECLARADO, "anio_documento": "2019", "metodo_original": "encuesta",
            "periodo_retorno": ANIO_NO_DECLARADO, "efecto_legal": "ninguno: no es un plan regulador",
            "hectareas": round(r.ha, 1), "error_m": err, "incluye_cauce": True, "pct_cauce_osm": round(r.pct),
            "url": FICHA}})
    meta = procedencia(
        fuente="Dirección General de Aguas (MOP), estudio SIT 449, anexo 8 SIG. Base BD_INUNDACION_PROT del Gobierno Regional del Biobío. "
               "Cauce comparado con OpenStreetMap (ODbL)",
        url=FICHA, capa_evidencia="E_documentado",
        metodo="La fuente declara «ENCUESTA» y no describe cómo se hizo. No es un modelo hidráulico. Aquí sólo se filtraron los ríos "
               f"Biobío, Laja y Carampangue, se cortó por comuna y se simplificó a {SIMPLIFICAR_M} m.",
        incertidumbre=f"Borde: {err} m (9 de cada 10 puntos comparables con la ribera de OpenStreetMap). Corrimiento general medido: "
                      f"{corrido:.0f} m. El borde que se abre hacia la vega no se pudo comprobar. No responde por una casa. "
                      "La mancha incluye el cauce normal del río: `pct_cauce_osm` dice qué parte, y es un mínimo, porque OpenStreetMap no dibuja todos los cauces. "
                      "Fuera de la mancha también puede inundarse.",
        escala_original=ANIO_NO_DECLARADO,
        fecha_dato="Documento de 2019. Año del levantamiento no declarado: el informe habla de un estudio de 2013-2014, "
                   "pero el metadato del archivo muestra que ya se procesaba en agosto de 2012")
    meta["licencia"] = "no declarada por la fuente; la ficha de la DGA dice sólo acceso «Público»"
    meta["mas_angosto_que_el_error_no_publicado_ha"] = {c: round(v, 1) for c, v in fuera.items() if v >= .1}
    escribir_geojson(feats, WEB_DATA / "zonas-dga.geojson", meta)
    for c, g in z.groupby("comuna"):
        log(f"  {c:20s} {g.ha.sum():7.0f} ha, {(g.ha * g.pct).sum() / g.ha.sum():3.0f} % cauce")
    log(f"  sin publicar por angostas: {meta['mas_angosto_que_el_error_no_publicado_ha']}")
    if "--imagenes" in sys.argv:
        imagenes(comunas, cauce)


def imagenes(comunas, cauce) -> None:
    """Control visual: la capa ya publicada, sobre las calles del fondo de mapa propio."""
    import geopandas as gpd
    import matplotlib
    import pyogrio
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z = gpd.read_file(WEB_DATA / "zonas-dga.geojson").to_crs(EPSG)
    puntos = gpd.read_file(WEB_DATA / "puntos-criticos-inundacion.geojson").to_crs(EPSG)
    detalle = next((WEB_DATA / "fondo").glob("detalle-*.pmtiles"))
    sal = DATA_PROC / "verificacion/zonas_dga"
    sal.mkdir(parents=True, exist_ok=True)
    rio = gpd.GeoSeries([cauce], crs=EPSG)
    for c, g in z.groupby("comuna"):
        o, s, e, n = g.total_bounds
        m = max(e - o, n - s) * .03 + 300
        caja = (o - m, s - m, e + m, n + m)
        vias = pyogrio.read_dataframe(detalle, layer="roads", bbox=tuple(
            gpd.GeoSeries.from_xy([caja[0], caja[2]], [caja[1], caja[3]], crs=EPSG).to_crs(3857).total_bounds)).to_crs(EPSG)
        alto = 13 * (caja[3] - caja[1]) / (caja[2] - caja[0])
        f, a = plt.subplots(figsize=(13, min(max(alto, 5), 16)))
        rio.plot(ax=a, color="#9cc9e8")
        vias[vias.geom_type.str.contains("Line")].plot(ax=a, color="#777", lw=.5)
        comunas.boundary.plot(ax=a, color="black", lw=.8, ls="--")
        g.plot(ax=a, facecolor="#d2232a40", edgecolor="#d2232a", lw=1.4)
        puntos.plot(ax=a, color="#5a2ca0", markersize=14)
        a.set(xlim=(caja[0], caja[2]), ylim=(caja[1], caja[3]), title=f"{c}: {g.hectareas.sum():.0f} ha")
        f.savefig(sal / f"{slug(c)}.png", dpi=80, bbox_inches="tight")
        plt.close(f)


if __name__ == "__main__":
    main()
