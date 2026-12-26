"""Dónde cae la huella del satélite: altura, comuna y tamaño, crecida por crecida.

Las dos preguntas del instrumento:
  1. Qué mide. Cuántas hectáreas de cada crecida caen a menos de 2 m (mar y estuarios), entre
     300 y 600 m y sobre 600 m (donde puede haber nieve húmeda), en qué comunas, y cuáles son
     las manchas más grandes, para mirarlas una por una (embalses y lagos engañan).
  2. Cómo sabría que se equivoca. Con `--control` le agrega a cada crecida una mancha falsa
     en la cordillera y otra al nivel del mar, y las dos tienen que aparecer en su franja.

Requiere: 14 (web/data/<region>/sar/ y data/processed/<region>/sar/<evento>/terreno.tif)
Uso: python tools/auditoria/bB_huella_biobio.py [--region biobio] [--control]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import box

RAIZ = Path(__file__).resolve().parents[2]
FRANJAS = ((-50, 2), (2, 300), (300, 600), (600, 9000))


def alturas(geom, src) -> np.ndarray:
    v = from_bounds(*geom.bounds, src.transform)
    c, f = int(v.col_off), int(v.row_off)
    v = rasterio.windows.Window(c, f, int(v.col_off + v.width) - c + 1, int(v.row_off + v.height) - f + 1)
    dem = src.read(1, window=v, boundless=True, fill_value=np.nan)
    m = geometry_mask([geom], dem.shape, src.window_transform(v), invert=True, all_touched=True)
    return dem[m & np.isfinite(dem)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="biobio")
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    web, proc = RAIZ / "web/data" / a.region, RAIZ / "data/processed" / a.region
    indice = json.loads((web / "sar/indice.json").read_text(encoding="utf-8"))
    g = gpd.read_file(web / "sar/huella-observada.geojson")
    com = gpd.read_file(web / "territorio/comunas.geojson")[["comuna", "geometry"]]
    bien = True
    for e in indice.get("eventos") or [indice]:
        d = g[g.evento == e["evento"]["nombre"]].copy()
        with rasterio.open(proc / "sar" / e["evento"]["id"] / "terreno.tif") as src:
            if a.control:
                dem = src.read(1)
                falsas = []
                for lo, hi in ((1500, 2500), (0.01, 1)):
                    f, c = np.argwhere((dem > lo) & (dem < hi))[0]
                    x, y = src.xy(int(f), int(c))
                    falsas.append(box(x - .0002, y - .0002, x + .0002, y + .0002))
                d = gpd.GeoDataFrame(geometry=falsas, crs=4326)
            d["alt"] = [float(np.median(z)) if (z := alturas(q, src)).size else np.nan for q in d.geometry]
        d["ha"] = d.to_crs(32718).area / 1e4
        por = {f: d[(d.alt >= f[0]) & (d.alt < f[1])].ha.sum() for f in FRANJAS}
        if a.control:
            bien &= por[FRANJAS[0]] > 0 and por[FRANJAS[3]] > 0
            continue
        t = d.ha.sum()
        print(f"\n{e['evento']['nombre']}: {e['resumen']['hectareas']:.0f} ha publicadas, {t:.0f} ha sumando órbitas")
        for k in e["tracks"]:
            print(f"  órbita {k['track']} {k['fecha_observacion']}: {k['km2'] * 100:.0f} ha, umbral {k['umbral_agua_db']} dB "
                  f"(crudo {k['umbral_crudo_db']}), agua permanente {k['px_agua_permanente']} px")
        for (lo, hi), h in por.items():
            print(f"  {lo:>4} a {hi} m: {h:6.0f} ha ({100 * h / max(t, 1e-9):.0f} %)")
        cen = gpd.GeoDataFrame(d[["ha"]], geometry=d.representative_point(), crs=4326)
        s = gpd.sjoin(cen, com, how="left").groupby("comuna").ha.sum().sort_values(ascending=False)
        print("  " + ", ".join(f"{c} {h:.0f}" for c, h in s.head(12).items()))
        for r in d.sort_values("ha", ascending=False).head(8).itertuples():
            p = r.geometry.representative_point()
            print(f"    {r.ha:5.0f} ha a {r.alt:4.0f} m en {p.y:.4f}, {p.x:.4f} (órbita {r.track})")
    if a.control:
        print("CONTROL:", "las manchas falsas caen en su franja" if bien else "NO DENUNCIA: el instrumento no sirve")
        return 0 if bien else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
