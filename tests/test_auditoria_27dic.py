"""Lo que encontró la auditoría del 27-dic-2026: el visor real en Node, sobre los lugares donde engañaba."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
JS = """
const { cargar } = require(process.argv[1]);
(async () => {
  const h = await cargar(process.argv[2]);
  const out = [];
  for (const [lon, lat] of JSON.parse(process.argv[3])) {
    const r = h.evaluar(lon, lat);
    h.ctx.__r = r; h.ctx.__ll = [lon, lat];
    h.run('globalThis.__c = comunaDe(__r, ...__ll); estado.ultimo = { res: __r, etiqueta: "x", lon: __ll[0], lat: __ll[1], comuna: __c }');
    const o = JSON.parse(h.run(`JSON.stringify({ nivel: __r.nivel, decide: __r.decide, titulo: __r.titulo, palabra: palabraNivel(__r),
      cerca: __r.cerca.map((c) => c.d), porque: textoPlano(porQue(__r)), filas: filasFuentes(__r, __c),
      pasos: pasos(__r, __c).map(textoPlano), texto: textoFicha() })`));
    o.detalle = h.renderDetalle(r, lon, lat).detalle.replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ');
    out.push(o);
  }
  console.log(JSON.stringify(out));
})();
"""


def consultar(region: str, *puntos):
    r = subprocess.run(["node", "-e", JS, str(RAIZ / "tools/auditoria/fA_harness_evaluar.js"), region, json.dumps(puntos)],
                       capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert r.returncode == 0, r.stderr[-800:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for o in out:
        assert not any(x in json.dumps(o, ensure_ascii=False).replace("null,", "").replace(": null", "") for x in ("undefined", "NaN"))
    return out


def fila(o, fuente):
    return next(f for f in o["filas"] if f["fuente"] == fuente)


def punto_en(region: str, archivo: str, cond):
    from shapely.geometry import shape
    d = json.loads((RAIZ / "web/data" / region / archivo).read_text(encoding="utf-8"))
    p = next(shape(f["geometry"]).representative_point() for f in d["features"] if cond(f["properties"]))
    return [p.x, p.y]


def test_un_registro_lejano_no_tapa_lo_que_marca_otra_fuente():
    modelo, propuesta = consultar("araucania", [-72.641667, -38.970833], [-72.123004, -38.66287])
    assert modelo["decide"] == "modelo" and propuesta["decide"] == "propuesta"
    for o in (modelo, propuesta):
        assert o["palabra"].startswith("Hay un indicio") and "Ninguna de las fuentes" not in o["porque"]
        assert "El registro más cercano de un desborde está a" in o["porque"]


def test_los_registros_del_otro_lado_del_limite_se_miran():
    o, = consultar("biobio", [-72.425516, -37.804734])
    assert o["cerca"][0] < 60 and o["nivel"] == "alto" and "a menos de 1,5 km" not in o["porque"]


def test_no_se_dice_no_donde_no_se_miro():
    o, = consultar("biobio", [-73.0498, -36.8270])       # centro de Concepción
    assert fila(o, "Plan regulador")["marca"] == "nd" and fila(o, "Estudio de la DGA")["marca"] == "nd"
    assert "no podemos decir si este punto está dentro o fuera" in o["detalle"]


def test_la_franja_de_borde_llega_hasta_el_error_declarado():
    o, = consultar("nuble", [-72.306695, -36.614944])     # a 22 m de una lámina de ±24 m
    assert o["decide"] == "borde" and fila(o, "Plan regulador")["marca"] == "duda"


@pytest.mark.parametrize("region,comuna,zona", [("biobio", "Cañete", "ZR-1"), ("biobio", "Negrete", "ZR-1"),
                                               ("nuble", "Cobquecura", "ZRI"), ("nuble", "Coelemu", "S19")])
def test_donde_el_plan_no_deja_construir_se_dice(region, comuna, zona):
    o, = consultar(region, punto_en(region, "areas-riesgo-inundacion.geojson",
                                    lambda p: p["comuna"] == comuna and p["zona"] == zona))
    if o["decide"] == "normativa":
        assert "no deja construir" in o["porque"]
    assert "no deja construir" in o["detalle"] and "no deja construir" in " ".join(o["pasos"])
    assert "Área de riesgo no es prohibición" not in " ".join(o["pasos"])


def test_todas_las_zonas_que_prohiben_llevan_su_frase():
    n = 0
    for region in ("araucania", "nuble", "biobio"):
        d = json.loads((RAIZ / "web/data" / region / "areas-riesgo-inundacion.geojson").read_text(encoding="utf-8"))
        n += sum(bool(f["properties"].get("no_deja_construir")) for f in d["features"])
    assert n >= 36


def test_tome_dice_que_el_plan_la_llama_deslizamiento():
    o, = consultar("biobio", punto_en("biobio", "areas-riesgo-inundacion.geojson",
                                      lambda p: p["comuna"] == "Tomé" and p["zona"] == "ZRes 2"))
    if o["decide"] == "sin_amenaza":
        assert "deslizamiento en masa" in o["porque"] and "no está claro" in o["titulo"]
    assert "deslizamiento en masa" in o["detalle"]


def test_quirihue_dice_en_que_esta_su_plan_y_no_se_contradice():
    faja = punto_en("nuble", "propuestas/zonas-agua.geojson", lambda p: p["codigo"] == "AR3" and p["clase"] == "proteccion")
    o, = consultar("nuble", faja)
    assert "desfavorable" in o["detalle"] and "que no es un área de riesgo" not in o["porque"]


def test_estudio_del_andalien():
    dentro = punto_en("biobio", "estudio-andalien.geojson", lambda p: p["clase"] == "mancha" and p["comuna"] == "Concepción")
    o, palomares, centro = consultar("biobio", dentro, [-72.9945, -36.8172], [-73.0498, -36.8270])
    assert fila(o, "Estudio del río Andalién")["marca"] == "si" and "una vez cada 100 años" in o["texto"] + o["porque"]
    assert "No sabemos qué defensas se construyeron después" in o["detalle"]
    assert not any("Andalién" in f["fuente"] for f in centro["filas"])       # ahí no estudió: no dice nada


def test_estudio_del_andalien_declara_error_y_no_se_ofrece_para_bajar():
    d = json.loads((RAIZ / "web/data/biobio/estudio-andalien.geojson").read_text(encoding="utf-8"))
    med = json.loads((RAIZ / "tools/auditoria/andalien_corrimiento.json").read_text(encoding="utf-8"))
    sirven = [v["desvio_m"] for v in med["paneles"].values() if v["sirve"]]
    assert len(sirven) >= 5 and max(sirven) <= med["error_declarado_m"]
    assert all(f["properties"]["error_m"] == med["error_declarado_m"] for f in d["features"])
    assert d["procedencia"]["capa_evidencia"] == "C_modelado"
    assert not list((RAIZ / "web/descargas/biobio").glob("*andalien*"))


def test_pinto_dice_que_es_propuesta_y_de_donde_salio():
    d = json.loads((RAIZ / "web/data/nuble/propuestas/zonas-agua.geojson").read_text(encoding="utf-8"))
    z = [f["properties"] for f in d["features"] if f["properties"]["comuna"] == "Pinto"]
    assert z and all(p["error_m"] >= 7 and p["situacion"] == "propuesta, todavía no rige" for p in z)
    assert 30 < sum(p["hectareas"] for p in z) < 50 and len(d["features"]) - len(z) == 132
    o, = consultar("nuble", punto_en("nuble", "propuestas/zonas-agua.geojson",
                                     lambda p: p["comuna"] == "Pinto" and p["hectareas"] > 10))
    assert o["propuesta"] if "propuesta" in o else "plan regulador propuesto de Pinto" in o["porque"]
    assert "lámina de su estudio de riesgos" in o["detalle"]


def test_crecida_del_itata():
    """Junio de 2015, recalculada por el MOP: es un cálculo de algo que ocurrió, y no de «100 años»."""
    d = json.loads((RAIZ / "web/data/nuble/estudio-itata.geojson").read_text(encoding="utf-8"))
    p = d["procedencia"]
    assert p["capa_evidencia"] == "C_modelado" and {f["properties"]["comuna"] for f in d["features"]} == {"Coelemu", "Trehuaco"}
    peor = max(m for v in p["ajuste_por_figura"].values() for m in v["corrido_del_sector_que_no_participo_m"].values())
    assert all(peor < f["properties"]["error_m"] <= 50 for f in d["features"])
    assert all(abs(v["giro_grados"]) < .5 for v in p["ajuste_por_figura"].values())
    dentro = punto_en("nuble", "estudio-itata.geojson", lambda q: q["comuna"] == "Trehuaco")
    o, = consultar("nuble", dentro)
    f = fila(o, "Estudio del río Itata")
    assert f["marca"] == "si" and "junio de 2015" in f["dice"]
    assert "barra de arena" in o["texto"] + o["porque"] and "100 años" not in o["porque"].split("barra de arena")[0]
    assert "defensas se construyeron después" not in o["detalle"]
    assert not list((RAIZ / "web/descargas/nuble").glob("*itata*"))
