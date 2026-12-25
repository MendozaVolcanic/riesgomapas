"""Prepara los puntos del censo para vO_objetivos.js: uno por unidad censal, con su
comuna y su localidad OFICIALES (Censo 2024, INE), que hacen de árbitro externo.

Las dos preguntas del instrumento:
 (1) Si el censo viniera incompleto, ¿fallaría? Sí: exige las 32 comunas y más de
     un millón de personas antes de escribir.
 (2) Si estuviera muerto, ¿se vería distinto? Sí: sin puntos no escribe y sale con 1.

Uso: python tools/auditoria/vO_puntos_censo.py SALIDA.json
"""
import json
import sys
from pathlib import Path

from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parents[2]
CENSO = RAIZ / "data/processed/censo/censo-2024-araucania.geojson"


def main() -> int:
    d = json.loads(CENSO.read_text(encoding="utf-8"))
    pts = []
    for f in d["features"]:
        p, g = f["properties"], shape(f["geometry"])
        if not p["n_per"]:
            continue
        r = g.representative_point()
        pts.append({"lon": r.x, "lat": r.y, "n": p["n_per"], "comuna": p["NOM_COMUNA"],
                    "localidad": p["ENTIDAD"], "tipo": p["unidad_censal"]})
    comunas, total = {p["comuna"] for p in pts}, sum(p["n"] for p in pts)
    if len(comunas) != 32 or total < 1_000_000:
        print("INSTRUMENTO MUERTO: censo incompleto", len(comunas), total)
        return 1
    Path(sys.argv[1]).write_text(json.dumps(pts, ensure_ascii=False), encoding="utf-8")
    print(len(pts), "puntos,", total, "personas,", len(comunas), "comunas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
