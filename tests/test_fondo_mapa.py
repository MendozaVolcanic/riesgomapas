"""El fondo de mapa propio: que los archivos sean legibles y estén conectados."""
import gzip
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FONDO = RAIZ / "web/data/araucania/fondo"
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("fondo_mapa", RAIZ / "scripts/27_fondo_mapa.py")
fm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fm)
INDICE = json.loads((FONDO / "indice.json").read_text(encoding="utf-8"))
SW = (RAIZ / "web/sw.js").read_text(encoding="utf-8")


def abrir(nombre):
    b = (FONDO / INDICE[nombre]["archivo"]).read_bytes()
    c = fm.leer_cabecera(b)
    ent = {}

    def bajar(ini, largo):
        for e in fm.leer_directorio(b[ini:ini + largo]):
            if e[1] == 0:
                bajar(c["hojas"] + e[3], e[2])
            else:
                for k in range(e[1]):
                    ent[e[0] + k] = b[c["datos"] + e[3]:c["datos"] + e[3] + e[2]]
    bajar(c["raiz"], c["raiz_n"])
    return b, c, ent


def capas(tesela):
    return {next(d for k, d, _ in fm.campos(v) if k == 1).decode()
            for n, v, _ in fm.campos(gzip.decompress(tesela)) if n == 3}


# Valores publicados en la especificación de PMTiles 3.
@pytest.mark.parametrize("zxy,esperado", [
    ((0, 0, 0), 0), ((1, 0, 0), 1), ((1, 0, 1), 2), ((1, 1, 1), 3), ((1, 1, 0), 4),
    ((2, 0, 0), 5), ((12, 3423, 1763), 19078479)])
def test_numero_de_tesela(zxy, esperado):
    assert fm.id_tesela(*zxy) == esperado


def test_directorio_ida_y_vuelta():
    e = [(5, 1, 100, 0), (6, 3, 50, 100), (90, 1, 7, 0), (400, 1, 300, 150)]
    assert fm.leer_directorio(fm.escribir_directorio(e)) == e


@pytest.mark.parametrize("nombre", ["base", "detalle"])
def test_archivo_coincide_con_el_indice(nombre):
    b, c, ent = abrir(nombre)
    assert len(b) == INDICE[nombre]["bytes"]
    assert len(ent) == INDICE[nombre]["teselas"] == c["dirigidas"]
    assert (c["zmin"], c["zmax"]) == (INDICE[nombre]["zmin"], INDICE[nombre]["zmax"])
    # GitHub rechaza archivos sobre 100 MB y avisa desde 50.
    assert len(b) < 50_000_000


def test_cada_comuna_tiene_calles_en_el_detalle():
    _, _, ent = abrir("detalle")
    sin = []
    for nombre, g in fm.comunas().items():
        p = g.representative_point()
        z = INDICE["detalle"]["zmax"]
        ids = fm.teselas_de(p.buffer(0.05), z)
        if not any("roads" in capas(ent[t]) for t in ids if t in ent):
            sin.append(nombre)
    assert not sin


def test_no_van_las_capas_que_no_se_dibujan():
    _, _, ent = abrir("detalle")
    vistas = set().union(*(capas(t) for t in list(ent.values())[::50]))
    assert "roads" in vistas and "water" in vistas
    assert not vistas & {x.decode() for x in fm.FUERA}


def test_el_service_worker_guarda_la_base_vigente():
    """Si cambia la fecha del mapa y no regiones.js, el fondo desaparece sin señal."""
    from test_regiones import archivos_guardados
    a = archivos_guardados("araucania")
    assert f"data/araucania/fondo/{INDICE['base']['archivo']}" in a
    assert not any("detalle" in x for x in a)      # ése lo elige la persona


def test_publicar_no_borra_las_zonas_guardadas():
    js = (RAIZ / "web/fondo.js").read_text(encoding="utf-8")
    nombre = re.search(r"CACHE_ZONAS = '([^']+)'", js).group(1)
    assert f"CACHE_ZONAS = '{nombre}'" in SW
    assert "n !== CACHE_ZONAS" in SW


def test_el_visor_no_pide_teselas_a_openstreetmap():
    for f in ("app.js", "fondo.js", "index.html"):
        assert "tile.openstreetmap" not in (RAIZ / "web" / f).read_text(encoding="utf-8")


def test_atribucion_y_letras():
    js = (RAIZ / "web/fondo.js").read_text(encoding="utf-8")
    assert "openstreetmap.org/copyright" in js and "© OpenStreetMap" in js
    for f in set(re.findall(r"'(Noto Sans \w+)'", js)):
        assert (RAIZ / "web/vendor/fuentes" / f / "0-255.pbf").exists()
        assert f"'vendor/fuentes/{f}/0-255.pbf'" in SW
        # El bloque de comillas y rayas tipográficas existe, aunque vacío: sin él se perdían rótulos en Biobío.
        assert (RAIZ / "web/vendor/fuentes" / f / "8192-8447.pbf").read_bytes().startswith(b"\x0a")
        assert f"'vendor/fuentes/{f}/8192-8447.pbf'" in SW


def test_todas_las_letras_de_los_rotulos_estan_en_la_tipografia():
    """Sólo se publica el bloque 0-255. Un nombre dibujado con otra letra
    pediría un archivo que no existe, y con él se cae el rótulo."""
    # Los que el estilo no dibuja: países lejanos y transbordadores.
    no_dibujados = {"country", "ferry"}
    malos = set()
    for archivo in ("base", "detalle"):
        for tes in set(abrir(archivo)[2].values()):
            for _, v, _ in fm.campos(gzip.decompress(tes)):
                c = list(fm.campos(v))
                claves = [d.decode() for k, d, _ in c if k == 3]
                valores = [next((s.decode() for q, s, _ in fm.campos(d) if q == 1), None)
                           for k, d, _ in c if k == 4]
                if not any(x and any(ord(y) > 255 for y in x) for x in valores):
                    continue
                for k, d, _ in c:
                    if k != 2:
                        continue
                    et = next((list(fm.varints(w)) for q, w, _ in fm.campos(d) if q == 2), [])
                    p = {claves[a]: valores[b] for a, b in zip(et[::2], et[1::2])}
                    n = p.get("name") or ""
                    if any(ord(y) > 255 for y in n) and p.get("kind") not in no_dibujados:
                        malos.add((n, p.get("kind")))
    assert not malos
