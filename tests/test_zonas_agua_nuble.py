"""Las zonas de agua de los planes propuestos de Quillón y Quirihue (Ñuble).

Dos cosas que la grilla de la hoja no dice y casi pasan: en Quillón seis de los ocho rótulos
de este están corridos un kilómetro, y en Quirihue la hoja entera está unos 30 m al norte de
las calles aunque su grilla ajusta a menos de 0,2 m.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest
import yaml
from pyproj import Transformer
from shapely.affinity import translate
from shapely.geometry import Point, mapping, shape

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tests"))
from test_zonas_agua_planos import problemas  # noqa: E402

RUTA = RAIZ / "web" / "data" / "nuble" / "propuestas" / "zonas-agua.geojson"
FC = json.loads(RUTA.read_text(encoding="utf-8"))
CFG = yaml.safe_load((RAIZ / "config" / "zonas_agua_planos_nuble.yaml").read_text(encoding="utf-8"))


def de(comuna, **k):
    return [f for f in FC["features"] if f["properties"]["comuna"] == comuna
            and all(f["properties"][c] == v for c, v in k.items())]


def test_toda_zona_dice_que_es_su_error_y_que_no_rige():
    assert {f["properties"]["comuna"] for f in FC["features"]} == {"Quillón", "Quirihue", "Pinto"}
    assert problemas(FC) == []
    malo = copy.deepcopy(FC)
    malo["features"][0]["properties"]["situacion"] = "vigente"
    assert problemas(malo)


def test_desborde_anegamiento_y_proteccion_van_separados():
    que = {(p["comuna"], p["clase"], p["fenomeno"]) for p in (f["properties"] for f in FC["features"])}
    assert que == {("Quillón", "riesgo", "inundación"), ("Quillón", "riesgo", "anegamiento"),
                   ("Quillón", "proteccion", "humedal"), ("Quirihue", "riesgo", "inundación"),
                   ("Quirihue", "riesgo", "anegamiento"), ("Quirihue", "proteccion", "protección de cauce"),
                   ("Pinto", "riesgo", "inundación")}
    # La faja de protección no repite el suelo que ya es riesgo: así las dibuja el plano.
    riesgo = [shape(f["geometry"]).buffer(0) for f in de("Quirihue", clase="riesgo", fenomeno="inundación")]
    for f in de("Quirihue", clase="proteccion"):
        g = shape(f["geometry"]).buffer(0)
        assert sum(g.intersection(r).area for r in riesgo) < .05 * g.area


def test_la_trama_de_anegamiento_no_deja_hoyos_falsos():
    """Un punto dentro de la mancha donde no cayó ningún trazo tiene que decir que está dentro."""
    manchas = de("Quirihue", fenomeno="anegamiento")
    assert manchas and not any(f["geometry"]["type"] != "Polygon" or len(f["geometry"]["coordinates"]) > 1 for f in manchas)


def test_el_corrimiento_de_quirihue_esta_descontado_y_escrito():
    assert {f["properties"]["corregido_m"] for f in de("Quillón")} == {None}
    c = {f["properties"]["corregido_m"] for f in de("Quirihue")}
    assert len(c) == 1 and 25 < c.pop() < 36
    assert all(f["properties"]["comprobado_con_calles"] for f in FC["features"])


# Vértice 16 del límite urbano que trae la ordenanza de Quillón (artículo del límite urbano,
# E 729600,36 N 5926905,30): en el plano es la esquina de la zona de desborde del Itata.
VERTICE_16 = (729600.36, 5926905.30)


def distancia_al_vertice(fs, este=0.0):
    a = Transformer.from_crs(4326, 32718, always_xy=True)
    from shapely.ops import transform
    p = Point(VERTICE_16[0] + este, VERTICE_16[1])
    return min(transform(a.transform, shape(f["geometry"])).distance(p) for f in fs)


def test_quillon_calza_con_la_ordenanza_y_no_con_los_rotulos_malos():
    fs = de("Quillón", fenomeno="inundación")
    assert distancia_al_vertice(fs) < 3
    assert distancia_al_vertice(fs, este=-1000) > 100    # donde lo dejaría la mayoría de los rótulos


def modulo_auditoria(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["auditoria_datos.py"])
    s = importlib.util.spec_from_file_location("aud", RAIZ / "tests" / "auditoria_datos.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


@pytest.mark.parametrize("region", ["araucania", "nuble"])
def test_la_auditoria_ve_una_zona_repetida(region, monkeypatch):
    aud = modulo_auditoria(monkeypatch)
    fs = json.loads((RAIZ / "web" / "data" / region / "propuestas" / "zonas-agua.geojson")
                    .read_text(encoding="utf-8"))["features"]
    assert aud.zonas_repetidas(fs) == []
    grande = max(fs, key=lambda f: f["properties"]["hectareas"])
    igual = copy.deepcopy(grande)
    corrida = copy.deepcopy(grande)          # la misma zona unos 10 m al lado y con menos vértices
    corrida["geometry"] = mapping(translate(shape(grande["geometry"]).simplify(2e-5).buffer(0), 1e-4, 0))
    for copia in (igual, corrida):
        assert len(aud.zonas_repetidas(fs + [copia])) == 1


def test_ninguna_escala_de_la_configuracion_se_lee_como_numero():
    """«1:2.000» sin comillas es 62.0 en YAML. Se publicó así en Galvarino."""
    def numeros(o, ruta=""):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from ([f"{ruta}.{k}"] if "escala" in str(k).lower() and isinstance(v, (int, float))
                            else numeros(v, f"{ruta}.{k}"))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                yield from numeros(v, f"{ruta}[{i}]")
    assert list(numeros(yaml.safe_load("a: {escala_original: 1:2.000}")))      # control
    for f in (RAIZ / "config").rglob("*.yaml"):
        assert not list(numeros(yaml.safe_load(f.read_text(encoding="utf-8")))), f.name
    lam = json.loads((RAIZ / "web/data/araucania/laminas/vectorizadas.geojson").read_text(encoding="utf-8"))
    assert {f["properties"]["escala_original"] for f in lam["features"]
            if f["properties"]["comuna"] == "GALVARINO"} == {"1:2.000"}
