"""Límite de cada comuna y nombre de cada localidad, para ubicar a quien consulta.

Por qué existe. El visor deducía la comuna por el punto crítico más cercano,
porque no tenía el límite administrativo. Medido el 24-dic-2026 contra el censo:
al 31 % de la población le atribuía otra comuna y al 10 % ninguna (en Temuco,
al 94 %). Con esa comuna salen el inventario y la solicitud por Ley 20.285, así
que la carta le pedía a un municipio el mapa de otro. El límite estaba en el mismo
GPKG del INE que ya usa el script 16, en la capa Comunal_CPV24.

Las localidades resuelven lo otro: escribir «Labranza» sin señal no encontraba
nada, y con señal entregaba el veredicto de un punto cualquiera del pueblo.

Qué NO es: evidencia de inundación. Va como `inventario` y nunca entra al nivel.
De las localidades se publican nombre y ubicación, no cuánta gente vive en ellas:
muchas son de pocas familias.

Requiere: 16 y 19 (16 baja el GPKG del INE a data/raw/censo_ine_2024_R09/)
Salida: web/data/territorio/comunas.geojson, web/data/territorio/localidades.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import RAIZ, escribir_geojson, log, procedencia, sello, slug  # noqa: E402

DESTINO = RAIZ / "web" / "data" / "territorio"
# Medido con 25, 60, 100, 150 y 250 m: ninguna deja a un punto del censo en otra
# comuna. Con 60 el archivo pesa la mitad que con 25 (138 KB comprimido).
TOLERANCIA_M = 60
N_COMUNAS = 32
FUENTE = "Censo 2024 (INE), cartografía censal"


def _censo():
    ruta = Path(__file__).resolve().parent / "16_censo_2024.py"
    spec = importlib.util.spec_from_file_location("censo_2024", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def nombre_propio(t: str) -> str:
    """«PADRE LAS CASAS» → «Padre las Casas»: mayúscula salvo en los nexos."""
    nexos = {"de", "del", "la", "las", "el", "los", "y"}
    pal = " ".join(str(t).split()).lower().split(" ")
    romanos = {"ii", "iii", "iv", "vi", "vii", "viii"}
    return " ".join(p if i and p in nexos else p.upper() if p in romanos
                    else p[:1].upper() + p[1:] for i, p in enumerate(pal))


def nombre_comuna(t: str) -> str:
    """«PADRE LAS CASAS» → «Padre Las Casas», como la escribe el resto del visor,
    pero con las tildes del INE: la solicitud a la autoridad lleva este nombre."""
    return " ".join(p[:1].upper() + p[1:] for p in str(t).lower().split())


def agrupar_localidades(filas) -> list[dict]:
    """(comuna, nombre, cajas) → una localidad por comuna y nombre, sin las vacías."""
    grupos: dict = {}
    for comuna, nombre, caja in filas:
        nombre = " ".join(str(nombre or "").split())
        if not nombre or "INDETERMINAD" in nombre.upper():
            continue
        grupos.setdefault((comuna, nombre), []).append(caja)
    out = []
    for (comuna, nombre), cajas in sorted(grupos.items()):
        w, s = min(c[0] for c in cajas), min(c[1] for c in cajas)
        e, n = max(c[2] for c in cajas), max(c[3] for c in cajas)
        out.append({"n": nombre_propio(nombre), "c": comuna,
                    "b": [round(v, 4) for v in (w, s, e, n)]})
    return out


def main() -> None:
    import geopandas as gpd
    import shapely

    censo = _censo()
    gpkg = censo._gpkg()          # verifica el sha256 antes de leer
    conocidas = {slug(c["comuna"]) for c in json.loads(
        (RAIZ / "web/data/estado-comunas.json").read_text(encoding="utf-8"))["comunas"]}

    com = gpd.read_file(gpkg, layer="Comunal_CPV24").to_crs(32718)
    if len(com) != N_COMUNAS:
        raise SystemExit(f"La capa comunal trae {len(com)} comunas, se esperaban {N_COMUNAS}.")
    com["comuna"] = [nombre_comuna(c) for c in com["COMUNA"]]
    sin = [c for c in com["comuna"] if slug(c) not in conocidas]
    if sin:
        raise SystemExit(f"Comunas del INE sin ficha en estado-comunas.json: {sin}")
    # `coverage_simplify` mueve igual el borde que comparten dos comunas: no deja
    # franjas de nadie ni de dos, que simplificar una por una sí deja.
    original = com.geometry.copy()
    com["geometry"] = shapely.coverage_simplify(com.geometry.values, TOLERANCIA_M)
    error = max(shapely.hausdorff_distance(a.boundary, b.boundary)
                for a, b in zip(original, com.geometry))
    com = com.to_crs(4326)
    com["geometry"] = shapely.set_precision(com.geometry.values, 1e-5)
    feats = [{"type": "Feature", "geometry": shapely.geometry.mapping(g),
              "properties": {"comuna": c, **sello(FUENTE, 2024)}}
             for g, c in zip(com.geometry, com["comuna"])]
    escribir_geojson(feats, DESTINO / "comunas.geojson", procedencia(
        fuente=FUENTE, url=censo.URL,
        metodo=(f"Capa Comunal_CPV24 simplificada como cobertura (tolerancia "
                f"{TOLERANCIA_M} m) para que comunas vecinas compartan el borde."),
        capa_evidencia="inventario",
        incertidumbre=(f"La simplificación mueve el límite hasta {error:.0f} m. Es "
                       "cartografía censal: sirve para saber a qué municipio "
                       "preguntarle, no para resolver un deslinde."),
        fecha_dato="2024"))
    log(f"  corrimiento máximo del límite: {error:.1f} m")

    filas = []
    for capa in ("Manzanas_CPV24", "Entidades_CPV24"):
        g = gpd.read_file(gpkg, layer=capa).to_crs(4326)
        cajas = g.geometry.bounds.values.tolist()
        for campo in ("ENTIDAD", "LOCALIDAD"):
            filas += [(nombre_comuna(c), n, b)
                      for c, n, b in zip(g["COMUNA"], g[campo], cajas)]
    locs = agrupar_localidades(filas)
    if len(locs) < 3000:
        raise SystemExit(f"Sólo {len(locs)} localidades: la cartografía cambió.")
    salida = {"procedencia": procedencia(
        fuente=FUENTE, url=censo.URL,
        metodo=("Nombres de ENTIDAD y LOCALIDAD de las manzanas y entidades del "
                "censo, agrupados por comuna, con la caja que las envuelve."),
        capa_evidencia="inventario",
        incertidumbre=("Ubica una localidad, no una casa: la caja puede medir "
                       "varios kilómetros. Por eso el visor acerca el mapa y no "
                       "responde sobre su centro."),
        fecha_dato="2024"), "localidades": locs}
    ruta = DESTINO / "localidades.json"
    # Una localidad por línea: el diff de git dice cuál cambió.
    compacto = {"ensure_ascii": False, "separators": (",", ":")}
    ruta.write_text('{"procedencia":' + json.dumps(salida["procedencia"], **compacto)
                    + ',"localidades":[\n'
                    + ",\n".join(json.dumps(x, **compacto) for x in locs) + "\n]}\n",
                    encoding="utf-8")
    log(f"  escrito: {ruta.relative_to(RAIZ)}: {len(locs)} localidades, "
        f"{ruta.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
