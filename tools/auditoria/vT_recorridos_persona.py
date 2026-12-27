"""Recorridos completos de una persona en el visor: qué ve en cada paso, de la portada a la respuesta.

Las dos preguntas del instrumento:
  1. Qué mide. Nada por sí solo: deja, en orden, la pantalla que ve quien busca, elige una comuna, escribe algo que
     no existe, abre las capas y el detalle. Anota el texto de cada pantalla y cuántas palabras tiene.
  2. Cómo sabría que se equivoca. Si un paso no cambia la pantalla, se cae.

    python tools/auditoria/vT_recorridos_persona.py --salida CARPETA [--url https://...] [--ancho 1280]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from vM_visor_celular import RAIZ, servir

LISTO = """() => typeof estado !== 'undefined' && estado.puntos && estado.mapa && estado.mapa.getLayer('pc-circ')"""

# La leyenda puede ser la de antes de mover el mapa: se vuelve a escribir con el mapa quieto.
QUIETO = """() => { const m = estado.mapa; if (m.isMoving() || !m.areTilesLoaded()) return false;
    pintarLeyenda(); return /^Lo que ves/.test(document.querySelector('#leyenda').innerText); }"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--url")
    ap.add_argument("--ancho", type=int, default=375)
    a = ap.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    base = (a.url or servir(RAIZ / "web")[0]).rstrip("/") + "/"
    cel, pasos = a.ancho < 700, []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": a.ancho, "height": 812 if cel else 900}, is_mobile=cel,
                              has_touch=cel, service_workers="block")
        pg = ctx.new_page()

        def foto(nombre: str, sel: str = "main", entera: bool = False) -> None:
            pg.wait_for_timeout(1800)
            # Con el mapa en movimiento la leyenda lista todo lo encendido: esa captura acusaba al visor de más.
            if pg.evaluate("() => typeof estado !== 'undefined' && !!estado.mapa"):
                try:
                    pg.wait_for_function(QUIETO, timeout=15000)
                except Exception:
                    print('la leyenda no se asentó en', nombre)
            n = f"{len(pasos) + 1:02d}_{nombre}"
            pg.screenshot(path=a.salida / f"{n}-{a.ancho}.png", full_page=entera)
            t = pg.locator(sel).inner_text()
            if not t.strip():
                raise SystemExit(f"{n}: pantalla sin texto")
            pasos.append({"paso": n, "palabras": len(t.split()), "texto": t})

        pg.goto(base)                       # como llega alguien por primera vez, sin región
        foto("primera_visita")
        pg.goto(f"{base}?region=biobio")
        pg.wait_for_function(LISTO, timeout=90000)
        pg.fill("#q", "Tal")
        foto("escribe_tres_letras")
        pg.fill("#q", "Talcahuano")
        pg.click("#btn-buscar")
        pg.wait_for_function("() => /talcahuano/i.test(document.querySelector('#respuesta').innerText)", timeout=20000)
        foto("elige_comuna", "#respuesta")
        pg.fill("#q", "")
        for nombre, lon, lat in (("talcahuano_centro", -73.1166, -36.7156), ("lota_bajo", -73.1590, -37.0930),
                                 ("mar_coronel", -73.1530, -37.0290), ("hualpen_sin_carta", -73.1350, -36.7960),
                                 ("los_angeles", -72.3536, -37.4697)):
            pg.evaluate("(q) => consultar(q[0], q[1], 'Mi terreno')", [lon, lat])
            pg.wait_for_function("() => /Mi terreno/.test(document.querySelector('#respuesta .direccion')?.innerText)", timeout=15000)
            foto(nombre, "#respuesta", entera=True)
        pg.evaluate("() => { document.querySelector('.capas-plegable').open = true;"
                    " document.querySelector('.capas-plegable').scrollIntoView(); }")
        foto("abre_capas", ".capas-plegable")
        pg.evaluate("() => irAPestana('detalle', false)")
        foto("detalle", "#panel-detalle", entera=True)
        pg.goto(f"{base}?region=nuble")
        pg.wait_for_function(LISTO, timeout=90000)
        pg.evaluate("() => { consultar(-72.8573, -36.37661, 'Mi terreno'); }")
        pg.wait_for_function("() => estado.ultimo?.etiqueta === 'Mi terreno'", timeout=15000)
        foto("trehuaco_itata", "#respuesta", entera=True)
        pg.goto(f"{base}que-hacer.html")
        foto("guia", entera=True)
        pg.goto(f"{base}documentos.html?region=biobio")
        foto("documentos", entera=False)
        nav.close()
    (a.salida / f"textos-{a.ancho}.json").write_text(json.dumps(pasos, ensure_ascii=False, indent=1), encoding="utf-8")
    print([(x["paso"], x["palabras"]) for x in pasos])


if __name__ == "__main__":
    main()
