"""Cartas de tsunami del SHOA: que estén en su lugar, sean fieles a la carta y digan lo que son."""
import importlib.util
import json
import re
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
import shapely
from shapely.affinity import translate

RAIZ = Path(__file__).resolve().parent.parent


def cargar(nombre, ruta):
    s = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


I = cargar("shoa_corrimiento", "tools/auditoria/shoa_corrimiento.py")
M = I.M
REGIONES = ("biobio", "nuble", "araucania")
RUTA = {r: RAIZ / f"web/data/{r}/tsunami-shoa.geojson" for r in REGIONES}
TEXTO = {r: p.read_text(encoding="utf-8") for r, p in RUTA.items()}
FC = {r: json.loads(t) for r, t in TEXTO.items()}
Z = {r: gpd.read_file(p).to_crs(M.EPSG) for r, p in RUTA.items()}


@pytest.mark.parametrize("region", REGIONES)
def test_pesa_poco_y_no_presume_precision(region):
    assert RUTA[region].stat().st_size < 1_500_000
    assert not re.search(r"\d\.\d{6,}", TEXTO[region].split('"features"')[1])


@pytest.mark.parametrize("region", REGIONES)
def test_dice_lo_que_es(region):
    p = FC[region]["procedencia"]
    assert p["capa_evidencia"] == "C_modelado"
    assert "Derechos reservados del SHOA" in p["licencia"] and "17.336" in p["licencia"]
    assert "más allá no hay dato" in p["incertidumbre"]
    cartas = {c[1]: c for c in M.CARTAS[region]}
    assert {f["properties"]["carta"] for f in FC[region]["features"]} == set(cartas)
    for f in FC[region]["features"]:
        q = f["properties"]
        _, carta, edicion, anio, escenario, escala = cartas[q["carta"]]
        assert (q["edicion"], q["anio"], q["escenario"], q["escala_original"]) == (edicion, str(anio), escenario, escala)
        assert (q["profundidad_min"], q["profundidad_max"]) == M.CLASES[q["profundidad"]]
        assert q["url"] == "https://www.shoa.cl/php/citsu.php" and carta in q["fuente"]
        assert q["error_m"] >= json.loads(M.CORRIMIENTO.read_text(encoding="utf-8"))[carta]["distancia_sin_mover_m"]["p90"]


def test_las_comunas_son_las_de_cada_carta():
    con = {r: {(c, k) for c, k in zip(z.carta, z.comuna)} for r, z in Z.items()}
    assert {("Lota", "Lota"), ("Tirúa", "Tirúa"), ("Lebu", "Lebu"), ("Dichato", "Tomé"), ("Coronel", "Coronel"),
            ("Bahías de Concepción y San Vicente", "Talcahuano"), ("San Pedro de la Paz", "Hualpén")} <= con["biobio"]
    assert {k for _, k in con["nuble"]} == {"Cobquecura", "Coelemu", "Trehuaco"}
    # Mehuín es de Los Ríos: no puede aparecer como si fuera de Toltén.
    assert con["araucania"] == {("Puerto Saavedra", "Saavedra"), ("Puerto Saavedra", "Carahue"), ("Queule y Mehuín", "Toltén")}
    tolten = gpd.read_file(RAIZ / "web/data/araucania/territorio/comunas.geojson").to_crs(M.EPSG).set_index("comuna").geometry["Toltén"]
    assert Z["araucania"].query("comuna == 'Toltén'").union_all().difference(tolten.buffer(105)).area < 1


@pytest.mark.parametrize("region", REGIONES)
def test_un_punto_tiene_una_sola_profundidad(region):
    z = Z[region]
    assert z.is_valid.all()
    assert z.area.sum() - z.union_all().area < 5000       # m2: sólo lo que mueve el redondeo


@pytest.mark.parametrize("region,carta", [("biobio", "Lota"), ("biobio", "Dichato"),
                                          ("biobio", "Bahías de Concepción y San Vicente")])
def test_la_orilla_calza_con_openstreetmap_y_corrida_no(region, carta):
    mancha = Z[region].query("carta == @carta").buffer(.8).union_all()
    suelo = I.tierra(region, mancha.bounds)
    costa = shapely.boundary(suelo)

    def p50(m):
        p, _ = I.orilla(m, suelo)
        d = shapely.distance(shapely.points(p), costa)
        return np.median(d[d < 250])
    bien = p50(mancha)
    assert bien < 15
    assert p50(translate(mancha, 120, 0)) > 2 * bien
    assert p50(translate(mancha, 190, 375)) > 2 * bien      # PSAD56 leído como WGS 84


# Queule va aparte: su carta sigue en Los Ríos y ese pedazo no se publica.
@pytest.mark.parametrize("region,carta", [(r, c[1]) for r, cs in M.CARTAS.items() for c in cs if "Queule" not in c[1]])
def test_el_borde_no_se_mueve_mas_de_5_m(region, carta):
    archivo, _, _, anio, escenario, _ = next(c for c in M.CARTAS[region] if c[1] == carta)
    if not (M.CRUDO / archivo).exists():
        pytest.skip("sin data/raw")
    antes = M.leer(M.CRUDO / archivo, anio, escenario).set_index("clase").geometry
    despues = Z[region].query("carta == @carta").dissolve("profundidad").geometry
    for clase in despues.index:
        a, d = antes[clase], despues[clase]
        assert d.difference(a.buffer(5)).area < 1
        # Por pedazo, no en suma: las rocas sueltas que no se publican dejan migajas de menos de 1 m2.
        assert shapely.area(shapely.get_parts(a.buffer(-5).difference(d.buffer(.8)))).max(initial=0) < 1
        assert abs(d.area / a.area - 1) < .03
    # Una clase que falta tiene que ser casi nada, y no un olvido.
    assert sum(antes[c].area for c in antes.index.difference(despues.index)) < 1000


def kmz(ruta, titulo="Carta 2023", ficha="según Riquelme &amp; Mocanu (2013)", clase="0 a 1 m"):
    aro = "-73,-37,0 -73.01,-37,0 -73.01,-37.01,0 -73,-37,0"
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("doc.kml", f"<kml><name>{titulo}</name><Placemark><name>Profundidad de la inundación: {clase}</name>"
                              f"<description>{ficha}</description><Polygon><outerBoundaryIs><LinearRing><coordinates>{aro}"
                              "</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></kml>")
    return ruta


def test_se_cae_si_el_kmz_no_es_el_esperado(tmp_path):
    assert len(M.leer(kmz(tmp_path / "a.kmz"), 2023, M.PROBABLE)) == 1
    for malo, anio, esc in (({"titulo": "Carta 2013"}, 2023, M.PROBABLE), ({}, 2023, M.DE_1960), ({}, 2023, M.DE_1835),
                            ({"clase": "3 a 9 m"}, 2023, M.PROBABLE)):
        with pytest.raises(SystemExit):
            M.leer(kmz(tmp_path / "b.kmz", **malo), anio, esc)


def test_simplificar_no_deja_rendijas_y_conserva_los_huecos():
    y = np.arange(0, 401, 10)
    diente = list(zip(200 + 2 * (y // 10 % 2), y))          # borde común en zigzag de 2 m
    hueco = shapely.box(50, 50, 100, 100)
    a = shapely.Polygon([(0, 0), *diente, (0, 400)]).difference(hueco)
    b = shapely.Polygon([(400, 0), *diente, (400, 400)])
    roca = shapely.box(900, 900, 905, 905)                  # 25 m2, suelta en el mar
    g = gpd.GeoDataFrame({"clase": ["0 a 1 m", "1 a 2 m"]}, geometry=[a.union(roca), b], crs=M.EPSG)
    s = M.simplificar(g).set_index("clase").geometry
    assert s["0 a 1 m"].intersection(s["1 a 2 m"]).area == 0
    assert s.union_all().symmetric_difference(shapely.box(0, 0, 400, 400).difference(hueco)).area < 1
    assert s.count_coordinates().sum() < g.count_coordinates().sum() / 2


def test_la_capa_entra_a_lo_que_el_visor_guarda():
    assert "tsunami-shoa.geojson" in cargar("m30", "scripts/30_regiones.py").GUARDAR


def test_avisa_donde_se_corta_cada_carta():
    """El fin del dibujo se leía como el fin del peligro. Hualpén: 4 km de corte recto al norte."""
    cortes = {r: {(x["carta"], x["lado"]): x for x in FC[r]["procedencia"]["donde_termina_la_carta"]} for r in REGIONES}
    assert ("San Pedro de la Paz", "norte") in cortes["biobio"]
    assert ("Puerto Saavedra", "norte") in cortes["araucania"]
    # Coronel y San Pedro se tocan: ahí sigue el dato y no se avisa un corte.
    assert ("San Pedro de la Paz", "sur") not in cortes["biobio"] and ("Coronel", "norte") not in cortes["biobio"]
    for r in REGIONES:
        for (carta, _), x in cortes[r].items():
            borde = Z[r].query("carta == @carta").union_all().boundary
            lineas = gpd.GeoSeries([shapely.LineString(q) for q in x["lineas"]], crs=4326).to_crs(M.EPSG)
            assert lineas.length.sum() >= 95
            assert shapely.hausdorff_distance(lineas.union_all(), lineas.union_all().intersection(borde.buffer(10))) < 10


@pytest.mark.parametrize("region", REGIONES)
def test_el_agua_no_se_come_la_orilla(region):
    """Ningún registro de SENAPRED ni localidad con gente puede caer en «el mar»."""
    agua = gpd.read_file(RAIZ / f"web/data/{region}/territorio/agua.geojson")
    mar = agua[agua.tipo == "mar"].union_all()
    puntos = gpd.read_file(RAIZ / f"web/data/{region}/puntos-criticos-inundacion.geojson")
    assert puntos.within(mar).sum() == 0
    assert (RAIZ / f"web/data/{region}/territorio/agua.geojson").stat().st_size < 600_000
