"""Los planos sobre el mapa, mirados en un navegador: ¿se entienden?

Qué mide: que al mostrar un plano aparezcan su título, el aviso de que los colores son usos
de suelo y su leyenda; que el toque responda la zona correcta; que todo dibujo del mapa
diga qué es al tocarlo, en las tres regiones; y que un plano ya visto siga entero sin señal.
Cómo sabría que se equivoca: las zonas esperadas no salen del visor, son puntos donde el
código está impreso en el plano.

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

VER = [("Cajón (lámina 2 de 2)", "vilcun"), ("Pucón (ciudad y península)", "pucon"),
       ("Galvarino", "galvarino")]
# capa → casilla que la enciende
CAPAS = {"ar-fill": "cap-areas", "lam-fill": "cap-derivadas", "sar-fill": "cap-sar",
         "gore-fill": "cap-gore", "jrc-fill": "cap-jrc", "camp-fill": "cap-camp"}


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


def quieto(page):
    page.wait_for_function("() => !estado.mapa.isMoving()", timeout=30000)


def punto_de_zona(page, corto, codigo, agua=False):
    """Una celda rodeada por celdas iguales, según la grilla publicada."""
    return page.evaluate("""async ([corto, codigo, agua]) => {
        const p = estado.planos.find((q) => q.corto === corto);
        const ley = (await cargarLeyendas()).planos[p.archivo].leyenda;
        const g = await cargarZonas(p);
        const f = ley.find((x) => agua ? x.grupo === 'agua' && g.riesgos.includes(x.id) : x.codigo === codigo);
        const [w, s, e, n] = p.bounds_wgs84;
        const si = (v) => v && (agua ? v.dentro.includes(f.id) : v.zona === f.id && !v.dentro.length && !v.borde.length);
        for (let i = 40; i < 260; i++) for (let j = 30; j < 260; j++) {
          const lon = w + (e - w) * i / 300, lat = s + (n - s) * j / 300;
          const d = (e - w) / 300;
          if ([[0, 0], [d, 0], [-d, 0], [0, d], [0, -d]].every(([a, b]) =>
            si(leerZona(g, p.bounds_wgs84, lon + a, lat + b)))) return { lon, lat, nombre: f.nombre };
        }
        return null; }""", [corto, codigo, agua])


def planos(page, aud, etq, capturas):
    casilla(page, "cap-planos", True)
    for corto, clave in VER:
        page.evaluate("""(c) => { const p = estado.planos.find((q) => q.corto === c);
            planoElegido = p.archivo; const [w, s, e, n] = p.bounds_wgs84;
            estado.mapa.fitBounds([[w, s], [e, n]], { padding: 10, animate: false, minZoom: 11.2 }); }""", corto)
        try:
            page.wait_for_function("(c) => document.querySelector('#leyenda-plano:not([hidden]) #lp-titulo')"
                                   "?.innerText.includes(c) && document.querySelectorAll('#leyenda-plano .lp-lista li').length > 3",
                                   arg=corto.split(" (")[0], timeout=30000)
        except Exception:
            aud.falla(f"leyenda de {corto} [{etq}]", page.evaluate(
                "() => document.querySelector('#leyenda-plano').innerText.slice(0, 200)"))
            continue
        t = page.locator("#leyenda-plano").inner_text()
        for debe in ("no rige", "usos de suelo", "No son riesgo de inundación", "PDF oficial", "tiene que ver con agua"):
            if debe.lower() not in t.lower():
                aud.falla(f"leyenda de {corto} [{etq}]", f"no dice «{debe}»")
        # Las de agua van primero.
        orden = page.evaluate("() => [...document.querySelectorAll('#leyenda-plano h4')].map(h => h.innerText)")
        if "agua" in orden[0]:
            aud.ok(f"leyenda de {corto} [{etq}]", f"{len(orden)} grupos, agua primero")
        else:
            aud.falla(f"leyenda de {corto} [{etq}]", f"el agua no va primero: {orden}")
        ancho = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
        if ancho > 1:
            aud.falla(f"ancho con {corto} [{etq}]", f"la página se corre {ancho} px al lado")
        try:
            page.wait_for_function("() => estado.mapa.areTilesLoaded()", timeout=15000)
        except Exception:
            pass
        q = punto_de_zona(page, corto, None, agua=True)
        if q:
            tocar(page, q["lon"], q["lat"])
            try:
                page.wait_for_function("(n) => document.querySelector('.maplibregl-popup')?.innerText.includes(n)",
                                       arg=q["nombre"][:40], timeout=20000)
                aud.ok(f"tocar un área de agua en {corto} [{etq}]", q["nombre"][:50])
            except Exception:
                aud.falla(f"tocar un área de agua en {corto} [{etq}]", page.evaluate(
                    "() => document.querySelector('.maplibregl-popup')?.innerText || 'no abrió globo'")[:200])
        page.evaluate("() => document.querySelector('#mapa').scrollIntoView({ block: 'start' })")
        page.wait_for_timeout(600)
        page.screenshot(path=str(capturas / f"plano_{clave}_{etq}.png"))
        page.evaluate("() => document.querySelector('#leyenda-plano').scrollIntoView({ block: 'start' })")
        page.wait_for_timeout(300)
        page.locator("#leyenda-plano").screenshot(path=str(capturas / f"leyenda_{clave}_{etq}.png"))
    # Un plano sin áreas de agua lo dice, y aclara qué no significa.
    page.evaluate("""() => { const p = estado.planos.find((q) => q.corto === 'Comuy'); planoElegido = p.archivo;
        const [w, s, e, n] = p.bounds_wgs84; estado.mapa.fitBounds([[w, s], [e, n]], { padding: 10, animate: false }); }""")
    try:
        page.wait_for_function("() => /no trae áreas inundables[^]*no significa que acá no se inunde/i"
                               ".test(document.querySelector('#leyenda-plano').innerText)", timeout=20000)
        aud.ok(f"Comuy dice que no trae áreas inundables [{etq}]")
    except Exception:
        aud.falla(f"plano sin agua [{etq}]", "no lo dice")
    q = punto_de_zona(page, "Comuy", "ZEE")
    tocar(page, q["lon"], q["lat"])
    try:
        page.wait_for_function("() => /ZEE[^]*Zona equipamiento/.test(document.querySelector('.maplibregl-popup')?.innerText)",
                               timeout=20000)
        aud.ok(f"tocar una zona dice su código y su nombre [{etq}]")
    except Exception:
        aud.falla(f"tocar una zona [{etq}]", "no dice ZEE · Zona equipamiento")
    # Desde el globo se consulta el punto.
    page.click(".globo-consultar")
    page.wait_for_function("() => !!(estado.ultimo && document.querySelector('#respuesta .veredicto'))", timeout=20000)
    aud.ok(f"desde el globo se consulta el punto [{etq}]")
    casilla(page, "cap-planos", False)
    page.wait_for_function("() => document.querySelector('#leyenda-plano').hidden", timeout=10000)
    aud.ok(f"al apagar los planos se va la leyenda [{etq}]")


def zonas_a_mano(page, aud, etq):
    """Las zonas donde el plano tiene el código impreso, leídas por el visor."""
    r = page.evaluate("""async (casos) => {
        const malos = [];
        for (const [corto, lon, lat, codigo] of casos) {
          const p = estado.planos.find((q) => q.corto === corto);
          const ley = (await cargarLeyendas()).planos[p.archivo].leyenda;
          const v = leerZona(await cargarZonas(p), p.bounds_wgs84, lon, lat);
          const f = v && ley.find((x) => x.id === v.zona);
          if (!f || f.codigo !== codigo) malos.push(`${corto} ${codigo}: ${f ? f.codigo : v && v.zona}`);
        }
        return malos; }""", ZONAS_IMPRESAS)
    if r:
        aud.falla(f"zonas con el código impreso [{etq}]", "; ".join(r))
    else:
        aud.ok(f"zonas con el código impreso [{etq}]", f"{len(ZONAS_IMPRESAS)} de {len(ZONAS_IMPRESAS)}")


def dibujos(page, aud, etq, region):
    """Cada capa del mapa dice qué es al tocarla."""
    for cid in list(CAPAS.values()) + ["cap-planos", "cap-puntos", "cap-doc"]:
        casilla(page, cid, False)
    for capa, cid in CAPAS.items():
        if not page.evaluate("(c) => !!estado.mapa.getLayer(c)", capa):
            continue
        fuente = capa.split("-")[0]
        casilla(page, cid, True)
        c = page.evaluate("""(id) => {
            const fc = { ar: estado.areasRiesgo, lam: estado.laminas, sar: estado.sar, gore: estado.gore,
                         jrc: estado.jrc, camp: estado.campamentos }[id];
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
    page.wait_for_timeout(1500)
    ver = """() => { const p = estado.planos.find((q) => q.corto === 'Comuy');
        const [w, s, e, n] = p.bounds_wgs84; estado.mapa.fitBounds([[w, s], [e, n]], { animate: false }); }"""
    page.evaluate(ver)
    casilla(page, "cap-planos", True)
    lista = "() => document.querySelectorAll('#leyenda-plano .lp-lista li').length > 3 && estado.mapa.areTilesLoaded()"
    page.wait_for_function(lista, timeout=60000)
    page.wait_for_timeout(2500)
    ctx.set_offline(True)
    try:
        abrir(page, base, "araucania")
        page.evaluate(ver)
        casilla(page, "cap-planos", True)
        page.wait_for_function("() => document.querySelectorAll('#leyenda-plano .lp-lista li').length > 3", timeout=30000)
        q = punto_de_zona(page, "Comuy", "ZEE")
        tocar(page, q["lon"], q["lat"])
        page.wait_for_function("() => /ZEE/.test(document.querySelector('.maplibregl-popup')?.innerText)", timeout=20000)
        aviso = page.evaluate("() => elEstado().textContent")
        if "no se pudo cargar" in aviso:
            aud.falla(f"plano ya visto, sin señal [{etq}]", aviso)
        else:
            aud.ok(f"plano ya visto, sin señal [{etq}]", "imagen, leyenda y zona")
    except Exception as ex:
        aud.falla(f"plano ya visto, sin señal [{etq}]", " ".join(str(ex).split())[:200])
    ctx.set_offline(False)


# (plano, longitud, latitud, código impreso ahí). La posición sale del rótulo en el PDF y de
# la georreferenciación del script 08, no de la grilla que se está probando.
ZONAS_IMPRESAS = [
    ("TraiguÃ©n", -72.676435, -38.26289, "P"),
    ("TraiguÃ©n", -72.680611, -38.249624, "EE1"),
    ("Galvarino", -72.781178, -38.411099, "Z-AV"),
    ("Comuy", -72.96118, -39.027258, "ZEC"),
    ("PitrufquÃ©n", -72.624103, -38.992545, "ZAV"),
    ("PitrufquÃ©n", -72.63457, -38.979971, "ZPI"),
    ("PucÃ³n (ciudad y penÃ\xadnsula)", -71.952564, -39.286202, "ZH2"),
    ("PucÃ³n (ciudad y penÃ\xadnsula)", -71.980112, -39.283046, "ZH3"),
    ("PucÃ³n (ciudad y penÃ\xadnsula)", -71.975739, -39.272584, "ZT3"),
    ("Barros Arana", -72.934049, -38.984619, "ZAPI"),
    ("Barros Arana", -72.919664, -38.988773, "ZIS"),
    ("HualpÃ\xadn", -73.188536, -39.081492, "ZAV"),
    ("Teodoro Schmidt", -73.094674, -39.002682, "ZE"),
    ("CajÃ³n (lÃ¡mina 1 de 2)", -72.508258, -38.67633, "PU"),
    ("CajÃ³n (lÃ¡mina 2 de 2)", -72.489555, -38.68093, "PU"),
    ("CajÃ³n (lÃ¡mina 2 de 2)", -72.504426, -38.680672, "BNUP"),
    ("VilcÃºn (lÃ¡mina 1 de 2)", -72.215616, -38.670231, "PU"),
    ("VilcÃºn (lÃ¡mina 2 de 2)", -72.206407, -38.673562, "ZR2"),
    ("VilcÃºn (lÃ¡mina 2 de 2)", -72.226879, -38.669636, "ZAV1"),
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
            zonas_a_mano(page, aud, etq)
            planos(page, aud, etq, a.capturas)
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
