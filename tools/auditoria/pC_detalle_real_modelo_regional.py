"""¿El modelo regional tiene el detalle de ~35 m que declara el visor?

Las dos preguntas del instrumento:
  1. Qué mide. El largo de los lados de los polígonos publicados. Un ráster de 35 m pasado a
     polígonos tiene lados de 35 m y múltiplos; uno generalizado los tiene mucho más largos.
  2. Cómo sabría que se equivoca. `--control` arma un polígono en escalera de 35 m, le mide los
     lados y exige que dé 35 m y no lo que dio la capa.

No dice si el modelo acierta: eso está en docs/auditorias/2026-12-06-peso-por-inferencia/.

    python tools/auditoria/pC_detalle_real_modelo_regional.py [--control]
"""
import json
import math
import sys
from pathlib import Path

CAPA = Path(__file__).resolve().parents[2] / "web/data/araucania/gore/amenaza-inundacion.geojson"


def lados(rasgos):
    out = []
    for f in rasgos:
        g = f["geometry"]
        for poli in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            for a in poli:
                for (x, y), (u, v) in zip(a, a[1:]):
                    k = math.cos(math.radians(y))
                    out.append(math.hypot((x - u) * 111320 * k, (y - v) * 111320))
    return sorted(x for x in out if x > 0)


def resumen(ls):
    n = len(ls)
    return {"lados": n, "mediana_m": round(ls[n // 2]), "p90_m": round(ls[int(.9 * n)]), "maximo_m": round(ls[-1]),
            "hasta_70_m_%": round(100 * sum(x <= 70 for x in ls) / n, 1)}


if "--control" in sys.argv:
    k, a = 35 / 111320, [[-72.7, -37.8]]
    for i in range(200):
        x, y = a[-1]
        a.append([x + k / math.cos(math.radians(y)), y] if i % 2 else [x, y + k])
    r = resumen(lados([{"geometry": {"type": "Polygon", "coordinates": [a]}}]))
    print("control, escalera de 35 m:", r)
    sys.exit(abs(r["mediana_m"] - 35) > 1)
print("publicado:", resumen(lados(json.loads(CAPA.read_text(encoding="utf-8"))["features"])))
