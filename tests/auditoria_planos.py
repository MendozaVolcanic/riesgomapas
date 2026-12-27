"""Lo que se toca en el mapa, mirado en un navegador: ¿se entiende?

Qué mide: que las zonas de agua de los planes propuestos se vean, digan que no rigen y no
suban el veredicto; que todo dibujo del mapa diga qué es al tocarlo, en las tres regiones;
y que siga así sin señal.
Cómo sabría que se equivoca: los puntos de prueba son rótulos impresos en los planos (la R-1
de Hualpín, la AR-2 de Galvarino), no salen de los polígonos que se prueban.

    python tests/auditoria_planos.py [--solo escritorio|movil] [--capturas CARPETA]

Requiere: web/ completo. Salida: capturas y código de salida 1 si algo falla.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auditoria_e2e import CAPTURAS, WEB, Auditoria, servir  # noqa: E402

VER = [("Vilcún", "Cajón", "vilcun"), ("Pucón", "Pucón", "pucon"), ("Galvarino", "Galvarino", "galvarino"),
       ("Teodoro Schmidt", "Hualpín", "hualpin"), ("Pitrufquén", "Pitrufquén", "pitrufquen")]
# capa → casilla que la enciende
CAPAS = {"ar-fill": "cap-areas", "lam-fill": "cap-derivadas", "sar-fill": "cap-sar",
         "gore-fill": "cap-gore", "jrc-fill": "cap-jrc", "camp-fill": "cap-camp",
         "prop-fill": "cap-propuestas", "dga-fill": "cap-dga", "est-fill": "cap-estudio"}  # los puntos (pc-circ, calles-circ) los toca el e2e


def abrir(page, base, region):
    page.goto(f"{base}/index.html?region={region}", wait_until="domcontentloaded")
    page.wait_for_function("() => window.estado !== null && typeof estado !== 'undefined' && !!estado.puntos"
                           " && !!estado.mapa && !!estado.mapa.getLayer('pc-circ')", timeout=60000)
    page.evaluate("() => { document.querySelector('details.capas-plegable').open = true; }")


def casilla(page, cid, on):
    page.evaluate("([id, on]) => { const c = document.getElementById(id);"
                  " if (c.checked !== on) { c.checked = on; c.dispatchEvent(new Event('change')); } }", [cid, on])


def tocar(page, lon, lat):
    """Un toque de verdad en ese punto de la pantalla."""
    page.evaluate("() => { for (const x of document.querySelectorAll('.maplibregl-popup')) x.remove();"
                  " document.querySelector('#mapa').scrollIntoView({ block: 'center' }); }")
    page.wait_for_timeout(300)
    x, y = page.evaluate("([a, b]) => { const p = estado.mapa.project([a, b]);"
                         " const r = document.querySelector('#mapa').getBoundingClientRect();"
                         " return [r.left + p.x, r.top + p.y]; }", [lon, lat])
    page.mouse.click(x, y)


def propuestas(page, aud, etq, capturas):
    casilla(page, "cap-propuestas", True)
    casilla(page, "cap-puntos", False)
    for comuna, localidad, clave in VER:
        page.evaluate("""([c, l]) => { let w = 180, s = 90, e = -180, n = -90;
            for (const f of estado.propuestas.features) {
              if (f.properties.comuna !== c || f.properties.localidad !== l) continue;
              for (const [x, y] of f.geometry.type === 'Polygon' ? f.geometry.coordinates[0] : f.geometry.coordinates.flat(2)) {
                w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y); } }
            estado.mapa.fitBounds([[w, s], [e, n]], { padding: 25, animate: false });
            document.querySelector('#mapa').scrollIntoView({ block: 'start' }); }""", [comuna, localidad])
        try:
            page.wait_for_function("() => estado.mapa.areTilesLoaded() && estado.mapa.queryRenderedFeatures"
                                   "({ layers: ['prop-fill'] }).length > 0", timeout=30000)
            aud.ok(f"zonas de {localidad} a la vista [{etq}]")
        except Exception:
            aud.falla(f"zonas de {localidad} [{etq}]", "no se dibujaron")
        page.wait_for_timeout(500)
        page.screenshot(path=str(capturas / f"zonas_{clave}_{etq}.png"))
    for lugar, lon, lat, codigo in ROTULOS:
        page.evaluate("(c) => { estado.mapa.jumpTo({ center: c, zoom: 15.5 }); }", [lon, lat])
        page.wait_for_timeout(1200)
        tocar(page, lon, lat)
        try:
            page.wait_for_function("(c) => { const t = document.querySelector('.maplibregl-popup')?.innerText || '';"
                                   " return t.includes(c) && /no rige/.test(t) && /± ?[0-9,]+ m de error/.test(t); }",
                                   arg=codigo, timeout=20000)
            aud.ok(f"tocar el rótulo {codigo} de {lugar} [{etq}]")
            page.wait_for_timeout(700)
            corta = page.evaluate("() => { const b = document.querySelector('.globo-consultar').getBoundingClientRect();"
                                  " const m = document.querySelector('#mapa').getBoundingClientRect();"
                                  " const x = document.elementFromPoint((b.left + b.right) / 2, b.bottom - 4);"
                                  " return b.bottom > m.bottom || b.right > m.right || !x?.closest('.globo-consultar'); }")
            if corta:
                aud.falla(f"globo cortado en {lugar} [{etq}]", "el botón queda fuera del mapa o tapado")
            page.screenshot(path=str(capturas / f"globo_{lugar.replace(' ', '_')}_{codigo}_{etq}.png"))
        except Exception:
            aud.falla(f"tocar el rótulo {codigo} de {lugar} [{etq}]", page.evaluate(
                "() => document.querySelector('.maplibregl-popup')?.innerText || 'no abrió globo'")[:200])
    # Desde el globo se consulta el punto, y la propuesta se muestra sin mandar.
    if page.locator(".globo-consultar").count():
        page.click(".globo-consultar")
        page.wait_for_function("() => !!(estado.ultimo && document.querySelector('#respuesta .veredicto'))", timeout=20000)
        aud.ok(f"desde el globo se consulta el punto [{etq}]")
    r = page.evaluate("""(ps) => ps.map(([, lon, lat]) => { const r = evaluar(lon, lat);
        const guardado = estado.propuestas; estado.propuestas = null;
        const sin = evaluar(lon, lat); estado.propuestas = guardado;
        return { con: r.nivel, sin: sin.nivel, n: r.propuestas.length, dice: /propuesto/.test(porQue(r)) }; })""", ROTULOS)
    if all(x["con"] == x["sin"] and x["n"] and x["dice"] for x in r):
        aud.ok(f"la propuesta se nombra y no cambia el nivel [{etq}]")
    else:
        aud.falla(f"peso de la propuesta [{etq}]", str(r))
    t = page.evaluate("() => { const p = estado.planos.find((x) => x.localidad === 'Comuy'); const [w, s, e, n] = p.bounds_wgs84;"
                      " consultar(w + (e - w) * .3, (s + n) / 2, 'Prueba'); return document.querySelector('#bloque-propuesta')?.innerText || ''; }")
    if "no trae ninguna zona ligada al agua" in " ".join(t.split()) and "no significa" in t:
        aud.ok(f"Comuy dice que su plano no trae zonas de agua [{etq}]")
    else:
        aud.falla(f"plano sin zonas de agua [{etq}]", t[:200])


def dibujos(page, aud, etq, region):
    """Cada capa del mapa dice qué es al tocarla."""
    for cid in list(CAPAS.values()) + ["cap-puntos", "cap-calles", "cap-doc"]:
        casilla(page, cid, False)
    for capa, cid in CAPAS.items():
        if not page.evaluate("(c) => !!estado.mapa.getLayer(c)", capa):
            continue
        fuente = capa.split("-")[0]
        casilla(page, cid, True)
        c = page.evaluate("""(id) => {
            const fc = { ar: estado.areasRiesgo, lam: estado.laminas, sar: estado.sar, gore: estado.gore,
                         jrc: estado.jrc, camp: estado.campamentos, prop: estado.propuestas,
                         dga: estado.zonasDga, est: estado.estudioRio }[id];
            for (const f of [...fc.features].sort((a, b) => (b.properties.hectareas || 0) - (a.properties.hectareas || 0))) {
              const poli = f.geometry.type === 'Polygon' ? f.geometry.coordinates : f.geometry.coordinates[0];
              const a = poli[0]; let w = 180, e = -180, s = 90, n = -90;
              for (const [x, y] of a) { w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y); }
              for (let i = 1; i < 12; i++) for (let j = 1; j < 12; j++) {
                const x = w + (e - w) * i / 12, y = s + (n - s) * j / 12, d = (e - w) / 40;
                if ([[0, 0], [d, 0], [-d, 0], [0, d], [0, -d]].every(([p, q]) =>
                  poligonosQueContienen(x + p, y + q, { features: [f] }).length)) return [x, y];
              }
            }
            return null; }""", fuente)
        if not c:
            print(f"  (sin polígonos en {capa}, {region})")
            casilla(page, cid, False)
            continue
        page.evaluate("(c) => { estado.mapa.jumpTo({ center: c, zoom: 16 }); }", c)
        try:
            page.wait_for_function("([c, p]) => estado.mapa.queryRenderedFeatures(estado.mapa.project(p), { layers: [c] }).length > 0",
                                   arg=[capa, c], timeout=30000)
            tocar(page, *c)
            page.wait_for_function("() => document.querySelector('.maplibregl-popup .globo')?.innerText.length > 40", timeout=20000)
            t = page.locator(".maplibregl-popup").inner_text()
            if "undefined" in t or "null" in t or "¿Se inunda este punto?" not in t:
                aud.falla(f"globo de {capa} en {region} [{etq}]", " ".join(t.split())[:200])
            else:
                aud.ok(f"globo de {capa} en {region} [{etq}]", " ".join(t.split())[:90])
        except Exception as ex:
            aud.falla(f"globo de {capa} en {region} [{etq}]", " ".join(str(ex).split())[:160])
        casilla(page, cid, False)


def sin_senal(page, ctx, aud, base, etq):
    abrir(page, base, "araucania")
    page.wait_for_function("() => navigator.serviceWorker.controller !== null", timeout=60000)
    page.wait_for_function("async () => true")
    for _ in range(60):
        if page.evaluate("async () => !!(await caches.match('data/araucania/propuestas/zonas-agua.geojson'))"):
            break
        page.wait_for_timeout(1000)
    ctx.set_offline(True)
    try:
        abrir(page, base, "araucania")
        n = page.evaluate("([, lon, lat]) => evaluar(lon, lat).propuestas.length", ROTULOS[0])
        if n:
            aud.ok(f"las zonas propuestas responden sin señal [{etq}]")
        else:
            aud.falla(f"sin señal [{etq}]", "las zonas propuestas no están")
    except Exception as ex:
        aud.falla(f"sin señal [{etq}]", " ".join(str(ex).split())[:200])
    ctx.set_offline(False)


# (localidad, longitud, latitud, código). Dónde está impreso cada código en el plano.
ROTULOS = [
    ("Galvarino", -72.794156, -38.410035, "AR-3"),
    ("Galvarino", -72.771493, -38.411701, "AR-2"),
    ("Pucón", -72.002659, -39.28954, "ZPBCL"),
    ("Barros Arana", -72.92746, -38.988947, "R-1"),
    ("Hualpín", -73.192643, -39.080631, "R-1"),
    ("Teodoro Schmidt", -73.089411, -38.999035, "R-1"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", choices=["escritorio", "movil"])
    ap.add_argument("--capturas", type=Path, default=CAPTURAS)
    a = ap.parse_args()
    a.capturas.mkdir(parents=True, exist_ok=True)
    base, httpd = servir(WEB)
    aud = Auditoria()
    perfiles = {"escritorio": {"viewport": {"width": 1280, "height": 860}},
                "movil": {"viewport": {"width": 375, "height": 812}, "is_mobile": True,
                          "has_touch": True, "device_scale_factor": 2}}
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for etq, k in perfiles.items():
            if a.solo and a.solo != etq:
                continue
            print(f"\n--- {etq} ---")
            ctx = nav.new_context(**k)
            page = ctx.new_page()
            page.set_default_timeout(30000)
            errores = []
            page.on("pageerror", lambda e: errores.append(str(e)))
            abrir(page, base, "araucania")
            propuestas(page, aud, etq, a.capturas)
            for region in ("araucania", "nuble", "biobio"):
                abrir(page, base, region)
                dibujos(page, aud, etq, region)
            sin_senal(page, ctx, aud, base, etq)
            if errores:
                aud.falla(f"errores de JavaScript [{etq}]", "; ".join(errores[:3]))
            ctx.close()
        nav.close()
    httpd.shutdown()
    sys.exit(1 if aud.resumen() else 0)


if __name__ == "__main__":
    main()
