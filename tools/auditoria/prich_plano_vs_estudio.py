"""Plano PRICH-R de Chillán: qué datum tiene, y si las zonas publicadas calzan con él.

Por qué existe. El plano firmado es una imagen con achurado; las zonas se tomaron del
dibujo vectorial del estudio de riesgos. Eso sólo vale si los dos dicen lo mismo, y si el
plano está leído con el datum correcto: su viñeta nombra dos que se contradicen.

Sus dos preguntas:
  (1) Qué mide. Datum: cuánto hay que mover las calles de OpenStreetMap, por bloques, para
      que calcen con las del plano, leyéndolo como WGS 84 y como PSAD56. Borde: a cuántos
      metros de la línea impresa cae cada tramo de lo publicado. Acierto: agua del satélite
      y zonas de los planes comunales dentro de lo publicado, contra la proporción que
      daría el azar.
  (2) Cómo sabría que se equivoca. `--control` corre lo publicado 60 m y exige que el error
      de borde lo denuncie; y corre la mancha 3 km y exige que el acierto se caiga.

No escribe nada. Las tres medidas corren a la vez.

Uso:  python tools/auditoria/prich_plano_vs_estudio.py --region nuble [--control]
      (en un worktree, con RIESGOMAPAS_RAW apuntando a la copia principal)
"""
from __future__ import annotations

import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
import shapely
import yaml
from shapely.affinity import translate
from shapely.geometry import LineString
from shapely.ops import substring

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("m28", RAIZ / "scripts/28_planos_escaneados.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
WEB = RAIZ / "web/data/nuble"
BUSCA = 16             # píxeles a cada lado en que se busca la línea impresa


def oscuro(canal: np.ndarray, tope: int) -> np.ndarray:
    """Líneas finas más oscuras que su entorno."""
    return np.minimum(cv2.morphologyEx(canal, cv2.MORPH_BLACKHAT, np.ones((9, 9), np.uint8)), tope).astype(np.float32)


def datum(im: np.ndarray, X, o, epsg: int, lado: int = 460, s: int = 130) -> np.ndarray:
    """(este, norte) entre plano y calles, en los bloques con señal clara."""
    fondo = json.loads((WEB / "fondo/indice.json").read_text(encoding="utf-8"))["detalle"]["archivo"]
    v = gpd.read_file(WEB / "fondo" / fondo, layer="roads", engine="pyogrio")
    v = v[v.kind.isin(["highway", "major_road", "minor_road"])].to_crs(4326).cx[-72.55:-71.75, -36.85:-36.45].to_crs(epsg)
    inv, calles = np.linalg.inv(X[1:]), np.zeros(im.shape[:2], np.uint8)
    for g in v.geometry.explode():
        if g.geom_type == "LineString":
            px = (np.array(g.coords)[:, :2] - o - X[0]) @ inv
            cv2.polylines(calles, [np.round(px).astype(np.int32)], False, 255, 2)
    plano, calles, out = oscuro(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), 60), calles.astype(np.float32), []
    for y in range(430, 4800 - lado - s, lado):
        for x in range(450, 10100 - lado - s, lado):
            t = calles[y:y + lado, x:x + lado]
            if (t > 0).mean() < .03:
                continue
            c = cv2.matchTemplate(plano[y - s:y + lado + s, x - s:x + lado + s], t, cv2.TM_CCOEFF_NORMED)
            f, k = np.unravel_index(c.argmax(), c.shape)
            otro = c.copy()
            cv2.circle(otro, (int(k), int(f)), 12, -1, -1)
            if c.max() / otro.max() > 1.35:
                out.append(-(np.array([k - s, f - s]) @ X[1:]))
    return np.array(out)


def borde(im: np.ndarray, X, o, zonas: list) -> np.ndarray:
    """Por tramo: metros hasta donde mejor calza con lo impreso, y contraste de la línea ahí mismo."""
    inv, rojo, out = np.linalg.inv(X[1:]), oscuro(im[..., 0], 70), []   # en rojo, el achurado de incendios casi no se ve
    m_px = float(np.sqrt(abs(np.linalg.det(X[1:]))))
    for g in zonas:
        for r in (g.exterior, *g.interiors):
            ln = LineString((np.array(r.coords)[:, :2] - o - X[0]) @ inv)
            n = max(1, round(ln.length / 160))
            for i in range(n):
                q = np.array(substring(ln, i * ln.length / n, (i + 1) * ln.length / n).coords)
                a, b = np.floor(q.min(0)).astype(int) - 3, np.ceil(q.max(0)).astype(int) + 4
                t = np.zeros((b[1] - a[1], b[0] - a[0]), np.float32)
                cv2.polylines(t, [np.round((q - a) * 16).astype(np.int32)], False, 1, 1, cv2.LINE_8, 4)
                w = rojo[a[1] - BUSCA:b[1] + BUSCA, a[0] - BUSCA:b[0] + BUSCA]
                if w.shape != (t.shape[0] + 2 * BUSCA, t.shape[1] + 2 * BUSCA):
                    continue
                c = cv2.matchTemplate(w, t, cv2.TM_CCORR)
                f, k = np.unravel_index(c.argmax(), c.shape)
                aqui = c[BUSCA - 1:BUSCA + 2, BUSCA - 1:BUSCA + 2].max()
                out.append((np.hypot(f - BUSCA, k - BUSCA) * m_px, aqui / max(np.median(c), 1e-6)))
    return np.array(out)


def aciertos(zonas: dict, mover: tuple = (0, 0)) -> dict:
    """{comparación: (parte dentro, parte esperada por azar)}."""
    lee = lambda r: gpd.read_file(WEB / r).to_crs(32718)  # noqa: E731
    com = lee("territorio/comunas.geojson")
    u = {c: shapely.union_all([g.simplify(4).buffer(0) for g in gs]) for c, gs in zonas.items()}
    dominio = shapely.union_all([*com[com.comuna.isin(["Chillán", "Chillán Viejo"])].geometry.make_valid(), *u.values()])
    u = {c: translate(g, *mover) for c, g in u.items()}
    sar, prc, out = lee("sar/huella-observada.geojson"), lee("areas-riesgo-inundacion.geojson"), {}
    for ev, g in sar.groupby("evento"):
        s = shapely.union_all(g.geometry.make_valid()).intersection(dominio)
        if s.area:
            out[f"agua del satélite, {ev} ({s.area / 1e4:.0f} ha) en ARD"] = (
                s.intersection(u["ARD"]).area / s.area, u["ARD"].intersection(dominio).area / dominio.area)
    for comuna in ("Chillán", "Chillán Viejo"):
        de = prc[prc.comuna == comuna]
        zona = shapely.union_all(de.geometry.make_valid()).convex_hull
        for tipo, clase in (("fluvial", "ARD"), ("anegamiento", "ARA")):
            r = shapely.union_all(de[de.tipo_hidrico == tipo].geometry.make_valid())
            out[f"plan comunal de {comuna}, {tipo} ({r.area / 1e4:.0f} ha) en {clase}"] = (
                r.intersection(u[clase]).area / r.area, u[clase].intersection(zona).area / zona.area)
    p = lee("puntos-criticos-inundacion.geojson")
    p = p[p.within(dominio)]
    cerca = u["ARD"].buffer(100)
    out[f"puntos de SENAPRED ({len(p)}) a menos de 100 m de ARD"] = (
        p.within(cerca).mean(), cerca.intersection(dominio).area / dominio.area)
    return out


def leer() -> tuple:
    p = next(x for x in yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]
             if x["id"] == "chillan-prich-r-2023")
    X, o, e = M.ajustar(p["grilla"])
    zonas = {z["clase"]: M.contornos_del_pdf(p["figuras"] | z["figura"]) for z in p["contornos"]}
    return p, X, o, e, zonas, [g for gs in zonas.values() for g in gs]


def medir(que: str) -> str:
    p, X, o, e, zonas, todas = leer()
    if que == "aciertos":
        return "\n".join(f"{k}: {dentro:.2f}, por azar {azar:.2f}, razón {dentro / azar:.1f}"
                         for k, (dentro, azar) in aciertos(zonas).items())
    im = np.asarray(M.imagen(p))
    if que == "datum":
        s = f"grilla: {len(p['grilla'])} cruces, {e:.1f} m dejando uno fuera cada vez"
        for nombre, epsg in (("WGS 84", 32718), ("PSAD56", 24878)):
            d = datum(im, X, o, epsg)
            s += (f"\ndatum {nombre}: {len(d)} bloques claros, mediana (este, norte) {np.median(d, 0).round().tolist()} m, "
                  f"distancia mediana {np.median(np.hypot(*d.T)):.0f} m")
        return s
    b = borde(im, X, o, todas)
    return (f"borde: {len(b)} tramos, media cuadrática {np.sqrt((b[:, 0] ** 2).mean()):.1f} m, "
            f"mitad bajo {np.median(b[:, 0]):.0f} m, 95 % bajo {np.percentile(b[:, 0], 95):.0f} m; "
            f"con línea impresa débil: {(b[:, 1] < 1.3).sum()}")


def main() -> None:
    if "--control" in sys.argv:
        p, X, o, _, zonas, todas = leer()
        im = np.asarray(M.imagen(p))
        b = borde(im, X, o, [translate(g, 60, 0) for g in todas])
        rms, real = np.sqrt((b[:, 0] ** 2).mean()), aciertos(zonas)
        k = next(iter(real))
        lejos = aciertos(zonas, (0, 3000))[k]
        print(f"CONTROL borde corrido 60 m: {rms:.0f} m (sin correr, {p['borde_m']})")
        print(f"CONTROL mancha corrida 3 km: {lejos[0]:.2f} (sin correr, {real[k][0]:.2f})")
        if rms < 2 * p["borde_m"] or lejos[0] > real[k][0] / 2:
            raise SystemExit("EL INSTRUMENTO NO DENUNCIA EL DEFECTO FABRICADO")
        print("OK: denuncia los dos defectos")
        return
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(medir, ("datum", "borde", "aciertos")):
            print(r)


if __name__ == "__main__":
    main()
