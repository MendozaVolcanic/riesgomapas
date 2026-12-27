"""Cuatro personas recorren el visor: capturas de lo que ve cada una.

Las dos preguntas del instrumento:
  1. Qué mide. Deja las pantallas y dos medidas: a qué altura aparece la respuesta y cuántas
     palabras tiene el detalle. No aprueba ni reprueba: lo juzga quien mira.
  2. Cómo sabría que se equivoca. Si una consulta no produce respuesta, se cae.

    python tools/auditoria/pC_personas.py --region biobio --salida CARPETA [--ancho 1280]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from pC_recorrido_capturas import QUIETO, RAIZ, servir

# quién, qué punto toca o qué comuna escribe
CASOS = {
    "araucania": {"temuco_colector": [-72.62614, -38.748505], "compra_dentro_plan": [-72.6886, -37.8066], "compra_sin_registro": [-72.30, -38.60],
                  "se_inundo_satelite": "sar", "funcionaria": "Padre Las Casas", "no_lee_mapas": "Temuco"},
    "nuble": {"compra_dentro_plan": [-72.15831, -36.62895], "compra_sin_registro": [-71.95, -36.45],
              "se_inundo_satelite": "sar", "funcionaria": "San Carlos", "solucionado": [-72.3460, -36.7104]},
    "biobio": {"compra_dentro_plan": [-73.07836917629145, -36.9107395],
               "compra_tsunami": [-73.26375697553101, -37.2374625],
               "curanilahue": [-73.3444, -37.4757], "concepcion": [-73.0498, -36.8270],
               "se_inundo_satelite": "sar", "funcionaria": "Concepción"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", required=True, choices=CASOS)
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--ancho", type=int, default=375)
    a = ap.parse_args()
    sal = a.salida / f"personas-{a.region}-{a.ancho}"
    sal.mkdir(parents=True, exist_ok=True)
    base, medidas, cel = servir(RAIZ / "web"), [], a.ancho < 700
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": a.ancho, "height": 812 if cel else 900},
                              is_mobile=cel, has_touch=cel, service_workers="block")
        pg = ctx.new_page()
        pg.goto(base + f"?region={a.region}")
        pg.wait_for_function(QUIETO, timeout=60000)
        for quien, donde in CASOS[a.region].items():
            pg.evaluate("() => irAPestana('respuesta', false)")
            if isinstance(donde, str) and donde != "sar":
                pg.fill("#q", donde)
                pg.click("#btn-buscar")
                pg.wait_for_timeout(1200)
            else:
                if donde == "sar":     # la mancha más grande: el centro de su primer anillo no sirve
                    donde = pg.evaluate("""() => { const g = estado.sar.features.slice().sort((a, b) =>
                        b.properties.hectareas - a.properties.hectareas)[0].geometry;
                      const an = (g.type === 'Polygon' ? g.coordinates : g.coordinates[0]);
                      const xs = an[0].map((c) => c[0]), ys = an[0].map((c) => c[1]);
                      for (let i = 1; i < 40; i++) for (let j = 1; j < 40; j++) {
                        const x = Math.min(...xs) + (Math.max(...xs) - Math.min(...xs)) * i / 40,
                              y = Math.min(...ys) + (Math.max(...ys) - Math.min(...ys)) * j / 40;
                        if (poligonosQueContienen(x, y, estado.sar).length) return [x, y]; } }""")
                pg.evaluate("(q) => consultar(q[0], q[1], 'El sitio que me interesa')", donde)
            pg.wait_for_function("() => !document.querySelector('#respuesta').classList.contains('oculto')", timeout=20000)
            pg.wait_for_timeout(900)
            pg.screenshot(path=sal / f"{quien}_1_respuesta.png")
            pg.locator("#mapa").scroll_into_view_if_needed()
            try:
                pg.wait_for_function(QUIETO, timeout=12000)
            except Exception:
                pass
            pg.locator("#mapa").screenshot(path=sal / f"{quien}_2_mapa.png")
            pg.evaluate("() => irAPestana('detalle', false)")
            pg.locator("#detalle-ficha").screenshot(path=sal / f"{quien}_3_detalle.png")
            medidas.append({"quien": quien, "donde": donde, "respuesta": pg.locator('#respuesta').inner_text(),
                            "palabras_detalle": len(pg.locator("#detalle-ficha").inner_text().split()),
                            "alto_detalle_px": pg.locator("#detalle-ficha").bounding_box()["height"],
                            "detalle": pg.locator("#detalle-ficha").inner_text()})
        if not cel:
            q = CASOS[a.region]["compra_dentro_plan"]
            pg.evaluate("(q) => consultar(q[0], q[1], 'El sitio que me interesa')", q)
            pg.wait_for_timeout(500)
            pg.pdf(path=sal / "hoja_impresa.pdf", format="Letter")
        pg.goto(base + f"documentos.html?region={a.region}")
        pg.wait_for_function("() => document.querySelectorAll('details.comuna').length > 0", timeout=15000)
        pg.wait_for_timeout(500)
        pg.screenshot(path=sal / "documentos.png")
        n = 0 if a.region != "biobio" else 5
        pg.locator("details.comuna").nth(n).evaluate("(d) => { d.open = true; }")
        pg.locator("details.comuna").nth(n).screenshot(path=sal / "documentos_comuna.png")
        pg.locator("#descargas").screenshot(path=sal / "documentos_descargas.png")
        medidas.append({"documentos": pg.locator("main").inner_text()})
        (sal / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1), encoding="utf-8")
        nav.close()
    print(a.region, a.ancho, "listo")


if __name__ == "__main__":
    main()
