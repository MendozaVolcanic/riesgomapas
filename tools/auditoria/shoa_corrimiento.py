"""¿Están en su lugar las cartas de tsunami del SHOA?

Qué mide. La distancia entre la orilla de cada carta y la costa de OpenStreetMap, que no
participó en dibujarla, y cuánto habría que mover la carta entera para que calcen. Incluye
lo que la playa cambió entre las dos, así que es un máximo del error de posición.

Cómo sabría que se equivoca. Con --control se corre cada carta a propósito (incluido el salto
de PSAD56 a WGS 84) y tiene que devolver ese corrimiento
(donde la costa es casi recta, sólo la parte perpendicular a ella).

Límite. Sólo compara la orilla. El borde de tierra adentro sale del modelo y no hay contra qué
compararlo. Tampoco dice nada sobre si el modelo acierta.

Uso: python tools/auditoria/shoa_corrimiento.py [--control]
Requiere: los KMZ del SHOA en data/raw y web/data/<region>/fondo/detalle-*.pmtiles
Salida: tools/auditoria/shoa_corrimiento.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyogrio
import shapely
from scipy.spatial import cKDTree

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(RAIZ / "scripts"), str(AQUI)]
from dga_corrimiento import ALCANCE, CONTROLES, mejor, puntos  # noqa: E402

RECTA = 1.7         # sobre esto la costa es casi recta: sólo vale el corrimiento a lo ancho

_s = importlib.util.spec_from_file_location("m39", RAIZ / "scripts/39_tsunami_shoa.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)


def tierra(region: str, caja) -> shapely.Geometry:
    """Tierra firme de OpenStreetMap, del fondo de mapa propio, unida para borrar el corte de las teselas."""
    b = gpd.GeoSeries([shapely.box(*caja).buffer(3000)], crs=M.EPSG).to_crs(3857).total_bounds
    t = pyogrio.read_dataframe(next((RAIZ / f"web/data/{region}/fondo").glob("detalle-*.pmtiles")),
                               layer="earth", bbox=tuple(b), columns=["kind"]).to_crs(M.EPSG)
    t = t[t.geom_type.str.contains("Polygon")]
    return t.make_valid().buffer(1).union_all().buffer(-1)


def orilla(mancha, suelo):
    """Puntos del borde de la carta que miran al mar: los que llegan a la costa sin cruzar la mancha,
    o que caen en el agua."""
    p, d = puntos([mancha])
    costa = shapely.boundary(suelo)
    pt = shapely.points(p)
    shapely.prepare(suelo)
    cerca = shapely.distance(pt, costa) < 700
    p, d, pt = p[cerca], d[cerca], pt[cerca]
    adentro = mancha.buffer(-1)
    shapely.prepare(adentro)
    libre = ~shapely.intersects(adentro, shapely.shortest_line(pt, costa))
    ok = libre | ~shapely.contains(suelo, pt)
    return p[ok], d[ok]


def a_lo_ancho(zd):
    """Dirección en que la costa sí deja medir. En una playa recta no se ve si la carta se corre a lo largo."""
    return np.linalg.svd(np.c_[-zd[:, 1], zd[:, 0]], full_matrices=False)[2][0]


def main() -> None:
    control, salida, malo = "--control" in sys.argv, {}, False
    for region, cartas in M.CARTAS.items():
        for archivo, carta, _, anio, escenario, _ in cartas:
            mancha = M.leer(M.CRUDO / archivo, anio, escenario).union_all()
            suelo = tierra(region, mancha.bounds)
            rp, rd = puntos([suelo])
            arbol = cKDTree(rp)
            zp, zd = orilla(mancha, suelo)
            base = mejor(zp, zd, rp, rd, arbol)
            if control:
                for nombre, m in CONTROLES.items():
                    q, qd = orilla(shapely.affinity.translate(mancha, *m), suelo)
                    a = mejor(q, qd, rp, rd, arbol)
                    e = a[0] + m - base[0] if a else np.array([np.inf, np.inf])
                    falta = float(np.hypot(*e)) if base[4] < RECTA else abs(float(e @ a_lo_ancho(zd)))
                    malo |= falta > 25
                    print(f"{carta:38s} {nombre:24s} error {falta:4.0f} m", flush=True)
                continue
            dist, j = arbol.query(zp, distance_upper_bound=ALCANCE)
            ok = np.isfinite(dist)
            ok[ok] &= np.abs((zd[ok] * rd[j[ok]]).sum(1)) > .94
            salida[carta] = {
                "puntos_de_orilla": len(zp), "comparados": int(ok.sum()), "fraccion_comparada": round(float(ok.mean()), 2),
                "distancia_sin_mover_m": dict(zip(("p50", "p68", "p90"), np.percentile(dist[ok], (50, 68, 90)).round(1).tolist())),
                "mover_m": np.round(base[0], 1).tolist() if base[4] < RECTA else None,
                "mover_a_lo_ancho_m": round(abs(float(base[0] @ a_lo_ancho(zd))), 1),
                "residuo_abs_m": dict(zip(("p50", "p90"), np.percentile(abs(base[1]), (50, 90)).round(1).tolist()))}
            print(carta, salida[carta], flush=True)
    if control:
        raise SystemExit("CONTROL FALLIDO" if malo else 0)
    (AQUI / "shoa_corrimiento.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
