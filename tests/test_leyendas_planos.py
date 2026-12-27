"""Todo plano publicado dice qué es: título en palabras y leyenda.

Se escribió porque los planos de plan regulador se mostraban como polígonos de colores sin
explicación, con el nombre del archivo por título, y varios encima de sí mismos.
"""
from __future__ import annotations

import base64
import copy
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PLANOS = RAIZ / "web" / "data" / "araucania" / "planos"
GRUPOS = {"agua", "riesgo", "uso", "proteccion", "base"}


def _lee(nombre):
    return json.loads((PLANOS / nombre).read_text(encoding="utf-8"))


def problemas(indice, leyendas) -> list[str]:
    malos = []
    for p in indice["planos"]:
        a, t = p["archivo"], p.get("titulo") or ""
        if p.get("comuna") not in t and p.get("localidad") not in t:
            malos.append(f"{a}: el título no dice de dónde es")
        if re.search(r"\bp\d{3}\b|\.pdf|_|PRC|Anteproyecto-", t):
            malos.append(f"{a}: el título es un nombre de archivo ({t})")
        if "no rige" not in (p.get("situacion") or "") and p["estado_tramite"] == "Anteproyecto":
            malos.append(f"{a}: no dice que es una propuesta que no rige")
        if not str(p.get("pdf_url")).startswith("https://eae.mma.gob.cl/") or not p.get("pagina"):
            malos.append(f"{a}: sin enlace al documento oficial")
        ley = leyendas["planos"].get(a)
        if not ley or len(ley["leyenda"]) < 3:
            malos.append(f"{a}: sin leyenda")
            continue
        for f in ley["leyenda"]:
            if f["grupo"] not in GRUPOS or not f["muestra"].startswith("data:image/png;base64,"):
                malos.append(f"{a}: fila mal hecha {f['nombre']}")
            if f["nombre"] is not None and not f["nombre"].strip():
                malos.append(f"{a}: una fila sin nombre no lo reconoce (tiene que ser null)")
        if not any(f["grupo"] == "uso" for f in ley["leyenda"]):
            malos.append(f"{a}: ninguna zona de uso de suelo")
    return malos


def test_todo_plano_publicado_tiene_leyenda_y_titulo():
    assert problemas(_lee("indice.json"), _lee("leyendas.json")) == []


def test_control_la_prueba_denuncia_lo_que_habia_antes():
    ind, ley = _lee("indice.json"), _lee("leyendas.json")
    malo = copy.deepcopy(ind)
    malo["planos"][0]["titulo"] = "04 Anteproyecto-Planos PRC Vilcún p001"
    assert problemas(malo, ley)
    sin = copy.deepcopy(ley)
    del sin["planos"][ind["planos"][3]["archivo"]]
    assert problemas(ind, sin)


def _traslape(a, b) -> float:
    w, s = max(a[0], b[0]), max(a[1], b[1])
    e, n = min(a[2], b[2]), min(a[3], b[3])
    area = lambda q: (q[2] - q[0]) * (q[3] - q[1])  # noqa: E731
    return max(0, e - w) * max(0, n - s) / min(area(a), area(b))


def test_una_sola_hoja_por_lugar():
    ind = _lee("indice.json")
    ps = ind["planos"]
    dobles = [(a["archivo"], b["archivo"]) for i, a in enumerate(ps) for b in ps[i + 1:]
              if _traslape(a["bounds_wgs84"], b["bounds_wgs84"]) > .8]
    assert dobles == []
    # Las apartadas siguen publicadas, y cada una dice cuál la reemplaza.
    visibles = {p["archivo"] for p in ps}
    for r in ind["repetidos"]:
        assert r["reemplazada_por"] in visibles and r["archivo"] not in visibles
        assert (PLANOS / r["archivo"]).exists()
    # Control: con las repetidas de vuelta, la prueba tiene que verlas.
    todas = ps + ind["repetidos"]
    assert sum(_traslape(a["bounds_wgs84"], b["bounds_wgs84"]) > .8
               for i, a in enumerate(todas) for b in todas[i + 1:]) == len(ind["repetidos"])


def test_la_grilla_de_zonas_calza_con_su_imagen():
    ind, ley = _lee("indice.json"), _lee("leyendas.json")
    for p in ind["planos"]:
        g = _lee(p["zonas"])
        ids = {f["id"] for f in ley["planos"][p["archivo"]]["leyenda"]}
        assert len(g["filas"]) == g["alto"]
        for f in g["filas"]:
            assert sum(f[1::2]) == g["ancho"]
            assert {v % 32 for v in f[::2]} <= ids | {0, 31}
        assert set(g["riesgos"]) <= ids and len(g["riesgos"]) <= 5
        # La misma forma que la imagen, o el toque respondería por otro lugar.
        assert abs(g["ancho"] / g["alto"] - p["ancho"] / p["alto"]) < .02


def test_el_acierto_medido_se_declara_y_alcanza():
    """Si la lectura de zonas empeora, no se puede seguir ofreciendo."""
    ley = _lee("leyendas.json")
    q = ley["prueba"]
    assert q["aciertos"] + q["errores"] > 2000
    assert q["errores"] / (q["aciertos"] + q["errores"]) < .03
    assert str(q["errores"]) in ley["procedencia"]["incertidumbre"]


def test_las_muestras_son_imagenes_de_verdad():
    for p in _lee("leyendas.json")["planos"].values():
        for f in p["leyenda"]:
            assert base64.b64decode(f["muestra"].split(",")[1])[:4] == b"\x89PNG"
