"""Mapas que existen y no podemos dibujar, por comuna, para enlazarlos en la ficha.

Requiere: config/mapas_de_otros.yaml y 24_territorio.py (nombres de las comunas)
Salida: web/data/<region>/mapas-de-otros.json
"""
from __future__ import annotations

import json

import yaml

from comun import RAIZ, WEB_DATA, log, procedencia


def main() -> None:
    cfg = yaml.safe_load((RAIZ / "config" / "mapas_de_otros.yaml").read_text(encoding="utf-8"))
    limites = json.loads((WEB_DATA / "territorio" / "comunas.geojson").read_text(encoding="utf-8"))
    propias = {f["properties"]["comuna"] for f in limites["features"]}
    mapas = [{**m, "comunas": [c for c in m["comunas"] if c in propias]} for m in cfg["mapas"]]
    mapas = [m for m in mapas if m["comunas"]]
    salida = {
        "procedencia": procedencia(
            fuente="Mapas de otras instituciones, revisados por el proyecto el 26-dic-2026",
            url="https://www.shoa.cl/php/citsu.php",
            metodo="Lista hecha a mano: cada mapa se abrió y se miró. Las comunas salen de cruzar "
                   "la carta con el límite del INE.",
            capa_evidencia="inventario",
            incertidumbre="Es una lista de lo que encontramos, no de todo lo que existe."),
        "mapas": mapas,
    }
    (WEB_DATA / "mapas-de-otros.json").write_text(
        json.dumps(salida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    log(f"  {len(mapas)} mapas en {len({c for m in mapas for c in m['comunas']})} comunas")


if __name__ == "__main__":
    main()
