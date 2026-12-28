"""La guía ciudadana sólo enlaza a fuentes oficiales, y cada afirmación tiene la suya.

Por qué existe: la guía (docs/GUIA_CIUDADANA.md y su resumen web/que-hacer.html)
le dice a una persona a quién reclamar y qué derechos tiene. Un error legal ahí le
hace daño a quien la usa. La defensa es que todo lo que afirma se pueda comprobar
en el texto oficial: la ley en la BCN, la página del organismo. Un enlace a un
blog de abogados o a la prensa no es fuente, aunque diga lo mismo.

Las dos preguntas del instrumento:
  - Qué mide: que todo enlace de la guía y de la página vaya a un dominio del
    Estado de Chile; que cada referencia [Fn] citada exista en la tabla de
    fuentes con su fecha de consulta; que la página funcione sin red (sin
    recursos externos y precacheada por el service worker).
  - Cómo sabría que se equivoca: las pruebas `test_control_*` fabrican el
    defecto (un enlace a un dominio privado, una cita sin fuente, una fuente sin
    fecha) y exigen que el detector lo denuncie. Si un control pasa en verde
    sin denunciar, el detector está ciego.
"""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parent.parent
GUIA = RAIZ / "docs" / "GUIA_CIUDADANA.md"
PAGINA = RAIZ / "web" / "que-hacer.html"
SW = RAIZ / "web" / "sw.js"

# Dominios oficiales aceptados. Se nombran uno por uno en vez de aceptar todo
# «.cl»: un estudio de abogados también es .cl. `gob.cl` cubre los ministerios y
# servicios (mop.gob.cl, dga.mop.gob.cl, minvu.gob.cl, chileatiende.gob.cl...).
OFICIALES = (
    "gob.cl",
    "bcn.cl",                  # Biblioteca del Congreso Nacional (Ley Chile)
    "leychile.cl",
    "senapred.cl",
    "contraloria.cl",
    "consejotransparencia.cl",
    "portaltransparencia.cl",
    "minvu.cl",
    "diariooficial.interior.gob.cl",
    "pjud.cl",                 # Poder Judicial (sentencias de la Corte Suprema)
    # Municipios: se agregan uno por uno, sólo los que la guía cita. Un dominio
    # municipal no termina en gob.cl, así que no lo cubre la regla general.
    "temuco.cl",
)

RE_URL = re.compile(r"https?://[^\s)\]>\"'<]+")


def _host_oficial(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in OFICIALES)


def enlaces_no_oficiales(texto: str) -> list[str]:
    """Devuelve los enlaces del texto cuyo dominio no es oficial."""
    return [u for u in RE_URL.findall(texto) if not _host_oficial(u.rstrip(".,;"))]


def citas_sin_fuente(texto: str) -> list[str]:
    """Referencias [Fn] usadas en el cuerpo que no están en la tabla de fuentes."""
    cuerpo, _, tabla = texto.partition("## Fuentes")
    # «[F2]» o «[F2, art. 116]»: la referencia puede llevar el artículo.
    usadas = set(re.findall(r"\[F(\d+)[\],]", cuerpo))
    definidas = set(re.findall(r"^\|\s*F(\d+)\s*\|", tabla, re.M))
    return sorted(usadas - definidas, key=int)


def fuentes_sin_fecha(texto: str) -> list[str]:
    """Filas de la tabla de fuentes sin URL o sin fecha de consulta AAAA-MM-DD."""
    _, _, tabla = texto.partition("## Fuentes")
    malas = []
    for fila in re.findall(r"^\|\s*F\d+\s*\|.*$", tabla, re.M):
        if not RE_URL.search(fila) or not re.search(r"\b20\d\d-\d\d-\d\d\b", fila):
            malas.append(fila[:80])
    return malas


# ---------------------------------------------------------------- la guía


def test_la_guia_existe_y_tiene_tabla_de_fuentes():
    texto = GUIA.read_text(encoding="utf-8")
    assert "## Fuentes" in texto
    assert re.search(r"^\|\s*F1\s*\|", texto, re.M), "la tabla de fuentes está vacía"


def test_la_guia_solo_enlaza_a_organismos_oficiales():
    malos = enlaces_no_oficiales(GUIA.read_text(encoding="utf-8"))
    assert not malos, f"enlaces a dominios no oficiales en la guía: {malos}"


def test_cada_cita_de_la_guia_tiene_su_fuente():
    faltan = citas_sin_fuente(GUIA.read_text(encoding="utf-8"))
    assert not faltan, f"referencias citadas que no están en la tabla de fuentes: F{faltan}"


def test_cada_fuente_tiene_url_y_fecha_de_consulta():
    malas = fuentes_sin_fecha(GUIA.read_text(encoding="utf-8"))
    assert not malas, f"fuentes sin URL o sin fecha de consulta: {malas}"


def test_la_guia_no_tiene_guiones_largos():
    for ruta in (GUIA, PAGINA):
        t = ruta.read_text(encoding="utf-8")
        assert chr(0x2014) not in t and chr(0x2013) not in t, f"guion largo o medio en {ruta.name}"


# ---------------------------------------------------------------- la página


def test_la_pagina_solo_enlaza_a_organismos_oficiales():
    html = PAGINA.read_text(encoding="utf-8")
    externos = [u for u in re.findall(r'href="([^"]+)"', html) if u.startswith("http")]
    assert externos, "la página no cita ninguna fuente oficial"
    malos = [u for u in externos if not _host_oficial(u)]
    assert not malos, f"enlaces a dominios no oficiales en la página: {malos}"


def test_la_pagina_parte_por_los_pasos_de_senapred():
    """Quien abre la guía con el agua subiendo necesita qué hacer, antes que leyes y alertas."""
    t = (RAIZ / "web/que-hacer.html").read_text(encoding="utf-8")
    durante = t[t.index('id="durante"'):t.index('id="antes"')]
    assert durante.count('class="guia-pasos"') == 2
    assert durante.index("Aléjate del agua") < durante.index("Sistema de Alerta de Emergencia")
    assert "senapred.cl/inundaciones/" in durante and "senapred.cl/tsunami/" in durante


def test_la_pagina_funciona_sin_red():
    """Sin scripts, hojas ni imágenes externas: todo lo que carga es local."""
    html = PAGINA.read_text(encoding="utf-8")
    recursos = re.findall(r'<(?:script|img|link)[^>]+(?:src|href)="([^"]+)"', html)
    externos = [r for r in recursos if r.startswith(("http:", "https:", "//"))]
    assert not externos, f"la página carga recursos de la red: {externos}"


def test_la_pagina_esta_en_el_armazon_del_service_worker():
    sw = SW.read_text(encoding="utf-8")
    armazon = sw.split("const ARMAZON", 1)[1].split("];", 1)[0]
    assert "'que-hacer.html'" in armazon, "que-hacer.html no se precachea: sin señal no abre"


def test_el_visor_enlaza_a_la_guia():
    assert 'href="que-hacer.html"' in (RAIZ / "web" / "index.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------- controles


def test_control_detecta_un_enlace_privado():
    texto = "Según [un estudio](https://www.abogados-ejemplo.cl/falta-de-servicio)."
    assert enlaces_no_oficiales(texto), "el detector no vio un dominio privado"
    # y no denuncia los oficiales (sin falsos positivos en lo que sí vale)
    assert not enlaces_no_oficiales("https://www.bcn.cl/leychile/navegar?idNorma=13560 "
                                    "https://dga.mop.gob.cl/ https://senapred.cl/")
    # un dominio que sólo termina parecido no pasa
    assert enlaces_no_oficiales("https://falsogob.cl/x https://senapred.cl.ejemplo.com/")


def test_control_detecta_una_cita_sin_fuente():
    texto = "Afirmación [F1]. Otra [F7, art. 3].\n\n## Fuentes\n\n| F1 | x | https://bcn.cl | 2026-12-06 |\n"
    assert citas_sin_fuente(texto) == ["7"]


def test_control_detecta_una_fuente_sin_fecha():
    texto = "## Fuentes\n\n| F1 | Ley | https://www.bcn.cl/x | consultada hoy |\n"
    assert fuentes_sin_fecha(texto), "el detector aceptó una fuente sin fecha"
