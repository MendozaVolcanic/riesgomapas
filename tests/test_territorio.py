"""El límite comunal y las localidades que ubican a quien consulta.

Qué mide: que el archivo publicado ponga cada punto crítico en la comuna que
declara SENAPRED, que es una fuente distinta del INE. Cómo sabría que se equivoca:
`test_control_*` corre el mismo comparador con las comunas cambiadas y exige que
el acierto se desplome.
"""
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path

from shapely.geometry import Point, shape

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
TERR = RAIZ / "web" / "data" / "araucania" / "territorio"


def _json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _k(t):
    return re.sub("[^a-z]", "", unicodedata.normalize("NFD", t).lower())


def _script():
    spec = importlib.util.spec_from_file_location("t24", RAIZ / "scripts/24_territorio.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def acierto(comunas):
    """Fracción de puntos de SENAPRED que caen en la comuna que declaran."""
    pts = _json(RAIZ / "web/data/araucania/puntos-criticos-inundacion.geojson")["features"]
    ok = 0
    for f in pts:
        p = Point(f["geometry"]["coordinates"])
        ok += any(g.contains(p) and _k(n) == _k(f["properties"]["comuna"]) for n, g in comunas)
    return ok / len(pts)


def _comunas():
    return [(f["properties"]["comuna"], shape(f["geometry"]))
            for f in _json(TERR / "comunas.geojson")["features"]]


def test_las_32_comunas_calzan_con_el_inventario():
    inv = {_k(c["comuna"]) for c in _json(RAIZ / "web/data/araucania/estado-comunas.json")["comunas"]}
    assert {_k(n) for n, _ in _comunas()} == inv
    assert len(inv) == 32


def test_el_limite_coincide_con_la_comuna_que_declara_senapred():
    assert acierto(_comunas()) >= 0.98


def test_control_comunas_cambiadas_se_denuncian():
    c = _comunas()
    corridas = [(c[(i + 1) % len(c)][0], g) for i, (_n, g) in enumerate(c)]
    assert acierto(corridas) < 0.1


def test_no_se_publica_cuanta_gente_vive_en_cada_localidad():
    d = _json(TERR / "localidades.json")
    assert d["procedencia"]["capa_evidencia"] == "inventario"
    assert {tuple(sorted(x)) for x in d["localidades"]} == {("b", "c", "n")}


def test_agrupar_une_cajas_y_omite_lo_indeterminado():
    r = _script().agrupar_localidades([
        ("Temuco", "LABRANZA", (0, 0, 1, 1)), ("Temuco", "LABRANZA ", (2, -1, 3, 1)),
        ("Pucón", "INDETERMINADA", (0, 0, 1, 1)), ("Pucón", None, (0, 0, 1, 1))])
    assert r == [{"n": "Labranza", "c": "Temuco", "b": [0, -1, 3, 1]}]


def test_funciona_sin_senal():
    sw = (RAIZ / "web/sw.js").read_text(encoding="utf-8")
    armazon = sw[sw.index("const ARMAZON"):sw.index("];")]
    assert "data/araucania/territorio/comunas.geojson" in armazon
    assert "data/araucania/territorio/localidades.json" in armazon


def test_lo_que_se_escribe_no_viaja_solo():
    """Sólo buscar() consulta al geocodificador; las sugerencias salen del aparato."""
    js = (RAIZ / "web/app.js").read_text(encoding="utf-8")
    assert js.count("nominatim.openstreetmap.org/search") == 1
    assert len(re.findall(r"\bgeocodificar\(", js)) == 2      # definición y buscar()


def test_el_recuadro_del_visor_contiene_toda_la_region():
    """Con el este en -70,90 una franja de Lonquimay respondía «fuera del alcance»."""
    js = (RAIZ / "web/app.js").read_text(encoding="utf-8")
    caja = lambda k: [float(x) for x in re.search(k + r": \[([-\d., ]+)\]", js).group(1).split(",")]
    bbox, vista = caja("bbox"), caja("vista")
    for _n, g in _comunas():
        o, s, e, n = g.bounds
        assert bbox[0] <= o and bbox[1] <= s and e <= bbox[2] and n <= bbox[3]
    assert vista[0] < bbox[0] and vista[1] < bbox[1] and bbox[2] < vista[2] and bbox[3] < vista[3]
