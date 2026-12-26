"""Planos escaneados: que caigan donde deben. El control los lee con el datum equivocado."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("m28", RAIZ / "scripts/28_planos_escaneados.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
PLANOS = yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]
CON_GRILLA = [p for p in PLANOS if "grilla" in p]
SIN_GRILLA = [p for p in PLANOS if "cruces" in p]


@pytest.mark.parametrize("p", CON_GRILLA, ids=lambda p: p["id"])
def test_la_grilla_calza(p):
    X, _, e = M.ajustar(p["grilla"])
    # Un plano 1:30.000 tiene píxeles de 5,5 m: ahí se exige píxel y medio.
    assert e < max(5, 1.5 * np.sqrt(abs(np.linalg.det(X[1:]))))


@pytest.mark.parametrize("p", CON_GRILLA, ids=lambda p: p["id"])
def test_control_un_rotulo_mal_leido_se_nota(p):
    malo = [list(x) for x in p["grilla"]]
    malo[1][3] += 500
    assert M.ajustar(malo)[2] > 50


@pytest.mark.parametrize("p", SIN_GRILLA, ids=lambda p: p["id"])
def test_control_un_cruce_mal_leido_agranda_el_error(p):
    malo = {**p, "cruces": [list(x) for x in p["cruces"]]}
    malo["cruces"][1][2] += 0.003          # unos 260 m al este
    assert M.ubicar(p)[3] < M.MAXIMO_M < M.ubicar(malo)[3]


def test_trovolhue_calza_con_lo_que_ya_publica_el_minvu():
    """Comprobación independiente del método: el dato oficial no participó en el ajuste."""
    import shapely
    def lee(ruta, filtro):
        fs = json.loads((RAIZ / ruta).read_text(encoding="utf-8"))["features"]
        return shapely.unary_union([shapely.make_valid(shape(f["geometry"])) for f in fs if filtro(f["properties"])])
    nuestro = lee("data/processed/araucania/planos_escaneados/trovolhue-pr2-1987.geojson", lambda p: True)
    oficial = lee("web/data/araucania/areas-riesgo-inundacion.geojson", lambda p: p["comuna"] == "Carahue" and p["zona"] in ("ZR1a", "ZR-1b"))
    assert nuestro.intersection(oficial).area / nuestro.area > 0.9


def test_control_leerlo_como_wgs84_lo_corre_cientos_de_metros():
    p = next(p for p in PLANOS if "control_px" in p)
    X, o, _ = M.ajustar(p["grilla"])
    assert np.hypot(*M.corrimiento(p, X, o)[0]) < 40
    assert np.hypot(*M.corrimiento(p, X, o, 32718)[0]) > 300


@pytest.mark.parametrize("p", [p for p in PLANOS if "contornos" not in p], ids=lambda p: p["id"])
def test_cae_en_su_comuna(p):
    ruta = RAIZ / "data/processed/araucania/planos_escaneados" / f"{p['id']}.geojson"
    com = {f["properties"]["comuna"]: shape(f["geometry"]) for f in json.loads(
        (RAIZ / "web/data/araucania/territorio/comunas.geojson").read_text(encoding="utf-8"))["features"]}
    for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]:
        assert com[p["comuna"]].contains(shape(f["geometry"]))
        assert f["properties"]["error_ubicacion_m"] < M.MAXIMO_M


# --------------------------------------------- Chillán: contornos del estudio de riesgos
PRICH = next(p for p in PLANOS if p["id"] == "chillan-prich-r-2023")


def _nuble(rel):
    return json.loads((RAIZ / rel).read_text(encoding="utf-8"))["features"]


def test_prich_sale_al_visor_por_fenomeno_y_con_todo_declarado():
    fs = [f["properties"] for f in _nuble("web/data/nuble/laminas/vectorizadas.geojson")]
    assert {(q["origen_lamina"], q["clase"], q["tipo_hidrico"]) for q in fs} == {
        ("chillan-prich-r-2023-ard", "ARD", "fluvial"), ("chillan-prich-r-2023-ara", "ARA", "anegamiento")}
    for q in fs:
        assert q["incertidumbre_borde_m"] >= PRICH["borde_m"]
        assert "Resolución 174" in q["efecto_legal"] and q["instrumento"] == "plan regulador intercomunal"
        assert q["anio"] == "2023" and q["metodo_original"] and q["escala_original"] == "1:30.000"
        assert q["estado_tramite"] == "derivado"
    # La capa normativa sigue siendo sólo la que publica el MINVU.
    assert not any("PRICH" in json.dumps(f["properties"]) for f in _nuble("web/data/nuble/areas-riesgo-inundacion.geojson"))


def test_prich_lo_que_sale_de_las_dos_comunas_va_avisado():
    import shapely
    com = {f["properties"]["comuna"]: shapely.make_valid(shape(f["geometry"]))
           for f in _nuble("web/data/nuble/territorio/comunas.geojson")}
    dos = shapely.union_all([com[c] for c in PRICH["comunas"]])
    avisados = 0
    for f in _nuble("web/data/nuble/laminas/vectorizadas.geojson"):
        g, aviso = shapely.make_valid(shape(f["geometry"])), "fuera de las dos comunas" in f["properties"]["efecto_legal"]
        avisados += aviso
        dentro = g.intersection(dos).area / g.area
        # Sin aviso sólo puede sobrar menos de una hectárea por borde: es diferencia de dibujo.
        sobra = f["properties"]["hectareas"] * (1 - dentro)
        assert dentro < .1 if aviso else dentro > .9 or sobra < 1, (f["properties"]["clase"], dentro, sobra)
    assert avisados


def test_prich_no_trae_la_leyenda():
    """La muestra de la leyenda tiene el mismo color y achurado, y mediría 324 ha en el mapa."""
    sur = min(y for f in _nuble("web/data/nuble/laminas/vectorizadas.geojson")
              for y in np.array(f["geometry"]["coordinates"][0])[:, 1])
    assert sur > -36.80


@pytest.mark.skipif(not (M.DATA_RAW / PRICH["figuras"]["carpeta"]).exists(), reason="sin data/raw")
def test_control_sin_el_filtro_la_leyenda_entra():
    z = PRICH["contornos"][1]
    con, sin = (M.contornos_del_pdf({**PRICH["figuras"], **z["figura"], "sur_minimo": s})
                for s in (PRICH["figuras"]["sur_minimo"], 0))
    nuevas = [g for g in sin if g.representative_point().y < 5926000]
    assert len(sin) == len(con) + len(nuevas) and max(g.area for g in nuevas) > 3e6


def test_un_trozo_fuera_de_la_comuna_se_marca_y_uno_chico_no():
    from shapely.geometry import box
    com = {"A": box(0, 0, 1000, 1000), "B": box(1000, 0, 2000, 1000)}
    out = M.por_comuna(box(900, 900, 1100, 1200), com)
    assert sorted((c, d) for c, d, _ in out if d) == [("A", True), ("B", True)]
    assert [round(g.area) for _, d, g in out if not d] == [40000]
    assert all(d for _, d, _ in M.por_comuna(box(900, 900, 950, 1001), com))
