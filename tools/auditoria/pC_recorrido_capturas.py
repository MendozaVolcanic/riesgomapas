"""Recorrido con capturas: cada capa sola, todas juntas, y qué responde el mapa al tocarla.

Las dos preguntas del instrumento:
  1. Qué mide. Nada por sí solo: deja las capturas y los textos para que los mire una
     persona. No aprueba ni reprueba.
  2. Cómo sabría que se equivoca. Una capa que no se dibuja en la vista elegida queda
     anotada como SIN DATO en `respuestas.json`, no como capa vacía.

Uso (por la fila de CPU):
    python tools/auditoria/pC_recorrido_capturas.py --region nuble --salida CARPETA
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
VISTAS = {
    "araucania": {"angol": (-72.71, -37.80, 12.6), "temuco": (-72.60, -38.745, 12.3),
                  "imperial": (-72.95, -38.74, 12.3)},
    "nuble": {"chillan": (-72.10, -36.61, 11.6), "coelemu": (-72.70, -36.488, 13)},
    "biobio": {"sanpedro": (-73.10, -36.85, 11.8), "laraquete": (-73.19, -37.17, 13),
               "nacimiento": (-72.66, -37.50, 12.2)},
}
CAPAS = {"cap-areas": "ar-fill", "cap-derivadas": "lam-fill", "cap-sar": "sar-fill",
         "cap-gore": "gore-fill", "cap-jrc": "jrc-fill", "cap-puntos": "pc-circ",
         "cap-camp": "camp-fill", "cap-doc": "doc-fill"}
# Un punto de la pantalla donde la capa se ve, para tocarla de verdad.
DONDE = """(capa) => { const m = estado.mapa, c = m.getCanvas(), w = c.clientWidth, h = c.clientHeight;
  if (!m.getLayer(capa)) return null;
  for (let r = 0; r < Math.max(w, h) / 2; r += 7) for (let a = 0; a < 16; a++) {
    const x = w / 2 + r * Math.cos(a * Math.PI / 8), y = h / 2 + r * Math.sin(a * Math.PI / 8);
    if (x < 12 || y < 12 || x > w - 50 || y > h - 40) continue;
    if (m.queryRenderedFeatures([x, y], {layers: [capa]}).length) return [x, y]; }
  return null; }"""
QUIETO = "() => estado.mapa && estado.mapa.getLayer('pc-circ') && !estado.mapa.isMoving() && estado.mapa.areTilesLoaded()"


def servir(carpeta: Path) -> str:
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(carpeta)))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", required=True, choices=VISTAS)
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--ancho", type=int, default=375)
    a = ap.parse_args()
    sal = a.salida / f"{a.region}-{a.ancho}"
    sal.mkdir(parents=True, exist_ok=True)
    base, notas = servir(RAIZ / "web"), []
    celular = a.ancho < 700
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": a.ancho, "height": 812 if celular else 900},
                              is_mobile=celular, has_touch=celular, service_workers="block")
        pg = ctx.new_page()
        pg.goto(base + f"?region={a.region}")
        pg.wait_for_function(QUIETO, timeout=60000)
        pg.screenshot(path=sal / "00_inicio.png")
        pg.screenshot(path=sal / "00_inicio_entera.png", full_page=True)
        pg.evaluate("() => { document.querySelector('.capas-plegable').open = true; }")
        pg.locator(".capas-plegable").screenshot(path=sal / "01_panel_capas.png")
        visibles = [c for c in CAPAS if pg.locator(f"#{c}").is_visible()]
        for vista, (lon, lat, z) in list(VISTAS[a.region].items())[:None if celular else 1]:
            for c in [*visibles, "todas"]:
                # Tocar un punto mueve y acerca el mapa: cada capa parte de la misma vista.
                pg.evaluate("(v) => { estado.mapa.stop(); estado.mapa.jumpTo({center: [v[0], v[1]], zoom: v[2]}); }", [lon, lat, z])
                pg.evaluate("""() => { document.querySelector('#btn-capas-ninguna').click();
                    document.querySelectorAll('.maplibregl-popup').forEach((e) => e.remove());
                    document.querySelector('#respuesta').classList.add('oculto');
                    if (estado.marcador) { estado.marcador.remove(); estado.marcador = null; } }""")
                pg.evaluate("(c) => document.querySelector(c === 'todas' ? '#btn-capas-todas' : '#' + c).click()", c)
                pg.wait_for_timeout(150)
                try:
                    pg.wait_for_function(QUIETO, timeout=15000)
                except Exception:
                    pass
                pg.wait_for_timeout(250)
                pg.locator("#mapa").screenshot(path=sal / f"{vista}_{c}.png")
                xy = pg.evaluate(DONDE, CAPAS.get(c, "ar-fill"))
                if not xy:
                    notas.append({"vista": vista, "capa": c, "estado": "SIN DATO: no se dibuja en esta vista"})
                    continue
                caja = pg.locator("#mapa").bounding_box()
                if not (0 <= caja["y"] + xy[1] < 800):
                    pg.locator("#mapa").scroll_into_view_if_needed()
                    caja = pg.locator("#mapa").bounding_box()
                pg.mouse.click(caja["x"] + xy[0], caja["y"] + xy[1])
                pg.wait_for_timeout(500)
                r = pg.evaluate("""() => ({ globos: [...document.querySelectorAll('.maplibregl-popup-content')].map((e) => e.innerText),
                    respuesta: document.querySelector('#respuesta').classList.contains('oculto') ? null
                      : document.querySelector('#respuesta').innerText.slice(0, 700) })""")
                pg.screenshot(path=sal / f"{vista}_{c}_toque.png")
                notas.append({"vista": vista, "capa": c, **r})
        (sal / "respuestas.json").write_text(json.dumps(notas, ensure_ascii=False, indent=1), encoding="utf-8")
        nav.close()
    print(f"{a.region} {a.ancho}: {len(notas)} toques en {sal}")


if __name__ == "__main__":
    main()
