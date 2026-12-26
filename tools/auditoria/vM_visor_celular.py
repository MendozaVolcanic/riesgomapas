"""Mide el visor en un celular de 375 px, en un navegador real (Chromium).

Por qué existe: el visor se usa sobre todo desde el celular, y la auditoría e2e
sólo miraba ahí una cosa, que la página no desborde a lo ancho. Un botón de
30 px que no se acierta con el dedo, o una respuesta que aparece fuera de la
pantalla mientras uno mira el mapa, no desbordan nada y pasaban de largo.

Preguntas del instrumento:
  (1) Qué mide. A 375 x 812, con toque: desborde horizontal; controles visibles
      de menos de 44 px de alto o de ancho (salvo enlaces dentro de un párrafo,
      que la norma WCAG 2.5.8 exime); texto de menos de 12 px; si después de
      buscar, de tocar el mapa y de apretar «Ver en el mapa» lo que la persona
      necesita ver (el veredicto o el mapa) queda dentro de la pantalla; si
      «Compartir» entrega el texto de la ficha.
  (2) Cómo sabría que se equivoca. Con `--control` se inyecta un CSS que
      fabrica tres defectos (un botón de 20 px, una franja de 600 px de ancho,
      texto de 9 px) y el instrumento tiene que denunciar los tres. Si no los
      denuncia, sus números no valen nada.

La geocodificación por Nominatim se intercepta con una respuesta fija (centro
de Temuco): así se prueba el botón «Buscar» sin depender de la red ni cargar
un servicio gratuito con pruebas.

Uso:
    python tools/auditoria/vM_visor_celular.py --salida docs/auditorias/2026-12-05-celular/antes
    python tools/auditoria/vM_visor_celular.py --control
    python tools/auditoria/vM_visor_celular.py --escritorio   # misma medición a 1280

Sale 1 si hay hallazgos (o, con --control, si NO los hay). No modifica nada
fuera de la carpeta de salida.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]


def servir(directorio: Path):
    """Servidor propio con hilos, sin caché y sin service worker heredado.

    Con hilos y no el de un solo hilo de auditoria_e2e: MapLibre abre varias
    conexiones a la vez y una que queda colgada bloqueaba la carga entera.
    """
    import functools
    import http.server
    import threading

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store, must-revalidate")
            super().end_headers()

    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(H, directory=str(directorio)))
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}", httpd

MIN_TOQUE = 44      # px, WCAG 2.5.5 y guías de Apple y Android
MIN_LETRA = 12      # px

CSS_CONTROL = """
#btn-buscar { height: 20px !important; min-height: 20px !important;
              padding: 0 !important; width: 60px !important; }
.buscador::after { content: ''; display: block; width: 600px; height: 2px; }
.para-que { font-size: 9px !important; }
"""

# Se graba lo que se compartiría, en vez de abrir la hoja del sistema.
INIT = """
window.__compartido = [];
navigator.share = async (d) => { window.__compartido.push(d); };
"""

JS_MEDIR = r"""
([minToque, minLetra]) => {
  const vw = innerWidth, vh = innerHeight;
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    const cs = getComputedStyle(e);
    return cs.visibility !== 'hidden' && cs.display !== 'none' && !e.closest('[hidden]');
  };
  const nombre = (e) => {
    const t = (e.getAttribute('aria-label') || e.textContent || e.value
               || e.placeholder || e.title || '').replace(/\s+/g, ' ').trim();
    return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}`
         + `${e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : ''}`
         + ` «${t.slice(0, 32)}»`;
  };
  // Controles: lo que se toca. Un input dentro de su <label> se toca por el
  // label, así que se mide el label y no la casilla.
  const sel = 'button, a[href], input:not([type=hidden]), select, summary, [role=tab], [role=option], label.chip';
  const chicos = [];
  document.querySelectorAll(sel).forEach((e) => {
    if (!visible(e)) return;
    if (e.matches('input') && e.closest('label')) return;
    // Enlace en medio de un párrafo: exento (WCAG 2.5.8, «inline»).
    if (e.matches('a') && e.closest('p, small, figcaption, .maplibregl-ctrl-attrib-inner')) return;
    const r = e.getBoundingClientRect();
    if (r.height < minToque - 0.5 || r.width < minToque - 0.5)
      chicos.push(`${nombre(e)} ${Math.round(r.width)}x${Math.round(r.height)}`);
  });
  const letra = [];
  document.querySelectorAll('body *').forEach((e) => {
    if (!visible(e)) return;
    if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) return;
    const fs = parseFloat(getComputedStyle(e).fontSize);
    if (fs < minLetra - 0.05) letra.push(`${nombre(e)} ${fs.toFixed(1)}px`);
  });
  const anchos = [];
  document.querySelectorAll('body *').forEach((e) => {
    if (!visible(e)) return;
    const r = e.getBoundingClientRect();
    if (r.right > vw + 1 && !e.closest('.maplibregl-canvas-container, .maplibregl-map canvas'))
      anchos.push(`${nombre(e)} hasta ${Math.round(r.right)}px`);
  });
  return {
    viewport: [vw, vh],
    ancho_documento: document.documentElement.scrollWidth,
    controles_chicos: [...new Set(chicos)],
    texto_chico: [...new Set(letra)],
    elementos_anchos: anchos.slice(0, 15),
  };
}
"""

JS_EN_PANTALLA = r"""
(sel) => {
  const e = document.querySelector(sel);
  if (!e) return { existe: false };
  const r = e.getBoundingClientRect();
  const vis = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
  return { existe: true, top: Math.round(r.top), alto: Math.round(r.height),
           visible_px: Math.round(vis),
           fraccion: r.height ? +(vis / Math.min(r.height, innerHeight)).toFixed(2) : 0 };
}
"""


class Registro:
    def __init__(self):
        self.hallazgos: list[str] = []
        self.medidas: dict = {}

    def falla(self, que: str):
        self.hallazgos.append(que)
        print(f"  [X] {que}")

    def ok(self, que: str):
        print(f"  [OK] {que}")


def medir_layout(page, reg: Registro, etapa: str, ancho: int, tactil: bool = True):
    """Sin pantalla táctil (escritorio), 44 px y 12 px se informan, no se
    denuncian: son criterios de dedo, y la vista grande no se tocó a propósito."""
    m = page.evaluate(JS_MEDIR, [MIN_TOQUE, MIN_LETRA])
    reg.medidas[etapa] = m
    if m["ancho_documento"] > ancho:
        reg.falla(f"[{etapa}] desborda a lo ancho: {m['ancho_documento']} px > {ancho}; "
                  f"{'; '.join(m['elementos_anchos'][:4])}")
    else:
        reg.ok(f"[{etapa}] sin desborde horizontal")
    marcar = reg.falla if tactil else (lambda t: print(f"  [i] {t}"))
    if m["controles_chicos"]:
        marcar(f"[{etapa}] {len(m['controles_chicos'])} controles bajo {MIN_TOQUE} px: "
                  + "; ".join(m["controles_chicos"][:8]))
    else:
        reg.ok(f"[{etapa}] todos los controles visibles miden {MIN_TOQUE} px o más")
    if m["texto_chico"]:
        marcar(f"[{etapa}] {len(m['texto_chico'])} textos bajo {MIN_LETRA} px: "
                  + "; ".join(m["texto_chico"][:6]))
    else:
        reg.ok(f"[{etapa}] ningún texto bajo {MIN_LETRA} px")


def en_pantalla(page, sel: str) -> dict:
    return page.evaluate(JS_EN_PANTALLA, sel)


def exigir_en_pantalla(page, reg: Registro, sel: str, que: str, minimo=0.5):
    p = en_pantalla(page, sel)
    reg.medidas[f"en_pantalla {que}"] = p
    if not p.get("existe"):
        reg.falla(f"{que}: no existe {sel}")
    elif p["fraccion"] < minimo:
        reg.falla(f"{que}: {sel} queda fuera de la pantalla "
                  f"(arriba en {p['top']} px, se ve {p['visible_px']} px)")
    else:
        reg.ok(f"{que}: {sel} en pantalla ({int(p['fraccion'] * 100)} %)")


def esperar_datos(page):
    page.wait_for_function("typeof estado !== 'undefined' && estado.puntos && estado.mapa"
                           " && estado.mapa.loaded()", timeout=60000)
    page.wait_for_timeout(800)


def correr(base: str, salida: Path | None, control: bool, escritorio: bool) -> Registro:  # noqa: C901
    reg = Registro()
    ancho, alto = (1280, 860) if escritorio else (375, 812)
    tiro = lambda n: salida and page.screenshot(path=str(salida / f"{n}.png"))  # noqa: E731
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        kw = {"viewport": {"width": ancho, "height": alto}}
        if not escritorio:
            kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx = nav.new_context(**kw)
        ctx.add_init_script(INIT)
        ctx.route("**/nominatim.openstreetmap.org/**", lambda r: r.fulfill(
            status=200, content_type="application/json",
            body=json.dumps([{"lat": "-38.7359", "lon": "-72.5904",
                              "display_name": "Balmaceda 500, Temuco, La Araucanía",
                              "address": {"house_number": "500", "road": "Balmaceda"},
                              "addresstype": "building", "type": "house",
                              "place_rank": 30,
                              "boundingbox": ["-38.7360", "-38.7358", "-72.5905", "-72.5903"]}])))
        page = ctx.new_page()
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        page.goto(base + "/?region=araucania", wait_until="domcontentloaded")
        if control:
            page.add_style_tag(content=CSS_CONTROL)
        esperar_datos(page)

        print("\n1. Portada")
        tiro("01-portada")
        medir_layout(page, reg, "portada", ancho, not escritorio)
        m = en_pantalla(page, "#mapa")
        reg.medidas["mapa en portada"] = m
        print(f"  [i] el mapa empieza a {m['top']} px de la parte de arriba "
              f"(pantalla de {alto}); se ve {m['visible_px']} px")
        if salida:
            page.screenshot(path=str(salida / "01b-portada-completa.png"), full_page=True)

        print("\n2. Capas abiertas")
        page.click(".capas-plegable > summary")
        page.wait_for_timeout(300)
        page.locator(".capas-plegable").scroll_into_view_if_needed()
        tiro("02-capas")
        medir_layout(page, reg, "capas abiertas", ancho, not escritorio)
        page.click(".capas-plegable > summary")

        print("\n3. Buscar una dirección con el botón")
        page.evaluate("scrollTo(0, 0)")
        page.fill("#q", "Balmaceda 500, Temuco")
        page.click("#btn-buscar")
        page.wait_for_selector("#respuesta:not(.oculto) .veredicto", timeout=20000)
        page.wait_for_timeout(1200)
        tiro("03-buscar-veredicto")
        exigir_en_pantalla(page, reg, "#respuesta .veredicto", "tras Buscar, el veredicto")
        medir_layout(page, reg, "veredicto", ancho, not escritorio)

        print("\n4. Compartir")
        page.click("#btn-compartir-corto")
        page.wait_for_timeout(300)
        comp = page.evaluate("window.__compartido")
        if comp and "Temuco" in (comp[-1].get("text") or ""):
            reg.ok(f"Compartir entrega la ficha ({len(comp[-1]['text'])} caracteres)")
        else:
            reg.falla(f"Compartir no entregó la ficha: {comp!r}"[:200])

        print("\n5. Detalle y fuentes")
        page.click("#btn-ver-detalle")
        page.wait_for_timeout(500)
        page.evaluate("scrollTo(0, 0)")
        tiro("05-detalle")
        medir_layout(page, reg, "detalle", ancho, not escritorio)
        if salida:
            page.screenshot(path=str(salida / "05b-detalle-completo.png"), full_page=True)

        print("\n6. «Ver en el mapa» desde el detalle")
        page.click("#btn-centrar")
        page.wait_for_timeout(1500)
        tiro("06-ver-en-mapa")
        exigir_en_pantalla(page, reg, "#mapa", "tras «Ver en el mapa», el mapa", 0.6)

        print("\n7. Tocar el mapa")
        page.click("#tab-respuesta")
        page.locator("#mapa").scroll_into_view_if_needed()
        page.wait_for_timeout(600)
        caja = page.locator("#mapa").bounding_box()
        antes = page.evaluate("document.querySelector('#respuesta').textContent")
        # Un toque en el borde izquierdo del mapa, lejos del marcador central.
        page.mouse.click(caja["x"] + 40, caja["y"] + caja["height"] * 0.35)
        page.wait_for_timeout(1500)
        despues = page.evaluate("document.querySelector('#respuesta').textContent")
        tiro("07-tocar-mapa")
        if antes == despues:
            print("  [i] el toque cayó sobre una capa con popup; no hubo consulta nueva")
        else:
            exigir_en_pantalla(page, reg, "#respuesta .veredicto", "tras tocar el mapa, el veredicto")

        if errores:
            reg.falla(f"errores de JavaScript: {errores[:3]}")
        ctx.close()
        nav.close()
    return reg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, help="carpeta para capturas y medidas")
    ap.add_argument("--control", action="store_true",
                    help="fabrica tres defectos y exige que se denuncien")
    ap.add_argument("--escritorio", action="store_true", help="medir a 1280 x 860")
    ap.add_argument("--web", type=Path, default=RAIZ / "web",
                    help="carpeta del visor a medir (para medir una versión anterior)")
    a = ap.parse_args()
    salida = a.salida
    if salida:
        salida = salida if salida.is_absolute() else RAIZ / salida
        salida.mkdir(parents=True, exist_ok=True)
    base, httpd = servir(a.web)
    try:
        reg = correr(base, salida, a.control, a.escritorio)
    finally:
        httpd.shutdown()
    if salida:
        (salida / "medidas.json").write_text(json.dumps(
            {"hallazgos": reg.hallazgos, "medidas": reg.medidas},
            ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(reg.hallazgos)} hallazgos")
    if a.control:
        esperados = {"bajo 44 px": "btn-buscar", "desborda a lo ancho": "",
                     "bajo 12 px": "para-que"}
        faltan = [k for k, aguja in esperados.items()
                  if not any(k in h and aguja in h for h in reg.hallazgos)]
        if faltan:
            print(f"CONTROL ROJO NO DETECTADO: {faltan}. El instrumento no sirve.")
            sys.exit(1)
        print("Control: los tres defectos fabricados se denunciaron.")
        sys.exit(0)
    sys.exit(1 if reg.hallazgos else 0)


if __name__ == "__main__":
    main()
