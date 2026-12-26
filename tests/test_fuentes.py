"""La página de planes, fuentes y originales no afirma nada sin respaldo.

Qué mide: que las 32 comunas estén, que cada afirmación tenga su enlace, que no se
llame «detenido» a un trámite y que toda copia tenga su huella. Cómo sabría que se
equivoca: los `test_control_*` fabrican el defecto y exigen que el script lo bote.
"""
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
WEB = RAIZ / "web" / "data" / "araucania"


def _mod(n, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / n)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


M = _mod("26_fuentes_y_originales.py", "m26")
PLANES = yaml.safe_load((RAIZ / "config/planes.yaml").read_text(encoding="utf-8"))["planes"]
COMUNAS = {M.slug(c["comuna"]) for c in json.loads(
    (WEB / "estado-comunas.json").read_text(encoding="utf-8"))["comunas"]}


def test_planes_cubre_las_32_con_fuente():
    M.validar_planes(PLANES, COMUNAS)
    assert len(PLANES) == 32


@pytest.mark.parametrize("romper", [
    lambda p: p.pop(),
    lambda p: p[0]["vigente"].update(url=None),
    lambda p: p[1]["tramite"].update(texto="El proceso está detenido."),
])
def test_control_un_plan_mal_declarado_bota_el_script(romper):
    malo = copy.deepcopy(PLANES)
    romper(malo)
    with pytest.raises(SystemExit):
        M.validar_planes(malo, COMUNAS)


def test_control_detecta_datos_personales():
    assert M.datos_personales("Juan Pérez, RUT 12.345.678-5")
    assert M.datos_personales("escribir a vecino@gmail.com")
    assert not M.datos_personales("N 5.773.074, Resolución 62 de 2025, contacto@munilumaco.cl")


def test_lo_publicado_sale_de_la_configuracion():
    f = json.loads((WEB / "fuentes.json").read_text(encoding="utf-8"))
    assert f["planes"] == PLANES
    assert all(x["url"].startswith("http") for x in f["fuentes"] + f["documentos"])


def test_cada_original_trae_su_huella():
    o = json.loads((WEB / "originales.json").read_text(encoding="utf-8"))["originales"]
    assert len(o) > 90
    for x in o.values():
        assert re.fullmatch(r"[0-9a-f]{64}", x["sha256"]) and x["sha256"][:8] in x["nombre"]
        assert x["copia"] is None or x["copia"].endswith(x["nombre"])


REVISION = yaml.safe_load((RAIZ / "config/originales_revision.yaml").read_text(encoding="utf-8"))


def test_solo_se_copia_lo_que_alguien_miro():
    o = json.loads((WEB / "originales.json").read_text(encoding="utf-8"))["originales"]
    assert not set(REVISION["retenidos"]) & set(REVISION["aptos"])
    for archivo, x in o.items():
        if x["copia"]:
            assert M.se_puede_copiar(archivo, x["sha256"], REVISION)


def test_control_no_se_copia_lo_retenido_ni_lo_nuevo_ni_otra_version():
    archivo, sha = next(iter(REVISION["aptos"].items()))
    assert M.se_puede_copiar(archivo, sha + "0" * 56, REVISION)
    assert not M.se_puede_copiar(archivo, "0" * 64, REVISION)
    assert not M.se_puede_copiar("recien-bajado.pdf", sha, REVISION)
    malo = {"retenidos": {archivo: "lista de asistencia"}, "aptos": REVISION["aptos"]}
    assert not M.se_puede_copiar(archivo, sha + "0" * 56, malo)


def test_lumaco_dice_en_que_estado_esta_su_plan():
    fs = [f["properties"] for f in json.loads((WEB / "areas-riesgo-inundacion.geojson").read_text(
        encoding="utf-8"))["features"] if f["properties"]["comuna"] == "Lumaco"]
    assert {p["tipo_hidrico"] for p in fs} == {"fluvial", "napa_freatica"}
    assert all("Diario Oficial" in p["estado_plan"] for p in fs)


def test_lumaco_no_se_duplica_ni_se_pierde():
    m = _mod("25_areas_plan_lumaco.py", "m25")
    otra = {"properties": {"origen_capa": "GeoIDE"}}
    mia = {"properties": {"origen_capa": m.ORIGEN}}
    assert m.combinar([otra, mia], [mia]) == [otra, mia]
    assert "areas_riesgo_lumaco.geojson" in (RAIZ / "scripts/06_areas_riesgo_prc.py").read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        m.propiedades("AR - 9", "Lumaco")


def test_funciona_sin_senal():
    from test_regiones import archivos_guardados
    assert {"data/araucania/fuentes.json", "data/araucania/originales.json"} <= archivos_guardados("araucania")
