"""¿A cuánta gente el visor le responde en verde, o «sin registros», y qué se le calla?

Las dos preguntas del instrumento:
  1. Qué mide. Corre `evaluar()` del visor real (arnés fA_harness_evaluar.js) en una muestra
     de manzanas y entidades del Censo 2024, sorteadas según su población, y cuenta qué nivel
     recibe la gente. Después mira cuántos de los que reciben verde o «sin registros» tienen a
     menos de 300 m un punto de SENAPRED de agua que el visor deja afuera por ser de drenaje.
  2. Cómo sabría que se equivoca. `--control` agrega un punto de drenaje falso en cada lugar
     de la muestra y exige que la cuenta suba al 100 %. La muestra lleva semilla fija; con
     2.000 lugares el error de un porcentaje es de unos 2 puntos (95 %).

Necesita data/processed/<region>/censo/ (fuera de git) en la carpeta que diga --procesados.

    python tools/auditoria/pC_quien_ve_verde.py --procesados C:/.../riesgomapas/data/processed [--region biobio] [--control]
"""
import argparse
import collections
import json
import math
import random
import subprocess
from pathlib import Path

from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parents[2]
JS = """const {cargar} = require('./fA_harness_evaluar.js'); const fs = require('fs');
(async () => { const c = await cargar(process.argv[1]); const ps = JSON.parse(fs.readFileSync(0, 'utf8'));
  fs.writeSync(1, '\\n@@' + JSON.stringify(ps.map(([x, y]) => { const r = c.evaluar(x, y); return [r.nivel, r.decide]; }))); process.exit(0); })();"""
DRENAJE = ("colector", "anegamiento")


def metros(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 111320)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--procesados", type=Path, required=True)
    ap.add_argument("--region", choices=("araucania", "nuble", "biobio"))
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    for region in [a.region] if a.region else ("araucania", "nuble", "biobio"):
        censo = next((a.procesados / region / "censo").glob("*.geojson"))
        fs = [f for f in json.loads(censo.read_text(encoding="utf-8"))["features"] if f["geometry"]]
        campo = next(k for k in ("n_per", "personas", "PERSONAS", "poblacion") if k in fs[0]["properties"])
        w = [float(f["properties"][campo] or 0) for f in fs]
        muestra = random.Random(26).choices(fs, w, k=a.n)
        pts = [list(shape(f["geometry"]).representative_point().coords[0]) for f in muestra]
        s = subprocess.run(["node", "-e", JS, region], input=json.dumps(pts), capture_output=True, text=True,
                           encoding="utf-8", cwd=RAIZ / "tools/auditoria")
        if "@@" not in s.stdout:
            raise SystemExit(f"{region}: el arnés no respondió\n{s.stderr[-800:]}")
        r = json.loads(s.stdout.split("@@")[1])
        todos = json.loads((a.procesados / region / "senapred_puntos_criticos.geojson").read_text(encoding="utf-8"))["features"]
        dren = [f["geometry"]["coordinates"][:2] for f in todos
                if any(d in (f["properties"].get("causa") or "").lower() for d in DRENAJE)]
        if a.control:
            dren += pts
        n = collections.Counter(x[0] for x in r)
        calmos = [p for p, x in zip(pts, r) if x[0] in ("bajo", "sindato")]
        cerca = sum(any(abs(p[1] - q[1]) < .003 and metros(p, q) <= 300 for q in dren) for p in calmos)
        print(f"{region}: " + ", ".join(f"{k} {100 * v / a.n:.0f} %" for k, v in n.most_common())
              + f" | puntos de drenaje fuera del visor: {len(dren)} | de quienes reciben verde o sin registros, "
              f"{100 * cerca / max(1, len(calmos)):.0f} % tiene uno a menos de 300 m ({100 * cerca / a.n:.0f} % de la gente)")


if __name__ == "__main__":
    main()
