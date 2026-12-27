"""¿Están en su lugar los siete paneles del estudio del Andalién?

Las dos preguntas del instrumento:
  1. Qué mide. Cuántos metros hay que mover las calles de OpenStreetMap para que calcen mejor
     con la foto aérea de cada panel, ya ubicado sólo por su cuadrícula. Las calles no
     participan en el ajuste: sólo eligieron el cruce, y los cruces están a 200 m o más.
  2. Cómo sabría que se equivoca. Compara el mejor calce con el segundo; si se parecen, el panel
     queda «sin medida» y no cuenta. Con --control corre el panel 40 m al este y exige encontrarlos.

    python tools/auditoria/andalien_corrimiento.py --region biobio [--control]
Requiere: data/raw/osm/concepcion_andalien_calles_2026-12-27.json
Salida: tools/auditoria/andalien_corrimiento.json (sin --control)
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
from comun import DATA_RAW, solo_para  # noqa: E402

e = importlib.util.spec_from_file_location("andalien", RAIZ / "scripts/36_estudio_andalien.py")
A = importlib.util.module_from_spec(e)
e.loader.exec_module(A)
TOPE = 70          # metros que se busca a cada lado
RAZON = 1.25       # cuánto mejor que el segundo calce tiene que ser el primero
RURALES = ("Z1", "Z2")   # sin calles: ahí sólo sirven la línea del tren y la autopista


def calles():
    from pyproj import Transformer
    t = Transformer.from_crs(4326, A.EPSG, always_xy=True)
    f = DATA_RAW / "osm/concepcion_andalien_calles_2026-12-27.json"
    for w in json.loads(f.read_text(encoding="utf-8"))["elements"]:
        x, y = t.transform([p["lon"] for p in w["geometry"]], [p["lat"] for p in w["geometry"]])
        yield w["tags"], np.column_stack([x, y])


def medir(z: str, vias, corrido: float = 0):
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter
    from scipy.signal import fftconvolve
    a = A.leer(z)
    M, _ = A.ajuste(z, a)
    lum = a.mean(2)
    f = np.clip(lum - gaussian_filter(lum, 7), -25, 25)
    f[gaussian_filter((a.min(2) > 243).astype(float), 3) > .02] = 0
    s = 1 / np.hypot(*M[:, 0])
    q = int(TOPE / s)
    h, w = f.shape
    im = Image.new("L", (w + 2 * q, h + 2 * q))
    d = ImageDraw.Draw(im)
    for t, c in vias:
        k = t.get("highway", "")
        grande = t.get("railway") or k.startswith(("motorway", "trunk", "primary"))
        if t.get("tunnel") or (z in RURALES and not grande) or \
           k in ("footway", "steps", "path", "cycleway", "track", "proposed", "construction"):
            continue
        p = M @ np.vstack([c[:, 0] + corrido - A.PANELES[z]["cruce"][0], c[:, 1] - A.PANELES[z]["cruce"][1], np.ones(len(c))]) + q
        d.line([tuple(v) for v in p.T], fill=255, width=3 if grande else 2)
    r = np.asarray(im).astype(float)
    r = (r - gaussian_filter(r, 7)) / 255
    # correlación normalizada para todos los corrimientos de una vez
    num = fftconvolve(r, f[::-1, ::-1], mode="valid")
    ene = np.maximum(fftconvolve(r ** 2, (f != 0)[::-1, ::-1].astype(float), mode="valid"), 1)
    n = num / np.sqrt(ene * (f ** 2).sum())
    j, i = np.unravel_index(n.argmax(), n.shape)
    otro = n.copy()
    otro[max(j - 7, 0):j + 8, max(i - 7, 0):i + 8] = 0
    # dónde quedan las calles respecto de la foto: al este y al norte son positivos
    mov = np.linalg.inv(M[:, :2]) @ np.array([i - q, j - q])
    return {"este_m": round(float(mov[0]), 1), "norte_m": round(float(mov[1]), 1), "desvio_m": round(float(np.hypot(*mov)), 1),
            "calce": round(float(n.max()), 3), "segundo": round(float(otro.max()), 3),
            "sirve": bool(n.max() > RAZON * otro.max() and max(abs(i - q), abs(j - q)) < q)}


def main() -> None:
    solo_para("biobio")
    vias = list(calles())
    solo = [x for x in sys.argv[1:] if x in A.PANELES]
    if "--control" in sys.argv:
        mal = 0
        for z in solo or ("Z5", "Z7"):
            b, c = medir(z, vias), medir(z, vias, 40)
            dif = c["este_m"] - b["este_m"]
            bien = abs(dif - 40) < 5
            mal += not bien
            print(z, "defecto de 40 m:", "lo encuentra" if bien else "NO LO VE", round(dif, 1))
        raise SystemExit(mal)
    r = {}
    for z in A.PANELES:
        r[z] = medir(z, vias)
        print(z, r[z], flush=True)
    buenos = [v["desvio_m"] for v in r.values() if v["sirve"]]
    if len(buenos) < 5:
        raise SystemExit(f"sólo {len(buenos)} de 7 paneles se pudieron medir contra las calles: no publicar")
    s = {"paneles": r, "error_declarado_m": math.ceil(max(buenos) / 5) * 5,
         "como": "el mayor desvío entre los paneles medidos, redondeado hacia arriba a 5 m"}
    (RAIZ / "tools/auditoria/andalien_corrimiento.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(s["error_declarado_m"], "m")


if __name__ == "__main__":
    main()
