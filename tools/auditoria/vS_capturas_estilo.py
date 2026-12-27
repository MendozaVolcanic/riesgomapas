"""Capturas comparables del visor, para mirar el antes y el después de un cambio de estilo.

Las dos preguntas del instrumento:
  1. Qué mide. Nada por sí solo: deja las mismas pantallas, con los mismos puntos y tamaños,
     de la versión que se le pida. Anota a qué altura queda el mapa después de responder.
  2. Cómo sabría que se equivoca. Si una consulta no produce respuesta o una hoja de
     estilos no cargó, se cae en vez de dejar una imagen a medias.

    python tools/auditoria/vS_capturas_estilo.py --salida CARPETA [--url https://...] [--solo 375]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from vM_visor_celular import RAIZ, servir

# nombre: (región, lon, lat). Uno por cada clase de respuesta.
PUNTOS = {
    "alto_chillan_viejo": ("nuble", -72.15831, -36.62895),
    "calles_temuco": ("araucania", -72.62614, -38.748505),
    "nosabemos_concepcion": ("biobio", -73.0498, -36.8270),
    "dga_quilaco": ("biobio", None, None),
    "andalien_palomares": ("biobio", -72.99647, -36.8184),
    "no_edificable_canete": ("biobio", -73.40318, -37.79813),
    "quillon": ("nuble", None, None),
    "sin_amenaza_san_pedro": ("biobio", -73.07836917629145, -36.9107395),
}
LISTO = """() => typeof estado !== 'undefined' && estado.puntos && estado.mapa
  && estado.mapa.getLayer('pc-circ') && estado.mapa.areTilesLoaded()"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--url", help="versión publicada; sin esto, la de web/")
    ap.add_argument("--solo", type=int, choices=[375, 1280])
    a = ap.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    base = a.url
    if not base:
        base = servir(RAIZ / "web")
        base = base[0] if isinstance(base, tuple) else base
    base = base.rstrip("/") + "/"
    medidas = {}
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for ancho in ([a.solo] if a.solo else [375, 1280]):
            cel = ancho < 700
            for tema in ("light", "dark"):
                ctx = nav.new_context(viewport={"width": ancho, "height": 812 if cel else 900}, is_mobile=cel,
                                      has_touch=cel, service_workers="block", color_scheme=tema)
                pg = ctx.new_page()
                region = None
                for nombre, (reg, lon, lat) in PUNTOS.items():
                    if tema == "dark" and nombre not in ("alto_chillan_viejo", "nosabemos_concepcion"):
                        continue
                    if reg != region:
                        pg.goto(f"{base}?region={reg}")
                        pg.wait_for_function(LISTO, timeout=90000)
                        if region is None:
                            pg.wait_for_timeout(2500)
                            pg.screenshot(path=a.salida / f"portada-{ancho}-{tema}.png")
                        region = reg
                    if lon is None:     # un punto de adentro de la zona que se quiere mirar
                        lon, lat = pg.evaluate("""(n) => { const fs = (n === 'quillon' ? estado.propuestas : estado.zonasDga).features
                            .filter((f) => f.properties.comuna.toLowerCase().startsWith(n === 'quillon' ? 'quill' : 'quilaco'));
                          for (const f of fs) { const a = (f.geometry.type === 'Polygon' ? f.geometry.coordinates : f.geometry.coordinates[0])[0];
                            const xs = a.map((c) => c[0]), ys = a.map((c) => c[1]);
                            for (let i = 1; i < 30; i++) for (let j = 1; j < 30; j++) {
                              const x = Math.min(...xs) + (Math.max(...xs) - Math.min(...xs)) * i / 30,
                                    y = Math.min(...ys) + (Math.max(...ys) - Math.min(...ys)) * j / 30;
                              const r = poligonosQueContienen(x, y, { features: [f] }).length && evaluar(x, y);
                              if (r && ['dga', 'propuesta'].includes(r.decide)) return [x, y]; } } }""", nombre.split("_")[0] if nombre == "quillon" else "dga")
                    pg.evaluate("(q) => consultar(q[0], q[1], 'El sitio que me interesa')", [lon, lat])
                    pg.wait_for_function("() => document.querySelector('#respuesta h2')", timeout=20000)
                    pg.wait_for_timeout(1500)
                    try:
                        pg.wait_for_function(LISTO, timeout=15000)
                    except Exception:
                        pass
                    pg.screenshot(path=a.salida / f"{nombre}-{ancho}-{tema}.png")
                    if tema == "light":
                        medidas[f"{nombre}-{ancho}"] = pg.evaluate(
                            "() => Math.round(document.querySelector('#mapa').getBoundingClientRect().top)")
                        pg.screenshot(path=a.salida / f"{nombre}-{ancho}-entera.png", full_page=True)
                if tema == "light":
                    pg.evaluate("() => irAPestana('detalle', false)")
                    pg.screenshot(path=a.salida / f"detalle-{ancho}.png", full_page=True)
                    if not cel:
                        pg.wait_for_timeout(500)
                        pg.pdf(path=a.salida / "hoja.pdf", format="Letter")
                    for otra in ("que-hacer.html", "documentos.html"):
                        pg.goto(f"{base}{otra}?region=nuble")
                        pg.wait_for_timeout(1500)
                        pg.screenshot(path=a.salida / f"{otra[:-5]}-{ancho}.png")
                ctx.close()
        nav.close()
    (a.salida / "medidas.json").write_text(json.dumps(medidas, indent=1), encoding="utf-8")
    print(json.dumps(medidas))


if __name__ == "__main__":
    main()
