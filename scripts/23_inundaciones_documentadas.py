"""Inundaciones documentadas: dónde la prensa o la autoridad registró agua.

Por qué existe. El visor tenía norma (A), radar (B), modelos (C) y puntos críticos
(D), y ninguna de esas capas dice dónde llegó el agua antes de que hubiera radar.
La validación histórica del 6-dic-2026 juntó 48 eventos desde notas de prensa y
documentos oficiales; los que la fuente describe como agua en viviendas o calles
son el único registro de inundaciones reales que tiene el proyecto. Nicolás
aprobó publicarlos como capa aparte (informe de esa validación, §9).

Qué cuidado tiene:

- **Entra sólo el agua confirmada por la fuente.** Una orden de evacuación, un
  corte de ruta o una remoción no prueban que el agua haya llegado a una casa, así
  que no entran aunque vengan de la misma nota.
- **Un círculo, no un alfiler.** La coordenada es la del lugar que la fuente
  nombra (una villa, una localidad, a veces la comuna entera), geocodificado
  después. Un alfiler en el centro afirmaría una precisión que la fuente no da;
  el círculo tiene el radio del error declarado (`error_m`) y eso es lo que se
  dibuja. No es la extensión de la inundación.
- **Procedencia por evento.** Cada feature lleva su fuente con enlace, el tipo de
  fuente (prensa u oficial), la confianza del investigador y si tuvo un segundo
  lector. Sólo 10 de los 48 lo tuvieron; para el resto, la clasificación sale de
  la paráfrasis del investigador, y la ficha lo dice.
- **No entra al veredicto.** Se sella como `E_documentado`, distinta de la capa B
  observada por radar, y `evaluar()` en web/app.js no la lee.

Dato incoherente, se cae (REGLAS §2): un valor de `agua`, `confianza` o
`fuente_tipo` que el script no conoce, o un evento publicable sin fuente, sin fecha
o sin error positivo.

Requiere: nada del pipeline. Lee data/processed/<region>/documentadas/eventos.json, copia
        del insumo de la validación histórica (ver el README de esa carpeta).
Salida: web/data/<region>/documentadas/inundaciones-documentadas.geojson
"""
from __future__ import annotations

import collections
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import (  # noqa: E402
    solo_para,
    DATA_PROC,
    WEB_DATA,
    escribir_geojson,
    log,
    procedencia,
    sello,
)

ENTRADA = DATA_PROC / "documentadas" / "eventos.json"
SALIDA = WEB_DATA / "documentadas" / "inundaciones-documentadas.geojson"

AGUA_SI = "confirmada por la fuente"
# Lista cerrada: un valor nuevo es un cambio de criterio que alguien tiene que
# decidir, no algo que el script resuelva por parecido.
AGUA_CONOCIDA = {AGUA_SI, "no aplica", "solo evacuación o aislamiento"}
CONFIANZA = {"alta", "media", "baja"}
TIPO_FUENTE = {"prensa", "oficial"}
# Fenómenos que no prueban agua. Hoy ninguno de los confirmados los trae; si
# aparece uno, se excluye y se anota, porque la regla es explícita.
NO_PRUEBAN_AGUA = ("evacu", "corte de ruta", "remoci", "amenaza de desborde")

VERTICES = 64
R_TIERRA = 6371008.8


def circulo(lon: float, lat: float, radio_m: float) -> dict:
    """Polígono geodésico del radio dado, en EPSG:4326.

    Se calcula el punto de destino sobre la esfera para cada rumbo. Con radios de
    hasta 10 km la diferencia con el elipsoide es de metros, muy por debajo del
    error que el círculo representa."""
    f1, l1 = math.radians(lat), math.radians(lon)
    d = radio_m / R_TIERRA
    anillo = []
    for i in range(VERTICES):
        az = 2 * math.pi * i / VERTICES
        f2 = math.asin(math.sin(f1) * math.cos(d) + math.cos(f1) * math.sin(d) * math.cos(az))
        l2 = l1 + math.atan2(math.sin(az) * math.sin(d) * math.cos(f1),
                             math.cos(d) - math.sin(f1) * math.sin(f2))
        anillo.append([round(math.degrees(l2), 6), round(math.degrees(f2), 6)])
    anillo.append(anillo[0])
    return {"type": "Polygon", "coordinates": [anillo]}


def segundo_lector(v) -> str:
    """Resume `verificacion_independiente` sin inventar: si no hubo segundo
    lector se dice así; si lo hubo, se conserva su veredicto tal como lo escribió."""
    if not v:
        return "no"
    veredicto = str(v).split(":", 1)[0].strip().lower()
    return f"sí ({veredicto})" if veredicto in ("confirmada", "parcial") else "sí"


def main() -> None:
    solo_para("araucania")
    log("inundaciones documentadas por prensa o autoridad")
    if not ENTRADA.exists():
        raise SystemExit(f"Falta {ENTRADA}. Cópialo desde la validación histórica: "
                         "ver data/processed/<region>/documentadas/README.md.")
    try:
        eventos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{ENTRADA} no se puede leer ({exc}). No se publica nada.")
    log(f"  {len(eventos)} eventos en el insumo")

    raros = sorted({str(e.get("agua")) for e in eventos} - AGUA_CONOCIDA)
    if raros:
        raise SystemExit(f"valores de `agua` sin clasificar: {raros}. Decide si "
                         "prueban agua antes de volver a correr.")

    motivos = collections.Counter()
    feats = []
    for e in eventos:
        if e.get("agua") != AGUA_SI:
            motivos[f"agua: {e.get('agua')}"] += 1
            continue
        if e.get("fuera_region"):
            motivos["fuera de la región"] += 1
            continue
        if e.get("lon") is None or e.get("lat") is None:
            motivos["sin coordenada"] += 1
            continue
        fen = str(e.get("fenomeno") or "")
        if any(k in fen.lower() for k in NO_PRUEBAN_AGUA):
            motivos[f"fenómeno que no prueba agua: {fen}"] += 1
            continue

        eid = e.get("id")
        faltan = [k for k in ("id", "fecha", "comuna", "lugar_texto", "fuente_url")
                  if not e.get(k)]
        if faltan:
            raise SystemExit(f"evento {eid}: confirma agua pero le falta {faltan}.")
        if not isinstance(e.get("error_m"), (int, float)) or e["error_m"] <= 0:
            raise SystemExit(f"evento {eid}: error_m={e.get('error_m')!r}. Ningún "
                             "evento se publica sin su error de ubicación.")
        if e.get("confianza") not in CONFIANZA:
            raise SystemExit(f"evento {eid}: confianza {e.get('confianza')!r} desconocida.")
        if e.get("fuente_tipo") not in TIPO_FUENTE:
            raise SystemExit(f"evento {eid}: fuente_tipo {e.get('fuente_tipo')!r} desconocido.")

        anio = str(e["fecha"])[:4]
        fuente = ("Prensa" if e["fuente_tipo"] == "prensa" else "Autoridad") + \
            f": {e['fuente_url']}"
        feats.append({
            "type": "Feature",
            "geometry": circulo(float(e["lon"]), float(e["lat"]), float(e["error_m"])),
            "properties": {
                "id": eid,
                "fecha": e["fecha"],
                "comuna": e["comuna"],
                "lugar": e["lugar_texto"],
                "fenomeno": fen,
                "fuente_url": e["fuente_url"],
                "fuente_tipo": e["fuente_tipo"],
                "fuente_dice": e.get("fuente_dice") or None,
                "precision": e.get("precision") or "no declarada",
                "error_m": e["error_m"],
                "lon": e["lon"],
                "lat": e["lat"],
                "confianza": e["confianza"],
                "segundo_lector": segundo_lector(e.get("verificacion_independiente")),
                "segundo_lector_nota": e.get("verificacion_independiente") or None,
                "capa_evidencia": "E_documentado",
                **sello(fuente, anio),
            },
        })

    if not feats:
        raise SystemExit("ningún evento publicable: el insumo cambió o el filtro está "
                         "mal. No se sobrescribe la capa publicada con una vacía.")

    meta = procedencia(
        fuente="Validación histórica de riesgomapas (6-dic-2026): notas de prensa y "
               "documentos de la autoridad, una URL por evento",
        url="data/processed/araucania/documentadas/eventos.json",
        metodo="Dos investigadores leyeron las fuentes y geocodificaron el lugar "
               "nombrado con Nominatim. Entra sólo lo que la fuente describe como "
               "agua en viviendas o calles; quedan fuera evacuaciones, cortes de "
               "ruta y remociones. Cada evento es un círculo del radio de su error.",
        capa_evidencia="E_documentado",
        incertidumbre="La coordenada es la del lugar nombrado, no la del agua: error "
                      "de 500 m (sector) a 10 km (comuna), declarado por evento. "
                      "Sólo algunos eventos tuvieron un segundo lector; los demás "
                      "dependen de la paráfrasis del investigador. No dice hasta "
                      "dónde llegó el agua ni es un mapa de amenaza.",
        escala_original="lugar nombrado en la nota (sector, localidad o comuna)",
        fecha_dato="eventos de 2021 a 2026; la fecha va por evento",
    )
    escribir_geojson(feats, SALIDA, meta)

    log("")
    log(f"PUBLICADOS: {len(feats)} eventos")
    for k, n in motivos.most_common():
        log(f"  fuera  {n:3d} · {k}")
    c = collections.Counter(f["properties"]["confianza"] for f in feats)
    t = collections.Counter(f["properties"]["fuente_tipo"] for f in feats)
    s = sum(f["properties"]["segundo_lector"] != "no" for f in feats)
    log(f"  confianza: {dict(c)} · fuente: {dict(t)} · con segundo lector: {s}")


if __name__ == "__main__":
    main()
