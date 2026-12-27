"""Zonas que inundaría un tsunami según las cartas CITSU del SHOA.

Por qué existe. Quien compra un terreno en la costa necesita saber si el mar puede llegar
ahí, y hasta ahora el visor sólo enlazaba la carta. Uso de estos datos aprobado por el
dueño del proyecto el 27-dic-2026.

Qué es. El resultado de un modelo numérico para UN terremoto extremo por carta (el de 1835,
el de 1960 o el «extremo probable» de Riquelme y Mocanu, 2013). No es agua observada ni
una norma: va como C_modelado. Cada carta avisa que un tsunami real puede ser distinto.

Tres cuidados. Las cartas no se mezclan: cada zona dice de cuál viene, porque dos vecinas
pueden usar terremotos distintos. La de Concepción y San Vicente llega sólo hasta «4 a 6 m»;
las demás tienen también «6 y más». Y donde termina el marco de una carta la mancha se corta
en línea recta: más allá no hay dato, que no es lo mismo que terreno seco.

El mar. La carta ya viene sin él: su borde es la «línea de referencia para medir áreas de
inundación». No se vuelve a cortar con otra costa, porque eso cambiaría el borde del SHOA por
el de otra fuente. El límite comunal del INE está simplificado (hasta 364 m) y deja fuera
playas y el lecho del Biobío: lo que cae ahí se anota a la comuna más cercana.

Requiere: 24 (límite de las comunas), tools/auditoria/shoa_corrimiento.json y los KMZ de
        data/raw/levantamiento_2026-12_puntos-ciegos/{biobio/citsu,nuble-araucania/shoa}/
Salida: web/data/<region>/tsunami-shoa.geojson
        con --imagenes DIR, un PNG de control por carta en DIR
"""
from __future__ import annotations

import html
import json
import math
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_RAW, RAIZ, REGION, WEB_DATA, escribir_geojson, log, procedencia, slug, solo_para  # noqa: E402

CRUDO = DATA_RAW / "levantamiento_2026-12_puntos-ciegos"
CORRIMIENTO = RAIZ / "tools/auditoria/shoa_corrimiento.json"
URL = "https://www.shoa.cl/php/citsu.php"
EPSG = 32718
SIMPLIFICAR_M = 4            # más el redondeo a 5 decimales (0,7 m), el borde se mueve menos de 5 m
ISLOTE_M2 = 50               # roca o mancha suelta más chica que el error: no se publica
CORTE_M = 100                # tramo recto mínimo para decir que la carta se corta ahí
LEJOS_M = 2000               # alcanza el lecho del Biobío y las rocas frente a Tumbes, a 1,5 km
PROBABLE = "Terremoto extremo probable, según Riquelme y Mocanu (2013)"
DE_1835 = "Terremoto del 20 de febrero de 1835"
DE_1960 = "Terremoto del 22 de mayo de 1960"
SEÑA = {PROBABLE: "Riquelme & Mocanu (2013)", DE_1835: "terremoto de", DE_1960: "22 de mayo de 1960"}
SIN_PDF = "no revisada: sólo se tuvo el KMZ de esta carta, que no la dice"
B, N = "biobio/citsu/", "nuble-araucania/shoa/"
# Título, edición, año, escenario y escala, leídos en cada carta. Lo que también viene en el
# KMZ (año y escenario) se comprueba al leerlo.
CARTAS = {
    "biobio": [
        (B + "CITSU_Lota_2a_ed_2023.kmz", "Lota", "2ª edición", 2023, PROBABLE, "1:10.000"),
        (B + "CITSU_Chivilingo_-_Laraquete_-_Arauco_2a_ed_2023.kmz", "Chivilingo, Laraquete y Arauco", "2ª edición", 2023, PROBABLE, "1:20.000"),
        (B + "citsu_tubul_llico_lavapie_2017.kmz", "Tubul, Llico y Lavapié", "1ª edición", 2017, PROBABLE, "1:20.000"),
        (B + "Coronel.kmz", "Coronel", "3ª edición", 2021, PROBABLE, "1:15.000"),
        (B + "San_Pedro_de_la_Paz.kmz", "San Pedro de la Paz", "1ª edición", 2021, PROBABLE, "1:15.000"),
        (B + "CITSU_Bahias_Concepcion_San%20Vicente_1ra_Ed2013.kmz", "Bahías de Concepción y San Vicente", "1ª edición", 2013, DE_1835, "1:25.000"),
        (B + "CITSU_Dichato_1ra_Ed_2016.kmz", "Dichato", "1ª edición", 2016, PROBABLE, SIN_PDF),
        (B + "CITSU_Lebu_2da_Ed_2018.kmz", "Lebu", "2ª edición", 2018, PROBABLE, "1:10.000"),
        (B + "CITSU_Tirua_1ra_Ed_2015.kmz", "Tirúa", "1ª edición", 2015, DE_1835, "1:7.000"),
    ],
    "nuble": [
        (N + "cobquecura_2016.kmz", "Cobquecura", "1ª edición", 2016, PROBABLE, "1:7.000"),
        (N + "itata_2016.kmz", "Boca Itata y Perales", "1ª edición", 2016, PROBABLE, "1:15.000"),
    ],
    "araucania": [
        (N + "saavedra_2014.kmz", "Puerto Saavedra", "1ª edición", 2014, DE_1960, "1:15.000"),
        (N + "queule_2020.kmz", "Queule y Mehuín", "1ª edición", 2020, DE_1960, "1:20.000"),
    ],
}
# Mehuín es de Los Ríos: al otro lado del límite hay otra comuna, no un río sin comuna.
LEJOS = {"Queule y Mehuín": 100}
CLASES = {"0 a 1 m": (0, 1), "1 a 2 m": (1, 2), "2 a 4 m": (2, 4), "4 a 6 m": (4, 6), "6 y más": (6, None)}


def leer(kmz: Path, anio: int, escenario: str):
    """Una fila por clase de profundidad, en metros. Se cae si el KMZ no es el que este script describe."""
    import geopandas as gpd
    import numpy as np
    import shapely
    with zipfile.ZipFile(kmz) as z:
        t = z.read("doc.kml").decode("utf-8")
    if str(anio) not in re.search(r"<name>(.*?)</name>", t, re.S)[1]:
        raise SystemExit(f"{kmz.name}: su título no dice {anio}")
    ficha = html.unescape(re.search(r"<description>(.*?)</description>", t, re.S)[1])
    if SEÑA[escenario] not in ficha or (escenario == DE_1835 and "1835" not in ficha):
        raise SystemExit(f"{kmz.name}: no declara el escenario «{escenario}»")

    def anillo(x):
        return [tuple(map(float, c.split(",")[:2])) for c in x.split()]
    partes = {}
    for pm in re.findall(r"<Placemark.*?</Placemark>", t, re.S):
        clase = re.sub(r"\s+", " ", re.search(r"<name>(.*?)</name>", pm, re.S)[1]).split(":")[1].strip()
        if clase not in CLASES:
            raise SystemExit(f"{kmz.name}: clase de profundidad desconocida «{clase}»")
        for p in re.findall(r"<Polygon.*?</Polygon>", pm, re.S):
            fuera, *huecos = (anillo(x) for b in ("outer", "inner") for y in
                              re.findall(rf"<{b}BoundaryIs>(.*?)</{b}BoundaryIs>", p, re.S)
                              for x in re.findall(r"<coordinates>(.*?)</coordinates>", y, re.S))
            partes.setdefault(clase, []).append(shapely.Polygon(fuera, huecos))
    return gpd.GeoDataFrame({"clase": list(partes)}, crs=4326, geometry=[
        shapely.union_all(shapely.make_valid(np.array(p))) for p in partes.values()]).to_crs(EPSG)


def simplificar(g):
    """Simplifica los bordes una sola vez, compartidos entre clases: así dos profundidades
    vecinas no quedan montadas ni con una rendija entre medio."""
    import geopandas as gpd
    import pandas as pd
    import shapely
    lineas = shapely.line_merge(shapely.union_all(g.boundary.values))
    lineas = shapely.simplify(shapely.get_parts(lineas), SIMPLIFICAR_M)
    caras = gpd.GeoDataFrame(geometry=list(shapely.get_parts(shapely.polygonize([shapely.union_all(lineas)]))), crs=g.crs)
    # Cada cara toma la clase que la cubre en más superficie. Un solo punto por cara no basta: en
    # las quebradas angostas caía al otro lado del borde y se perdían hasta 0,8 ha.
    cubre = pd.DataFrame({c: shapely.area(shapely.intersection(caras.geometry.values, h)) for c, h in zip(g.clase, g.geometry)})
    caras["clase"] = cubre.idxmax(axis=1)
    caras = caras[cubre.sum(axis=1) > caras.area / 2]
    sueltos = shapely.get_parts(caras.union_all())
    chicos = shapely.union_all(sueltos[shapely.area(sueltos) < ISLOTE_M2])
    return caras[~caras.representative_point().within(chicos)].dissolve("clase").reset_index()


def por_comuna(g, comunas, lejos: float):
    """Reparte la mancha entre comunas. Lo que no cae en ninguna va a la más cercana, hasta `lejos`."""
    import geopandas as gpd
    import pandas as pd
    capas, resto = [], g
    for ancho in (0, 25, 50, 100, 200, 400, 800, 2000):
        if ancho > lejos or resto.empty:
            break
        for c in comunas.itertuples():
            zona = c.geometry.buffer(ancho) if ancho else c.geometry
            i = resto.assign(geometry=resto.intersection(zona), comuna=c.comuna, prestada=ancho > 0)
            capas.append(i[i.area > 0])
            resto = resto.assign(geometry=resto.difference(zona))
            resto = resto[resto.area > 0]
    x = pd.concat(capas).explode(index_parts=False)
    x = gpd.GeoDataFrame(x[x.geom_type == "Polygon"], crs=g.crs)
    prestada = x[x.prestada].area.sum() / 1e4
    return x.dissolve(["comuna", "clase"]).reset_index(), prestada, resto.area.sum() / 1e4


def main() -> None:
    solo_para(*CARTAS)
    import geopandas as gpd
    from shapely import make_valid, set_precision
    from shapely.geometry import mapping

    comunas = gpd.read_file(WEB_DATA / "territorio/comunas.geojson").to_crs(EPSG)
    medido = json.loads(CORRIMIENTO.read_text(encoding="utf-8"))
    feats, prestadas, fuera, errores = [], {}, {}, {}
    for archivo, carta, edicion, anio, escenario, escala in CARTAS[REGION]:
        m = medido[carta]
        errores[carta] = error = math.ceil(m["distancia_sin_mover_m"]["p90"] / 5) * 5
        z, prestadas[carta], fuera[carta] = por_comuna(
            simplificar(leer(CRUDO / archivo, anio, escenario)), comunas, LEJOS.get(carta, LEJOS_M))
        z["ha"] = z.area / 1e4
        z["orden"] = z.clase.map(list(CLASES).index)
        z = z.sort_values(["comuna", "orden"])
        for r, g in zip(z.itertuples(), set_precision(z.to_crs(4326).geometry.values, 1e-5)):
            if g.is_empty:
                continue
            baja, alta = CLASES[r.clase]
            feats.append({"type": "Feature", "geometry": mapping(make_valid(g)), "properties": {
                "comuna": r.comuna, "carta": carta, "edicion": edicion, "anio": str(anio), "tipo_hidrico": "tsunami",
                "profundidad": r.clase, "profundidad_min": baja, "profundidad_max": alta, "escenario": escenario,
                "escala_original": escala, "hectareas": round(r.ha, 1), "error_m": error,
                "fuente": f"SHOA, carta de inundación por tsunami de {carta}, {edicion} ({anio})", "url": URL}})
        log(f"  {carta}: {', '.join(f'{c} {h:.0f} ha' for c, h in z.groupby('comuna').ha.sum().items())}")
    meta = procedencia(
        fuente="Servicio Hidrográfico y Oceanográfico de la Armada de Chile (SHOA), Cartas de Inundación por Tsunami (CITSU)",
        url=URL, capa_evidencia="C_modelado",
        metodo="Modelo numérico del SHOA para un terremoto extremo por carta. Aquí sólo se leyó el KMZ oficial, se partió por comuna y se "
               f"simplificó el borde con {SIMPLIFICAR_M} m de tolerancia. Las manchas sueltas de menos de {ISLOTE_M2} m2 no se publican. Las cartas no se mezclan entre sí.",
        incertidumbre="No es agua observada ni una norma. La carta avisa que un tsunami real puede inundar distinto, y que no sirve para medir distancias. "
                      "La fuente no declara el error del borde ni el nivel de marea que usó. Lo que se midió aquí es la posición de la orilla: `error_m` es la distancia "
                      "entre la costa de la carta y la de OpenStreetMap en 9 de cada 10 puntos comparables, e incluye lo que la playa cambió entre "
                      "ambas. El borde de tierra adentro, que es el que importa para un terreno, no se pudo comprobar. "
                      "En las playas la carta parte más arriba que el mar: la franja de arena entre ambos no está pintada, y eso no la hace segura. "
                      "Donde la carta se corta en línea recta termina su marco: más allá no hay dato, y puede inundarse igual.",
        escala_original="Una por carta: ver `escala_original` en cada zona",
        fecha_dato="Año de cada carta: " + ", ".join(f"{c[1]} {c[3]}" for c in CARTAS[REGION]))
    meta["licencia"] = ("Derechos reservados del SHOA. Las cartas prohíben reproducirlas, distribuirlas o publicarlas, completas o en parte, "
                        "sin su autorización previa y por escrito (Ley 17.336)")
    meta["error_m_por_carta"] = errores
    meta["fuera_del_limite_comunal_asignado_a_la_mas_cercana_ha"] = {c: round(v, 1) for c, v in prestadas.items()}
    meta["fuera_de_la_region_no_publicado_ha"] = {c: round(v, 1) for c, v in fuera.items()}
    # Las cartas se tocan borde con borde: donde sigue la vecina no termina el dato.
    manchas = {c[1]: leer(CRUDO / c[0], c[3], c[4]).union_all() for c in CARTAS[REGION]}
    zona = comunas.union_all().buffer(LEJOS_M if REGION == "biobio" else 400)
    meta["donde_termina_la_carta"] = [
        {"carta": c[1], **corte} for c in CARTAS[REGION]
        for corte in donde_se_corta(CRUDO / c[0], [m for k, m in manchas.items() if k != c[1]], zona)]
    for x in meta["donde_termina_la_carta"]:
        log(f"  se corta: {x['carta']}, {x['lado']} en {x['valor']}")
    escribir_geojson(feats, WEB_DATA / "tsunami-shoa.geojson", meta)
    if "--imagenes" in sys.argv:
        imagenes(comunas, Path(sys.argv[sys.argv.index("--imagenes") + 1]))


def donde_se_corta(kmz: Path, vecinas: list, zona) -> list[dict]:
    """Los lados donde la mancha termina en línea recta, porque ahí termina la carta.

    Un lado cuenta si la mancha original corre pegada al borde de su propio recuadro por al menos
    CORTE_M. No se inventa el resto del marco: donde la mancha no lo toca no se sabe dónde va.
    Donde sigue otra carta no hay corte que avisar. `vecinas`: las otras manchas, en metros."""
    import geopandas as gpd
    import numpy as np
    import shapely
    with zipfile.ZipFile(kmz) as z:
        t = z.read("doc.kml").decode("utf-8")
    aros = [np.array([list(map(float, c.split(",")[:2])) for c in x.split()])
            for x in re.findall(r"<coordinates>(.*?)</coordinates>", t, re.S)]
    aros = [a for a in aros if len(a) > 3]
    o, s = np.min([a.min(0) for a in aros], axis=0)
    e, n = np.max([a.max(0) for a in aros], axis=0)
    tramos = np.vstack([np.hstack([a[:-1], a[1:]]) for a in aros])
    cortes = []
    for lado, eje, valor in (("oeste", 0, o), ("sur", 1, s), ("este", 0, e), ("norte", 1, n)):
        pegado = (abs(tramos[:, eje] - valor) < 3e-5) & (abs(tramos[:, eje + 2] - valor) < 3e-5)
        if not pegado.any():
            continue
        g = gpd.GeoSeries(list(shapely.linestrings(tramos[pegado].reshape(-1, 2, 2))), crs=4326).to_crs(EPSG)
        linea = shapely.union_all(g.values)
        if linea.length < CORTE_M:
            continue
        for v in vecinas:
            cerca = shapely.clip_by_rect(v, *(np.array(linea.bounds) + [-60, -60, 60, 60])) if not linea.is_empty else v
            linea = linea.difference(cerca.buffer(30))      # sólo el pedazo vecino: entera demora minutos
        linea = linea.intersection(zona)
        if linea.length < CORTE_M:
            continue
        h = gpd.GeoSeries([linea], crs=EPSG).to_crs(4326).iloc[0]
        partes = shapely.get_parts(shapely.line_merge(h) if h.geom_type != "LineString" else h)
        cortes.append({"lado": lado, "valor": round(float(valor), 5),
                       "lineas": [[[round(x, 5), round(y, 5)] for x, y in q.coords] for q in partes if q.geom_type == "LineString"]})
    return cortes


def imagenes(comunas, sal: Path) -> None:
    """Control visual: la capa ya escrita, sobre la costa y las calles del fondo de mapa propio."""
    import geopandas as gpd
    import matplotlib
    import pyogrio
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z = gpd.read_file(WEB_DATA / "tsunami-shoa.geojson").to_crs(EPSG)
    detalle = next((WEB_DATA / "fondo").glob("detalle-*.pmtiles"))
    colores = dict(zip(CLASES, ("#fdd49e", "#fdae6b", "#f16913", "#cb181d", "#67000d")))
    sal.mkdir(parents=True, exist_ok=True)
    for carta, g in z.groupby("carta"):
        o, s, e, n = g.total_bounds + [-300, -300, 300, 300]
        caja = tuple(gpd.GeoSeries.from_xy([o, e], [s, n], crs=EPSG).to_crs(3857).total_bounds)
        f, a = plt.subplots(figsize=(13, min(max(13 * (n - s) / (e - o), 6), 18)))
        for capa, tipo, estilo in (("water", "Polygon", {"color": "#9cc9e8"}), ("roads", "Line", {"color": "#555", "lw": .5})):
            v = pyogrio.read_dataframe(detalle, layer=capa, bbox=caja, columns=["kind"]).to_crs(EPSG)
            v[v.geom_type.str.contains(tipo)].plot(ax=a, **estilo)
        for clase, h in g.groupby("profundidad"):
            h.plot(ax=a, color=colores[clase], alpha=.6)
        comunas.boundary.plot(ax=a, color="black", lw=.8, ls="--")
        a.set(xlim=(o, e), ylim=(s, n), title=f"{carta}: {g.hectareas.sum():.0f} ha")
        a.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, alpha=.6, label=k) for k, c in colores.items()])
        f.savefig(sal / f"{slug(carta.replace(',', ''))}.png", dpi=80, bbox_inches="tight")
        plt.close(f)


if __name__ == "__main__":
    main()
