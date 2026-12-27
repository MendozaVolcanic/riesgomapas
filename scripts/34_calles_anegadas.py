"""Calles que se anegan con la lluvia, según SENAPRED: capa propia, aparte del desborde.

Por qué existe. El visor responde por ríos y esteros, y dejaba fuera sin decirlo los
colectores que colapsan y los pasos que se anegan. Parado sobre uno de esos puntos con
riesgo «Muy Alto», respondía que ninguna fuente registraba inundación: falso, SENAPRED
lo registra (docs/auditorias/2026-12-26-puntos-ciegos, hallazgo 2).

Por qué no se junta con los puntos de desborde. Son fenómenos distintos, con otra
mitigación y otro servicio responsable, y contra la huella del satélite uno da 2,1 veces
el azar y el otro 1,0 (REGLAS §1.4, config/comun.yaml). Por eso no cambia el nivel de la
respuesta: se nombra al lado, con su distancia.

No baja nada: lee lo que dejó el 01, que conserva todas las causas.

Requiere: 01_senapred_puntos_criticos.py
Salida: web/data/<region>/calles-anegadas.geojson
"""
from __future__ import annotations

import json

from comun import DATA_PROC, WEB_DATA, escribir_geojson, log, procedencia

CAUSAS = ("Colapso colectores de aguas lluvia/alcantarillados",
          "Anegamiento de caminos/pasos a desnivel")
# Lo que el visor muestra. El resto del registro sigue en puntos-criticos/<comuna>.geojson.
CAMPOS = ("comuna", "sector", "causa", "nivel", "temporadas_registrado", "cronico", "anio")


def elegir(features: list[dict]) -> list[dict]:
    """Sólo las dos causas de drenaje, con los campos que se muestran."""
    return [{"type": "Feature", "geometry": f["geometry"],
             "properties": {c: f["properties"].get(c) for c in CAMPOS}}
            for f in features if f["properties"].get("causa") in CAUSAS]


def main() -> None:
    fc = json.loads((DATA_PROC / "senapred_puntos_criticos.geojson").read_text(encoding="utf-8"))
    puntos = elegir(fc["features"])
    if not puntos:
        raise SystemExit("ningún punto de calles anegadas: ¿cambió el nombre de las causas en SENAPRED?")
    p = fc["procedencia"]
    meta = procedencia(
        fuente=p["fuente"], url=p["url"],
        metodo="Puntos críticos de SENAPRED con causa de drenaje urbano: colectores que colapsan y "
               "caminos o pasos bajo nivel que se anegan. No son desborde de un río y se muestran "
               "aparte.",
        capa_evidencia="D_operacional",
        incertidumbre="Puntos, no áreas: no dicen hasta dónde llega el agua. Reflejan lo que el "
                      "municipio reportó, así que la ausencia de puntos no significa que las calles "
                      "no se aneguen. SENAPRED no declara el error de ubicación.",
        fecha_dato=p["fecha_dato"])
    escribir_geojson(puntos, WEB_DATA / "calles-anegadas.geojson", meta)
    log(f"  {len(puntos)} puntos en {len({f['properties']['comuna'] for f in puntos})} comunas")


if __name__ == "__main__":
    main()
