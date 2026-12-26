"""Pesos de las capas medidos contra inundaciones documentadas.

Por qué: desde el 6-dic-2026 el titular no sube un modelo por una regla escrita
a mano, sino si su lift medido tiene cota inferior > 1 (web/data/araucania/pesos-capas.json,
producido por tools/auditoria/vH_inferencia_pesos.js). Si el archivo dijera
«validada» sin que el intervalo lo sostenga, el visor subiría el nivel por una
afirmación que los datos no respaldan. Estas pruebas atan la etiqueta a su número.
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PESOS = RAIZ / "web" / "data" / "araucania" / "pesos-capas.json"


def cargar() -> dict:
    return json.loads(PESOS.read_text(encoding="utf-8"))


def test_archivo_existe_y_declara_su_metodo():
    d = cargar()
    assert d["eventos"] > 0 and d["conglomerados"] > 0
    assert "bootstrap" in d["metodo"] and d["instrumento"].endswith("vH_inferencia_pesos.js")


def test_validada_solo_si_la_cota_inferior_supera_1():
    for capa, t in cargar()["capas"].items():
        li, ls = t["ic95"]
        assert li <= t["lift"] <= ls or t["aciertos"] == 0, capa
        if capa.startswith("C_"):
            assert t["validada"] is (li > 1), capa
        else:
            # Las capas A y D no las sube esta regla: su peso sigue en evaluar().
            assert t["validada"] is None, capa


def test_cada_numero_trae_su_error():
    for capa, t in cargar()["capas"].items():
        assert len(t["ic95"]) == 2 and t["esperados"] > 0, capa


def test_el_service_worker_lo_guarda_offline():
    from test_regiones import archivos_guardados
    assert "data/araucania/pesos-capas.json" in archivos_guardados("araucania")


def test_evaluar_lee_el_archivo_y_no_escribe_pesos_a_mano():
    app = (RAIZ / "web" / "app.js").read_text(encoding="utf-8")
    assert "opcional('pesos-capas.json')" in app
    assert "validada === true" in app
