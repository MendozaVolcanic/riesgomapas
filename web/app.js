/* riesgomapas: el visor
 *
 * REGLA DE DECISIÓN (explícita a propósito: si el sitio le dice a alguien que su
 * casa está en riesgo, tiene que poder mostrar exactamente por qué lo dijo).
 *
 *   ALTO    ≥1 punto crítico de inundación de nivel Muy Alto/Alto a ≤300 m
 *           o ≥3 puntos de inundación de cualquier nivel a ≤300 m
 *   MEDIO   ≥1 punto crítico de inundación a ≤500 m
 *   BAJO    ningún punto a ≤500 m, pero sí alguno a ≤1500 m
 *   SIN DATO ningún punto a ≤1500 m
 *
 * "SIN DATO" NO es "seguro". Es ausencia de registro, que en comunas con poca
 * capacidad técnica municipal es exactamente lo que se espera encontrar.
 */
'use strict';

// Va en los textos que se reenvían: sin el enlace, quien recibe la ficha no
// puede comprobarla ni mirar su propia casa.
const SITIO = 'https://mendozavolcanic.github.io/riesgomapas/';
/** Con la región: sin ella, a quien lo recibe se le pregunta antes de mostrar nada. */
const enlaceSitio = () => `${SITIO}?region=${Region.id}`;
/** El mismo lugar, para quien lo reciba. Las coordenadas van después del «#», que el navegador
 *  no le manda a ningún servidor: el sitio sigue sin saber qué miró nadie. */
const enlaceLugar = (lon, lat) => `${enlaceSitio()}#punto=${lon.toFixed(5)},${lat.toFixed(5)}`;
/** Se lee al cargar, antes de que las pestañas escriban su nombre en el «#». */
const PUNTO_DEL_ENLACE = (location.hash.match(/^#punto=(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$/) || []).slice(1).map(Number);

const RADIOS = { cercano: 300, medio: 500, contexto: 1500 };
const PEGADO = 50;   // metros: con un registro a esa distancia, «no sabemos si alcanza» se lee como burla

/* Alcance: la región elegida (region.js). Su nombre, su recuadro y su lista de
 * archivos salen de regiones.js, que escribe scripts/30_regiones.py desde
 * config/regiones/. Fuera del recuadro no se responde nada, se dice que no se sabe:
 * «sin registros» leído como «no se inunda» es el error que el resto del sitio se
 * esfuerza en evitar.
 *
 * `bbox` es el alcance de las respuestas; `vista`, hasta dónde se desplaza el mapa,
 * que es el recorte del fondo propio. Los dos son [oeste, sur, este, norte].
 */
let REGION = null;
/** Carpeta de datos de la región. */
let DATOS = '';

/** Si la región publica ese archivo. No es lo mismo que no haya podido bajar. */
const tiene = (archivo) => REGION.archivos.includes(archivo);

/** Holgura del límite comunal: la simplificación del script 24 lo mueve hasta
 *  141 m. A menos de esto del borde no se afirma que un punto quedó afuera. */
const HOLGURA_LIMITE_M = 300;

/** El recuadro incluye tierra de Biobío, Los Ríos y Argentina. Con el límite
 *  comunal cargado manda ese; sin él, el recuadro, que es lo que había. */
const dentroDeRegion = (lon, lat) => {
  const [o, s, e, n] = REGION.bbox;
  if (!(lon >= o && lon <= e && lat >= s && lat <= n)) return false;
  return !estado.limites || Boolean(comunaPorLimite(lon, lat));
};

/** Límites de desplazamiento del mapa, en el formato que espera MapLibre. */
const limitesMapa = () => {
  const [o, s, e, n] = REGION.vista;
  return [[o, s], [e, n]];
};

const estado = {
  noLlego: [],          // archivos que la región tiene y no se pudieron cargar
  capasSolas: new Set(),   // las que encendió una respuesta y no la persona
  puntos: null,        // FeatureCollection de puntos críticos de inundación
  jrc: null,           // FeatureCollection mancha modelada RP100
  gore: null,          // amenaza modelada regional del GORE 2016 (~35 m)
  sar: null,           // capa B — huella de agua observada por Sentinel-1
  sarCobertura: null,  // dónde el satélite SÍ pudo mirar (imprescindible: sin
                       // esto, "no hay huella" se confunde con "no se inundó")
  sarIndice: null,     // resumen del evento y de cada pasada
  comunas: null,
  limites: null,       // límite comunal del INE (script 24)
  localidades: [],     // nombres de localidad con su caja, para buscar sin señal
  mapa: null,
  marcador: null,
  ultimo: null,        // último resultado, para compartir
  base: 'calles',      // mapa base activo: 'calles' o 'satelite'
  estadoComunas: null, // qué tiene y qué le falta a cada comuna
  propuestas: null,    // zonas de agua de planes propuestos: no rigen (script 32)
  laminas: null,       // capa A DERIVADA: láminas que vectorizamos nosotros
  areasRiesgo: null,   // capa A normativa (MINVU)
  planos: null,        // planos de PRC georreferenciados
  campamentos: null,   // campamentos MINVU en área de riesgo
  // Capa E: agua que registró la prensa o la autoridad. Sólo se dibuja; NO la
  // lee `evaluar()` ni entra al nivel ni al titular (script 23).
  documentadas: null,
  // Precisión en metros que informó el GPS del aparato, o null si la posición
  // no viene de ahí (una dirección escrita, un toque en el mapa). Decide el
  // ancho de la franja donde el veredicto no puede distinguir adentro de
  // afuera, así que arrastrar la del GPS a una dirección escrita sería mentir.
  precisionPos: null,
};

const $ = (sel) => document.querySelector(sel);
const elEstado = () => $('#estado');

/* ------------------------------------------------------------------ datos */

async function cargarJSON(ruta) {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`${ruta}: HTTP ${r.status}`);
  return r.json();
}

/** Una capa que puede no estar. Si la región no la tiene, ni se pide. */
async function opcional(archivo) {
  if (!tiene(archivo)) return null;
  try { return await cargarJSON(DATOS + archivo); } catch { /* un corte breve: se prueba otra vez */ }
  await new Promise((r) => { setTimeout(r, 700); });
  try { return await cargarJSON(DATOS + archivo); } catch { estado.noLlego.push(archivo); return null; }
}

/** Con mala señal un mapa puede no llegar. La respuesta decía «no sabemos» igual que si lo hubiera
 *  revisado, y era falso: ahora dice cuál falta y que hay que cargar de nuevo. */
const NOMBRE_ARCHIVO = {
  'areas-riesgo-inundacion.geojson': 'las áreas de riesgo del plan regulador',
  'laminas/vectorizadas.geojson': 'las zonas de los planos en papel',
  'propuestas/zonas-agua.geojson': 'los planes propuestos',
  'sar/huella-observada.geojson': 'el agua que vio el satélite', 'sar/cobertura-sar.geojson': 'por dónde pasó el satélite',
  'gore/amenaza-inundacion.geojson': 'el modelo regional', 'jrc/rp100.geojson': 'el modelo mundial',
  'calles-anegadas.geojson': 'las calles que se anegan', 'campamentos-inundacion.geojson': 'los campamentos',
  'zonas-dga.geojson': 'el estudio de la DGA', 'estudio-andalien.geojson': 'el estudio del río Andalién', 'estudio-itata.geojson': 'el estudio del río Itata',
  'tsunami-shoa.geojson': 'las cartas de tsunami', 'registros-vecinos.geojson': 'los desbordes de la región vecina',
  'territorio/comunas.geojson': 'los límites de las comunas',
};
function avisoIncompleto() {
  const xs = estado.noLlego.map((a) => NOMBRE_ARCHIVO[a]).filter(Boolean);
  return xs.length ? `<p class="aviso-fuerte incompleta"><strong>Esta respuesta está incompleta.</strong> No se
    ${xs.length > 1 ? 'pudieron' : 'pudo'} cargar ${listaEnEspanol(xs)}. Carga la página de nuevo cuando tengas mejor señal.</p>` : '';
}

/** Los elementos de una capa con ese valor, con su procedencia. Null si la región no la tiene. */
const soloDe = (fc, campo, valor) => fc && { ...fc, features: fc.features.filter((f) => f.properties[campo] === valor) };

/** Los lados donde una carta de tsunami se corta (script 39), como líneas para dibujar y medir. */
const bordesDeCarta = (fc) => ({ type: 'FeatureCollection',
  features: (fc?.procedencia?.donde_termina_la_carta || []).map((x) => ({ type: 'Feature',
    properties: { carta: x.carta, lado: x.lado, valor: x.valor },
    geometry: { type: 'MultiLineString', coordinates: x.lineas } })) });

async function cargarDatos() {
  const [puntos, comunas] = await Promise.all([
    cargarJSON(`${DATOS}puntos-criticos-inundacion.geojson`),
    cargarJSON(`${DATOS}indice-comunas.json`),
  ]);
  // Todo lo demás es opcional: si una capa falta, el sitio funciona igual y lo dice.
  // `estado.puntos` se fija al final: es la señal de que ya se puede consultar, y
  // responder con las capas a medio cargar diría «no cae» de algo que no se miró.
  const [jrc, limites, localidades, gore, pesos, areasRiesgo, planos, propuestas, laminas, estadoComunas,
    expuesta, inventario, campamentos, documentadas, sar, sarCobertura, sarIndice, calles, mapasDeOtros, zonasDga, vecinos, estudioRio, tsunami, agua] = await Promise.all([
    opcional('jrc/rp100.geojson'),
    opcional('territorio/comunas.geojson'),
    opcional('territorio/localidades.json'),
    opcional('gore/amenaza-inundacion.geojson'),
    // Pesos medidos contra inundaciones documentadas (ver modeloValidado()). Sin
    // el archivo ninguna capa de modelo sube el nivel: es la opción conservadora.
    opcional('pesos-capas.json'),
    opcional('areas-riesgo-inundacion.geojson'),
    // Qué planos propuestos hay, para enlazar su PDF oficial en la ficha.
    opcional('planos/indice.json'),
    // Las zonas de esos planos ligadas al agua. Aparte de `areasRiesgo` y nunca unidas:
    // aquéllas rigen y éstas son una propuesta.
    opcional('propuestas/zonas-agua.geojson'),
    // Capa A DERIVADA: láminas que convertimos nosotros desde documentos impresos.
    // Va aparte de `areasRiesgo` a propósito y nunca se fusiona: el vectorial del
    // MINVU tiene efecto legal y esto no.
    opcional('laminas/vectorizadas.geojson'),
    // Inventario del vacío por comuna. Es lo que se comparte: «en mi comuna no hay
    // ningún mapa de inundación» es verificable y no empuja a nadie a una mala
    // decisión. Ver docs/DIFUSION.md §0b.
    opcional('estado-comunas.json'),
    // Cuánta gente vive dentro de cada mapa (script 21). Cada cifra pertenece a una
    // capa de evidencia y no se suman entre capas.
    opcional('poblacion-expuesta.json'),
    // Qué tiene el visor y con qué peso legal (script 22). Si no está, la sección no
    // se muestra: mejor callar que mostrar un inventario a medias.
    opcional('inventario.json'),
    opcional('campamentos-inundacion.geojson'),
    opcional('documentadas/inundaciones-documentadas.geojson'),
    // Capa B, en tres piezas separadas a propósito: la cobertura vale por sí sola
    // aunque no haya huella («el satélite miró y no vio agua»), y el índice sólo
    // aporta el resumen de cada crecida.
    opcional('sar/huella-observada.geojson'),
    opcional('sar/cobertura-sar.geojson'),
    opcional('sar/indice.json'),
    // Colectores que colapsan y pasos que se anegan. Es otro fenómeno (REGLAS §1.4): va en
    // su propia capa y no cambia el nivel, pero callarlo hacía decir «nadie lo registra».
    opcional('calles-anegadas.geojson'),
    // Mapas que existen y no podemos dibujar por su licencia: se enlazan por comuna.
    opcional('mapas-de-otros.json'),
    // Estudio de la DGA que declara como método «encuesta» y nada más: se muestra y se
    // nombra, pero no sube el nivel de la respuesta.
    opcional('zonas-dga.geojson'),
    // Registros de SENAPRED de las otras regiones, a menos de 1,5 km del límite (script 37).
    opcional('registros-vecinos.geojson'),
    // Crecida de 100 años calculada para un río (script 36). Trae la mancha y el área estudiada.
    // En Ñuble, una crecida que ocurrió, recalculada (script 41). Una región tiene a lo más uno.
    opcional(['estudio-andalien.geojson', 'estudio-itata.geojson'].find(tiene)),
    // Cartas de tsunami del SHOA: hasta dónde entraría el mar y con qué profundidad, según su modelo.
    opcional('tsunami-shoa.geojson'),
    // Mar, lagos y ríos anchos (script 40). No es evidencia: avisa que el punto cayó en el agua.
    opcional('territorio/agua.geojson'),
  ]);
  Object.assign(estado, { propuestas, jrc, limites, gore, pesos, areasRiesgo, laminas, expuesta, inventario,
    campamentos, documentadas, sar, sarCobertura, sarIndice, comunas, calles, zonasDga,
    vecinos: { rios: soloDe(vecinos, 'capa', 'rios'), calles: soloDe(vecinos, 'capa', 'calles') },
    tsunami, agua, bordesCarta: bordesDeCarta(tsunami),
    estudioRio: soloDe(estudioRio, 'clase', 'mancha'), estudioRioArea: soloDe(estudioRio, 'clase', 'estudiado'),
    mapasDeOtros: mapasDeOtros?.mapas || [],
    areasConAgua: areasRiesgo && { ...areasRiesgo, features: areasRiesgo.features.filter(declaraAgua) },
    localidades: localidades?.localidades || [], planos: planos?.planos || [],
    estadoComunas: estadoComunas?.comunas || [] });
  estado.puntos = puntos;

  const p = puntos.procedencia || {};
  $('#sello-datos').textContent =
    `${puntos.features.length} puntos críticos de origen hídrico · ` +
    `${p.fecha_dato || ''} · datos generados ${(p.generado || '').slice(0, 10)}`;
}

/* --------------------------------------------------------------- geometría */

function distancia(lat1, lon1, lat2, lon2) {
  const R = 6371000;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) ** 2 +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

function dentroAnillo(lon, lat, anillo) {
  let dentro = false;
  for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
    const [xi, yi] = anillo[i], [xj, yj] = anillo[j];
    if ((yi > lat) !== (yj > lat) &&
        lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) dentro = !dentro;
  }
  return dentro;
}

/** Devuelve los features del FeatureCollection que contienen el punto. */
function poligonosQueContienen(lon, lat, fc) {
  const dentro = [];
  if (!fc) return dentro;
  for (const f of fc.features) {
    const g = f.geometry;
    if (!g) continue;
    const polis = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
    for (const poli of polis) {
      if (dentroAnillo(lon, lat, poli[0]) &&
          !poli.slice(1).some((h) => dentroAnillo(lon, lat, h))) { dentro.push(f); break; }
    }
  }
  return dentro;
}

function dentroDeMancha(lon, lat, fc) {
  return poligonosQueContienen(lon, lat, fc).length > 0;
}

/* --------------------------------------------------------- borde del dato
 *
 * El sitio pide «mira la mancha, no su borde» y a la vez respondía «no cae
 * dentro» a un punto que estaba a tres metros de esa mancha. Las dos cosas no
 * pueden ser ciertas: si el borde tiene ±7,7 m de incertidumbre —el píxel de la
 * figura de Angol— y tu ubicación otros tantos, adentro y afuera no se
 * distinguen a esa distancia, y decir «no» con la misma cara que se dice «no» a
 * un kilómetro es afirmar algo que el dato no sostiene.
 *
 * Medido el 6-sep-2026 sobre las manzanas del Censo 2024: en Catripulli el 37 %
 * de la gente vive a menos de 10 m del borde de la mancha derivada. Una de cada
 * tres personas estaba recibiendo un veredicto binario sobre una franja donde el
 * dato no alcanza a decidir.
 */

/** Cota mínima del borde de un polígono que no declara su incertidumbre.
 *  No sale de la fuente: es una elección del visor, del orden del grosor de una
 *  línea de trazo a la escala de un plan regulador (0,5 mm a 1:20.000 son 10 m).
 *  Los datos que SÍ la declaran —las láminas que vectorizamos— usan la suya. */
const BORDE_MINIMO_M = 10;

function _distPuntoSegmento(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay;
  if (dx === 0 && dy === 0) return Math.hypot(px - ax, py - ay);
  let t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy);
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}

/** Incertidumbre del borde de un polígono, en metros: la que declare el dato, o
 *  la cota mínima del visor. */
function incertidumbreBorde(f) {
  const i = Number(f && f.properties && f.properties.incertidumbre_borde_m);
  if (Number.isFinite(i) && i > 0) return i;
  // La huella del radar sale en celdas de unos 50 m (lo declara su procedencia): media celda.
  return f?.properties?.fecha_observacion ? 25 : BORDE_MINIMO_M;
}

/** El polígono cuyo borde está más cerca del punto, y a cuántos metros, dentro
 *  de `tope`. Devuelve null si ninguno cae dentro del tope.
 *
 *  Trabaja en metros locales (la latitud fija la escala de la longitud), que a
 *  estas distancias es indistinguible de hacerlo sobre el elipsoide y no obliga
 *  a traer una librería de proyecciones a una PWA que tiene que caber en pocos
 *  kilobytes. El pre-filtro por caja envolvente es lo que permite recorrer las
 *  2.539 manchas del modelo regional sin que la consulta se note. */
function bordeMasCercano(lon, lat, fc, tope) {
  if (!fc || !fc.features) return null;
  const mLat = 111320, mLon = 111320 * Math.cos(lat * Math.PI / 180);
  const gLat = tope / mLat, gLon = tope / mLon;
  let mejor = null;
  for (const f of fc.features) {
    const g = f.geometry;
    if (!g) continue;
    const polis = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
    for (const poli of polis) {
      for (const anillo of poli) {
        // Caja envolvente del anillo, ampliada por el tope.
        let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
        for (const [x, y] of anillo) {
          if (x < w) w = x; if (x > e) e = x;
          if (y < s) s = y; if (y > n) n = y;
        }
        if (lon < w - gLon || lon > e + gLon || lat < s - gLat || lat > n + gLat) continue;
        const px = lon * mLon, py = lat * mLat;
        for (let i = 1; i < anillo.length; i++) {
          const d = _distPuntoSegmento(px, py,
            anillo[i - 1][0] * mLon, anillo[i - 1][1] * mLat,
            anillo[i][0] * mLon, anillo[i][1] * mLat);
          if (d <= tope && (!mejor || d < mejor.d)) mejor = { d, f };
        }
      }
    }
  }
  return mejor;
}

/** Planos de plan regulador cuya hoja cubre este punto. */
function planosQueCubren(lon, lat) {
  return (estado.planos || []).filter((p) => {
    const [w, s, e, n] = p.bounds_wgs84;
    return lon >= w && lon <= e && lat >= s && lat <= n;
  });
}

/** Las casillas que encienden capas del mapa. Vive acá arriba porque la
 *  usan dos cosas: el botón «todas / ninguna» y la sincronización que corre
 *  cuando el mapa termina de agregar capas. */
const CASILLAS_CAPAS = ['cap-areas', 'cap-derivadas', 'cap-propuestas', 'cap-sar', 'cap-gore',
                        'cap-jrc', 'cap-puntos', 'cap-calles', 'cap-camp', 'cap-doc', 'cap-dga', 'cap-estudio', 'cap-tsunami'];

/* ------------------------------------------------------------------ fechas */

const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
               'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];

/** "2026-08-04" → "4 de agosto de 2026". Devuelve null si la fuente no trae una
 *  fecha con forma de fecha: el año no se inventa ni se rellena. Se parsea a
 *  mano y no con `new Date`, que interpreta la cadena en UTC y en Chile puede
 *  mostrar el día anterior. */
function fechaLarga(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso ?? ''));
  if (!m) return null;
  const mes = MESES[+m[2] - 1];
  return mes ? `${+m[3]} de ${mes} de ${m[1]}` : null;
}

/** Fechas distintas de pasada del satélite sobre este punto, ya legibles. */
function fechasDePasada(features) {
  return [...new Set((features || [])
    .map((f) => f.properties?.fecha_observacion).filter(Boolean))]
    .sort()
    .map((d) => fechaLarga(d) || d);
}

/** Las crecidas que miró el satélite, cada una con su nombre y sus fechas. Nunca se
 *  juntan: son inundaciones distintas (REGLAS §1.3). */
const crecidas = () => estado.sarIndice?.eventos || (estado.sarIndice ? [estado.sarIndice] : []);

/** Los elementos de una crecida. Con una sola, el dato puede no traer su nombre. */
const deCrecida = (features, c) => (crecidas().length < 2 ? features
  : features.filter((f) => f.properties.evento === c.evento.nombre));

/** Cuándo hubo agua acá: una fecha por crecida, la más antigua primero. */
function fechasDeAgua(sar) {
  const dias = crecidas().length < 2 ? [sar[0].properties.fecha_observacion]
    : crecidas().map((c) => deCrecida(sar, c)[0]?.properties.fecha_observacion);
  return listaEnEspanol(dias.filter(Boolean).sort().map(fechaLarga).filter(Boolean));
}

/** Una mancha por cada crecida que mojó este punto. */
const aguaPorCrecida = (sar) => (crecidas().length < 2 ? sar.slice(0, 1)
  : crecidas().map((c) => deCrecida(sar, c)[0]).filter(Boolean));

/** Las crecidas en que el satélite pasó por acá y no vio agua. */
const crecidasSinAgua = (res) => (crecidas().length < 2 ? [] : crecidas().filter((c) =>
  !deCrecida(res.sar, c).length && deCrecida(res.coberturaSar, c).length));

function listaEnEspanol(xs) {
  if (xs.length <= 1) return xs[0] || '';
  return `${xs.slice(0, -1).join(', ')} y ${xs[xs.length - 1]}`;
}

/* ------------------------------------------------------------- evaluación */

/** Qué norma es la lámina con efecto legal. No siempre es un plan regulador: hay
 *  comunas que sólo tienen límite urbano, y ese también declara zonas inundables. */
const instrumentoDe = (laminas) =>
  laminas.find((f) => f.properties.efecto_legal)?.properties.instrumento || 'plan regulador';

/** Un plan intercomunal no es «de tu comuna»: lo aprueba la región y abarca varias. */
const esIntercomunal = (laminas) => /intercomunal/i.test(instrumentoDe(laminas));

/** Qué fenómeno declara la lámina con efecto legal. Sólo dice «anegamiento» si ninguna
 *  de las que contienen el punto es de río (REGLAS §1.4). */
function fenomenoDe(laminas) {
  const ts = laminas.filter((f) => f.properties.efecto_legal).map((f) => f.properties.tipo_hidrico);
  return ts.length && ts.every((t) => t && t !== 'fluvial') ? FENOMENO_CORTO[ts[0]] || ts[0] : 'inundación';
}

/** Clase alta o con efecto legal de una lámina derivada (F-107). */
function laminaAlta(f) {
  const p = f.properties || {};
  return Boolean(p.efecto_legal) || /alt/i.test(String(p.clase || ''));
}

/* Peso por inferencia, no por jerarquía escrita a mano (decisión de Nicolás,
 * 6-dic-2026). Una capa de modelo sube el nivel a «medio» sólo si, comparada
 * con inundaciones que sí ocurrieron, la cota inferior de su lift supera 1:
 * dentro de su mancha se inundó más que en el resto de la misma comuna, aun en
 * el extremo pesimista del intervalo. El peso no se escribe acá: se lee de
 * data/pesos-capas.json, que produce tools/auditoria/vH_inferencia_pesos.js.
 *
 * Medido el 6-dic-2026 con 23 eventos en 12 conglomerados (comuna y año):
 * GORE 1,54 [0,79; 2,03], GORE máxima 1,91 [0,54; 2,88], JRC 5,34 [0,00; 8,45].
 * Ninguna cota inferior supera 1, así que hoy esta función no valida nada y el
 * visor responde igual que antes. No es un olvido: con tan pocos eventos los
 * datos no sostienen el peso, y no se inventa. La única capa cuya cota supera
 * 1 es «registro a menos de 500 m», 2,26 [1,21; 3,05], y ésa ya sube a medio.
 *
 * Las capas no se fusionan (REGLAS §1.3): la regla elige UNA capa, la de mayor
 * lift entre las validadas que contienen el punto, y el titular la nombra. */
function modeloValidado(gore, enMancha) {
  const c = estado.pesos && estado.pesos.capas;
  if (!c) return null;
  const maxima = gore.some((f) => f.properties.clase === 'MAXIMA');
  const media = gore.some((f) => f.properties.clase === 'MEDIA') && !maxima;
  const dentro = { C_jrc100: enMancha, C_gore_maxima: maxima, C_gore_media: media, C_gore: gore.length > 0 };
  const validas = Object.keys(dentro)
    .filter((k) => dentro[k] && c[k] && c[k].validada === true)
    .sort((a, b) => c[b].lift - c[a].lift);
  return validas.length ? { capa: validas[0], ...c[validas[0]], eventos: estado.pesos.eventos } : null;
}

/** El plan dice que esta zona es de agua. En San Pedro de la Paz hay barrios enteros que la
 *  ordenanza llama «de riesgo» sin decir de qué, y el agua la pone sólo la capa nacional:
 *  decirles «riesgo de inundación» a secas le quita valor a una casa sin motivo. */
function declaraAgua(f) { return f.properties.amenaza_declarada !== false; }

/** SENAPRED lo da por solucionado. Acá se inundó, pero no es lo mismo que uno pendiente. */
const solucionado = (f) => /^solucionado/i.test(f.properties.nivel || '');

/** Los puntos de una capa hasta `radio` metros, del más cercano al más lejano. */
function puntosCerca(lon, lat, fc, radio) {
  const xs = [];
  for (const f of fc?.features || []) {
    const [flon, flat] = f.geometry.coordinates;
    const d = distancia(lat, lon, flat, flon);
    if (d <= radio) xs.push({ f, d });
  }
  return xs.sort((a, b) => a.d - b.d);
}

/** Qué dice el estudio hidráulico de un río sobre este punto. Null si no lo estudió. */
function estudioDelRio(lon, lat) {
  if (!estado.estudioRio) return null;
  const f = poligonosQueContienen(lon, lat, estado.estudioRio)[0];
  if (f) return { dentro: true, f };
  const b = bordeMasCercano(lon, lat, estado.estudioRio, 2 * estado.estudioRio.features[0].properties.error_m);
  if (b) return { dentro: false, borde: b.d, f: b.f };
  const a = poligonosQueContienen(lon, lat, estado.estudioRioArea)[0];
  return a ? { dentro: false, f: a } : null;
}

/** Si el punto queda más allá de un lado donde se corta una carta de tsunami, a qué distancia. Ahí
 *  la carta no dijo «no»: no llegó. Sólo mira cerca: más lejos no se sabe qué carta le tocaría. */
function cartaQueTermina(lon, lat) {
  let mejor = null;
  const mLat = 111320, mLon = mLat * Math.cos(lat * Math.PI / 180);
  for (const { properties: p, geometry: g } of estado.bordesCarta?.features || []) {
    const afuera = { norte: lat > p.valor, sur: lat < p.valor, este: lon > p.valor, oeste: lon < p.valor }[p.lado];
    if (!afuera) continue;
    for (const l of g.coordinates) {
      for (let i = 1; i < l.length; i++) {
        const d = _distPuntoSegmento(lon * mLon, lat * mLat, l[i - 1][0] * mLon, l[i - 1][1] * mLat, l[i][0] * mLon, l[i][1] * mLat);
        if (d <= RADIOS.contexto && (!mejor || d < mejor.d)) mejor = { d, carta: p.carta };
      }
    }
  }
  return mejor;
}

/** Cuando nada marca el punto pero algo empieza al lado, el titular lo dice. Primero lo que tiene
 *  efecto legal. */
const tituloDeAlLado = (plan, mar) => (plan ? `No sabemos si acá se inunda, pero hay un área de riesgo a ${metros(plan.d)}`
  : mar && `No sabemos si acá se inunda, pero un tsunami grande podría llegar a ${metros(mar.d)} de acá`);

function evaluar(lon, lat) {
  // Con los de la región vecina: el límite no detiene al río, y un vecino de Mulchén leía
  // «ninguno a menos de 1,5 km» con un registro a 55 m, del lado de Collipulli.
  const cerca = [...puntosCerca(lon, lat, estado.puntos, RADIOS.contexto),
    ...puntosCerca(lon, lat, estado.vecinos.rios, RADIOS.contexto)].sort((a, b) => a.d - b.d);
  const calles = [...puntosCerca(lon, lat, estado.calles, RADIOS.cercano),
    ...puntosCerca(lon, lat, estado.vecinos.calles, RADIOS.cercano)].sort((a, b) => a.d - b.d);

  const en = (r) => cerca.filter((c) => c.d <= r);
  // «A menos de 500 metros» con un registro a 6 decía mucho menos de lo que se sabe.
  const masCerca = () => {
    const c = cerca.find((x) => !solucionado(x.f));
    return c && c.d <= 100 ? `; la más cercana, a ${metros(c.d)}` : '';
  };
  const graves = en(RADIOS.cercano)
    .filter((c) => ['Muy Alto', 'Alto'].includes(c.f.properties.nivel));

  // Capa A: áreas de riesgo del plan regulador. Es la única con efecto legal,
  // así que si el punto cae dentro de una, manda sobre el resto.
  const areas = poligonosQueContienen(lon, lat, estado.areasRiesgo);
  const areasAgua = areas.filter(declaraAgua);

  // Capa B: huella observada por radar. Manda con la misma fuerza que el área
  // normativa —y se evalúa antes— porque no es una declaración ni un modelo:
  // es agua medida en el terreno en una fecha concreta. Las dos ramas dejan el
  // nivel en 'alto', así que el orden sólo decide qué titular se muestra.
  const sar = poligonosQueContienen(lon, lat, estado.sar);
  const coberturaSar = poligonosQueContienen(lon, lat, estado.sarCobertura);

  // Capa A DERIVADA: las láminas de peligro que vectorizamos nosotros desde el
  // documento impreso. Se dibujaban en el mapa y no entraban acá, así que un
  // vecino de Angol parado dentro del AR-2a de su propio plan regulador leía
  // «no cae dentro de un área de riesgo»: en ese momento creíamos que Angol no
  // tenía vectorial del MINVU, y ésta era la única evidencia de su plan. Desde
  // el 15-nov-2026 Angol sale de GeoIDE (capa normativa) y su lámina del plan
  // queda de respaldo; esta rama sigue sirviendo a Curarrehue y a los estudios
  // de riesgo, que no son plan regulador.
  const laminas = poligonosQueContienen(lon, lat, estado.laminas);
  // Lo que marca un plan PROPUESTO. Se muestra y no manda: una propuesta puede cambiar y
  // no obliga a nadie, y subir el nivel por ella le daría el peso de una norma.
  const propuestas = poligonosQueContienen(lon, lat, estado.propuestas);
  const gore = poligonosQueContienen(lon, lat, estado.gore);
  const dga = poligonosQueContienen(lon, lat, estado.zonasDga);
  const enMancha = dentroDeMancha(lon, lat, estado.jrc);
  const estudio = estudioDelRio(lon, lat);
  // Dos cartas pueden cubrir el mismo lugar con distinto escenario: primero la más honda.
  const tsunami = poligonosQueContienen(lon, lat, estado.tsunami)
    .sort((x, y) => (y.properties.profundidad_min || 0) - (x.properties.profundidad_min || 0));

  // Lo que está al lado y no toca el punto. Con un área de riesgo a cien metros, «no lo marca»
  // a secas se leía «acá no hay nada» (dos lectores sin contexto, 27-dic-2026).
  const planCerca = areas.length || laminas.length ? null
    : [bordeMasCercano(lon, lat, estado.areasConAgua, RADIOS.medio),
      bordeMasCercano(lon, lat, estado.laminas && { features: estado.laminas.features.filter((f) => f.properties.efecto_legal) }, RADIOS.medio)]
      .filter(Boolean).sort((x, y) => x.d - y.d)[0] || null;
  const tsunamiCerca = tsunami.length ? null : bordeMasCercano(lon, lat, estado.tsunami, RADIOS.medio);
  const finDeCarta = tsunami.length ? null : cartaQueTermina(lon, lat);

  // Si no cae dentro de nada, ¿cae en la franja donde el dato ya no distingue?
  const precision = estado.precisionPos || 0;
  let borde = null;
  if (!sar.length && !areas.length && !laminas.length) {
    for (const [capa, fc] of [['normativa', estado.areasConAgua],
                              ['derivada', estado.laminas],
                              ['observada', estado.sar]]) {
      if (!fc) continue;
      // El tope sale del mayor error que declara la capa: fijo en 20 m dejaba fuera a las
      // láminas de ±24 y ±33 m, y a 22 m de una de ellas se respondía «sin registros».
      const tope = Math.max(...fc.features.map(incertidumbreBorde), BORDE_MINIMO_M) * 2 + precision;
      const b = bordeMasCercano(lon, lat, fc, tope);
      if (b && b.d <= incertidumbreBorde(b.f) * 2 + precision &&
          (!borde || b.d < borde.d)) borde = { ...b, capa };
    }
  }

  const campamentos = poligonosQueContienen(lon, lat, estado.campamentos);

  // `decide` dice qué regla puso el titular. porQue(), la ficha y el texto que
  // se reenvía lo leen en vez de volver a deducirlo cada uno por su cuenta: así
  // se desalinearon antes, y el texto compartido quedaba sin la capa que mandó.
  let nivel, titulo, decide, validado = null;
  if (sar.length >= 1) {
    nivel = 'alto';
    decide = 'observada';
    const f = fechasDeAgua(sar);
    titulo = f ? `El agua llegó hasta acá el ${f}`
               : 'El agua llegó hasta acá: huella observada por satélite';
  } else if (areasAgua.length >= 1) {
    nivel = 'alto';
    decide = 'normativa';
    // El fenómeno se nombra acá, no sólo en la pestaña de detalle. Que el río
    // se salga y que el colector no dé abasto son cosas distintas —otra física,
    // otra mitigación y otro servicio a quién reclamarle—, el sitio lo argumenta
    // en todas partes, y el titular seguía llamando «inundación» a los seis
    // polígonos de anegamiento, napa y marejada.
    titulo = `El plan regulador marca este lugar como área de riesgo por ${fenomenosDe(areasAgua)}`;
  } else if (laminas.length >= 1) {
    // Una clase «media» de un estudio sin efecto legal no es la misma evidencia
    // que agua medida o un área legal: el estudio distingue dos clases y el
    // veredicto las borraba al pintar las dos de rojo (auditoría 15-nov, F-107).
    // Sube a alto lo que tiene efecto legal o clase alta; lo medio queda medio.
    const altas = laminas.filter(laminaAlta);
    nivel = altas.length ? 'alto' : 'medio';
    decide = 'derivada';
    // El título distingue lo que la fuente distingue: 26 de estos polígonos son
    // el área de riesgo de un plan regulador aprobado —traen `efecto_legal`— y
    // el resto son levantamientos de riesgo sin efecto normativo propio.
    titulo = laminas.some((f) => f.properties.efecto_legal)
      ? `El ${instrumentoDe(laminas)} marca este lugar como área de riesgo por ${fenomenoDe(laminas)}`
      : altas.length
        ? 'Estás dentro de la zona que el estudio de riesgo de tu comuna marcó como inundable'
        : 'Estás en una zona que el estudio de riesgo de tu comuna marcó con peligro medio';
  } else if (graves.length >= 1 || en(RADIOS.cercano).filter((c) => !solucionado(c.f)).length >= 3) {
    // Los registros graves van ANTES que la banda de borde. Al revés, estar a
    // pocos metros de un polígono BAJABA el nivel: el mismo punto daba «medio»
    // a 0 m del borde y «alto» a 60 m (auditoría 15-nov-2026, F-105). La banda
    // existe para no afirmar de más, no para quitarle peso a lo registrado; si
    // también hay borde, porQue() lo dice igual.
    nivel = 'alto';
    decide = 'registros';
    titulo = `El municipio reportó inundaciones a menos de 300 metros de acá${masCerca()}`;
  } else if (areas.length) {
    nivel = 'medio';
    decide = 'sin_amenaza';
    titulo = areas[0].properties.el_plan_la_llama
      ? 'El plan regulador restringe esta zona, y no está claro si es por agua'
      : 'El plan regulador restringe esta zona por riesgo, pero no dice de qué';
  } else if (borde) {
    // Ni dentro ni fuera: en la franja donde el borde del dato y la precisión
    // de tu ubicación se superponen. Decir «no» acá sería afirmar de más.
    nivel = 'medio';
    decide = 'borde';
    titulo = 'Estás tan cerca de una zona marcada como inundable que no se distingue si quedas adentro';
  } else if (campamentos.length) {
    // El catastro del MINVU ubica este campamento en área de riesgo por
    // inundación, y la ficha lo decía; el titular, en cambio, podía decir «Sin
    // registros» (Temuco, La Ribera: auditoría 15-nov, F-108). No es norma ni
    // medición, así que no sube a alto: queda medio y se nombra.
    nivel = 'medio';
    decide = 'campamento';
    titulo = 'Estás en un campamento que el catastro del MINVU ubica en área de riesgo por inundación';
  } else if (tsunami.length && !(estudio?.dentro && estudio.f.properties.caso)) {
    // Una crecida que ya ocurrió (el Itata en 2015) va antes: para quien compra pesa más que un caso extremo.
    // Un modelo hecho para este lugar por el servicio a cargo. Medio, igual que el estudio de un río.
    nivel = 'medio';
    decide = 'tsunami';
    titulo = 'Un tsunami grande podría llegar hasta acá';
  } else if (estudio?.dentro) {
    // Un cálculo hidráulico con relieve medido, para este río. Medio, igual que la clase media de
    // un estudio de riesgo sin efecto legal: es más que un modelo a grandes rasgos y menos que
    // agua medida o una norma.
    nivel = 'medio';
    decide = 'estudio';
    titulo = estudio.f.properties.caso
      ? `Un estudio calcula que el río ${estudio.f.properties.rio} pudo llegar hasta acá en ${estudio.f.properties.caso}`
      : `Un estudio calculó que una crecida grande del río ${estudio.f.properties.rio} llega hasta acá`;
  } else if (en(RADIOS.medio).length >= 1) {
    nivel = 'medio';
    decide = 'registros';
    titulo = en(RADIOS.medio).every((c) => solucionado(c.f))
      ? 'Cerca hubo inundaciones que SENAPRED da por solucionadas' : `El municipio reportó inundaciones a menos de 500 metros de acá${masCerca()}`;
  } else if ((validado = modeloValidado(gore, enMancha))) {
    // Un modelo cuyo acierto contra inundaciones reales está medido (ver
    // modeloValidado). Va después de los registros a menos de 500 m porque esa
    // capa tiene mayor lift medido (2,26), y antes de los registros lejanos.
    nivel = 'medio';
    decide = 'modelo_validado';
    titulo = 'Un modelo que acertó en inundaciones pasadas marca este punto';
  } else if (dga.length) {
    nivel = 'sindato';
    decide = 'dga';
    titulo = 'Un estudio de la DGA marca este sector como inundable';
  } else if (calles.length && !gore.length && !enMancha && !propuestas.length) {
    // No sube el nivel: contra la huella del satélite estos puntos no dicen más que el azar
    // (config/comun.yaml). Pero es agua en la calle, y el titular no puede callarlo.
    nivel = 'sindato';
    decide = 'calles';
    titulo = 'Cerca se anegan las calles cuando llueve, según SENAPRED';
  } else if (propuestas.length) {
    // Mismo caso que el modelo de abajo: no sube el nivel, pero «sin registros en las
    // fuentes consultadas» sería falso.
    nivel = 'sindato';
    decide = 'propuesta';
    titulo = propuestas.some((f) => f.properties.clase === 'riesgo')
      ? 'Un plan que todavía no rige marca este lugar como área de riesgo por agua'
      : 'Un plan que todavía no rige quiere proteger este lugar por el agua';
  } else if (gore.length || enMancha) {
    // No hay registro NI norma, pero un modelo sí dice algo de este punto.
    // «Sin registros en las fuentes consultadas» era falso acá: el modelo
    // regional es una fuente consultada, se muestra en la misma ficha, y a
    // veces clasifica el punto como amenaza máxima. Las capas no se fusionan
    // (REGLAS §1.3), así que el modelo no levanta el nivel — pero el titular
    // deja de negar lo que la ficha de más abajo afirma.
    nivel = 'sindato';
    decide = 'modelo';
    titulo = 'Un cálculo a grandes rasgos marca este lugar, y nada más lo confirma';
  } else if (cerca.length >= 1) {
    // Va después de la propuesta y del modelo: un registro a 900 m no puede tapar que otra
    // fuente marca este mismo punto (1 de cada 10 respuestas de La Araucanía decía «ninguna
    // fuente marca este punto» y dos líneas después que un modelo sí).
    // El nombre interno es «bajo», pero no es una buena noticia: ninguna fuente puede decir
    // que un lugar es seguro, así que se pinta y se advierte igual que «sin registros».
    nivel = 'bajo';
    decide = 'lejanos';
    titulo = tituloDeAlLado(planCerca, tsunamiCerca)
      || `No sabemos si acá se inunda. El desborde más cercano que se conoce está a ${metros(cerca[0].d)}`;
  } else {
    nivel = 'sindato';
    decide = 'nada';
    titulo = tituloDeAlLado(planCerca, tsunamiCerca) || 'No sabemos si acá se inunda: las fuentes que revisamos no lo dicen';
  }

  return { nivel, titulo, decide, validado, precision: estado.precisionPos || null, cerca, calles, areas, areasAgua, sar, coberturaSar, laminas, propuestas, borde, dga,
           enCoberturaSar: coberturaSar.length > 0,
           estudio, tsunami, planCerca, tsunamiCerca, finDeCarta, planos: planosQueCubren(lon, lat),
           campamentos,
           enMancha, gore };
}

/* ------------------------------------------------- estado de la comuna */

/** Nombre de la comuna según el límite del INE, o null si el punto queda fuera
 *  de la región. Cerca del borde, donde el límite simplificado no distingue, se
 *  toma la comuna cuyo borde está más cerca. */
function comunaPorLimite(lon, lat) {
  const f = poligonosQueContienen(lon, lat, estado.limites)[0]
    || (bordeMasCercano(lon, lat, estado.limites, HOLGURA_LIMITE_M) || {}).f;
  return f ? f.properties.comuna : null;
}

/** La ficha de inventario de la comuna del punto consultado.
 *
 *  Hasta el 24-dic-2026 se deducía del punto crítico más cercano, y contra el
 *  censo eso le daba otra comuna al 31 % de la población (94 % en Temuco) y
 *  ninguna al 10 %: la solicitud por Ley 20.285 salía a nombre de otro
 *  municipio. Ahora decide el límite del INE. Si el archivo no cargó no se
 *  adivina: es peor pedirle el mapa a quien no corresponde que no ofrecerlo.
 *  (tools/auditoria/vO_objetivos.js mide el acierto.) */
function comunaDe(_res, lon, lat) {
  return estado.limites ? estadoDeComuna(comunaPorLimite(lon, lat)) : null;
}

/** La ficha de inventario de una comuna, por nombre, con o sin tildes. */
function estadoDeComuna(nombre) {
  if (!estado.estadoComunas || !nombre) return null;
  const k = (t) => String(t || '').normalize('NFD')
    .replace(/[̀-ͯ]/g, '').replace(/[^a-z]/gi, '').toLowerCase();
  const c = estado.estadoComunas.find((x) => k(x.comuna) === k(nombre));
  if (!c) return null;
  // El inventario trae los nombres sin tilde («Pucon»); el límite del INE, con.
  const l = (estado.limites?.features || []).find((f) => k(f.properties.comuna) === k(nombre));
  return l ? { ...c, comuna: l.properties.comuna } : c;
}

/** Las cifras de gente expuesta de una comuna, una por capa, sin sumarlas.
 *
 *  Cada entrada trae los cuatro criterios de cruce (dentro, punto, reparto,
 *  cualquier). Se muestra el reparto como cifra central y siempre el rango
 *  entre «dentro» y «cualquier», porque el censo no ubica las casas dentro de
 *  la manzana y ese rango ES la incertidumbre (F-303). Nunca se suman capas
 *  distintas: un plan regulador y una lámina derivada no dicen lo mismo.
 */
function expuestaDeComuna(nombre) {
  if (!estado.expuesta || !nombre) return [];
  const k = (t) => String(t || '').normalize('NFD')
    .replace(/[̀-ͯ]/g, '').replace(/[^a-z]/gi, '').toLowerCase();
  const out = [];
  for (const b of estado.expuesta.capas || []) {
    const hit = Object.entries(b.comunas || {}).find(([c]) => k(c) === k(nombre));
    if (hit && hit[1].personas.cualquier > 0) out.push({ capa: b, v: hit[1] });
  }
  return out;
}

/** Una cifra central sin precisión falsa: el reparto no sabe de unidades. */
function redondeo(n) {
  const r = n >= 1000 ? Math.round(n / 100) * 100 : n >= 100 ? Math.round(n / 10) * 10 : n;
  return r.toLocaleString('es-CL');
}
function cifraCentral(n) {
  return n < 10 ? 'menos de 10' : `unas ${redondeo(n)}`;
}

const ETIQUETA_CAPA = { A_normativo: 'Lo que dice la norma', A_derivado: 'Dibujado por nosotros' };

function bloqueExpuesta(c) {
  const filas = expuestaDeComuna(c.comuna);
  if (!filas.length) return '';
  const n = (x) => x.toLocaleString('es-CL');
  const items = filas.map(({ capa, v }) => {
    const p = v.personas;
    const partes = [`<strong>${cifraCentral(p.reparto)}</strong> personas. Podrían
      ser desde ${n(p.dentro)} hasta ${n(p.cualquier)}: el censo cuenta por manzana, no por casa.`];
    if (v.reparto_con_borde) {
      const [lo, hi] = v.reparto_con_borde;
      partes.push(`Si el borde que dibujamos se corre en su error
        (±${String(capa.incertidumbre_borde_m).replace('.', ',')} m), la cifra
        central va de ${n(lo)} a ${n(hi)}.`);
    }
    if (v.fraccion_rural >= 0.5) {
      partes.push(`La mayor parte está en sectores rurales, donde las casas no
        se reparten parejo: ahí la cifra central vale poco y manda el rango.`);
    }
    const vu = v.vulnerabilidad || {};
    const pob = [];
    if ((vu.n_edad_60_mas?.reparto || 0) >= 1) pob.push(`${redondeo(vu.n_edad_60_mas.reparto)} de 60 años o más`);
    if ((vu.n_edad_0_5?.reparto || 0) >= 1) pob.push(`${redondeo(vu.n_edad_0_5.reparto)} niños de 0 a 5 años`);
    if ((vu.n_discapacidad?.reparto || 0) >= 1) pob.push(`${redondeo(vu.n_discapacidad.reparto)} con discapacidad`);
    if (pob.length) partes.push(`Entre ellas, cerca de ${pob.join(', ')}.`);
    if ((vu.n_fuente_agua_rio?.reparto || 0) >= 1) {
      partes.push(`Unas ${redondeo(vu.n_fuente_agua_rio.reparto)} viviendas sacan el
        agua de un río o vertiente: en una crecida pierden también el agua.`);
    }
    return `<li><strong>${esc(capa.nombre)}</strong>
      <span class="etiqueta">${ETIQUETA_CAPA[capa.capa_evidencia] || ''}</span>:
      ${partes.join(' ')}</li>`;
  });
  return `<p><strong>Cuánta gente vive dentro de estos mapas</strong>
      (Censo 2024):</p>
    <ul class="expuesta">${items.join('')}</ul>
    <details class="incert"><summary>Por qué es un rango</summary>
      El censo cuenta personas por manzana, no por casa. Si el mapa corta una
      manzana no se sabe cuántos de sus vecinos quedan dentro. La cifra más baja
      cuenta sólo las manzanas que quedan enteras dentro; la más alta, todas las
      que el mapa toca. La central reparte a la gente según la parte de la
      manzana que cae dentro. Cada mapa se cuenta por separado y no se suman:
      dicen cosas distintas y se traslapan.
    </details>`;
}

/** Qué tiene y qué le falta a la comuna, en la pestaña de detalle.
 *
 *  Es deliberadamente la unidad que se comparte, y no la ficha de un punto.
 *  «En mi comuna no hay ningún mapa de inundación» es verificable, no predice
 *  nada y no empuja a nadie a una mala decisión; un veredicto sobre una casa
 *  reenviado por WhatsApp sí puede. Ver docs/DIFUSION.md §0b.
 */
/** Mapas de otros que cubren la comuna y no podemos dibujar. */
function enlacesDeOtros(c) {
  const xs = estado.mapasDeOtros.filter((m) => m.comunas.some((x) => normalizaTexto(x) === normalizaTexto(c.comuna)));
  if (!xs.length) return '';
  return `<p><strong>Otros mapas de esta comuna, en su sitio original:</strong></p><ul class="de-otros">${
    xs.map((m) => `<li><a href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${esc(m.titulo)}, ${esc(m.anio)}</a>
      <br><span class="incert">${esc(m.autor)}. ${esc(m.que)} ${esc(m.por_que_no_esta)}</span></li>`).join('')}</ul>`;
}

function bloqueComuna(c) {
  if (!c) return '';
  const nCalles = (estado.calles?.features || [])
    .filter((f) => normalizaTexto(f.properties.comuna) === normalizaTexto(c.comuna)).length;
  const n = (v) => (v === null || v === undefined)
    ? '<span class="incert">sin dato</span>' : v.toLocaleString('es-CL');
  const tiene = [];
  if (c.poligonos_area_riesgo) {
    tiene.push(`${c.poligonos_area_riesgo} áreas de riesgo en el mapa digital del MINVU`);
  }
  if (c.laminas_localizadas) {
    tiene.push(`${c.laminas_localizadas} láminas con mapas encontradas
                dentro de ${c.documentos} documentos públicos`);
  }
  if (c.zonas_agua_propuestas) {
    tiene.push(`${c.zonas_agua_propuestas} zonas ligadas al agua en su plan
                propuesto, que no rige`);
  }
  if ((c.planos_sin_agua || []).length) {
    tiene.push(`un plano propuesto para ${listaEnEspanol(c.planos_sin_agua.map(esc))} que no trae
                ninguna zona ligada al agua. Eso no significa que no se inunde`);
  }
  if (c.estudio_rio) tiene.push(`un estudio que calcula una crecida del río ${esc(c.estudio_rio)}, sin efecto legal y sólo a sus orillas`);
  if (c.zonas_dga) tiene.push('una zona de riesgo de inundación en un estudio de la DGA, sin efecto legal');
  if (c.poligonos_vectorizados_por_nosotros) {
    tiene.push(`${c.poligonos_vectorizados_por_nosotros} zonas que
                convertimos nosotros desde una lámina impresa`);
  }

  return `<div class="evidencia bloque-comuna">
    <h3>Con qué cuenta ${esc(c.comuna)} <span class="etiqueta">INVENTARIO</span></h3>
    <p class="incert">Esto no dice si tu casa se inunda. Dice qué información
       existe para saberlo, y es lo que hace falta para exigir que la haya.</p>
    <ul class="cifras-comuna">
      <li><strong>${n(c.personas)}</strong> habitantes (Censo 2024)</li>
      <li><strong>${n(c.puntos_inundacion)}</strong> puntos donde el municipio
          reportó que se desbordó un río o estero, <strong>${n(c.puntos_cronicos)}</strong> de ellos
          repetidos en 3 o más temporadas</li>
      ${nCalles ? `<li><strong>${n(nCalles)}</strong> puntos donde se anegan las calles con la lluvia,
          que es otro problema</li>` : ''}
    </ul>
    ${enlacesDeOtros(c)}
    ${bloqueExpuesta(c)}
    ${tiene.length
      ? `<p><strong>Qué hay:</strong></p><ul><li>${tiene.join('</li><li>')}</li></ul>`
      : REGION.laminas_buscadas
        ? '<p><strong>No encontramos nada consultable para esta comuna.</strong></p>'
        : `<p><strong>Todavía no tenemos un mapa de inundación consultable para esta comuna.</strong>
           Falta revisar sus documentos.</p>`}
    ${c.le_falta.length
      ? `<p><strong>Qué falta:</strong></p><ul class="falta"><li>${
          c.le_falta.map(esc).join('</li><li>')}</li></ul>`
      : '<p>No detectamos vacíos en las fuentes que revisamos.</p>'}
    <p><a href="documentos.html?region=${Region.id}#${esc(normalizaTexto(c.comuna).replace(/ /g, '-'))}">En qué está el
       plan regulador de ${esc(c.comuna)} y dónde están los originales</a></p>
    <div class="acciones">
      <button type="button" class="secundario" id="btn-compartir-comuna">
        Compartir el estado de ${esc(c.comuna)}</button>
      <button type="button" class="secundario" id="btn-solicitud">
        Pedirle el mapa a la autoridad</button>
    </div>
    <p class="incert">La solicitud usa la <strong>Ley 20.285</strong>: el
       organismo está obligado a responderte por escrito en 20 días hábiles. Se
       envía en
       <a href="https://www.portaltransparencia.cl" rel="noopener"
          target="_blank">portaltransparencia.cl</a>, es gratis y no necesitas
       abogado.</p>
  </div>`;
}

/** Solicitud de acceso a información, Ley 20.285, lista para enviar.
 *
 *  Por qué el visor la genera en vez de sólo mostrar el vacío: porque el vacío
 *  sin un camino de acción es sólo una queja. Un organismo del Estado está
 *  obligado a responder por escrito en 20 días hábiles, y **las dos respuestas
 *  posibles sirven**: si el mapa existe, se pide y el visor mejora; si no
 *  existe, el vacío queda documentado con timbre y fecha, que es lo que
 *  convierte «lo dicen dos geólogos» en «lo dice el organismo».
 *
 *  Se dirige al organismo que corresponde según lo que falte, no a uno
 *  genérico: el instrumento es del MINVU, la amenaza hidráulica es de la DGA.
 */
function textoSolicitud(c) {
  const sinArea = !c.poligonos_area_riesgo;
  const l = [
    `Solicitud de acceso a información pública (Ley N° 20.285)`,
    ``,
    `Materia: cartografía de amenaza y áreas de riesgo por inundación en la `
    + `comuna de ${c.comuna}, Región ${REGION.de}.`,
    ``,
    `De acuerdo a la Ley N° 20.285 sobre Acceso a la Información Pública, `
    + `solicito la siguiente información:`,
    ``,
    `1. Si esa institución dispone de cartografía de amenaza o de áreas de `
    + `riesgo por inundación fluvial para la comuna de ${c.comuna}, indicando `
    + `su fecha de elaboración y la metodología empleada.`,
    `2. En caso afirmativo, copia digital de dicha cartografía en formato `
    + `vectorial (shapefile, GeoJSON o equivalente), junto con el estudio que `
    + `la fundamenta.`,
    `3. En caso negativo, indicar si existe algún estudio en curso o `
    + `programado, y qué organismo tiene la competencia para elaborarlo.`,
  ];
  // Dos casos distintos. Si el plan está en GeoIDE sin área de riesgo por
  // inundación, decir que «no está disponible» es falso: está publicado y no la
  // trae. Se pregunta si la define. Si no está, la pregunta no presupone que
  // exista (verificado contra GeoIDE el 17-nov-2026: 7 comunas en el primer caso).
  if (sinArea && c.prc_en_geoide) {
    l.push(`4. El Plan Regulador Comunal de ${c.comuna} está publicado en el `
           + `servicio de datos territoriales del MINVU (GeoIDE), pero esa `
           + `publicación no contiene áreas de riesgo por inundación. Solicito `
           + `indicar si el plan vigente define áreas de riesgo por inundación `
           + `conforme al artículo 2.1.17 de la Ordenanza General de Urbanismo y `
           + `Construcciones y, si las define, por qué no forman parte de esa `
           + `publicación.`);
  } else if (sinArea) {
    l.push(`4. Si el Plan Regulador Comunal vigente de ${c.comuna} define áreas `
           + `de riesgo por inundación conforme al artículo 2.1.17 de la `
           + `Ordenanza General de Urbanismo y Construcciones y, si las define, `
           + `por qué razón no se encuentran disponibles en el servicio `
           + `público de datos territoriales del MINVU.`);
  }
  l.push(``,
    `Fundamento de la consulta: al revisar fuentes públicas no fue posible `
    + `encontrar esta información en formato consultable para la comuna. `
    + `Específicamente:`);
  for (const f of c.le_falta) l.push(`   • ${f}`);
  l.push(``,
    `Solicito la respuesta en formato digital al correo electrónico que indico `
    + `en este formulario.`,
    ``,
    `Saluda atentamente,`);
  return l.join('\n');
}

/** El texto que se reenvía. Se arma acá y no se deriva del HTML para que diga
 *  exactamente lo mismo que la pantalla, sin adornos ni recortes. */
function textoComuna(c) {
  const l = [`${c.comuna.toUpperCase()}: ¿qué información hay sobre inundaciones?`, ''];
  if (c.personas) l.push(`${c.personas.toLocaleString('es-CL')} habitantes (Censo 2024)`);
  l.push(`${c.puntos_inundacion} puntos con inundación reportada por el municipio`
         + (c.puntos_cronicos ? `, ${c.puntos_cronicos} de ellos crónicos` : ''));
  const exp = expuestaDeComuna(c.comuna);
  if (exp.length) {
    l.push('', 'Gente que vive dentro de los mapas que existen (Censo 2024; rango según cómo se cuente):');
    for (const { capa, v } of exp) {
      const p = v.personas;
      l.push(`• ${capa.nombre}: ${cifraCentral(p.reparto)} personas, `
             + `entre ${p.dentro.toLocaleString('es-CL')} y ${p.cualquier.toLocaleString('es-CL')}`);
    }
  }
  l.push('');
  if (c.le_falta.length) {
    l.push('LO QUE FALTA:');
    for (const f of c.le_falta) l.push(`• ${f}`);
  } else {
    l.push('No detectamos vacíos en las fuentes que revisamos.');
  }
  l.push('',
    'Que falte el mapa NO significa que no se inunde: significa que nadie lo ha',
    'levantado. Chile no tiene un mapa nacional de inundaciones.',
    '',
    'Proyecto abierto de Nicolás Mendoza y Roberto Laregla, geólogos.',
    'A título personal, sin respaldo institucional.',
    'No es información oficial ni un pronóstico.',
    `Revisa tu comuna en ${enlaceSitio()}`);
  return l.join('\n');
}

/* ---------------------------------------------------------------- resumen */

/** La frase que explica el veredicto, en una línea y sin jerga.
 *
 *  Nombra la evidencia que MANDÓ, no todas: quien pregunta si se le inunda la
 *  casa necesita una razón, no un inventario. El inventario está a un toque.
 */
/** Qué dice de este punto un plan que no rige. Área de riesgo y protección de un cauce o
 *  un humedal no son lo mismo: cada una va con su nombre. */
function frasePropuesta(res) {
  const p = res.propuestas[0].properties;
  const riesgo = res.propuestas.filter((f) => f.properties.clase === 'riesgo');
  const que = riesgo.length
    ? `área de riesgo por ${listaEnEspanol([...new Set(riesgo.map((f) => esc(f.properties.fenomeno)))])}`
    : p.fenomeno === 'protección de cauce'
      ? `faja de protección de un cauce (código ${esc(p.codigo)})`
      : `zona que el plan quiere cuidar (${esc(p.nombre)}). No es un área de riesgo, y tampoco significa que esté protegida de inundarse`;
  const faja = !riesgo.length && p.fenomeno === 'protección de cauce' ? ` ${esc(p.nota || '')}` : '';
  return `el ${esc(p.plan.charAt(0).toLowerCase() + p.plan.slice(1))} lo marca como
          <strong>${que}</strong>. Es una ${esc(p.situacion)}.${faja}`;
}

function partesPorQue(res) {
  const base = porQueBase(res);
  // Lo que acompaña a la razón principal sin cambiar el nivel. Las capas no se
  // fusionan (REGLAS §1.3): el modelo no sube un registro lejano, pero tampoco
  // se calla. Con un registro a 900 m el resumen hablaba sólo de esa distancia
  // aunque el modelo regional marcara el punto como amenaza máxima (F-110).
  const extra = [];
  if (res.borde && res.decide === 'registros') extra.push(`Además, ${fraseBorde(res)}`);
  if ((res.gore.length || res.enMancha) &&
      ['registros', 'borde', 'campamento', 'sin_amenaza', 'estudio'].includes(res.decide)) {
    extra.push(`Por otra parte, ${fraseModelo(res)}. Un modelo no es un
                registro: dice dónde podría llegar el agua, no dónde llegó.`);
  }
  if (res.propuestas.length && res.decide !== 'propuesta') {
    extra.push(`Además, ${frasePropuesta(res)}`);
  }
  if ((res.gore.length || res.enMancha) && res.decide === 'propuesta') {
    extra.push(`También ${fraseModelo(res)}.`);
  }
  if (res.dga.length && res.decide !== 'dga') extra.push(fraseDga(res));
  if (res.estudio?.dentro && res.decide !== 'estudio') extra.push(fraseEstudio(res));
  if (res.tsunami.length && res.decide !== 'tsunami') extra.push(fraseTsunami(res));
  if (['propuesta', 'modelo', 'dga', 'estudio', 'sin_amenaza'].includes(res.decide) && res.cerca.length) {
    extra.push(`El registro más cercano de un desborde está a ${metros(res.cerca[0].d)}.`);
  }
  if (res.calles.length && res.decide !== 'calles') extra.push(`Además, ${fraseCalles(res)}`);
  const n500 = res.cerca.filter((c) => c.d <= RADIOS.medio).length;
  if (n500 && ['tsunami', 'borde', 'campamento', 'observada', 'normativa', 'derivada'].includes(res.decide)) {
    extra.push(`El municipio reportó ${n500} ${n500 === 1 ? 'desborde' : 'desbordes'} de un río o estero a menos de
      ${RADIOS.medio} metros; el más cercano, a ${metros(res.cerca[0].d)}.`);
  }
  if (res.planCerca && !res.borde) {
    extra.push(`A ${metros(res.planCerca.d)} hay un <strong>área de riesgo del ${esc(res.planCerca.f.properties.efecto_legal ? instrumentoDe([res.planCerca.f]) : 'plan regulador')}</strong>. No llega hasta este
      punto según su mapa. Pregunta en la Dirección de Obras cuánto se acerca a tu terreno.`);
  }
  if (res.tsunamiCerca) extra.push(`A ${metros(res.tsunamiCerca.d)} empieza la zona que un tsunami muy grande podría inundar, según el SHOA.`);
  return [base, ...extra];
}

/** Todo seguido, para el texto que se comparte y la hoja. */
const porQue = (res) => partesPorQue(res).join(' ');

/** En pantalla: la razón principal, y lo demás en una lista. Todo junto era un párrafo de cien
 *  palabras que nadie termina en un celular. */
function razonHtml(res) {
  const [base, ...extra] = partesPorQue(res);
  const limpia = (t) => t.replace(/^(Además|Por otra parte|También),? /, '').replace(/^./, (x) => x.toUpperCase());
  return `<p class="por-que">${base}</p>${extra.length
    ? `<p class="tambien-titulo">Además:</p><ul class="tambien">${extra.map((t) => `<li>${limpia(t)}</li>`).join('')}</ul>` : ''}`;
}

/** La crecida que calculó un estudio para un río: qué caso, de cuándo y qué no cubre. */
function fraseEstudio(res) {
  const p = res.estudio.f.properties;
  if (p.caso) {
    return `El Ministerio de Obras Públicas recalculó en ${esc(p.anio)} la crecida del río ${esc(p.rio)} de <strong>${esc(p.caso)}</strong>, y este punto
            queda adentro. Probó dos casos, porque no se sabe cuán abierta estaba la barra de arena de la desembocadura: acá el agua
            llega en al menos uno de los dos. Es un cálculo, no agua medida, y el borde que dibujamos tiene
            ±${esc(num(p.error_m))} m de error.`;
  }
  return `El Instituto Nacional de Hidráulica calculó en ${esc(p.anio)} hasta dónde llegaría una crecida
          del río ${esc(p.rio)} muy grande, que ocurre en promedio <strong>una vez cada 100 años</strong> y puede pasar
          cualquier año. Este punto queda adentro. Probó dos casos: con las defensas que había en 2015 y con todas las que estaban proyectadas. Acá el agua llega
          en al menos uno de los dos. Es un cálculo, no agua medida, y el borde que dibujamos tiene
          ±${esc(num(p.error_m))} m de error.`;
}

/** Cuánta agua: la clase tal como la declara la carta, dicha en palabras. */
function profundidad(p) {
  const [a, b] = [p.profundidad_min, p.profundidad_max];
  if (b == null) return `más de ${num(a)} metros`;
  return a ? `entre ${num(a)} y ${num(b)} metros` : `hasta ${num(b)} ${b === 1 ? 'metro' : 'metros'}`;
}

/** La carta de tsunami del SHOA: qué calcula y qué no. */
function fraseTsunami(res) {
  const p = res.tsunami[0].properties;
  return `El Servicio Hidrográfico de la Armada (SHOA) calculó hasta dónde entraría el mar en un tsunami muy
          grande, y este lugar queda adentro, con <strong>${esc(profundidad(p))} de agua</strong> (carta de
          ${esc(p.anio)}). Es un cálculo para un caso extremo: no dice cuándo va a pasar ni que vaya a pasar. La orilla
          de la carta calza con la costa a unos ${esc(num(p.error_m))} metros; su borde tierra adentro no lo pudimos comprobar.`;
}

/** El estudio de la DGA. Lo que no declara se dice: es lo que le quita peso. */
function fraseDga(res) {
  const p = res.dga[0].properties;
  return `La Dirección General de Aguas marca esta zona como de <strong>riesgo de inundación</strong>
          (ríos: ${esc(p.rio)}; documento de ${esc(p.anio_documento)}). No explica cómo la trazó ni cada cuántos
          años se inunda, incluye el cauce del río, y su borde tiene cerca de ±${esc(num(p.error_m))} m de error: habla del
          sector, no de una casa.`;
}

/** Las calles que se anegan, dichas aparte del desborde. */
function fraseCalles(res) {
  const { f, d } = res.calles[0];
  const n = res.calles.length;
  return `${d < 15 ? 'justo acá' : `a ${metros(d)}`} SENAPRED registra
          ${/colector/i.test(f.properties.causa) ? 'colectores de lluvia que no dan abasto'
    : 'un camino o paso que se anega'}${
    solucionado(f) ? ' (lo da por solucionado)' : ` (riesgo ${esc(String(f.properties.nivel).toLowerCase())})`}${
    n > 1 ? `, y hay ${n} puntos así a menos de ${RADIOS.cercano} metros` : ''}. No es un río que se
          sale: es agua de lluvia que no alcanza a escurrir.`;
}

/** Qué borde es. «Un área marcada como inundable» a secas no dice si es norma,
 *  trazado nuestro o agua medida, y eso cambia cuánto pesa. */
const QUE_BORDE = {
  normativa: 'un área de riesgo del plan regulador',
  derivada: 'una zona que la cartografía de un documento oficial marca como inundable (el dibujo es nuestro, desde un plano en papel o imagen)',
  observada: 'una mancha donde el satélite midió agua',
};

function fraseBorde(res) {
  const i = incertidumbreBorde(res.borde.f);
  return `estás a ${metros(res.borde.d)} del borde de
          ${QUE_BORDE[res.borde.capa] || 'un área marcada como inundable'}. Ese
          borde puede estar corrido unos ${num(i)} metros${
            res.precision ? ` y tu ubicación ±${Math.round(res.precision)} m` : ''},
          así que a esta distancia <strong>adentro y afuera no se distinguen</strong>.`;
}

function metros(d) {
  if (d >= 1000) return `${num((d / 1000).toFixed(1))} km`;
  const n = Math.round(d);
  return `${n} ${n === 1 ? 'metro' : 'metros'}`;
}

/** La clase de un estudio, en una frase que se pueda leer: el dato trae «alto» o «susceptibilidad media». */
function conClase(c) {
  const t = String(c || '').toLowerCase();
  if (/^suscept/.test(t)) return `con ${t}: el terreno se presta para que llegue el agua`;
  return /^(muy )?(alt|medi|baj)/.test(t) ? `con peligro ${t}` : `como ${t}`;
}

function claseGore(c) {
  return { MAXIMA: 'máxima', MEDIA: 'media' }[c] || String(c || '').toLowerCase();
}

function fraseModelo(res) {
  return res.gore.length
    ? `un cálculo regional de 2016 pone este punto en su <strong>${
      res.gore[0].properties.clase === 'MAXIMA' ? 'nivel más alto' : 'segundo nivel más alto'}</strong> de amenaza
       de inundación (sirve para ver un valle, no una cuadra)`
    : `un cálculo mundial, muy a grandes rasgos, dice que hasta acá podría llegar una crecida muy grande,
       de las que ocurren en promedio una vez cada 100 años`;
}

/** Lo más importante para quien quiere comprar: si el plan derechamente no deja construir. */
const zonaNoEdificable = (res) => res.areas.find((a) => a.properties.no_deja_construir);
const noDeja = (res) => (zonaNoEdificable(res)
  ? ` <strong>El plan no deja construir en esta zona</strong>: dice «${esc(zonaNoEdificable(res).properties.no_deja_construir)}».` : '');

/** Cuando la ordenanza dice cada cuánto se inunda la zona. Es de lo más útil que puede traer un plan. */
function cadaCuanto(areas) {
  const c = areas.find((a) => a.properties.se_inunda_cada)?.properties.se_inunda_cada;
  return c ? ` La ordenanza dice que aquí se inunda <strong>${esc(c)}</strong>.` : '';
}

function porQueBase(res) {
  switch (res.decide) {
    case 'observada': {
      const f = fechasDeAgua(res.sar);
      return `Un satélite midió agua sobre este punto${f ? ` el ${f}` : ''}. No es un
              modelo: es agua que estuvo ahí.`;
    }
    case 'normativa': {
      return `El plan regulador de tu comuna declaró esta zona <strong>área de riesgo
              por ${esc(fenomenosDe(res.areasAgua))}</strong>.
              ${res.areasAgua[0].properties.estado_plan
                ? `Ese plan está ${esc(res.areasAgua[0].properties.estado_plan)}: pregunta en la
                   Dirección de Obras si ya rige.`
                : 'Esto cuenta por ley cuando pides un permiso para construir.'}${
                cadaCuanto(res.areasAgua)}${noDeja(res)}`;
    }
    case 'dga': return `${fraseDga(res)} Ningún registro cercano ni plan regulador marca este punto.`;
    case 'estudio': return fraseEstudio(res);
    case 'tsunami': return fraseTsunami(res);
    case 'sin_amenaza': {
      const p = res.areas[0].properties;
      if (p.el_plan_la_llama) {
        return `Es la zona <strong>${esc(p.zona)}</strong> del plan regulador de ${esc(p.comuna)}, y el plan la
                restringe por <strong>${esc(p.el_plan_la_llama)}</strong>. Otra capa del mismo ministerio la llama zona
                de inundación. Las dos no pueden tener razón: pregunta en la Dirección de Obras cuál es la amenaza.${noDeja(res)}`;
      }
      return `Es la zona <strong>${esc(p.nombre || p.zona)}</strong> del plan regulador de ${esc(p.comuna)}.
              El plan la restringe y no explica por cuál amenaza. Otra capa del MINVU le pone
              ${esc((String(p.nota_fuente).split('MINVU: ')[1] || 'inundación').replace(/\.$/, ''))}, sin
              decir en qué se basa. <strong>Puede ser por el agua o por otra cosa</strong>: pregúntalo en la
              Dirección de Obras antes de sacar conclusiones.${noDeja(res)}`;
    }
    case 'calles': {
      const t = fraseCalles(res);
      return `${t.charAt(0).toUpperCase() + t.slice(1)} De ríos y esteros no hay registro
              ${res.cerca.length ? `en este punto; el más cercano está a ${metros(res.cerca[0].d)}` : 'a menos de 1,5 km'}.`;
    }
    case 'derivada': {
      const p = (res.laminas.find(laminaAlta) || res.laminas[0]).properties;
      const norma = res.laminas.some((f) => f.properties.efecto_legal);
      return `${norma
        ? `El plano del ${esc(instrumentoDe(res.laminas))}${esIntercomunal(res.laminas) ? '' : ' de tu comuna'} marca esta zona como
           <strong>área de riesgo por ${esc(fenomenoDe(res.laminas))}</strong>`
        : `El estudio de riesgo de tu comuna (${esc(p.anio)}) marcó esta zona <strong>${esc(conClase(p.clase))}</strong>`}.
        Ese plano está publicado sólo como imagen: la mancha la dibujamos nosotros desde
        el plano, y su borde puede estar corrido unos ${esc(num(incertidumbreBorde(res.laminas[0])))} metros.${String(p.efecto_legal || '').includes('Ojo:')
          ? ' <strong>El plano llega hasta acá, pero este lugar queda fuera de las comunas del plan</strong>: pregunta en la Dirección de Obras si rige.' : ''}`;
    }
    case 'borde': {
      const t = fraseBorde(res);
      return t.charAt(0).toUpperCase() + t.slice(1);
    }
    case 'registros': {
      const cercanos = res.cerca.filter((c) => c.d <= RADIOS.medio);
      const cronicos = cercanos.filter((c) => c.f.properties.cronico).length;
      const nSol = cercanos.filter((c) => solucionado(c.f)).length;
      return `Hay ${cercanos.length} punto${cercanos.length > 1 ? 's' : ''} donde el
              municipio reportó inundación a menos de 500 metros` +
             (cronicos ? `, y ${cronicos} ${cronicos > 1 ? 'aparecen' : 'aparece'} en 3 o más temporadas de invierno.` : '.')
             + (nSol ? ` SENAPRED da por ${nSol > 1 ? `solucionados ${nSol === cercanos.length ? 'todos' : nSol}` : 'solucionado uno'}: pregunta qué obra se hizo.` : '');
    }
    case 'campamento': {
      const c = res.campamentos[0].properties;
      return `El catastro de campamentos del MINVU (${esc(c.anio)}) ubica el
              campamento <strong>${esc(c.nombre)}</strong> dentro de un área de
              riesgo por inundación. Es un catastro, no una norma ni una medición
              del agua.`;
    }
    case 'lejanos':
      return `Ninguna de las fuentes consultadas marca este punto. El registro más cercano de un río
              o estero que se desbordó está a ${metros(res.cerca[0].d)}.`;
    case 'propuesta':
      return `Ningún registro observado ni norma vigente alcanza este punto, pero
              ${frasePropuesta(res)}`;
    // Antes esta frase se mostraba también cuando el modelo regional clasificaba
    // el punto como amenaza máxima cuatro párrafos más abajo, en la misma ficha.
    case 'modelo':
      return `Ningún registro observado ni norma alcanza este punto, pero
              ${fraseModelo(res)}. Un modelo no es un registro: dice dónde podría
              llegar el agua, no dónde llegó.`;
    case 'modelo_validado': {
      const v = res.validado;
      const quien = v.capa === 'C_jrc100'
        ? 'la mancha que un modelo global calcula para una crecida de 100 años'
        : `el modelo regional de 2016${v.capa === 'C_gore_maxima' ? ', en su clase de amenaza máxima,' : ''}`;
      return `Ningún registro cercano ni norma alcanza este punto, pero cae en
              ${quien}. Ese modelo se comparó con ${esc(v.eventos)} inundaciones
              documentadas: dentro de su mancha hubo ${esc(num(v.lift))} veces más
              inundaciones que en el resto de la comuna (entre ${esc(num(v.ic95[0]))}
              y ${esc(num(v.ic95[1]))}, con 95 % de confianza). Sigue siendo un
              modelo: dice dónde podría llegar el agua, no dónde llegó.`;
    }
    default:
      return `Ninguna de las fuentes consultadas registra que un río o estero se haya desbordado en este punto
              ni a menos de 1,5 km.`;
  }
}

/** El mismo texto sin etiquetas, para lo que se reenvía como texto plano. */
function textoPlano(html) {
  return String(html).replace(/<[^>]+>/g, '')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'").replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ').trim();
}

/** Qué conviene hacer con esta respuesta, según qué la decidió. Devuelve frases
 *  cortas en HTML. Todo sale de docs/GUIA_CIUDADANA.md, que cita la norma de cada
 *  punto: acá no se agrega ninguna afirmación legal que no esté allá. No habla de
 *  emergencia ni predice nada: es para antes de comprar, arrendar o construir. */
function pasos(res, c) {
  const dom = c ? `la Dirección de Obras de ${esc(c.comuna)}` : 'la Dirección de Obras de tu municipalidad';
  const norma = res.areas.length || res.laminas.some((f) => f.properties.efecto_legal);
  const certificado = `Pide en ${dom} el <strong>Certificado de Informaciones Previas</strong> del predio, el papel que dice qué reglas tiene ese terreno`;
  if (zonaNoEdificable(res)) {
    return [`${certificado}: debe decir si está en área de riesgo.`,
      `<strong>El plan no deja construir en esta zona.</strong> Antes de firmar o de pagar, pide por escrito en la
       Dirección de Obras si eso rige para este predio.`];
  }
  if (norma) {
    return [`${certificado}: debe decir si está en área de riesgo.`,
      `En general se puede construir, pero sólo con un <strong>estudio fundado</strong>: firmado por un
       especialista, aprobado, y que diga qué obras hacer. Pregunta si existe antes de firmar o de gastar.`];
  }
  const l = [`${certificado}. Si no menciona inundación, <strong>no significa que no se
      inunde</strong>: sólo informa lo que el plan regulador estudió.`,
    `Antes de comprar o arrendar, pregunta a los vecinos si se ha inundado, y al dueño
     <strong>por escrito</strong>: la respuesta queda.`];
  if (res.calles.length) {
    l.push(`Anda a mirar las calles un día de lluvia fuerte y pregunta hasta dónde llega el agua.`);
  }
  if (c && c.le_falta.length && ['sindato', 'bajo'].includes(res.nivel)) {
    l.push(`En ${esc(c.comuna)} falta información pública. En el detalle hay una solicitud
            lista para pedírsela a la autoridad.`);
  }
  return l;
}

/** Qué tan clara es la respuesta, en palabras. Va con un dibujo distinto por nivel (achurado
 *  tupido, achurado suelto, puntos), para que se distinga sin ver el color y en una hoja
 *  impresa en blanco y negro. No es una escala de alarma: dice cuánto se sabe. */
function palabraNivel(res) {
  if (res.decide === 'calles') return 'De ríos y esteros no lo sabemos';
  if (['dga', 'propuesta', 'modelo'].includes(res.decide)) return 'Hay un indicio, sin confirmar';
  if (res.nivel === 'alto' && res.decide === 'registros') return 'Hay evidencia muy cerca de este lugar';
  return { alto: 'Hay evidencia en este lugar', medio: 'Hay señales, pero falta confirmarlo',
    bajo: 'No lo sabemos', sindato: 'No lo sabemos' }[res.nivel];
}

const cintaVeredicto = (res, etiquetaTitulo = 'h2') => `<div class="veredicto v-${res.nivel}">
    <p class="nivel">${palabraNivel(res)}</p>
    <${etiquetaTitulo}>${esc(res.titulo)}</${etiquetaTitulo}>
  </div>`;

/** Cuántas veces pasó el satélite, sin la lista de fechas: está en el detalle. */
function pasadasEnPalabras(res) {
  const f = fechasDePasada(res.coberturaSar);
  if (!f.length) return 'Pasó y no vio agua';
  return f.length === 1 ? `Pasó el ${f[0]} y no vio agua` : `Pasó ${f.length} días y no vio agua; el último, el ${f[f.length - 1]}`;
}

/** Una línea por fuente: qué dice cada una de este punto. No se suman ni se promedian
 *  (REGLAS §1.3): la persona ve de un vistazo cuáles lo marcan, cuáles no y cuáles no
 *  miraron. `marca`: si, no, o nd cuando la fuente no puede decir nada de este lugar. */
function filasFuentes(res, c) {
  const filas = [];
  const pon = (marca, fuente, dice, anio) => filas.push({ marca, fuente, dice, anio });
  const a = res.areasAgua[0] || res.areas[0];
  const legal = res.laminas.find((f) => f.properties.efecto_legal);
  const sinMapa = c && !c.poligonos_area_riesgo && !c.poligonos_vectorizados_por_nosotros;
  const bordePlan = res.borde && ['normativa', 'derivada'].includes(res.borde.capa);
  if (res.areasAgua.length) pon('si', 'Plan regulador', `Área de riesgo por ${fenomenosDe(res.areasAgua)}`, a.properties.anio);
  else if (legal) pon('si', 'Plan regulador', `Área de riesgo por ${fenomenoDe(res.laminas)}, dibujada por nosotros desde el plano`, legal.properties.anio);
  else if (a) pon('duda', 'Plan regulador', a.properties.el_plan_la_llama
    ? `Zona restringida por ${a.properties.el_plan_la_llama}; otra capa dice inundación` : 'Zona restringida por riesgo, sin decir de qué', a.properties.anio);
  else if (bordePlan) pon('duda', 'Plan regulador', `A ${metros(res.borde.d)} de una zona de riesgo: no se distingue si está adentro`);
  else if (sinMapa) pon('nd', 'Plan regulador', `No encontramos el mapa de riesgo del plan de ${c.comuna}`);
  else if (res.planCerca) pon('no', 'Plan regulador', `No marca este punto. La zona de riesgo más cercana está a ${metros(res.planCerca.d)}`);
  else pon('no', 'Plan regulador', 'Sus zonas de riesgo no marcan este punto; puede que el plan no llegue hasta acá');
  const estudio = res.laminas.find((f) => !f.properties.efecto_legal);
  if (estudio) pon('si', 'Estudio de riesgo', `Marca el lugar ${conClase(estudio.properties.clase)}; el dibujo es nuestro`, estudio.properties.anio);
  if (res.propuestas.length) {
    const r = res.propuestas.some((f) => f.properties.clase === 'riesgo');
    pon('duda', 'Plan propuesto', `${r ? 'Lo marca como área de riesgo' : 'Lo cuida por ser humedal, lago o cauce'}, pero todavía no rige`);
  }
  if (res.estudio) {
    const { anio } = res.estudio.f.properties;
    const rio = `Estudio del río ${res.estudio.f.properties.rio}`;
    const { caso } = res.estudio.f.properties;
    if (res.estudio.dentro) pon('si', rio, caso ? `Calcula que en ${caso} el agua pudo llegar hasta acá` : 'Calcula que una crecida muy grande llega hasta acá', anio);
    else if (res.estudio.borde != null) pon('duda', rio, 'Justo en el borde de la crecida que calcula', anio);
    else pon('no', rio, 'La crecida muy grande que calcula no llega a este punto', anio);
  }
  if (estado.tsunami) {
    const conCarta = c && estado.tsunami.features.some((f) => normalizaTexto(f.properties.comuna) === normalizaTexto(c.comuna));
    if (res.tsunami.length) pon('si', 'Tsunami, según el SHOA', `El mar llegaría con ${profundidad(res.tsunami[0].properties)} de agua`, res.tsunami[0].properties.anio);
    else if (res.finDeCarta) pon('nd', 'Tsunami, según el SHOA', `Una carta termina a ${metros(res.finDeCarta.d)} de acá: no sabemos si alguien calculó este lugar`);
    else if (res.tsunamiCerca) pon('no', 'Tsunami, según el SHOA', `No marca este punto. La zona que marca está a ${metros(res.tsunamiCerca.d)}`);
    else if (conCarta) pon('no', 'Tsunami, según el SHOA', 'Su carta no marca este lugar; puede que no llegue hasta acá');
  }
  if (res.campamentos.length) {
    pon('si', 'Catastro de campamentos', 'Lo ubica en área de riesgo por inundación', res.campamentos[0].properties.anio);
  }
  if (res.sar.length) pon('si', 'Satélite', `Vio agua el ${fechasDeAgua(res.sar)}`);
  else if (res.borde?.capa === 'observada') pon('duda', 'Satélite', `Vio agua a ${metros(res.borde.d)}: no se distingue si llegó acá`);
  else if (res.enCoberturaSar) pon('no', 'Satélite', `${pasadasEnPalabras(res)}. Entre casas, en laderas y bajo árboles casi no la distingue`);
  else pon('nd', 'Satélite', 'No pasó por acá durante las crecidas que revisamos');
  const cerca500 = res.cerca.filter((x) => x.d <= RADIOS.medio).length;
  const temporada = estado.puntos.features[0]?.properties.anio;
  if (cerca500) pon('cerca', 'Desbordes reportados', `${cerca500} a menos de ${RADIOS.medio} m`, temporada);
  else if (res.cerca.length) pon('no', 'Desbordes reportados', `El más cercano, a ${metros(res.cerca[0].d)}`, temporada);
  else pon('no', 'Desbordes reportados', 'Ninguno a menos de 1,5 km', temporada);
  if (estado.calles) {
    pon(res.calles.length ? 'cerca' : 'no', 'Calles que se anegan', res.calles.length
      ? `${res.calles.length} a menos de ${RADIOS.cercano} m, por lluvia` : `Ninguna reportada a menos de ${RADIOS.cercano} m`,
    temporada);
  }
  if (estado.zonasDga) {
    // Sólo dibuja tres ríos. En las comunas donde no trae ninguna zona no dijo «no»: no habló.
    if (res.dga.length) pon('duda', 'Estudio de la DGA', `La marca como zona de riesgo (${res.dga[0].properties.rio}), sin decir cómo la trazó`, '2019');
    else if (c && !c.zonas_dga) pon('nd', 'Estudio de la DGA', `No trae ninguna zona en ${c.comuna}`, '2019');
    else pon('no', 'Estudio de la DGA', 'No marca este punto', '2019');
  }
  const mod = [res.gore.length ? 'el regional' : '', res.enMancha ? 'el mundial' : ''].filter(Boolean);
  pon(mod.length ? 'si' : 'no', 'Modelos', mod.length
    ? `Lo marca ${mod.join(' y ')}: es un cálculo, a grandes rasgos` : 'No marcan este punto', '2016');
  return filas;
}
const DICE = { si: 'Sí lo marca', cerca: 'Hay cerca', no: 'No lo marca', nd: 'No lo sabe', duda: 'No es claro' };
const tablaFuentes = (res, c) => `<ul class="fuentes-punto">${filasFuentes(res, c).map((f) => `
  <li class="f-${f.marca}"><span class="marca"></span>
    <strong>${esc(f.fuente)}<span class="dice">${DICE[f.marca]}</span></strong>
    <span>${esc(f.dice)}${f.anio ? ` <span class="f-anio">${esc(f.anio)}</span>` : ''}</span></li>`).join('')}</ul>`;

/** Qué significa para quien tiene que decidir, en una frase. No agrega ningún dato: traduce el
 *  titular. Donde no se sabe, eso ya lo dice el recuadro de abajo. */
function enSimple(res) {
  if (zonaNoEdificable(res)) return 'El plan no deja construir en esta zona. Confírmalo por escrito antes de firmar.';
  const legal = 'No está prohibido comprar, pero para construir te van a exigir un estudio. Averígualo antes de firmar.';
  return {
    observada: 'Acá ya hubo agua. Antes de decidir, pregunta hasta dónde llegó y qué se ha hecho desde entonces.',
    normativa: legal,
    derivada: res.laminas.some((f) => f.properties.efecto_legal) ? legal
      : 'No es una norma, pero es una buena razón para preguntar antes de firmar.',
    registros: res.nivel === 'alto' ? 'Muy cerca ya hubo problemas. Pregunta a los vecinos hasta dónde llegó el agua.'
      : res.cerca.find((c) => !solucionado(c.f))?.d <= PEGADO ? 'Casi en este mismo lugar ya hubo un desborde. Pregunta a los vecinos hasta dónde llegó el agua.'
        : 'Cerca hubo problemas, pero no sabemos si el agua alcanza este lugar. Pregunta a los vecinos.',
    sin_amenaza: 'Puede ser por el agua o por otra cosa. Pregúntalo en la municipalidad antes de decidir.',
    borde: 'El mapa no alcanza a distinguir si este lugar queda adentro o afuera. Lo prudente es tratarlo como si quedara adentro.',
    tsunami: 'Es para un caso extremo, pero conviene saberlo antes de comprar o construir en la costa.',
    estudio: res.estudio?.f.properties.caso ? 'Es un cálculo de una crecida que ya ocurrió. Pregunta a los vecinos hasta dónde llegó el agua ese año.'
      : 'Es un cálculo para una crecida muy grande. Es una buena razón para preguntar antes de firmar.',
    dga: 'Es una pista, no una prueba. Pregunta más antes de decidir.',
    propuesta: 'Todavía no obliga a nadie, pero podría cambiar lo que se puede construir. Pregunta en qué va ese plan.',
    modelo: 'Es una pista, no una prueba. Pregunta más antes de decidir.',
    calles: 'No es un río, pero con lluvia fuerte el agua puede quedarse en la calle.',
  }[res.decide] || '';
}

/** Preguntas listas para mandar. Quien compra no sabe qué preguntar, y una respuesta por escrito
 *  queda. No afirman nada: sólo preguntan. */
function textoPreguntas(para) {
  const { etiqueta, lon, lat, comuna } = estado.ultimo;
  const l = para === 'vende'
    ? ['Hola. Antes de decidir por este terreno necesito que me respondas por escrito:', '',
      '1. ¿Se ha inundado alguna vez el terreno, la casa o la calle? ¿Cuándo y hasta qué altura?',
      '2. ¿Tienes el Certificado de Informaciones Previas del predio? ¿Me mandas una copia?',
      '3. ¿Se ha hecho algún estudio de riesgo o alguna obra para que no entre el agua?']
    : [`Hola. Necesito información sobre un predio${comuna ? ` en ${comuna.comuna}` : ''}:`, '',
      '1. ¿Está en un área de riesgo del plan regulador vigente? ¿Por cuál amenaza?',
      '2. ¿Se puede construir ahí? ¿Qué estudio se exige?',
      '3. ¿Hay un plan nuevo en trámite que cambie eso?',
      '4. ¿La municipalidad tiene registro de inundaciones en ese sector?',
      '5. ¿Qué necesito para pedir el Certificado de Informaciones Previas?'];
  return [...l, '', `El lugar: ${etiqueta}`, enlaceLugar(lon, lat)].join('\n');
}

async function copiar(texto, listo) {
  try { await navigator.clipboard.writeText(texto); elAviso().textContent = listo; }
  catch { elAviso().textContent = 'No se pudo copiar en este aparato.'; }
}
/** El resultado de un botón se dice al lado del botón: arriba, junto al buscador, no se ve. */
const elAviso = () => $('#resultado-boton') || elEstado();

/** Leer la respuesta en voz alta. Sólo con una voz instalada en el aparato: las otras mandan el
 *  texto a un servidor, y este sitio promete que la consulta no sale de aquí. */
function vozLocal() {
  const vs = window.speechSynthesis?.getVoices().filter((v) => v.localService && /^es/i.test(v.lang)) || [];
  return vs.find((v) => /CL|419|MX|US/i.test(v.lang)) || vs[0] || null;
}
function escuchar() {
  const s = window.speechSynthesis;
  const b = $('#btn-escuchar');
  if (s.speaking) { s.cancel(); b.textContent = 'Escuchar'; return; }
  const { res, comuna } = estado.ultimo;
  const u = new SpeechSynthesisUtterance([palabraNivel(res), res.titulo, enSimple(res), textoPlano(partesPorQue(res)[0]),
    'Qué puedes hacer ahora.', ...pasos(res, comuna).map(textoPlano)].filter(Boolean).join('. ').replace(/±/g, 'más o menos ')
    .replace(/\.\./g, '.'));
  u.voice = vozLocal(); u.lang = u.voice.lang; u.rate = 0.95;
  u.onend = () => { b.textContent = 'Escuchar'; };
  b.textContent = 'Detener';
  s.speak(u);
}

const PALABRAS = [
  ['Plan regulador', 'La norma de la comuna que dice qué se puede construir en cada zona.'],
  ['Área de riesgo', 'Zona donde el plan reconoce un peligro, como el agua. Se puede comprar, pero para construir se exige un estudio.'],
  ['Certificado de Informaciones Previas', 'Papel de la municipalidad que dice qué reglas rigen para un predio. Se pide en la Dirección de Obras.'],
  ['Dirección de Obras', 'La oficina de la municipalidad que da los permisos para construir.'],
  ['Plan propuesto', 'Un borrador. Puede cambiar y todavía no obliga a nadie.'],
  ['Anegamiento', 'Agua que se junta y no escurre. No es un río que se sale.'],
  ['Crecida de una vez cada 100 años', 'Cada año hay cerca de 1 posibilidad en 100 de que ocurra una así o mayor. Puede pasar el próximo invierno.'],
  ['Modelo o cálculo', 'Una cuenta de hasta dónde podría llegar el agua. Nadie la vio ahí.'],
  ['DGA y MINVU', 'La Dirección General de Aguas y el Ministerio de Vivienda y Urbanismo.'],
  ['SENAPRED', 'El servicio público a cargo de prevenir y responder a los desastres.'],
];

/** Respuesta corta: qué se sabe, por qué, qué hacer y qué dice cada fuente. */
function resumen(res, etiqueta, c) {
  const cont = $('#respuesta');
  let html = `${cintaVeredicto(res)}
    <div class="respuesta-cuerpo">
    <p class="direccion">${esc(etiqueta)}</p>
    ${avisoIncompleto()}${enSimple(res) ? `<p class="en-simple">${enSimple(res)}</p>` : ''}
    ${razonHtml(res)}`;

  // «Sin registros» es la respuesta que más fácil se lee al revés. La aclaración va pegada
  // al titular, no enterrada, y viaja también en el texto que se comparte por WhatsApp.
  // «Sin registro acá, el más cercano a 784 m» se lee igual de tranquilizador.
  if (['sindato', 'bajo'].includes(res.nivel)) {
    html += `<p class="aviso-fuerte">${['dga', 'propuesta', 'modelo'].includes(res.decide)
      ? 'Que falte una norma vigente o un registro <strong>no significa que acá no se inunde</strong>. Tómalo como un motivo para preguntar más.'
      : `Esto <strong>no significa que acá no se inunde</strong>. Significa que las fuentes que revisamos
             no lo dicen: muchas comunas no tienen quién lo mida.`}</p>`;
  }
  cont.innerHTML = `${html}</div>`;
  const sigue = $('#respuesta-sigue');
  sigue.innerHTML = `<div class="pasos"><h3>Qué puedes hacer ahora</h3>
    <ol><li>${pasos(res, c).join('</li><li>')}</li></ol>
    <p class="preguntas">Preguntas listas para mandar:</p>
    <div class="acciones">
      <button type="button" class="secundario" id="btn-preguntas-vende">Copiar para quien vende</button>
      <button type="button" class="secundario" id="btn-preguntas-muni">Copiar para la municipalidad</button>
    </div>
    <p class="estado" id="resultado-boton" role="status" aria-live="polite"></p>
    <details class="letra-chica palabras"><summary>Qué significan estas palabras</summary>
      <dl>${PALABRAS.map(([p, q]) => `<dt>${p}</dt><dd>${q}</dd>`).join('')}</dl></details>
  </div>
  <h3 class="titulo-fuentes">Qué dice cada fuente de este punto</h3>
  ${tablaFuentes(res, c)}
  <div class="acciones">
    <button type="button" id="btn-ver-detalle">Ver todo el detalle y las fuentes</button>
    <button type="button" class="secundario" id="btn-compartir-corto">Compartir este lugar</button>
    ${vozLocal() ? '<button type="button" class="secundario" id="btn-escuchar">Escuchar</button>' : ''}
  </div>
  <p class="si-sube"><a href="que-hacer.html#durante">Si el agua ya está subiendo, parte por acá</a></p>`;
  cont.classList.remove('oculto');
  sigue.classList.remove('oculto');
  document.body.classList.add('con-respuesta');
  $('#btn-ver-detalle').addEventListener('click', () => irAPestana('detalle'));
  $('#btn-compartir-corto').addEventListener('click', compartir);
  $('#btn-preguntas-vende').addEventListener('click', () => copiar(textoPreguntas('vende'), 'Copiado. Pégalo en WhatsApp o en un correo.'));
  $('#btn-preguntas-muni').addEventListener('click', () => copiar(textoPreguntas('muni'), 'Copiado. Pégalo en un correo a la municipalidad.'));
  window.speechSynthesis?.cancel();   // no seguir leyendo el lugar anterior
  $('#btn-escuchar')?.addEventListener('click', escuchar);
  traerRespuesta();
}

/** La hoja que se imprime: respuesta, mapa, qué pedir y qué dice cada fuente, en una página.
 *  Detrás se imprime el detalle. La imagen del mapa se pide recién dibujado, porque WebGL
 *  borra el lienzo apenas lo muestra. */
function armarHoja() {
  const el = $('#hoja');
  if (!estado.ultimo) { el.innerHTML = ''; document.body.classList.remove('con-hoja'); return; }
  const { res, etiqueta, lon, lat, comuna } = estado.ultimo;
  let mapa = '';
  if (estado.mapa) {
    try {
      // Desde la pestaña de detalle el mapa está oculto y mide cero; y si la persona lo movió,
      // el círculo del centro marcaría otro lugar. Se arregla, se copia y se deja como estaba.
      const m = estado.mapa;
      const panel = $('#panel-respuesta');
      const oculto = panel.hidden;
      const antes = { center: m.getCenter(), zoom: m.getZoom(), bearing: m.getBearing() };
      panel.hidden = false;
      m.resize();
      m.jumpTo({ center: [lon, lat], zoom: Math.max(antes.zoom, 13), bearing: 0 });
      m.redraw();
      mapa = `<img class="hoja-mapa" alt="Mapa del lugar consultado" src="${
        estado.mapa.getCanvas().toDataURL('image/jpeg', 0.85)}"><span class="hoja-cruz" aria-hidden="true"></span>`;
      m.jumpTo(antes);
      panel.hidden = oculto;
    } catch { /* sin mapa la hoja sirve igual */ }
  }
  const hoy = new Date();
  el.innerHTML = `
    <p class="hoja-sitio">¿Se inunda donde vivo? · ${esc(REGION.nombre)} · consulta del ${
      hoy.getDate()} de ${MESES[hoy.getMonth()]} de ${hoy.getFullYear()}</p>
    ${cintaVeredicto(res, 'h1')}
    <p><strong>Lugar:</strong> ${esc(etiqueta)}${comuna ? `, comuna de ${esc(comuna.comuna)}` : ''}
      (latitud ${lat.toFixed(5)}, longitud ${lon.toFixed(5)}).</p>
    ${avisoIncompleto()}<p>${porQue(res)}</p>
    ${mapa ? `<div class="hoja-doble"><div class="hoja-marco">${mapa}</div>${$('#leyenda').outerHTML.replace('id="leyenda"', '')}</div>` : ''}
    <h2>Qué pedir</h2><ol><li>${pasos(res, comuna).join('</li><li>')}</li></ol>
    <h2>Qué dice cada fuente de este punto</h2>${tablaFuentes(res, comuna)}
    <p class="hoja-pie"><strong>No es información oficial del Estado ni un pronóstico.</strong> Que una
      fuente no marque el lugar no significa que no se inunde. Proyecto personal de Nicolás Mendoza y
      Roberto Laregla, geólogos, sin respaldo institucional. Mapa: © colaboradores de OpenStreetMap${
      estado.base === 'satelite' ? ' e imágenes de Esri, Maxar, Earthstar Geographics' : ''}.
      ${esc(enlaceLugar(lon, lat))}</p>`;
  document.body.classList.add('con-hoja');
}

/** Las respuestas que no son de un punto no tienen segunda parte: la vieja no puede quedar. */
function sinSegundaParte() {
  $('#respuesta-sigue').innerHTML = '';
  $('#respuesta-sigue').classList.add('oculto');
  document.body.classList.add('con-respuesta');
}

/** Lleva el veredicto a la pantalla si quedó fuera de ella.
 *
 *  En un celular de 375 px la respuesta aparece debajo del buscador, del texto
 *  de para qué sirve y del descargo: a 790 px de arriba, en una pantalla de
 *  812. Quien tocaba «Buscar» no veía cambiar nada; quien tocaba el mapa, que
 *  está más abajo, tampoco, porque la respuesta le quedaba arriba, fuera de la
 *  vista (medido el 5-dic-2026, tools/auditoria/vM_visor_celular.py). Si ya se
 *  ve, no se mueve nada: en escritorio la página no salta. */
function traerRespuesta() {
  $('#sobre-el-visor').open = false;   // con una respuesta a la vista, lo general espera plegado
  const el = $('#respuesta');
  if (!el || el.classList.contains('oculto') || el.closest('[hidden]')) return;
  const r = el.getBoundingClientRect();
  if (r.top >= 0 && r.top < innerHeight * 0.6) return;
  const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
  el.scrollIntoView({ block: 'start', behavior: quieto ? 'auto' : 'smooth' });
}

/** Muestra el mapa desde cualquier pestaña y después lo mueve.
 *
 *  «Ver en el mapa» y «Ver el plano» viven en la pestaña de detalle, pero el
 *  mapa vive en la otra. Movían un mapa oculto: el botón no hacía nada visible,
 *  en ningún tamaño de pantalla. Ahora se cambia de pestaña, MapLibre vuelve a
 *  medirse (irAPestana) y la página baja hasta el mapa antes de moverlo. */
function verEnMapa(mover) {
  irAPestana('respuesta', false);
  const env = document.querySelector('.mapa-envoltorio');
  if (env) env.scrollIntoView({ block: 'start' });
  if (estado.mapa && mover) mover(estado.mapa);
}

/* ----------------------------------------------------------------- render */

/* Cómo se nombra cada fenómeno hídrico en pantalla. Sólo se muestra cuando NO
 * es fluvial: el visor es de inundación fluvial, así que lo que hay que
 * advertir es cuando un polígono declara otra cosa. */
/** El fenómeno en dos palabras, para el titular. La versión larga de abajo
 *  explica; ésta sólo tiene que evitar que un anegamiento se lea como desborde. */
const FENOMENO_CORTO = {
  anegamiento: 'anegamiento',
  napa_freatica: 'agua subterránea que sube (napa)',
  litoral: 'inundación desde el mar',
};
/** En cuántas comunas hay alguna área de riesgo: cambia mucho de una región a otra. */
function fraseComunasConArea() {
  if (!estado.areasRiesgo) return '';
  const n = new Set(estado.areasRiesgo.features.map((f) => normalizaTexto(f.properties.comuna))).size;
  return `Además, en esta región sólo ${n} de ${REGION.comunas.length} comunas tienen alguna.`;
}
/** Todos los fenómenos de las áreas que cubren el punto. En la costa del Biobío una zona
 *  de río y una de tsunami se montan, y nombrar sólo la primera escondía la otra. */
function fenomenosDe(areas) {
  const tipos = [...new Set(areas.map((a) => a.properties.tipo_hidrico || 'fluvial'))]
    .sort((a, b) => (b === 'fluvial') - (a === 'fluvial'));
  const n = (t) => FENOMENO_CORTO[t] || (t === 'fluvial' ? 'inundación' : t);
  if (tipos.length === 1) return n(tipos[0]);
  return listaEnEspanol(tipos.map((t) => (t === 'fluvial' ? 'desborde de un cauce' : n(t))))
    .replace(/ y (?=i[^aeou])/, ' e ');
}
const FENOMENO = {
  anegamiento: 'anegamiento, no desborde',
  napa_freatica: 'afloramiento de napa',
  litoral: 'inundación desde el mar (tsunami o marejada), no de un río',
};
/** El desglose de las áreas de riesgo por fenómeno. Un número solo se lee como
 *  «inundación», y casi un tercio es napa, drenaje o mar (REGLAS §1.4). Un tipo
 *  sin nombre acá se muestra tal cual: esconderlo haría que la suma no cuadre. */
const FENOMENO_AREAS = {
  fluvial: 'de desborde de cauces',
  napa_freatica: 'de afloramiento de napa',
  anegamiento: 'de anegamiento por drenaje',
  litoral: 'de inundación desde el mar',
  sin_amenaza_declarada: 'en que el plan no dice de qué es el riesgo',
};
const desgloseFenomeno = (cuenta) => listaEnEspanol(Object.entries(cuenta)
  .sort((a, b) => b[1] - a[1])
  .map(([t, k]) => `${k.toLocaleString('es-CL')} ${FENOMENO_AREAS[t] || t}`));
const CLASE_NIVEL = {
  'Muy Alto': 'p-muyalto', 'Alto': 'p-alto', 'Medio': 'p-medio', 'Bajo': 'p-bajo',
};

function esc(t) {
  return String(t ?? '').replace(/[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

/** Globo de un evento de la capa E. Todo lo que dice sale del feature: fecha,
 *  lugar, fenómeno, fuente con enlace, tipo de fuente, error de ubicación,
 *  confianza y segundo lector. Las propiedades llegan como texto o número
 *  porque MapLibre aplana los features al consultarlos. */
function popupDocumentada(p) {
  const url = String(p.fuente_url || '');
  const enlace = /^https?:\/\//i.test(url)
    ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">abrir la fuente</a>`
    : 'enlace no declarado';
  const tipo = p.fuente_tipo === 'oficial' ? 'autoridad (oficial)' : 'prensa';
  const lector = p.segundo_lector === 'no'
    ? 'no: la clasificación es la del primer investigador'
    : esc(p.segundo_lector);
  const fecha = String(p.fecha || 'no declarada').replace('/', ' a ');
  return `<strong>Inundación documentada · ${esc(fecha)}</strong><br>` +
    `<span style="font-size:.85em">${esc(p.lugar)} · ${esc(p.comuna)}<br>` +
    `Fenómeno: ${esc(p.fenomeno)}</span>` +
    (p.fuente_dice
      ? `<br><span style="font-size:.8em">Qué dice la fuente (resumen nuestro): ` +
        `${esc(p.fuente_dice)}</span>` : '') +
    `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
    `Fuente: ${tipo} · ${enlace}<br>` +
    `Error de ubicación: ±${esc(p.error_m)} m (lugar nombrado: ${esc(p.precision)})<br>` +
    `Confianza: ${esc(p.confianza)}` +
    (p.confianza === 'baja' ? ' <strong>(baja)</strong>' : '') + `<br>` +
    `Segundo lector: ${lector}` +
    (p.segundo_lector_nota && p.segundo_lector_nota !== 'null'
      ? `<br><em>${esc(p.segundo_lector_nota)}</em>` : '') + `</span>`;
}

/** Globo con todos los eventos bajo el toque y, una sola vez, qué es la capa. */
function globoDocumentadas(lista) {
  return `<div style="max-height:230px;overflow:auto">` +
    lista.map(popupDocumentada).join('<hr style="margin:.5em 0;border-width:2px">') +
    `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
    `Registro de prensa o de la autoridad, no mapa de amenaza. ` +
    `El círculo es el error de ubicación, no hasta dónde llegó el agua.</span></div>`;
}


/** Línea de atribución. Todo dato mostrado tiene que decir de dónde salió y de
 *  cuándo es: un área de riesgo de un plan regulador de 1978 no significa lo
 *  mismo que una de 2022, y un modelo de 2016 no conoce las obras posteriores.
 *  Se lee del sello que cada feature trae pegado, no de una constante del
 *  frontend, para que no se pueda desincronizar del dato. */
/** Un número en el español de Chile: coma decimal. El resto del sitio ya lo
 *  hace en la ficha del satélite; la incertidumbre del borde salía «7.7 m». */
function num(x) {
  return String(x).replace('.', ',');
}

function atribucion(fc, primerFeature) {
  const p = primerFeature?.properties || {};
  const proc = fc?.procedencia || {};
  const fuente = p.fuente || proc.fuente || 'fuente no declarada';
  // Sin un polígono concreto no hay año que atribuir. Antes se caía al año de
  // la procedencia, que describe la descarga y no el instrumento: bajo un punto
  // de Angol (que entonces no tenía polígonos en la capa del MINVU) salía
  // «Año: 2010», que es el del plan de Temuco.
  const anio = primerFeature ? (p.anio || proc.fecha_dato || 'año no declarado') : null;
  const bajado = (proc.generado || '').slice(0, 10);
  return `<p class="fuente"><strong>Fuente:</strong> ${esc(fuente)}` +
         (anio ? ` · <strong>Año:</strong> ${esc(anio)}` : '') +
         // GeoIDE trae la resolución y su fecha en el Diario Oficial: es lo que
         // permite ir a buscar el instrumento, no sólo su año (F-111).
         (primerFeature && p.instrumento ? ` · <strong>Instrumento:</strong> ${esc(p.instrumento)}` : '') +
         (bajado ? ` · <span class="incert">datos obtenidos ${esc(bajado)}</span>` : '') +
         `</p>`;
}

/** Las fuentes que no dicen nada del punto van juntas y plegadas, después de las que sí. Con todo
 *  abierto el detalle pasaba de dos mil palabras y lo que importaba quedaba repartido. */
function plegarLoQueNoMarca(cont) {
  const bloques = [...cont.querySelectorAll('.evidencia[data-no-marca]')];
  if (!bloques.length) return;
  const d = document.createElement('details');
  d.className = 'letra-chica no-marcan';
  d.innerHTML = `<summary>Lo que revisamos y no marca este punto (${bloques.length})</summary>
    <p class="incert">Que no lo marquen no significa que no se inunde. Acá está qué mira cada una y qué no puede ver.</p>`;
  const despues = [...cont.querySelectorAll('.evidencia:not([data-no-marca]):not(.bloque-comuna)')].pop();
  if (despues) despues.after(d); else bloques[0].before(d);
  bloques.forEach((b) => d.appendChild(b));
}

/** El detalle de una consulta pasaba las mil palabras. De cada fuente queda a la vista lo que
 *  dice, su fuente y su año; las explicaciones largas van plegadas, y al imprimir se abren.
 *  No se pliega nada que cambie la lectura: los límites del radar van en su lista. */
function plegarLetraChica(cont) {
  for (const ev of cont.querySelectorAll('.evidencia:not(.bloque-comuna)')) {
    const chicas = [...ev.children].filter((x) => x.matches('p.incert'));
    if (!chicas.length) continue;
    const d = document.createElement('details');
    d.className = 'letra-chica';
    d.innerHTML = '<summary>Cómo leerlo y cuánto se equivoca</summary>';
    chicas.forEach((x) => d.appendChild(x));
    ev.appendChild(d);
  }
}

function render(res, etiqueta, lon, lat) {
  // La evidencia completa vive en la pestaña de detalle. Acá no se recorta
  // nada: lo que cambió es dónde se muestra, no cuánto se cuenta.
  const cont = $('#detalle-ficha');
  const comuna = comunaDe(res, lon, lat);
  resumen(res, etiqueta, comuna);
  const cercanos = res.cerca.slice(0, 5);
  const cronicos = res.cerca.filter((c) => c.f.properties.cronico);
  const responsables = [...new Set(
    res.cerca.filter((c) => c.d <= RADIOS.medio).map((c) => c.f.properties.responsable)
  )].filter(Boolean);

  let html = `${cintaVeredicto(res, 'h2')}
    <p class="direccion">${esc(etiqueta)}</p>
    ${razonHtml(res)}`;
  // La razón va también acá, no sólo en el resumen. Esta pestaña es la que se
  // copia y se imprime para la Dirección de Obras; con titular de borde traía
  // el titular y, debajo, «no cae dentro» sin distancia ni incertidumbre: quien
  // la leía se quedaba con la frase negativa (auditoría 15-nov-2026, F-100).

  /* --- Capa A: plan regulador. Va primera porque es la única con efecto legal --- */
  const noMarca = (si) => (si ? ' data-no-marca' : '');
  html += `<div class="evidencia"${noMarca(!res.areas.length && !res.laminas.length && !res.borde)}>
    <h3>Plan Regulador Comunal <span class="etiqueta">A · Lo que dice la norma</span></h3>`;
  if (res.areas.length) {
    html += `<p>Este punto cae dentro de <strong>${res.areas.length}</strong>
             ${res.areas.length === 1 ? 'área de riesgo declarada' : 'áreas de riesgo declaradas'}
             por el plan regulador:</p><ul>`;
    for (const a of res.areas) {
      const p = a.properties;
      html += `<li><strong>${esc(p.clasificacion || 'Área de riesgo')}</strong>`;
      // El fenómeno, dicho aparte del código de la zona. No es lo mismo que el
      // río se salga a que el colector no dé abasto: otra física, otra
      // mitigación y otro servicio a quién reclamarle. El sitio argumenta esa
      // distinción en todas partes y aun así los mostraba a todos juntos.
      if (!declaraAgua(a)) {
        html += ` <span class="sello sello-anteproyecto">${p.el_plan_la_llama ? 'no está claro si es por agua' : 'el plan no dice de qué es el riesgo'}</span>`;
      } else if (p.tipo_hidrico && p.tipo_hidrico !== 'fluvial') {
        html += ` <span class="sello sello-anteproyecto">${esc(
          FENOMENO[p.tipo_hidrico] || p.tipo_hidrico)}</span>`;
      }
      if (p.zona) html += ` <span class="incert">(zona ${esc(p.zona)})</span>`;
      if (p.otras_amenazas) {
        html += `<br><span class="incert">También figura por: ${esc(p.otras_amenazas)}.</span>`;
      }
      if (p.se_inunda_cada) html += `<br>Según la ordenanza, se inunda <strong>${esc(p.se_inunda_cada)}</strong>.`;
      if (p.nota_fuente) html += `<br><span class="incert">Ojo: ${esc(p.nota_fuente)}</span>`;
      if (p.no_deja_construir) html += '<br><strong>El plan no deja construir en esta zona.</strong>';
      if (p.usos_permitidos) html += `<br><span class="incert">Lo que el plan permite: ${esc(p.usos_permitidos)}</span>`;
      if (p.usos_prohibidos) {
        html += `<br><span class="incert">Usos prohibidos: ${esc(p.usos_prohibidos)}</span>`;
      }
      // Sólo se ofrece el enlace si el dato dice que sigue vigente: 9 de los 63
      // polígonos traen URL y varias llevaban a un 404. Un enlace roto en la
      // única capa con efecto legal es peor que no ofrecer ninguno.
      if (p.ordenanza_url && p.ordenanza_url_vigente) {
        html += `<br><a href="${esc(p.ordenanza_url)}" rel="noopener">Ver ordenanza</a>`;
      } else {
        html += `<br><span class="incert">La ordenanza de este plan no está
                 publicada en un enlace estable: pídela en la Dirección de Obras
                 de tu municipalidad.</span>`;
      }
      html += `</li>`;
    }
    const dudoso = res.areas.find((a) => a.properties.estado_plan)?.properties.estado_plan;
    html += dudoso
      ? `</ul><p>Este plan está <strong>${esc(dudoso)}</strong>: no sabemos si ya tiene efecto legal. Si rige,
             condiciona los permisos de edificación y los usos de suelo.</p>`
      : `</ul><p>Esto <strong>sí tiene efecto legal</strong>: condiciona permisos
             de edificación y usos de suelo en ese terreno.</p>`;
    // La norma es del plan, pero el dibujo de GeoIDE es del MINVU: su ficha lo
    // declara «Interpretación de los planos oficiales» con licencia
    // «Información referencial» (16-nov-2026). Sin esto, «efecto legal» se lee
    // como si el borde dibujado fuera el legal.
    if (res.areas.some((a) => String(a.properties.origen_capa || '').startsWith('GeoIDE'))) {
      html += `<p class="incert">El dibujo lo hizo el MINVU a partir de los planos
               oficiales y lo publica como <strong>información referencial</strong>.
               Lo que tiene efecto legal es el plano del plan regulador: cerca del
               borde, consúltalo en la Dirección de Obras de tu municipalidad.</p>`;
    }
    html += `
             <p class="incert">${zonaNoEdificable(res)
               ? 'En general, un área de riesgo condiciona y no prohíbe, pero <strong>el texto de esta zona no deja construir</strong>.'
               : 'Ojo con lo que esto significa: un área de riesgo <strong>no prohíbe construir, condiciona</strong>.'} La Ordenanza General
             (art. 2.1.17) permite autorizar proyectos si se acompaña un
             <strong>estudio fundado de un profesional especialista</strong>, aprobado
             por el organismo competente, que defina las obras de mitigación, y esas
             obras se ejecutan. Distinto es una <em>zona no edificable</em>, que sí
             prohíbe.</p>`;
  } else if (estado.areasRiesgo) {
    // Con cuidado: este bloque habla del VECTORIAL que publica el MINVU, no de
    // «el plan regulador» a secas. Decir «no cae dentro de un área declarada en
    // el plan regulador» era falso donde el plan sí la declara en un plano de
    // papel que nosotros vectorizamos (Angol hasta el 15-nov-2026), y el titular de
    // esta misma ficha lo dice cuatro centímetros más arriba. Una ficha que se
    // contradice consigo misma no se puede usar para decidir nada.
    // Si el punto cae en la banda de un borde normativo o derivado, «no cae
    // dentro» afirma de más: a esa distancia el dato no distingue.
    const bordeA = res.borde && ['normativa', 'derivada'].includes(res.borde.capa)
      ? res.borde : null;
    html += res.laminas.length
      ? `<p>Este punto no está en el mapa digital que publica el MINVU. Sí está
         dentro de la cartografía de otro documento oficial, que aparece más
         abajo: el organismo todavía no la publica en formato consultable.</p>`
      : bordeA
        ? `<p>Este punto queda a <strong>${metros(bordeA.d)}</strong>
           del borde de ${QUE_BORDE[bordeA.capa]}. Ese borde tiene
           ±${esc(num(incertidumbreBorde(bordeA.f)))} m de incertidumbre${
             res.precision ? ` y tu ubicación ±${Math.round(res.precision)} m` : ''},
           así que a esta distancia <strong>adentro y afuera no se
           distinguen</strong>: no se puede afirmar que quede fuera.</p>`
        : comuna && !comuna.poligonos_area_riesgo && !comuna.poligonos_vectorizados_por_nosotros
          ? `<p><strong>No encontramos el mapa de riesgo del plan regulador de ${esc(comuna.comuna)}</strong>, así que
             no podemos decir si este punto está dentro o fuera de un área de riesgo.</p>`
          : `<p>Este punto no cae dentro de ninguna de las áreas de riesgo por inundación que
             encontramos para el plan regulador.</p>`;
    html += `<p class="incert">Que no aparezca no significa que no exista: esta capa
             sólo trae instrumentos ya vigentes y publicados, y va por detrás de las
             aprobaciones. ${fraseComunasConArea()} Consulta en la Dirección de Obras de tu
             municipalidad.</p>`;
  }
  // Sin polígono en el punto no hay año que atribuir: pasarle el primero de la
  // capa mostraba el año del instrumento de OTRA comuna —«Año: 2010», que es el
  // de Temuco— bajo un punto de Angol, que entonces no tenía polígonos del MINVU.
  html += atribucion(estado.areasRiesgo, res.areas[0] || null);
  if (res.areas.length) {
    // Sólo cuando el polígono no trae su instrumento: los de GeoIDE dicen la
    // resolución y su fecha, y decirles «el año no está declarado» los
    // contradecía dos líneas más abajo.
    const conEae = res.areas.filter((a) => a.properties.eae_fecha_ingreso &&
                                           !a.properties.instrumento);
    if (conEae.length) {
      const a = conEae[0].properties;
      html += `<p class="incert">El año del plan regulador no está declarado en la
               capa publicada por MINVU. Lo que sí consta: el procedimiento
               «${esc(a.eae_procedimiento)}» ingresó a Evaluación Ambiental
               Estratégica el ${esc(a.eae_fecha_ingreso)} y su estado es
               «${esc(a.eae_estado)}». Eso indica actividad de actualización, no la
               vigencia del polígono que estás viendo.</p>`;
    }
  }
  html += `<p class="incert">Sólo existen dentro del límite urbano de comunas cuyo
           plan regulador las haya zonificado: que no haya polígono no significa
           que no se inunde, significa que el plan no lo declaró.</p></div>`;

  /* --- Capa A DERIVADA: cartografía que existía sólo en papel y que
     convertimos en geometría. Va inmediatamente después del bloque normativo
     porque donde no hay vectorial del MINVU es la ÚNICA evidencia que hay (en
     Angol lo fue hasta el 15-nov-2026, cuando apareció su capa en GeoIDE), y hasta el
     7-sep-2026 no aparecía en ninguna parte de esta ficha: se dibujaba en el
     mapa y nada más. El sello dice «derivado» con TEXTO, no sólo con el
     achurado del borde, porque REGLAS §1.5 lo exige y porque el color no se
     lee en blanco y negro ni se escucha en un lector de pantalla. --- */
  if (res.laminas.length) {
    const p = res.laminas[0].properties;
    const norma = res.laminas.some((f) => f.properties.efecto_legal);
    html += `<div class="evidencia">
      <h3>${esIntercomunal(res.laminas) ? 'Cartografía del plan intercomunal' : 'Cartografía del documento comunal'}
          <span class="etiqueta">A · Dibujado por nosotros</span></h3>
      <p>Este punto cae dentro de <strong>${res.laminas.length}</strong>
         ${res.laminas.length === 1 ? 'zona marcada' : 'zonas marcadas'} como
         ${fenomenoDe(res.laminas) === 'inundación' ? 'inundable' : 'anegable'} en la cartografía ${
           esIntercomunal(res.laminas) ? 'de un plan que abarca más de una comuna' : 'de tu comuna'}:</p><ul>`;
    for (const f of res.laminas) {
      const q = f.properties;
      html += `<li><strong>${esc(q.clase)}</strong>`;
      if (q.descripcion) html += ` <span class="incert">(${esc(q.descripcion)})</span>`;
      html += ` <span class="sello sello-anteproyecto">trazado derivado</span>`;
      html += `<br><span class="incert">${esc(q.fuente)}</span>`;
      if (q.efecto_legal) {
        html += `<br><span class="incert"><strong>Efecto legal:</strong>
                 ${esc(q.efecto_legal)}</span>`;
      }
      if (q.metodo_original) {
        html += `<br><span class="incert">Método del estudio original:
                 ${esc(q.metodo_original)}</span>`;
      }
      html += `</li>`;
    }
    html += `</ul>
      <p class="incert"><strong>Qué es nuestro y qué no.</strong> El contenido es
      del documento original, con su año y su método${norma
        ? `, y su efecto legal rige: es el plano de un ${esc(instrumentoDe(res.laminas))} aprobado`
        : `; es un levantamiento de riesgo, no una norma`}. Lo que construimos
      nosotros es el <strong>trazado</strong>: esa cartografía existe sólo como
      figura impresa, así que la georreferenciamos y la convertimos en geometría.
      El borde tiene ±${esc(num(incertidumbreBorde(res.laminas[0])))} m de
      incertidumbre, y no es el borde del vectorial oficial del MINVU.</p>`;
    html += atribucion(estado.laminas, res.laminas[0]);
    html += `</div>`;
  }

  /* --- Capa B: huella observada por radar. Va pegada al bloque normativo
     porque es la evidencia más fuerte que tiene el visor: no es lo que la
     norma declara ni lo que un modelo estima, es agua medida en una fecha.
     Los cuatro casos —vio agua, miró y no vio, no miró, y no tenemos la
     capa— están escritos: el que más importa es el tercero. --- */
  html += `<div class="evidencia"${noMarca(!res.sar.length && res.borde?.capa !== 'observada')}>
    <h3>Huella de inundación observada por satélite
        <span class="etiqueta">B · Observado por satélite</span></h3>`;
  if (res.sar.length) {
    for (const { properties: p } of aguaPorCrecida(res.sar)) {
      const f = fechaLarga(p.fecha_observacion);
      html += `<p>El radar del satélite <strong>detectó agua justo en este
               punto</strong>${f ? ` el <strong>${esc(f)}</strong>` : ''}.</p>`;
      if (p.evento) {
        html += `<p>Corresponde al evento <strong>${esc(p.evento)}</strong>. Esto no
                 es una zonificación ni un modelo: es agua medida desde el espacio
                 ese día.</p>`;
      }
      html += `<ul>`;
      if (p.hectareas != null) {
        html += `<li>La mancha de agua que contiene este punto mide
                 <strong>${esc(Number(p.hectareas).toLocaleString('es-CL',
                   { maximumFractionDigits: 1 }))} hectáreas</strong>.</li>`;
      }
      if (p.track) {
        // La dirección de la órbita se traduce, pero sólo si se reconoce: si la
        // fuente trae otra cosa se muestra tal cual, sin inventarle significado.
        const dir = { descending: 'descendente', ascending: 'ascendente' }[p.direccion]
                    || p.direccion;
        const detalle = [
          p.orbita_relativa != null ? `órbita relativa ${p.orbita_relativa}` : null,
          dir || null,
        ].filter(Boolean).join(', ');
        html += `<li>Pasada <strong>${esc(p.track)}</strong>` +
                (detalle ? ` (${esc(detalle)})` : '') +
                (p.plataforma ? ` del satélite ${esc(p.plataforma.toUpperCase())}` : '') +
                `.</li>`;
      }
      const refs = (p.fechas_referencia || []).map((d) => fechaLarga(d) || d);
      if (refs.length && p.caida_db != null && p.umbral_agua_db != null) {
        html += `<li>Se comparó con ${refs.length}
                 ${refs.length === 1 ? 'pasada previa' : 'pasadas previas'} de la misma
                 órbita (${esc(listaEnEspanol(refs))}): para contar como agua, el
                 eco del radar tenía que caer al menos
                 ${esc(String(Math.abs(p.caida_db)).replace('.', ','))} dB y quedar bajo
                 ${esc(String(p.umbral_agua_db).replace('.', ','))} dB, que es la firma
                 del agua abierta (lisa, devuelve la señal lejos de la antena y por eso
                 se ve negra).</li>`;
      }
      html += `</ul>`;
    }
    for (const c of crecidasSinAgua(res)) {
      html += `<p>También pasó sobre esta zona durante otra crecida (<strong>${esc(c.evento.nombre)}</strong>)
               y esa vez <strong>no detectó agua</strong>. Eso no quiere decir que no la hubiera.</p>`;
    }
    html += atribucion(estado.sar, res.sar[0]);
    html += `<p class="incert">Es la foto del instante en que pasó el satélite, no
             el máximo del evento: donde el agua subió y bajó entre dos pasadas,
             la huella queda corta. Lo que sí está: acá hubo agua.</p>`;
  } else if (res.enCoberturaSar) {
    const fechas = fechasDePasada(res.coberturaSar);
    const cuando = fechas.length === 1
      ? ` el <strong>${esc(fechas[0])}</strong>`
      : fechas.length ? ` los días <strong>${esc(listaEnEspanol(fechas))}</strong>` : '';
    // «Sí miró este punto» decía de más: la cobertura es un contorno de bloques
    // de ~1,5 km y adentro hay laderas y terrazas donde el método no busca agua
    // (pendiente > 5°). Ahí el dato no dice «no vio», dice «no podía ver»
    // (auditoría 15-nov, F-109).
    html += `<p>El satélite <strong>pasó sobre esta zona</strong>${cuando}
             y <strong>no detectó agua</strong>
             ${fechas.length > 1 ? 'en esas pasadas' : 'en esa pasada'}. Ojo: el
             método sólo busca agua en terreno casi plano (pendiente de hasta 5°);
             si estás en una ladera o una terraza alta, ahí el satélite no podía
             verla.</p>
             ${res.borde && res.borde.capa === 'observada'
               ? `<p>Pero queda a <strong>${metros(res.borde.d)}</strong>
                  del borde de una mancha donde sí midió agua, y ese borde tiene
                  ±${esc(num(incertidumbreBorde(res.borde.f)))} m de
                  incertidumbre: a esta distancia adentro y afuera no se
                  distinguen.</p>` : ''}
             <p><strong>Eso no quiere decir que no se haya inundado.</strong> El radar
             tiene cuatro límites conocidos, y los cuatro empujan en la misma
             dirección: hacia quedarse corto.</p>
             <ul class="limitaciones">
               <li><strong>No ve el agua bajo bosque cerrado.</strong> El dosel
                   devuelve la señal antes de que llegue al suelo.</li>
               <li><strong>Subestima en zona urbana densa</strong>, justo donde vive
                   más gente: el rebote entre la pared y el suelo inundado mantiene
                   la señal alta, así que el agua se lee como ciudad seca.</li>
               <li><strong>No ve el agua con viento.</strong> El oleaje rompe el
                   espejo que hace que el agua se vea negra en el radar.</li>
               <li><strong>Es la foto de un instante</strong>, no el máximo del
                   evento. El agua que subió y bajó entre dos pasadas no aparece en
                   ninguna de las dos.</li>
             </ul>
             ${Region.id !== 'araucania' ? '' : `<p class="incert">Un caso real de este mismo evento, para que se
             entienda cuánto pesa el último límite: en <strong>Angol</strong> el
             estero Rehue se desbordó la madrugada del <strong>2 de agosto</strong>
             y el agua superó 1,5 m dentro de las casas. Las dos pasadas satelitales
             sobre Angol fueron el <strong>3</strong>, y no vieron nada: el agua ya
             había bajado. Esta capa registra 7,7 ha en esa comuna, y la inundación
             fue de las peores de la región.</p>`}`;
    html += atribucion(estado.sarCobertura, res.coberturaSar[0]);
  } else if (estado.sarCobertura) {
    const ventanas = crecidas().map((c) => [c.evento.fecha_inicio, c.evento.fecha_fin].map(fechaLarga))
      .filter(([a, b]) => a && b).map(([a, b]) => `entre el ${esc(a)} y el ${esc(b)}`);
    html += `<p><strong>El satélite no pasó por acá</strong>` +
            (ventanas.length === 1
              ? ` ${ventanas[0]}, que es la ventana del evento`
              : ventanas.length
                ? ` ${listaEnEspanol(ventanas)}, que son las crecidas que revisamos`
                : ' en la ventana del evento') +
            `, o pasó con una geometría que no alcanza a cubrir este punto.</p>
             <p><strong>No observado no es lo mismo que no inundado.</strong> Este
             visor puede decir dónde vio agua; donde el radar no miró no tiene nada
             que declarar, y ese vacío no es evidencia de que acá estuviste a
             salvo.</p>`;
    html += atribucion(estado.sarCobertura, estado.sarCobertura.features[0]);
  } else {
    html += `<p>La huella de inundación observada por satélite <strong>todavía no
             está publicada</strong> en esta instalación del visor.</p>
             <p><strong>Que no esté observada no significa que no se inunde:</strong>
             es un dato que falta, no un riesgo descartado.</p>`;
  }
  html += `</div>`;

  /* --- Lo que propone un plan que todavía no rige --- */
  if (res.propuestas.length || res.planos.length) {
    const hoja = res.planos[0];
    const p = res.propuestas[0]?.properties || hoja;
    html += `<div class="evidencia" id="bloque-propuesta">
      <h3>Lo que propone un plan que no rige
        <span class="sello sello-anteproyecto">${esc(p.situacion)}</span></h3>`;
    if (res.propuestas.length) {
      html += `<p>El plan regulador propuesto de ${esc(p.comuna)} marca este punto como:</p>
        <ul>${res.propuestas.map((f) => {
        const q = f.properties;
        return `<li>${q.codigo ? `<strong>${esc(q.codigo)}</strong> · ` : ''}<strong>${esc(q.nombre)}</strong><br>
          <span class="incert">${q.clase === 'riesgo' ? 'Área de riesgo propuesta.'
          : q.fenomeno === 'protección de cauce' ? 'Es una faja de protección del cauce.' : 'Es una protección, no un área de riesgo.'} ${q.nota ? esc(q.nota) : ''}
          El borde tiene ±${esc(num(q.error_m))} m de error.${q.corregido_m
          ? ` El plano venía corrido y lo movimos ${esc(num(q.corregido_m))} m para que calce con las calles.` : ''}${q.vigente_pct >= 50
          ? ' El plan vigente ya marca como inundable la mayor parte de esta zona.' : ''}</span></li>`;
      }).join('')}</ul>`;
    } else if (estado.propuestas?.sin_agua?.some((x) => x.localidad === hoja.localidad)) {
      html += `<p>El plano propuesto para ${esc(hoja.localidad)} no trae ninguna zona ligada al agua.
        <strong>Eso no significa que acá no se inunde</strong>: significa que esa propuesta no lo dice.</p>`;
    } else {
      html += `<p>Hay un plano propuesto para ${esc(hoja.localidad)}, y no marca este punto con ninguna
        zona ligada al agua. <strong>Eso no significa que no se inunde.</strong></p>`;
    }
    const url = p.pdf_url || p.url;
    html += `<p class="aviso-fuerte">Una propuesta puede cambiar y no obliga a nadie: no la uses como norma.</p>
      <p class="incert">${p.fecha ? `Plano de ${esc(p.fecha)}, del` : 'Plano sin fecha, del'} ${esc(p.informe)}.
        ${hoja?.tramite || p.tramite ? `<strong>En qué está el plan:</strong> ${esc(hoja?.tramite?.texto || p.tramite)}` : ''}
        <a href="${esc(encodeURI(url))}" target="_blank" rel="noopener noreferrer">Abrir el PDF oficial, página ${esc(p.pagina)}</a>.</p></div>`;
  }

  /* --- Capa D: registro municipal --- */
  html += `<div class="evidencia"${noMarca(!cercanos.length)}>
    <h3>Registro oficial de puntos críticos <span class="etiqueta">D · Reportado por la autoridad</span></h3>`;
  if (cercanos.length) {
    html += `<p>Hay <strong>${res.cerca.length}</strong> ${res.cerca.length === 1 ? 'punto crítico registrado' : 'puntos críticos registrados'}
             a menos de ${RADIOS.contexto} m. Los más cercanos:</p><ul>`;
    for (const { f, d } of cercanos) {
      const p = f.properties;
      html += `<li><strong>${Math.round(d)} m</strong>: ${esc(p.causa || 'sin causa declarada')}
        <span class="pill ${CLASE_NIVEL[p.nivel] || 'p-sol'}">${esc(p.nivel || '?')}</span>
        ${p.sector ? `<br><span class="incert">${esc(p.sector)}</span>` : ''}
        ${p.cronico ? `<br><span class="incert">Registrado en ${p.temporadas_registrado} temporadas: problema crónico</span>` : ''}
        </li>`;
    }
    html += `</ul>`;
    if (cronicos.length) {
      html += `<p><strong>${cronicos.length}</strong> de estos puntos ${cronicos.length === 1 ? 'aparece' : 'aparecen'} en 3 o más
               temporadas del Programa Invierno: no es un evento aislado.</p>`;
    }
    if (responsables.length) {
      html += `<p>Responsable declarado de la solución:
               <strong>${esc(responsables.join(', '))}</strong>.</p>`;
    }
  } else {
    html += `<p>No hay puntos críticos registrados a menos de ${RADIOS.contexto} m.</p>`;
  }
  html += atribucion(estado.puntos, cercanos[0]?.f || estado.puntos.features[0]);
  html += `<p class="incert">Son puntos, no polígonos, y reflejan lo que el
           municipio reportó. La ausencia de registro no equivale a ausencia de
           riesgo.</p></div>`;

  if (res.estudio) {
    const p = res.estudio.f.properties;
    html += `<div class="evidencia"${noMarca(!res.estudio.dentro && res.estudio.borde == null)}><h3>Estudio del río ${esc(p.rio)} <span class="etiqueta">C · Calculado</span></h3>
      <p>${res.estudio.dentro ? fraseEstudio(res) : `${res.estudio.borde != null
        ? `Este punto queda a ${metros(res.estudio.borde)} del borde de la crecida ${p.caso ? `de ${esc(p.caso)}` : 'de 100 años'} que calculó un estudio de ${esc(p.anio)}. El borde tiene ±${esc(num(p.error_m))} m de error, así que no se distingue si está adentro o afuera.`
        : `Un estudio de ${esc(p.anio)} calculó hasta dónde llegaría una crecida de 100 años y su mancha no alcanza este punto. <strong>Eso no significa que no se inunde</strong>: es sólo ese río, con el relieve y las obras de entonces.`}`}</p>
      ${atribucion(estado.estudioRio, res.estudio.f)}
      <p class="incert">${p.caso ? `No tiene efecto legal. El dibujo incluye el cauce del río y se corta donde termina la figura del estudio: más allá no
        hay dato. El estudio no declara el error de su cálculo.` : `No tiene efecto legal. No sabemos qué defensas se construyeron después: pregúntalo en la Dirección de
        Obras Hidráulicas del MOP. El estudio advierte que se detuvo donde terminaba su relieve, así que el agua podría seguir más allá.`}
        <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver el estudio</a></p></div>`;
  }

  if (res.tsunami.length) {
    const p = res.tsunami[0].properties;
    html += `<div class="evidencia"><h3>Tsunami <span class="etiqueta">C · Calculado</span></h3>
      <p>${fraseTsunami(res)}</p>${atribucion(estado.tsunami, res.tsunami[0])}
      ${res.tsunami.length > 1 ? `<p>Otras cartas que cubren este lugar: ${res.tsunami.slice(1).map((f) =>
        `${esc(f.properties.carta)} (${esc(f.properties.anio)}), ${esc(profundidad(f.properties))}`).join('; ')}.</p>` : ''}
      <p class="incert">${esc(estado.tsunami.procedencia?.incertidumbre || '')}
        <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver las cartas originales del SHOA</a></p></div>`;
  }
  if (res.dga.length) {
    const p = res.dga[0].properties;
    html += `<div class="evidencia"><h3>Zona de un estudio de la DGA <span class="etiqueta">E · Según un documento</span></h3>
      <p>${fraseDga(res)}</p>${atribucion(estado.zonasDga, res.dga[0])}
      <p class="incert">El archivo original declara que se hizo por «${esc(p.metodo_original)}». No tiene efecto legal.
        De esta mancha, al menos ${esc(num(p.pct_cauce_osm))} % es cauce.
        <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver el estudio</a></p></div>`;
  }

  /* --- Calles que se anegan: el mismo registro, otro fenómeno --- */
  if (estado.calles) {
    html += `<div class="evidencia"${noMarca(!res.calles.length)}>
      <h3>Calles que se anegan con la lluvia <span class="etiqueta">D · Reportado por la autoridad</span></h3>`;
    html += res.calles.length
      ? `<p>A menos de ${RADIOS.cercano} m hay <strong>${res.calles.length}</strong>
         ${res.calles.length === 1 ? 'punto' : 'puntos'} de este tipo:</p><ul>${
        res.calles.slice(0, 5).map(({ f, d }) => `<li><strong>${Math.round(d)} m</strong>:
          ${esc(f.properties.causa)} <span class="pill ${CLASE_NIVEL[f.properties.nivel] || 'p-sol'}">${
          esc(f.properties.nivel)}</span>${f.properties.sector
          ? `<br><span class="incert">${esc(f.properties.sector)}</span>` : ''}</li>`).join('')}</ul>`
      : `<p>No hay ninguno registrado a menos de ${RADIOS.cercano} m.</p>`;
    html += atribucion(estado.calles, res.calles[0]?.f || estado.calles.features[0]);
    html += `<p class="incert">Es lluvia que no alcanza a escurrir: colectores que se llenan y
             pasos bajo nivel. No es un río que se sale, así que <strong>no cambia el nivel de la
             respuesta</strong>. El arreglo tampoco es el mismo: le toca a la red de aguas lluvias.</p></div>`;
  }

  /* --- Capa C: modelo global --- */
  html += `<div class="evidencia"${noMarca(!res.enMancha && !res.gore.length)}>
    <h3>Modelo global de inundación <span class="etiqueta">C · Calculado</span></h3>`;
  if (estado.jrc) {
    html += res.enMancha
      ? `<p>Este punto cae <strong>dentro</strong> de la mancha modelada para una
         crecida de 100 años de período de retorno.</p>`
      : `<p>Este punto queda fuera de la mancha modelada de 100 años.</p>`;
    html += atribucion(estado.jrc, estado.jrc.features[0]);
    html += `<p class="incert">Resolución ~1 km: un píxel cubre varias manzanas y el
             modelo no representa el drenaje urbano. Además es un modelo de 2016,
             así que no incorpora obras fluviales ni cambios de uso de suelo
             posteriores. Sirve como contexto regional, <strong>no</strong> para
             decidir sobre una propiedad concreta.</p>`;
    // El acierto de los modelos se midió con inundaciones de La Araucanía. No se
    // traslada: se dice que acá no está comprobado.
    if (!tiene('pesos-capas.json')) {
      html += `<p class="incert">No hemos comparado este modelo con inundaciones ocurridas en
               ${esc(REGION.nombre)}: <strong>no sabemos cuánto acierta acá</strong>. Por eso no
               cambia el nivel de la respuesta.</p>`;
    }
  }
  // Segundo modelo, de la propia región. Va en el mismo
  // bloque C porque es la misma clase de evidencia, y se muestra aparte porque
  // dice algo distinto: el global habla en períodos de retorno y éste en clases
  // ordinales sin significado físico. Mezclarlos sería inventar una equivalencia.
  if (estado.gore) {
    const clase = res.gore.length ? res.gore[0].properties.clase : null;
    html += clase
      ? `<p>El modelo regional del Gobierno Regional clasifica este punto como
         amenaza de inundación <strong>${clase === 'MAXIMA' ? 'máxima' : 'media'}</strong>.</p>`
      : `<p>El modelo regional del Gobierno Regional <strong>no</strong> clasifica
         este punto en sus dos categorías más altas.</p>`;
    html += atribucion(estado.gore, res.gore[0] || estado.gore.features[0]);
    html += `<p class="incert">El estudio dice haber trabajado a unos 35 m, pero el archivo que se
             publica es más grueso: los lados de sus manchas miden cientos de metros. Sirve para
             ver un valle, <strong>no una cuadra</strong>. Además, sus clases <strong>no significan un período de retorno</strong>:
             «máxima» no equivale a ningún «cada tantos años». Se contrastó contra los puntos críticos de
             SENAPRED, que no participaron en su elaboración: el 39,5 % de los
             desbordes reales cae en la clase máxima, que ocupa el 8,2 % del
             territorio. El estudio que lo encargó nunca llegó a aprobarse.</p>`;
  } else if (tiene('gore/amenaza-inundacion.geojson')) {
    html += `<p class="incert">El modelo regional no se pudo cargar.</p>`;
  }
  for (const x of REGION.no_disponible) {
    html += `<p class="incert">En ${esc(REGION.nombre)} no encontramos ${esc(x)}.</p>`;
  }
  html += `</div>`;

  /* --- Campamentos: quiénes viven en el área de riesgo --- */
  if (res.campamentos.length) {
    const p = res.campamentos[0].properties;
    html += `<div class="evidencia">
      <h3>Viviendas en el área de riesgo <span class="etiqueta">D · Reportado por la autoridad</span></h3>
      <p>Este punto está dentro del campamento <strong>${esc(p.nombre)}</strong>,
         que el catastro nacional registra con <strong>${p.hogares}</strong>
         ${p.hogares === 1 ? 'hogar' : 'hogares'} en área de riesgo por
         ${esc((p.tipo_riesgo || 'inundación').toLowerCase())}.</p>`;
    html += atribucion(estado.campamentos, res.campamentos[0]);
    html += `<p class="incert">El catastro es de ${esc(p.anio)}: el campamento
             puede haber crecido, cambiado o haber sido erradicado desde
             entonces. El número de hogares es el del levantamiento, no un dato
             de hoy.</p></div>`;
  }

  /* Cierre de la ficha. Cada capa ya declaró arriba su fuente y su error; lo que
     falta decir es lo que ninguna dice por separado y la gente necesita oír: que
     ninguna de ellas es un pronóstico, y que el borde de la mancha es justo
     donde el mapa se equivoca más. Va acá y no en el encabezado a propósito —
     antes de leer la evidencia suena a excusa, después suena a instrucción. */
  html += bloqueComuna(comuna);

  html += `<p class="incert cierre-ficha">Ninguno de estos mapas predice la
           próxima inundación: cada uno es la conclusión de un estudio, con su
           fecha y su método, y están hechos con métodos distintos. <strong>Mira
           la mancha, no su borde</strong>: quedar justo afuera no es una buena
           noticia. <a href="#como-leer">Cómo leer un mapa de inundación</a>.</p>`;

  html += `<div class="acciones">
    <button type="button" id="btn-compartir">Compartir esta ficha</button>
    <button type="button" class="secundario" id="btn-centrar">Ver en el mapa</button>
  </div>`;

  cont.innerHTML = html;
  plegarLetraChica(cont);
  plegarLoQueNoMarca(cont);
  cont.classList.remove('oculto');
  cont.focus();

  estado.ultimo = { res, etiqueta, lon, lat, comuna };
  $('#btn-compartir').addEventListener('click', compartir);
  $('#btn-centrar').addEventListener('click', () =>
    verEnMapa((m) => m.flyTo({ center: [lon, lat], zoom: 14 })));

  enlazarBloqueComuna(comuna);

}

/* --------------------------------------------------------------- acciones */

/** Los dos botones del bloque de la comuna: compartir su estado y pedirle el
 *  mapa a la autoridad. Los usan la ficha de un punto y la de una comuna. */
function enlazarBloqueComuna(c) {
  if (!c) return;
  const btnComuna = $('#btn-compartir-comuna');
  if (btnComuna) {
    btnComuna.addEventListener('click', async () => {
      const texto = textoComuna(c);
      if (navigator.share) {
        try { await navigator.share({ title: `Inundaciones en ${c.comuna}`, text: texto }); return; }
        catch { /* el usuario canceló */ }
      }
      try {
        await navigator.clipboard.writeText(texto);
        elEstado().textContent = `Estado de ${c.comuna} copiado. Ya lo puedes pegar.`;
      } catch { elEstado().textContent = 'No se pudo copiar automáticamente.'; }
    });
  }
  const btnSol = $('#btn-solicitud');
  if (btnSol) {
    btnSol.addEventListener('click', async () => {
      const texto = textoSolicitud(c);
      try {
        await navigator.clipboard.writeText(texto);
        elEstado().textContent =
          'Solicitud copiada. Pégala en portaltransparencia.cl, dirigida al '
          + `MINVU (SEREMI ${REGION.de}), a la DGA o a tu municipalidad.`;
      } catch {
        elEstado().textContent = 'No se pudo copiar automáticamente.';
      }
    });
  }
}

function textoFicha() {
  const { res, etiqueta } = estado.ultimo;
  // La razón del titular viaja en la segunda línea, igual que en pantalla.
  // Sin ella llegaba por WhatsApp «ESTÁS EN UN ÁREA DE RIESGO...» respaldado
  // sólo por «el satélite miró y no detectó agua», que se lee al revés
  // (auditoría 15-nov-2026, F-102).
  const razon = textoPlano(porQue(res));
  const l = [`${res.titulo.toUpperCase()}`, `Ubicación: ${etiqueta}`,
             `Por qué: ${razon}`, ...(avisoIncompleto() ? [textoPlano(avisoIncompleto())] : []), ''];
  // La huella observada va arriba: es el dato más concreto de la ficha —una
  // fecha en que hubo agua acá— y es el que la gente reenvía.
  if (res.sar.length) {
    for (const { properties: p } of aguaPorCrecida(res.sar)) {
      const f = fechaLarga(p.fecha_observacion) || p.fecha_observacion || 'fecha no declarada';
      l.push(`Huella de inundación OBSERVADA por satélite: el agua llegó hasta acá el ${f}.`);
      if (p.evento) l.push(`• Evento: ${p.evento}`);
      l.push(`  Fuente: ${p.fuente || estado.sar?.procedencia?.fuente || 'fuente no declarada'}` +
             ` (año: ${p.anio || 'no declarado'})`);
    }
    for (const c of crecidasSinAgua(res)) {
      l.push(`En otra crecida (${c.evento.nombre}) el satélite pasó y no detectó agua: no prueba que no la hubiera.`);
    }
    l.push('');
  } else if (res.enCoberturaSar) {
    const fechas = fechasDePasada(res.coberturaSar);
    const cuando = fechas.length === 1 ? ` el ${fechas[0]}`
                 : fechas.length ? ` los días ${listaEnEspanol(fechas)}` : '';
    l.push(`El satélite pasó sobre esta zona${cuando} y no detectó agua. Pudo haberla antes o después.`);
    l.push('  Ojo: el radar no ve agua bajo bosque cerrado ni en zona urbana densa,');
    l.push('  y es la foto del instante de la pasada, no el máximo del evento.');
    l.push('');
  } else if (estado.sarCobertura) {
    l.push('El satélite no pasó por acá en la ventana del evento.');
    l.push('  No observado NO es lo mismo que no inundado.');
    l.push('');
  }
  if (res.areas.length) {
    const p0 = res.areas[0].properties;
    l.push('Plan Regulador, área de riesgo declarada:');
    for (const a of res.areas) l.push(`• ${a.properties.clasificacion || 'Área de riesgo'}`);
    l.push(`  Fuente: ${p0.fuente} (año: ${p0.anio})`);
    l.push('');
  }
  if (res.laminas.length) {
    l.push(`Cartografía del ${esIntercomunal(res.laminas) ? 'plan intercomunal' : 'documento comunal'} (trazado derivado: la dibujamos nosotros`,
           `desde la lámina impresa, con ±${num(incertidumbreBorde(res.laminas[0]))} m en el borde):`);
    // Cada zona con su propia fuente: en Angol se superponen el plano del plan
    // regulador y el estudio de 2013, y no dicen lo mismo.
    for (const f of res.laminas) {
      const q = f.properties;
      l.push(`• ${q.clase}${q.efecto_legal ? ` (${instrumentoDe([f])}, con efecto legal)`
                                            : ' (estudio de riesgo, sin efecto legal)'}`,
             `  Fuente: ${q.fuente} (año: ${q.anio || 'no declarado'})`);
    }
    l.push('');
  }
  if (res.propuestas.length) {
    l.push('Lo que propone un plan que no rige:');
    for (const { properties: q } of res.propuestas) {
      l.push(`• ${q.codigo ? `${q.codigo}, ` : ''}${q.nombre} (${q.situacion}; borde ±${num(q.error_m)} m)`,
             `  Fuente: ${q.plan}, ${q.url} (página ${q.pagina})`);
    }
    l.push('');
  }
  if (res.gore.length || res.enMancha) {
    if (res.gore.length) {
      const g = res.gore[0].properties;
      l.push(`Modelo regional: amenaza ${claseGore(g.clase)}.`,
             `  Fuente: ${g.fuente || 'no declarada'} (año: ${g.anio || 'no declarado'})`);
    }
    if (res.enMancha) {
      l.push('Modelo global: dentro de la mancha de una crecida de 100 años (resolución ~1 km).');
    }
    if (!/Un modelo no es un registro/.test(razon)) {
      l.push('  Un modelo no es un registro: dice dónde podría llegar el agua, no dónde llegó.');
    }
    l.push('');
  }
  if (res.campamentos.length) {
    const c = res.campamentos[0].properties;
    l.push(`Este punto está dentro del campamento ${c.nombre}: el catastro de ${c.anio}`,
           `  registra ${c.hogares} ${c.hogares === 1 ? 'hogar' : 'hogares'} en área de riesgo por ` +
           `${String(c.tipo_riesgo || 'inundación').toLowerCase()}.`, '');
  }
  // Se listan los tres más cercanos, pero se dice cuántos hay: recortar sin
  // decirlo hacía que 15 registros se leyeran como 3 (F-113).
  const cerca = res.cerca.slice(0, 3);
  if (cerca.length) {
    l.push(`Puntos críticos registrados a menos de 1,5 km: ${res.cerca.length}.` +
           (res.cerca.length > cerca.length ? ` Los ${cerca.length} más cercanos:` : ''));
    for (const { f, d } of cerca) {
      l.push(`• ${Math.round(d)} m: ${f.properties.causa} (riesgo ${f.properties.nivel})`);
    }
    l.push(`  Fuente: ${cerca[0].f.properties.fuente} (temporada ${cerca[0].f.properties.anio})`);
  } else {
    l.push('Sin puntos críticos registrados en 1,5 km.');
  }
  if (res.tsunami.length) l.push(textoPlano(fraseTsunami(res)), `  Fuente: ${res.tsunami[0].properties.fuente}`, '');
  if (res.estudio?.dentro) l.push(textoPlano(fraseEstudio(res)), `  Fuente: ${res.estudio.f.properties.fuente}`, '');
  if (res.dga.length) l.push(textoPlano(fraseDga(res)), `  Fuente: ${res.dga[0].properties.fuente}`, '');
  if (res.calles.length) {
    l.push(`Calles que se anegan con la lluvia (no es desborde de un río), a menos de ${RADIOS.cercano} m: ${res.calles.length}.`,
           `  Fuente: SENAPRED, puntos críticos (temporada ${res.calles[0].f.properties.anio})`);
  }
  // La aclaración viaja en el texto compartido, no sólo en la pantalla: la
  // ficha se reenvía por WhatsApp y ahí «sin registros» queda solo, sin el
  // contexto que lo matiza.
  // El nivel vive en `estado.ultimo.res.nivel`, no en `estado.ultimo.nivel`:
  // leerlo mal hacía que esta advertencia —la más importante que tiene el
  // sitio— no viajara NUNCA en el texto que se reenvía, justo en el veredicto
  // donde más falta hace. En pantalla sí estaba, así que no se notaba.
  if (estado.ultimo && estado.ultimo.res && ['sindato', 'bajo'].includes(estado.ultimo.res.nivel)) {
    l.push('', 'OJO: que no haya registro NO significa que acá no se inunde.',
           'Significa que las fuentes que revisamos no lo dicen.');
  }
  l.push('', 'Qué puedes hacer:');
  for (const t of pasos(res, estado.ultimo.comuna)) l.push(`• ${textoPlano(t)}`);
  l.push('', 'Esto NO es información oficial ni un pronóstico.',
         'En emergencia: SENAPRED y tu municipio.',
         `Abre este mismo lugar en el mapa: ${enlaceLugar(estado.ultimo.lon, estado.ultimo.lat)}`);
  return l.join('\n');
}

async function compartir() {
  const texto = textoFicha();
  if (navigator.share) {
    try { await navigator.share({ title: '¿Se inunda donde vivo?', text: texto }); return; }
    catch { /* el usuario canceló */ }
  }
  try {
    await navigator.clipboard.writeText(texto);
    elAviso().textContent = 'Copiado. Ya puedes pegarlo en WhatsApp.';
  } catch {
    elAviso().textContent = 'No se pudo copiar automáticamente.';
  }
}

/* ------------------------------------------------------------ geocodifica */

async function geocodificar(texto) {
  // Nominatim: gratuito y sin clave, pero con política de uso estricta.
  // Para producción hay que montar geocodificador propio o usar el de IDE Chile.
  const url = 'https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1'
            + '&countrycodes=cl&accept-language=es'
            + `&viewbox=${REGION.bbox[0]},${REGION.bbox[3]},${REGION.bbox[2]},${REGION.bbox[1]}`
            + `&bounded=1&q=${encodeURIComponent(texto)}`;
  const r = await fetch(url, { headers: { 'Accept': 'application/json' } });
  if (!r.ok) throw new Error(`geocodificador HTTP ${r.status}`);
  const j = await r.json();
  if (!j.length) return null;
  // `place_rank` 30 es una casa, un edificio o un lugar con nombre. Bajo eso es
  // una calle, un sector o un pueblo, y su punto medio no lo eligió nadie. Antes
  // se comparaba el tipo contra house|building|address, que no reconocía «place»
  // (así llama Nominatim a una casa con número) y avisaba que no la había
  // encontrado justo cuando sí (medido el 24-dic-2026).
  const [s, n, o, e] = (j[0].boundingbox || []).map(Number);
  return { lon: +j[0].lon, lat: +j[0].lat, etiqueta: j[0].display_name,
           exacto: Number(j[0].place_rank) >= 30, caja: [o, s, e, n] };
}

/* ------------------------------------------------------------ sugerencias */

const SUG = { items: [], activo: -1 };

/** Comunas y localidades que coinciden con lo escrito. Salen de datos ya
 *  cargados: aparecen al instante, funcionan sin señal y no le cuentan a nadie lo
 *  que se está escribiendo. */
function lugares(texto, exacto = false) {
  const t = normalizaTexto(texto).replace(/\s*,\s*/g, ', ');
  if (t.length < 2) return [];
  const calza = (n) => (exacto ? n === t : n.includes(t));
  // Las comunas de las otras regiones se reconocen sin preguntarle a nadie: están en
  // regiones.js. Van al final, y elegirlas cambia de región.
  const ajenas = Object.entries(REGIONES).filter(([id]) => id !== Region.id)
    .flatMap(([id, r]) => r.comunas.filter((n) => calza(normalizaTexto(n))).map((n) => ({
      tipo: 'comuna', titulo: n,
      detalle: Region.id ? `comuna ${r.de}: cambia el visor a esa región` : `comuna ${r.de}`,
      accion: () => { cerrarSugerencias(); cambiarRegion(id, { comuna: n }); },
    })));
  const comunas = (estado.comunas?.comunas || [])
    .filter((c) => calza(normalizaTexto(c.comuna)))
    .map((c) => ({
      tipo: 'comuna',
      titulo: estadoDeComuna(c.comuna)?.comuna || c.comuna,
      detalle: `comuna, ${c.puntos_inundacion} puntos críticos de inundación`,
      accion: () => { cerrarSugerencias(); zoomComuna(c); },
    }));
  const locs = estado.localidades
    .map((l) => ({ l, n: normalizaTexto(l.n), c: normalizaTexto(l.c) }))
    // La localidad que se llama igual que su comuna ya está como comuna.
    .filter(({ n, c }) => n !== c && (calza(n) || calza(`${n}, ${c}`)))
    .sort((a, b) => (b.n === t) - (a.n === t) || b.n.startsWith(t) - a.n.startsWith(t)
                    || a.n.length - b.n.length)
    .map(({ l }) => ({
      tipo: 'localidad', titulo: l.n, detalle: `localidad de ${l.c}`,
      accion: () => {
        cerrarSugerencias();
        $('#q').value = `${l.n}, ${l.c}`;
        renderLugar(`${l.n}, ${l.c}`, l.b, l.c);
      },
    }));
  return [...comunas, ...locs, ...ajenas];
}

function sugerenciasLocales(texto) {
  const q = texto.trim();
  const l = lugares(q).slice(0, 6);
  // La dirección se busca sólo si la persona lo pide. Antes viajaba a Nominatim
  // letra a letra, y su política de uso prohíbe el autocompletado.
  if (q.length >= 4) {
    l.push({ tipo: 'direccion', titulo: `Buscar «${q}» como dirección`,
             detalle: 'consulta a OpenStreetMap, necesita señal',
             accion: () => { cerrarSugerencias(); buscar(true); } });
  }
  return l;
}

function normalizaTexto(t) {
  return (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
}

function pintarSugerencias(items) {
  const ul = $('#sugerencias');
  SUG.items = items;
  if (!items.length) { cerrarSugerencias(); return; }
  SUG.activo = -1;
  ul.innerHTML = items.map((s, i) => `
    <li role="option" id="sug-${i}" aria-selected="false" data-i="${i}">
      <span class="sug-icono" aria-hidden="true">${s.tipo === 'direccion' ? '⌖' : '◧'}</span>
      <span class="sug-txt"><strong>${esc(s.titulo)}</strong>
        ${s.detalle ? `<small>${esc(s.detalle)}</small>` : ''}</span>
    </li>`).join('');
  ul.classList.remove('oculto');
  $('#q').setAttribute('aria-expanded', 'true');
  ul.querySelectorAll('li').forEach((li) => {
    li.addEventListener('mousedown', (e) => {   // mousedown: antes del blur
      e.preventDefault();
      elegirSugerencia(items[+li.dataset.i]);
    });
  });
}

/** El buscador está arriba de las dos pestañas y la respuesta vive en la primera. */
function elegirSugerencia(s) {
  irAPestana('respuesta', false);
  s.accion();
}

function marcarSugerencia(i) {
  SUG.activo = i;
  $('#sugerencias').querySelectorAll('li').forEach((li, k) => {
    const act = k === i;
    li.classList.toggle('activa', act);
    li.setAttribute('aria-selected', String(act));
  });
  $('#q').setAttribute('aria-activedescendant', `sug-${i}`);
}

function cerrarSugerencias() {
  const ul = $('#sugerencias');
  ul.classList.add('oculto');
  ul.innerHTML = '';
  SUG.items = [];
  SUG.activo = -1;
  $('#q').setAttribute('aria-expanded', 'false');
  $('#q').removeAttribute('aria-activedescendant');
}

function moverSugerencia(delta) {
  if (!SUG.items.length) return;
  marcarSugerencia((SUG.activo + delta + SUG.items.length) % SUG.items.length);
}

function pedirSugerencias() {
  const texto = $('#q').value;
  if (normalizaTexto(texto).length < 2) { cerrarSugerencias(); return; }
  pintarSugerencias(sugerenciasLocales(texto));
}

async function consultar(lon, lat, etiqueta, precision = null) {
  // La precisión de la posición entra por acá y en ningún otro lado. Era un
  // estado global que cada vía de consulta tenía que acordarse de borrar; la
  // sugerencia de dirección y la elección de comuna no lo hacían, y una
  // dirección escrita heredaba el ±65 m del GPS de la consulta anterior
  // (auditoría 15-nov-2026, F-106). Sólo ubicarme() la pasa.
  estado.precisionPos = Number.isFinite(precision) ? precision : null;
  // La interfaz se enlaza antes de que lleguen los datos, a propósito. Si
  // alguien alcanza a consultar en ese rato, se le dice — que es infinitamente
  // mejor que un error de JavaScript o una ficha en blanco.
  if (!estado.puntos) {
    elEstado().textContent = 'Todavía se están cargando los datos. Un momento…';
    return;
  }
  // Fuera del alcance no se evalúa. Si se dejara pasar, `evaluar` devolvería
  // «SIN DATO», que es una afirmación sobre la región elegida, para un punto de
  // Antofagasta, y la ficha se leería como que ahí no se inunda.
  const agua = Number.isFinite(precision) ? null : aguaEn(lon, lat);
  if (agua === 'mar' || (agua && dentroDeRegion(lon, lat) && ['bajo', 'sindato'].includes(evaluar(lon, lat).nivel))) {
    renderAgua(etiqueta, lon, lat, agua);
    return;
  }
  if (!dentroDeRegion(lon, lat)) {
    renderFuera(etiqueta, lon, lat, precision);
    return;
  }
  const res = evaluar(lon, lat);
  render(res, etiqueta, lon, lat);
  ponerMarcador(lon, lat);
  mostrarLoQueDecide(res);
  estado.mapa && estado.mapa.flyTo({ center: [lon, lat], zoom: 14 });
}

/** «mar», «río o lago» o null. El contorno viene metido 20 m hacia el agua, para no tomar por
 *  agua una casa de la orilla. */
const aguaEn = (lon, lat) => poligonosQueContienen(lon, lat, estado.agua)[0]?.properties.tipo || null;

/** Tocar el agua no es una duda sobre un terreno. En un río o lago con alguna señal sí se responde. */
function renderAgua(etiqueta, lon, lat, tipo) {
  sinSegundaParte();
  estado.ultimo = null;   // no hay ficha que compartir
  $('#detalle-ficha').innerHTML = '<p class="nota">El punto que marcaste cayó en el agua. Marca un terreno para ver el detalle.</p>';
  $('#respuesta').innerHTML = `
    <div class="veredicto v-comuna"><h2>Marcaste un punto en ${tipo === 'mar' ? 'el mar' : 'un río o un lago'}</h2></div>
    <p class="direccion">${esc(etiqueta)}</p>
    <p class="por-que">Para saber de tu terreno, acerca el mapa y tócalo en tierra firme. Si está justo en la orilla, toca el
      lugar donde está o estaría la casa.</p>
    <p class="incert">El borde del agua sale de OpenStreetMap, y ríos y playas cambian de lugar.</p>
    ${estado.mapa ? '<div class="acciones"><button type="button" id="btn-marcar">Marcar el lugar en el mapa</button></div>' : ''}`;
  $('#respuesta').classList.remove('oculto');
  $('#btn-marcar')?.addEventListener('click', () => { elEstado().textContent = ''; verEnMapa(); });
  ponerMarcador(lon, lat);
  encender(tipo === 'mar' && estado.tsunami ? ['cap-tsunami'] : []);
  estado.mapa?.flyTo({ center: [lon, lat], zoom: Math.max(14, estado.mapa.getZoom()) });
  traerRespuesta();
}

/** Respuesta para un punto fuera del prototipo. No dice «sin riesgo»: dice que
 *  este sitio no tiene nada que decir sobre ese lugar, que es distinto. */
async function renderFuera(etiqueta, lon, lat, precision = null) {
  sinSegundaParte();
  const cont = $('#respuesta');
  $('#detalle-ficha').innerHTML =
    `<p class="nota">El punto que elegiste queda fuera de ${esc(REGION.nombre)}, `
    + 'así que no hay evidencia que mostrar.</p>';
  cont.innerHTML = `
    <div class="veredicto v-fuera">
      <span>Fuera del alcance de este prototipo</span>
    </div>
    <p class="direccion">${esc(etiqueta)}</p>
    <div class="evidencia">
      <p>Ahora estás viendo <strong>sólo la Región ${esc(REGION.de)}</strong>,
         y el punto que elegiste queda afuera.<span id="fuera-extra"></span></p>
      <p class="incert"><strong>Eso no dice nada sobre el riesgo de ese lugar.</strong>
         No es que no se inunde: es que acá no hay dato para responder. El resto
         de Chile tampoco tiene un mapa nacional de inundaciones: esa es
         justamente la razón de este proyecto.</p>
      <p class="incert">Para ese sector, consulta la Dirección de Obras de su
         municipalidad y el plan regulador de su comuna. En emergencia,
         <a href="https://senapred.cl" rel="noopener">SENAPRED</a>.</p>
    </div>`;
  cont.classList.remove('oculto');
  cont.focus({ preventScroll: true });
  traerRespuesta();
  estado.ultimo = null;   // no hay ficha que compartir
  if (!Number.isFinite(lon)) return;
  // ¿Lo cubre otra de las regiones? Se responde primero y se averigua después: puede
  // haber que bajar su límite. Si mientras tanto se consultó otra cosa, se descarta.
  const mia = cont.firstElementChild;
  const id = await regionDePunto(lon, lat, Region.id);
  if (cont.firstElementChild !== mia) return;
  if (id === undefined) {
    $('#fuera-extra').textContent = ' No pudimos revisar si queda en otra región de este visor: parece que no hay señal.';
  }
  if (!id) return;
  const r = REGIONES[id];
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <h2>Este punto está en la Región ${esc(r.de)}</h2>
    </div>
    <p class="direccion">${esc(etiqueta)}</p>
    <p class="por-que">Ahora estás viendo ${esc(REGION.nombre)}. Para tener la respuesta de este
       punto hay que cambiar de región: se bajan sus datos.</p>
    <div class="acciones"><button type="button" id="btn-otra-region">Ver este punto en ${esc(r.nombre)}</button></div>`;
  $('#btn-otra-region').addEventListener('click', () =>
    cambiarRegion(id, { punto: [lon, lat], etiqueta, precision }));
  elEstado().textContent = '';
  traerRespuesta();
}

/** Busca lo escrito. Primero entre comunas y localidades, que no necesitan red;
 *  si no calza con ninguna, o si se pidió como dirección, le pregunta al
 *  geocodificador. */
async function buscar(comoDireccion = false) {
  irAPestana('respuesta', false);   // el buscador se ve desde las dos pestañas
  const q = $('#q').value.trim();
  if (!q) return;
  if (!Region.id) {
    const l = comoDireccion ? [] : lugares(q, true);
    if (l.length) l[0].accion();
    else elEstado().textContent = 'Primero elige la región. Con eso buscamos la dirección de inmediato.';
    return;
  }
  if (!estado.puntos) {
    elEstado().textContent = 'Todavía se están cargando los datos. Un momento…';
    return;
  }
  // Se suelta el campo: en un celular eso cierra el teclado, que si no tapa
  // media pantalla justo donde aparece la respuesta.
  $('#q').blur();
  elEstado().textContent = '';
  if (!comoDireccion) {
    const l = lugares(q, true);
    if (l.length === 1 || (l.length && l[0].tipo === 'comuna')) { l[0].accion(); return; }
    if (l.length) { renderOpciones(`Hay ${l.length} lugares que se llaman «${q}»`, l); return; }
  }
  const btn = $('#btn-buscar');
  btn.disabled = true;
  elEstado().textContent = 'Buscando la dirección…';
  // Si no hay respuesta, lo parecido que sí está en el aparato.
  const parecidos = () => lugares(q.split(',')[0]).slice(0, 8);
  try {
    const hit = await geocodificar(q);
    if (!hit) {
      elEstado().textContent = `No se encontró esa dirección en ${REGION.nombre}. `
        + 'Toca el mapa sobre el lugar o prueba con el nombre de la localidad.';
      // El geocodificador sólo busca en la región elegida: se ofrece buscar en las otras.
      const otras = Object.entries(REGIONES).filter(([id]) => id !== Region.id).map(([id, r]) => ({
        titulo: `Buscar «${q}» en ${r.nombre}`, detalle: 'cambia el visor a esa región',
        accion: () => cambiarRegion(id, { texto: q }) }));
      const p = parecidos();
      renderOpciones(p.length ? '¿Será alguno de estos lugares?' : '¿Queda en otra región?', [...p, ...otras]);
      return;
    }
    elEstado().textContent = '';
    if (hit.exacto) await consultar(hit.lon, hit.lat, hit.etiqueta);
    else renderLugar(hit.etiqueta, hit.caja, comunaPorLimite(hit.lon, hit.lat), /\d/.test(q));
  } catch {
    elEstado().textContent = 'No se pudo buscar la dirección: parece que no hay señal. '
      + 'Tu ubicación, el mapa y los nombres de localidades funcionan igual.';
    if (parecidos().length) renderOpciones('¿Será alguno de estos lugares?', parecidos());
  } finally {
    btn.disabled = false;
  }
}

/** Varias opciones y ninguna respuesta: se muestran para que la persona elija. */
function renderOpciones(titulo, items) {
  sinSegundaParte();
  const cont = $('#respuesta');
  estado.ultimo = null;
  cont.innerHTML = `
    <div class="veredicto v-comuna"><h2>${esc(titulo)}</h2>
    </div>
    <div class="opciones">${items.slice(0, 12).map((x, i) =>
      `<button type="button" class="secundario" data-i="${i}">${esc(x.titulo)}
        <small>${esc(x.detalle)}</small></button>`).join('')}</div>`;
  cont.querySelectorAll('.opciones button').forEach((b) =>
    b.addEventListener('click', () => items[+b.dataset.i].accion()));
  cont.classList.remove('oculto');
  traerRespuesta();
}

/** Se encontró un pueblo, un sector o una calle, no una casa. No hay veredicto:
 *  se acerca el mapa y se pide marcar el lugar.
 *
 *  Medido el 24-dic-2026 con el censo: en las localidades de más de una manzana,
 *  el 37 % de la gente tiene otro nivel que el centro de su localidad, y 45.984
 *  personas están en alto donde el centro no. Es el mismo defecto que F-101
 *  corrigió al elegir una comuna, y seguía vivo al escribir y tocar «Buscar». */
function renderLugar(etiqueta, caja, comuna, pidioNumero = false) {
  const inv = estadoDeComuna(comuna);
  if (!inv) { renderFuera(etiqueta, (caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2); return; }
  if (estado.marcador) { estado.marcador.remove(); estado.marcador = null; }
  estado.precisionPos = null;
  estado.ultimo = null;
  if (estado.mapa) {
    estado.mapa.fitBounds([[caja[0], caja[1]], [caja[2], caja[3]]], { padding: 30, maxZoom: 16 });
  }
  sinSegundaParte();
  const cont = $('#respuesta');
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <h2>Falta un paso: marca el lugar exacto</h2>
    </div>
    <p class="direccion">${esc(etiqueta)}</p>
    <p class="por-que">${pidioNumero ? 'No encontramos ese número, sólo la calle o el sector. ' : ''}Esto
       es una zona, no una casa, y dentro de una misma zona la respuesta cambia de una
       cuadra a otra.</p>
    <div class="acciones">
      ${estado.mapa ? '<button type="button" id="btn-marcar">Marcar el lugar en el mapa</button>' : ''}
      <button type="button" class="secundario" id="btn-aqui">Estoy ahí: usar mi ubicación</button>
      <button type="button" class="secundario" id="btn-ver-detalle">Qué información hay para ${esc(inv.comuna)}</button>
    </div>`;
  cont.classList.remove('oculto');
  if ($('#btn-marcar')) $('#btn-marcar').addEventListener('click', () => {
    elEstado().textContent = '';
    verEnMapa();
  });
  $('#btn-aqui').addEventListener('click', ubicarme);
  $('#btn-ver-detalle').addEventListener('click', () => irAPestana('detalle'));
  $('#detalle-ficha').innerHTML = bloqueComuna(inv);
  enlazarBloqueComuna(inv);
  traerRespuesta();
}

function ubicarme() {
  irAPestana('respuesta', false);
  if (!navigator.geolocation) {
    elEstado().textContent = 'Tu navegador no permite compartir ubicación.';
    return;
  }
  elEstado().textContent = 'Obteniendo tu ubicación…';
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const { longitude: lon, latitude: lat, accuracy } = pos.coords;
      // La precisión que informa el aparato se guarda y se usa: decide el ancho
      // de la franja donde el veredicto no puede distinguir adentro de afuera.
      // Se descartaba, y con ella la única medida de cuánto se puede confiar en
      // la posición desde la que se responde. Viaja como argumento de
      // consultar(), que es quien la fija para esta consulta y sólo para ésta.
      //
      // Se avisa ANTES de consultar: quien abre esto desde otra región merece
      // saber por qué no obtiene respuesta, en vez de deducirlo de una ficha
      // vacía.
      if (!Region.id) { ubicarSinRegion(lon, lat, accuracy); return; }
      elEstado().textContent = dentroDeRegion(lon, lat) ? '' : `Estás fuera de ${REGION.nombre}.`;
      consultar(lon, lat, 'Tu ubicación actual', accuracy);
    },
    (err) => {
      // err.message lo escribe el navegador y viene en su idioma, casi siempre
      // en inglés: «User denied Geolocation». Se traduce el caso que importa.
      const MOTIVO = {
        1: 'no diste permiso de ubicación a esta página',
        2: 'tu dispositivo no pudo determinar dónde está',
        3: 'la ubicación tardó demasiado',
      };
      elEstado().textContent =
        `No se pudo obtener tu ubicación: ${MOTIVO[err.code] || err.message}. `
        + 'Puedes tocar el mapa o escribir una dirección.';
    },
    { enableHighAccuracy: true, timeout: 12000 }
  );
}

/** La primera vez, con la ubicación basta: se deduce la región sin preguntar. */
async function ubicarSinRegion(lon, lat, precision) {
  const id = await regionDePunto(lon, lat);
  if (Region.id) return;
  if (id) { cambiarRegion(id, { punto: [lon, lat], etiqueta: 'Tu ubicación actual', precision }); return; }
  elEstado().textContent = id === undefined
    ? 'No pudimos saber en qué región estás: parece que no hay señal. Elígela acá arriba.'
    : `Estás fuera de las regiones que cubre este visor: ${listaEnEspanol(Object.values(REGIONES).map((r) => r.nombre))}. `
      + 'Eso no dice nada sobre el riesgo de tu lugar.';
}

/** Lo que se estaba haciendo al cambiar de región. */
function retomarPendiente() {
  const p = Region.pendiente;
  Region.pendiente = null;
  if (!p && PUNTO_DEL_ENLACE.length === 2) {
    consultar(...PUNTO_DEL_ENLACE, 'El lugar que te compartieron');
    return;
  }
  if (!p) return;
  if (p.punto) consultar(p.punto[0], p.punto[1], p.etiqueta, p.precision);
  else if (p.comuna) {
    zoomComuna((estado.comunas.comunas || [])
      .find((c) => normalizaTexto(c.comuna) === normalizaTexto(p.comuna)) || { comuna: p.comuna });
  } else if (p.texto) { $('#q').value = p.texto; buscar(); }
  else if (p.caja && estado.mapa) {
    const [o, s, e, n] = p.caja;
    verEnMapa((m) => m.fitBounds([[o, s], [e, n]], { padding: 20 }));
  }
}

/* -------------------------------------------------------------- pestañas */

const PESTANAS = ['respuesta', 'detalle'];

/** Cambia de pestaña. Mueve el foco al panel para que quien navega con teclado
 *  o lector de pantalla llegue al contenido, no se quede en el botón. */
function irAPestana(cual, moverFoco = true) {
  if (!PESTANAS.includes(cual)) cual = 'respuesta';
  for (const p of PESTANAS) {
    const tab = $(`#tab-${p}`);
    const panel = $(`#panel-${p}`);
    if (!tab || !panel) continue;
    const activa = p === cual;
    tab.setAttribute('aria-selected', activa ? 'true' : 'false');
    tab.tabIndex = activa ? 0 : -1;
    panel.hidden = !activa;
  }
  // El mapa vive en el primer panel: si estuvo oculto, MapLibre midió cero y
  // hay que decirle que vuelva a medirse o queda un lienzo en blanco.
  if (cual === 'respuesta' && estado.mapa) estado.mapa.resize();
  if (moverFoco) {
    const panel = $(`#panel-${cual}`);
    if (panel) panel.focus({ preventScroll: true });
  }
  if (location.hash.slice(1) !== cual) history.replaceState(null, '', `#${cual}`);
}

function enlazarPestanas() {
  PESTANAS.forEach((p, i) => {
    const tab = $(`#tab-${p}`);
    if (!tab) return;
    tab.addEventListener('click', () => irAPestana(p));
    tab.addEventListener('keydown', (e) => {
      const salto = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!salto) return;
      e.preventDefault();
      const destino = PESTANAS[(i + salto + PESTANAS.length) % PESTANAS.length];
      irAPestana(destino);
      $(`#tab-${destino}`).focus();
    });
  });
  // Los enlaces internos del detalle («Cómo leer un mapa») apuntan a secciones
  // que ahora viven en la otra pestaña: sin esto no llevan a ninguna parte.
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const destino = document.querySelector(a.getAttribute('href'));
    if (!destino) return;
    const panel = destino.closest('[role="tabpanel"]');
    if (panel && panel.hidden) {
      irAPestana(panel.id.replace('panel-', ''), false);
      requestAnimationFrame(() => destino.scrollIntoView({ block: 'start' }));
    }
  });
  irAPestana(location.hash.slice(1) || 'respuesta', false);
}

/* -------------------------------------------------------------------- mapa */

/* Dos mapas base, y no es un adorno.
 *
 * El de calles ubica: dice en qué esquina estás. El satelital muestra el
 * terreno — dónde está el cauce de verdad, qué es potrero y qué está
 * construido, si la mancha cae sobre casas o sobre un paño vacío. Para juzgar
 * un área de riesgo, ver el suelo real cambia la lectura más que cualquier
 * leyenda.
 *
 * El de calles es propio (ver fondo.js). ⚠️ El satelital sigue siendo de Esri,
 * que exige atribución y limita el uso: no se guarda por adelantado.
 */
const BASES = {
  calles: {
    capas: ESTILO_FONDO.layers.map((c) => c.id),
  },
  satelite: {
    capas: ['sat'],
    // El esquema de Esri invierte el orden {y}/{x} respecto del de OSM.
    tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/'
            + 'World_Imagery/MapServer/tile/{z}/{y}/{x}'],
    atribucion: 'Imágenes © Esri, Maxar, Earthstar Geographics',
    maxzoom: 19,
  },
};

const ESTILO = {
  version: 8,
  glyphs: ESTILO_FONDO.glyphs,
  sources: {
    ...ESTILO_FONDO.sources,
    sat: {
      type: 'raster', tiles: BASES.satelite.tiles, tileSize: 256,
      attribution: BASES.satelite.atribucion, maxzoom: BASES.satelite.maxzoom,
    },
  },
  // Los dos van en el estilo desde el principio y se alternan por visibilidad,
  // no agregando y quitando capas: así las capas de datos —que se agregan
  // después y por tanto quedan encima— no se pierden al cambiar de base.
  layers: [
    ...ESTILO_FONDO.layers,
    { id: 'sat', type: 'raster', source: 'sat', layout: { visibility: 'none' } },
  ],
};

/** Cuál de los dos mapas base está activo. Se recuerda entre visitas. */
function baseGuardada() {
  try {
    const v = localStorage.getItem('riesgomapas.base');
    return (v && BASES[v]) ? v : 'calles';
  } catch { return 'calles'; }
}

function aplicarBase(cual) {
  const m = estado.mapa;
  if (!m || !BASES[cual]) return;
  for (const [nombre, b] of Object.entries(BASES)) {
    for (const id of b.capas) {
      if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', nombre === cual ? 'visible' : 'none');
    }
  }
  estado.base = cual;
  try { localStorage.setItem('riesgomapas.base', cual); } catch { /* modo privado */ }
  // Sobre la imagen satelital el texto oscuro de las etiquetas se pierde; la
  // hoja de estilos usa esta marca para aclararlas.
  document.body.classList.toggle('base-satelite', cual === 'satelite');
  // El selector tiene que mostrar lo que de verdad está activo, incluida la
  // preferencia recordada de una visita anterior.
  const radio = $(`#base-${cual}`);
  if (radio && !radio.checked) radio.checked = true;
}

function ponerMarcador(lon, lat) {
  if (!estado.mapa) return;
  if (estado.marcador) estado.marcador.remove();
  estado.marcador = new maplibregl.Marker({ color: '#10242b' })   // celeste se perdía sobre el río
    .setLngLat([lon, lat]).addTo(estado.mapa);
}

/** Un tono por crecida, del mismo color de la capa: la más reciente, el de siempre. */
const TONOS_CRECIDA = ['#c9268f', '#f6a5d6', '#6d1048', '#8f7bff'];
const tonoCrecida = () => (crecidas().length < 2 ? TONOS_CRECIDA[0]
  : ['match', ['get', 'evento'],
    ...crecidas().flatMap((c, i) => [c.evento.nombre, TONOS_CRECIDA[i % TONOS_CRECIDA.length]]),
    TONOS_CRECIDA[0]]);

/* Sin verde a propósito: un punto de riesgo «Bajo» es un lugar donde igual se desbordó un
 * estero, y el verde se leía «acá está bien». El color va de claro a oscuro; el blanco con
 * borde es lo que SENAPRED da por solucionado. */
const TONO_NIVEL = { 'Muy Alto': '#7a2600', Alto: '#c4500a', Medio: '#f08c2e', Bajo: '#fbd19b' };
const TONO_CALLES = { 'Muy Alto': '#3d1f6b', Alto: '#6b46a8', Medio: '#a68bd4', Bajo: '#d9cdf0' };
/* De poca a mucha agua. Celeste a azul de noche: es el mar, y es el único relleno en gama. */
const TONO_TSUNAMI = ['#8ec5f2', '#3f8fdb', '#1a4fb0', '#14207a'];   // desde 0, 1, 2 y 4 metros
const TONO_SOL = '#ffffff';
const porNivel = (t) => ['match', ['get', 'nivel'], ...Object.entries(t).flat(), TONO_SOL];
const SEGUN_AMENAZA = (si, no) => ['case', ['==', ['get', 'amenaza_declarada'], false], no, si];

/* Qué se ve en el mapa, al lado del mapa. La leyenda vivía dentro de un panel cerrado: se
 * veían manchas sin saber de qué. `fila` puede traer varias muestras. */
const muestra = (color, clase = '') => `<span class="muestra ${clase}" style="background:${color}"></span>`;
const gama = (t) => Object.entries(t).reverse().map(([, c]) => muestra(c, 'm-circulo')).join('');
const LEYENDA = {
  'cap-areas': { capas: ['ar-fill'], fila: () => [
    ['<span class="muestra m-areas"></span>', 'Área de riesgo del plan regulador', declaraAgua],
    ...(estado.areasRiesgo?.features.some((f) => !declaraAgua(f))
      ? [['<span class="muestra m-sin-amenaza"></span>', 'Zona restringida: el plan no dice de qué es el riesgo', (f) => !declaraAgua(f)]] : [])] },
  'cap-derivadas': { capas: ['lam-fill'], fila: () => [
    ['<span class="muestra m-derivadas"></span>', 'Zona que dibujamos desde un plano en papel']] },
  'cap-propuestas': { capas: ['prop-fill'], fila: () => [
    ['<span class="muestra m-propuestas"></span>', 'Área de riesgo propuesta, todavía no rige', (f) => f.properties.clase === 'riesgo'],
    ['<span class="muestra m-proteccion"></span>', 'Protección de un cauce, humedal o lago: no es riesgo', (f) => f.properties.clase !== 'riesgo']] },
  'cap-sar': { capas: ['sar-fill'], fila: () => (crecidas().length < 2
    ? [[muestra(`${TONOS_CRECIDA[0]}80`), 'Agua que vio el satélite: llegó al menos hasta acá']]
    : crecidas().map((c, i) => [muestra(`${TONOS_CRECIDA[i % TONOS_CRECIDA.length]}80`),
      `Agua que vio el satélite: ${esc(c.evento.nombre)}`, (f) => f.properties.evento === c.evento.nombre])) },
  'cap-doc': { capas: ['doc-fill', 'doc-punto'], fila: () => [
    ['<span class="muestra m-doc"></span>', 'Inundación documentada: fue en algún lugar del círculo']] },
  'cap-gore': { capas: ['gore-fill'], fila: () => [
    [muestra('#5b93c952') + muestra('#1d4f8c8c'), 'Modelo regional, calculado a grandes rasgos: amenaza media y máxima']] },
  'cap-jrc': { capas: ['jrc-fill'], fila: () => [
    ['<span class="muestra m-jrc"></span>', 'Modelo mundial: calculado, muy a grandes rasgos']] },
  'cap-puntos': { capas: ['pc-circ'], fila: () => [
    [gama(TONO_NIVEL), 'Se desbordó un río o estero: de riesgo bajo a muy alto', (f) => !solucionado(f)],
    ...(estado.puntos.features.some(solucionado)
      ? [[muestra(TONO_SOL, 'm-circulo'), 'Se desbordó, y SENAPRED lo da por solucionado', solucionado]] : [])] },
  'cap-calles': { capas: ['calles-circ'], fila: () => [
    [gama(TONO_CALLES), 'Calle que se anega con la lluvia: de riesgo bajo a muy alto']] },
  'cap-dga': { capas: ['dga-fill'], fila: () => [
    ['<span class="muestra m-dga"></span>', 'Zona de riesgo según un estudio de la DGA, a grandes rasgos']] },
  'cap-tsunami': { capas: ['tsu-fill', 'tsu-fin'], fila: () => [
    [TONO_TSUNAMI.map((c) => muestra(`${c}a6`)).join(''),
      'Agua que dejaría un tsunami muy grande: menos de 1 metro, de 1 a 2, de 2 a 4, y más de 4', (f) => f.layer.id === 'tsu-fill'],
    ['<span class="muestra m-fin-carta"></span>', 'Acá se corta la carta de tsunami: más allá no hay dato', (f) => f.layer.id === 'tsu-fin']] },
  'cap-estudio': { capas: ['est-fill'], fila: () => [
    ['<span class="muestra m-est"></span>', estado.estudioRio?.features[0]?.properties.caso
      ? `Hasta dónde pudo llegar el río ${esc(estado.estudioRio.features[0].properties.rio)} en ${esc(estado.estudioRio.features[0].properties.caso)}, según un cálculo`
      : 'Hasta dónde llegaría una crecida grande del río Andalién, según un estudio']] },
  'cap-camp': { capas: ['camp-fill', 'camp-punto'], fila: () => [
    ['<span class="muestra m-camp"></span>', 'Campamento en área de riesgo']] },
};

/** Escribe la leyenda de lo encendido, y avisa de lo encendido que no aparece en la vista:
 *  una casilla que no cambia nada se lee como visor roto. */
function pintarLeyenda() {
  const el = $('#leyenda');
  const m = estado.mapa;
  if (!el || !m || !estado.puntos) return;
  const filas = [];
  const ausentes = [];
  // A medio mover o a medio cargar no se sabe qué hay a la vista. Decir «no hay nada» sería
  // falso, y listar todo bajo «lo que ves», también: se dice que es lo que está encendido.
  const quieto = !m.isMoving() && m.areTilesLoaded();
  for (const [id, l] of Object.entries(LEYENDA)) {
    const capas = l.capas.filter((c) => m.getLayer(c));
    if (!$(`#${id}`)?.checked || !capas.length) continue;
    // Fila por fila: dos colores de una misma capa no siempre están los dos a la vista.
    const vistos = quieto ? m.queryRenderedFeatures({ layers: capas }) : [];
    for (const [mu, texto, es] of l.fila()) {
      if (!quieto || (es ? vistos.some(es) : vistos.length)) filas.push([mu, texto]);
      else if (!/^Acá/.test(texto)) ausentes.push([mu, texto]);   // un corte que no está a la vista no se anuncia
    }
  }
  // Sin el nombre de la crecida, «Agua que vio el satélite» salía dos veces seguidas.
  const nombres = {};
  for (const [, t] of ausentes) { const [a, ...b] = t.split(': '); (nombres[a] ??= []).push(b.join(': ')); }
  const faltan = Object.entries(nombres).map(([a, b]) => (/satélite/.test(a) && b[0] ? `${a} (${b.join(', ')})` : a));
  const html = `<p class="leyenda-titulo">${quieto ? 'Lo que ves en el mapa' : 'Lo que está encendido en el mapa'}</p>${
    filas.length ? `<ul>${filas.map(([mu, t]) => `<li>${mu}<span>${t}</span></li>`).join('')}</ul>`
      : '<p>No hay nada marcado en esta parte del mapa. Eso no significa que no se inunde.</p>'}${
    filas.length && ausentes.length ? `<p class="leyenda-ausente">También encendido, pero sin nada en esta vista: ${
      faltan.join('; ')}.</p>` : ''}${
    filas.length ? '<p class="leyenda-ausente">Donde no hay color puede que nadie lo haya estudiado. No significa que sea seguro.</p>' : ''}`;
  if (el.innerHTML !== html) el.innerHTML = html;
}

/** La casilla de la capa que puso el titular. Hay capas que parten apagadas: sin esto la
 *  respuesta decía «estás en un área de riesgo» y el mapa mostraba el lugar fuera de toda
 *  mancha, como si se hubiera salvado por poco. */
function casillasDeLaRespuesta(res) {
  const borde = { normativa: 'cap-areas', derivada: 'cap-derivadas', observada: 'cap-sar' };
  const ids = [{ observada: 'cap-sar', normativa: 'cap-areas', sin_amenaza: 'cap-areas',
    derivada: 'cap-derivadas', registros: 'cap-puntos', lejanos: 'cap-puntos', calles: 'cap-calles',
    campamento: 'cap-camp', tsunami: 'cap-tsunami', dga: 'cap-dga', estudio: 'cap-estudio', propuesta: 'cap-propuestas', borde: res.borde && borde[res.borde.capa],
    modelo: res.gore.length ? 'cap-gore' : 'cap-jrc',
    modelo_validado: res.validado?.capa === 'C_jrc100' ? 'cap-jrc' : 'cap-gore' }[res.decide]];
  // Y lo demás que la respuesta nombra: decir «un plan propuesto lo marca» sin mostrarlo en el
  // mapa se lee como un error.
  const borde2 = res.borde && borde[res.borde.capa];
  ids.push(res.calles.length && 'cap-calles', res.propuestas.length && 'cap-propuestas', res.dga.length && 'cap-dga',
    res.estudio?.dentro && 'cap-estudio', (res.tsunami.length || res.tsunamiCerca || res.finDeCarta) && 'cap-tsunami', res.planCerca && (res.planCerca.f.properties.efecto_legal ? 'cap-derivadas' : 'cap-areas'), res.sar.length && 'cap-sar',
    res.laminas.length && 'cap-derivadas', res.areas.length && 'cap-areas', borde2,
    ['registros', 'borde', 'campamento', 'sin_amenaza', 'estudio', 'propuesta', 'modelo', 'tsunami'].includes(res.decide)
      && (res.gore.length ? 'cap-gore' : res.enMancha && 'cap-jrc'));
  return [...new Set(ids.filter(Boolean))];
}

/** Enciende lo que respalda la respuesta. Lo que se prendió solo en la consulta anterior se
 *  apaga; lo que tocó la persona no se mueve. */
const mostrarLoQueDecide = (res) => encender(casillasDeLaRespuesta(res));

function encender(ids) {
  const poner = (id, v) => {
    const el = $(`#${id}`);
    if (!el || el.checked === v) return;
    el.checked = v;
    el.dispatchEvent(new CustomEvent('change', { detail: 'sola' }));
  };
  for (const id of estado.capasSolas) if (!ids.includes(id)) { poner(id, false); estado.capasSolas.delete(id); }
  for (const id of ids) if (!$(`#${id}`)?.checked) { poner(id, true); estado.capasSolas.add(id); }
}

function iniciarMapa() {
  registrarFondo();
  const m = new maplibregl.Map({
    container: 'mapa', style: ESTILO,
    center: REGION.inicio.slice(0, 2), zoom: REGION.inicio[2], attributionControl: true,
    // El prototipo es regional: no se deja salir del recuadro ni alejar hasta
    // ver el país entero. Además de acotar el alcance, evita que alguien
    // termine tocando Santiago y reciba una ficha vacía. Ver REGION.
    maxBounds: limitesMapa(), minZoom: 6.5,
  });
  estado.mapa = m;

  m.addControl(new maplibregl.NavigationControl(), 'top-right');
  m.addControl(new maplibregl.ScaleControl({ unit: 'metric' }));

  // Las capas se agregan cuando el ESTILO está listo, no en el evento 'load'.
  // 'load' espera además al primer cuadro renderizado, así que en una pestaña en
  // segundo plano, con la ventana minimizada o en un dispositivo que no compone
  // (gama baja, contexto WebGL perdido) no dispara nunca y el mapa queda vacío
  // sin ningún error visible.
  let capasPuestas = false;
  const agregarCapas = () => {
    // La condición es que el estilo ACEPTE capas, no que esté «cargado».
    // `isStyleLoaded()` sólo es cierto cuando además terminaron de bajar las
    // teselas del mapa base, así que sin señal —o con el servidor de teselas
    // caído, que es el escenario para el que existe este sitio— se quedaba
    // permanentemente en falso y el mapa nunca recibía NINGUNA capa de datos:
    // ni áreas de riesgo, ni puntos críticos, ni la huella del satélite. Sin
    // error y con las casillas ofreciendo encender lo que no existe. Que la
    // capa base ya esté en el estilo sí es una condición sobre contenido, y es
    // suficiente para agregar: el flag de más abajo evita repetirlo.
    if (capasPuestas || !(m.getLayer('fondo-lienzo') || m.isStyleLoaded())) return;
    capasPuestas = true;

    if (estado.jrc) {
      m.addSource('jrc', { type: 'geojson', data: estado.jrc });
      m.addLayer({
        id: 'jrc-fill', type: 'fill', source: 'jrc',
        layout: { visibility: 'none' },
        // Oliva: el violeta de antes se confundía con los campamentos y con una de las crecidas.
        paint: { 'fill-color': '#6b7a1f', 'fill-opacity': 0.4 },
      });
    }
    // Amenaza regional del GORE 2016: mismo tipo de evidencia que el JRC, con más
    // detalle. Va justo encima porque es más fina, y en dos tonos
    // porque sus clases son ordinales — pintarlas de un solo color perdería lo
    // único que el modelo distingue.
    if (estado.gore) {
      m.addSource('gore', { type: 'geojson', data: estado.gore });
      m.addLayer({
        id: 'gore-fill', type: 'fill', source: 'gore',
        layout: { visibility: 'none' },
        paint: {
          'fill-color': ['match', ['get', 'clase'],
                         'MAXIMA', '#1d4f8c', 'MEDIA', '#5b93c9', '#5b93c9'],
          'fill-opacity': ['match', ['get', 'clase'], 'MAXIMA', 0.55, 0.32],
        },
      });
    }
    if (estado.zonasDga) {
      m.addSource('dga', { type: 'geojson', data: estado.zonasDga });
      m.addLayer({ id: 'dga-fill', type: 'fill', source: 'dga', layout: { visibility: 'none' },
        paint: { 'fill-color': '#1f5f8b', 'fill-opacity': 0.24 } });
      m.addLayer({ id: 'dga-line', type: 'line', source: 'dga', layout: { visibility: 'none' },
        paint: { 'line-color': '#1f5f8b', 'line-width': 1.6, 'line-dasharray': [4, 2] } });
    }
    if (estado.tsunami) {
      m.addSource('tsu', { type: 'geojson', data: estado.tsunami });
      m.addLayer({ id: 'tsu-fill', type: 'fill', source: 'tsu', layout: { visibility: 'none' },
        paint: { 'fill-opacity': 0.65, 'fill-outline-color': '#14207a', 'fill-color': ['step', ['get', 'profundidad_min'],
          TONO_TSUNAMI[0], 1, TONO_TSUNAMI[1], 2, TONO_TSUNAMI[2], 4, TONO_TSUNAMI[3]] } });
      // Dónde se corta la carta. Sin esta línea, el fin del dibujo se leía como el fin del peligro.
      m.addSource('tsu-fin', { type: 'geojson', data: estado.bordesCarta });
      m.addLayer({ id: 'tsu-fin', type: 'line', source: 'tsu-fin', layout: { visibility: 'none' },
        paint: { 'line-color': '#b3127d', 'line-width': 4, 'line-dasharray': [2, 1.2] } });
    }
    if (estado.estudioRio) {
      m.addSource('est', { type: 'geojson', data: estado.estudioRio });
      m.addLayer({ id: 'est-fill', type: 'fill', source: 'est', layout: { visibility: 'none' },
        paint: { 'fill-color': '#0b7a75', 'fill-opacity': 0.3 } });
      m.addLayer({ id: 'est-line', type: 'line', source: 'est', layout: { visibility: 'none' },
        paint: { 'line-color': '#0b7a75', 'line-width': 1.4 } });
    }
    // Capa B, agregada justo después del JRC: queda SOBRE la mancha modelada y
    // BAJO las áreas normativas y los puntos críticos, que se añaden más abajo.
    // El orden de apilado es el orden de evidencia, y así se lee sin leyenda.
    if (estado.sar) {
      m.addSource('sar', { type: 'geojson', data: estado.sar });
      m.addLayer({
        id: 'sar-fill', type: 'fill', source: 'sar',
        layout: { visibility: 'none' },
        paint: { 'fill-color': tonoCrecida(), 'fill-opacity': 0.5 },
      });
      m.addLayer({
        id: 'sar-line', type: 'line', source: 'sar',
        layout: { visibility: 'none' },
        // De lejos el borde tapa el relleno: con varias crecidas lleva el mismo tono.
        paint: { 'line-color': crecidas().length < 2 ? '#ff5fc0' : tonoCrecida(), 'line-width': 1.6 },
      });
    }
    if (estado.laminas) {
      m.addSource('lam', { type: 'geojson', data: estado.laminas });
      // ACHURADO, no relleno sólido: la simbología tiene que decir sola que
      // esto no es el vectorial oficial. Un relleno igual al de la capa
      // normativa haría pasar por instrumento legal algo que construimos
      // nosotros desde una figura impresa.
      m.addLayer({
        id: 'lam-fill', type: 'fill', source: 'lam',
        layout: { visibility: 'none' },
        // Lo legal y la clase alta, más cargado: es la misma distinción del veredicto.
        paint: { 'fill-color': '#c98a1e', 'fill-opacity': ['case',
          ['any', ['has', 'efecto_legal'], ['in', 'alt', ['downcase', ['get', 'clase']]]], 0.38, 0.18] },
      });
      m.addLayer({
        id: 'lam-line', type: 'line', source: 'lam',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#c98a1e', 'line-width': 1.4, 'line-dasharray': [3, 2] },
      });
    }
    if (estado.propuestas) {
      // Punteado y sin relleno fuerte: se tiene que ver que no es lo que rige. Riesgo en
      // naranjo y protección en verde agua, que no son lo mismo.
      m.addSource('prop', { type: 'geojson', data: estado.propuestas });
      const tono = ['match', ['get', 'clase'], 'riesgo', '#d9541e', '#0d8f7f'];
      m.addLayer({
        id: 'prop-fill', type: 'fill', source: 'prop',
        layout: { visibility: 'none' },
        paint: { 'fill-color': tono, 'fill-opacity': 0.2 },
      });
      m.addLayer({
        id: 'prop-line', type: 'line', source: 'prop',
        layout: { visibility: 'none' },
        paint: { 'line-color': tono, 'line-width': 1.8, 'line-dasharray': [1.5, 1.5] },
      });
    }
    if (estado.areasRiesgo) {
      m.addSource('ar', { type: 'geojson', data: estado.areasRiesgo });
      m.addLayer({
        id: 'ar-fill', type: 'fill', source: 'ar',
        // Las que el plan restringe sin decir de qué van en pardo: no son «de inundación».
        paint: { 'fill-color': SEGUN_AMENAZA('#b4453f', '#85705f'), 'fill-opacity': 0.32 },
      });
      m.addLayer({
        id: 'ar-line', type: 'line', source: 'ar',
        paint: { 'line-color': SEGUN_AMENAZA('#c8322f', '#6b5a4c'), 'line-width': 1.2 },
      });
    }
    if (estado.campamentos) {
      m.addSource('camp', { type: 'geojson', data: estado.campamentos });
      m.addLayer({
        id: 'camp-fill', type: 'fill', source: 'camp',
        layout: { visibility: 'none' },
        paint: { 'fill-color': '#6a3fa0', 'fill-opacity': 0.45 },
      });
      m.addLayer({
        id: 'camp-line', type: 'line', source: 'camp',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#6a3fa0', 'line-width': 1.5 },
      });
      // De lejos un campamento mide menos de un píxel: no se dibujaba y la leyenda decía que
      // no había nada. Un punto lo reemplaza hasta que se alcanza a ver la forma.
      m.addSource('camp-c', { type: 'geojson', data: { type: 'FeatureCollection',
        features: estado.campamentos.features.map((f) => {
          const c = f.geometry.coordinates.flat(f.geometry.type === 'Polygon' ? 1 : 2);
          const medio = (i) => (Math.min(...c.map((x) => x[i])) + Math.max(...c.map((x) => x[i]))) / 2;
          return { type: 'Feature', properties: f.properties, geometry: { type: 'Point', coordinates: [medio(0), medio(1)] } };
        }) } });
      m.addLayer({ id: 'camp-punto', type: 'circle', source: 'camp-c', maxzoom: 12, layout: { visibility: 'none' },
        paint: { 'circle-radius': 5, 'circle-color': '#6a3fa0', 'circle-stroke-width': 1.5, 'circle-stroke-color': '#ffffff' } });
      m.on('mouseenter', 'camp-fill', () => { m.getCanvas().style.cursor = 'pointer'; });
      m.on('mouseleave', 'camp-fill', () => { m.getCanvas().style.cursor = ''; });
    }
    if (estado.documentadas) {
      // Capa E. Cada evento es un CÍRCULO del radio de su error de ubicación,
      // no un alfiler: la fuente nombra una villa o una localidad, y un alfiler
      // en su centro afirmaría una precisión que la nota no da. El círculo no
      // es la extensión del agua, y el popup lo dice.
      m.addSource('doc', { type: 'geojson', data: estado.documentadas });
      m.addLayer({
        id: 'doc-fill', type: 'fill', source: 'doc',
        layout: { visibility: 'none' },
        paint: { 'fill-color': '#37474f', 'fill-opacity': 0.08 },
      });
      m.addLayer({
        id: 'doc-line', type: 'line', source: 'doc',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#37474f', 'line-width': 1.8, 'line-dasharray': [2, 1.5] },
      });
      // Un punto central sólo a zoom regional, donde un círculo de 500 m mide
      // menos de un píxel y no se podría tocar. Desde zoom 11 queda sólo el
      // círculo, que es lo que dice la verdad sobre la ubicación.
      m.addSource('doc-c', { type: 'geojson', data: {
        type: 'FeatureCollection',
        features: estado.documentadas.features.map((f) => ({
          type: 'Feature', properties: f.properties,
          geometry: { type: 'Point', coordinates: [f.properties.lon, f.properties.lat] },
        })),
      } });
      m.addLayer({
        id: 'doc-punto', type: 'circle', source: 'doc-c', maxzoom: 11,
        layout: { visibility: 'none' },
        paint: { 'circle-radius': 5, 'circle-color': '#37474f',
                 'circle-stroke-width': 1.5, 'circle-stroke-color': '#ffffff' },
      });
      for (const capa of ['doc-fill', 'doc-punto']) {
        m.on('click', capa, (e) => {
          // Los círculos se traslapan (en Angol hay cinco villas en 2 km): se
          // listan todos los eventos bajo el toque, no sólo el de encima. Un
          // solo globo aunque el toque caiga en el círculo y en su punto.
          if (capa === 'doc-fill' && m.queryRenderedFeatures(e.point,
            { layers: ['doc-punto'] }).length) return;
          // Con un círculo bajo el dedo, el globo que queda es el de la fuente
          // documentada: dos encimados no se leen.
          for (const el of m.getContainer().querySelectorAll('.maplibregl-popup')) el.remove();
          const vistos = new Map();
          for (const f of e.features) vistos.set(f.properties.id, f.properties);
          new maplibregl.Popup({ maxWidth: '320px' }).setLngLat(e.lngLat)
            .setHTML(globoDocumentadas([...vistos.values()])).addTo(m);
        });
        m.on('mouseenter', capa, () => { m.getCanvas().style.cursor = 'pointer'; });
        m.on('mouseleave', capa, () => { m.getCanvas().style.cursor = ''; });
      }
    }
    if (estado.calles) {
      m.addSource('calles', { type: 'geojson', data: estado.calles });
      m.addLayer({
        id: 'calles-circ', type: 'circle', source: 'calles',
        layout: { visibility: 'none' },
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 6, 2, 12, 5, 16, 9],
          'circle-color': porNivel(TONO_CALLES),
          'circle-stroke-width': 1, 'circle-stroke-color': '#2b1650', 'circle-opacity': 0.85,
        },
      });
    }
    m.addSource('pc', { type: 'geojson', data: { type: 'FeatureCollection',
      features: [...estado.puntos.features, ...(estado.vecinos.rios?.features || [])] } });
    m.addLayer({
      id: 'pc-circ', type: 'circle', source: 'pc',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 6, 2.5, 12, 6, 16, 10],
        'circle-color': porNivel(TONO_NIVEL),
        'circle-stroke-width': 1,
        'circle-stroke-color': 'rgba(0,0,0,.55)',
        'circle-opacity': 0.85,
      },
    });

    m.on('click', 'pc-circ', (e) => {
      const p = e.features[0].properties;
      new maplibregl.Popup({ maxWidth: '280px' })
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>Acá se desbordó un río, estero o quebrada</strong><br>${esc(p.sector || '')}<br>` +
          (/^solucionado/i.test(p.nivel || '') ? '<strong>SENAPRED lo da por solucionado.</strong><br>'
            : `Riesgo de que se repita, según SENAPRED: <strong>${esc(String(p.nivel || 'no declarado').toLowerCase())}</strong><br>`) +
          `<span style="font-size:.8em">${esc(p.comuna || '')} · ` +
          `responsable: ${esc(p.responsable || 'no declarado')}</span>` +
          `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
          `${esc(p.fuente || 'fuente no declarada')}<br>` +
          `Temporada: ${esc(p.anio || 'no declarada')}</span>`)
        .addTo(m);
    });
    m.on('mouseenter', 'pc-circ', () => { m.getCanvas().style.cursor = 'pointer'; });
    m.on('mouseleave', 'pc-circ', () => { m.getCanvas().style.cursor = ''; });

    // Tocar el mapa consulta ese punto: alternativa al buscador cuando la
    // dirección no existe en OSM, que en zonas rurales es lo habitual.
    m.on('click', (e) => {
      // Los puntos críticos y las fuentes documentadas abren su propio globo.
      const hay = (capas) => m.queryRenderedFeatures(e.point,
        { layers: capas.filter((c) => m.getLayer(c)) }).length > 0;
      if (hay(['pc-circ', 'doc-fill', 'doc-punto'])) return;
      const consultarPunto = () => consultar(e.lngLat.lng, e.lngLat.lat,
        `Punto seleccionado (${e.lngLat.lat.toFixed(4)}, ${e.lngLat.lng.toFixed(4)})`);
      // Todo dibujo dice qué es al tocarlo, y desde ahí se consulta el punto. Antes la
      // huella, los modelos y las láminas consultaban directo: la ficha respondía por
      // el lugar, pero nadie decía qué era esa mancha. Dos respuestas a la vez tampoco
      // sirven, porque la ficha tapa al globo.
      if (!globoDelPunto(m, e.point, e.lngLat, consultarPunto)) consultarPunto();
    });
  };

  // Cada vez que el estilo se recarga hay que volver a fijar cuál base se
  // muestra: MapLibre la deja en su valor por defecto.
  // Las capas se agregan apagadas y cada casilla las enciende. Si alguien marca
  // una casilla ANTES de que su capa exista —el mapa tarda, la pestaña está en
  // segundo plano, el dispositivo es lento— el manejador no encuentra la capa,
  // no hace nada y no avisa: la casilla queda marcada y la capa apagada. La
  // interfaz miente sobre lo que se está viendo, que es el mismo modo de falla
  // que este proyecto persigue en los datos. Después de agregar capas se
  // vuelven a aplicar las casillas ya marcadas, reusando la lógica de cada una.
  const sincronizarCasillas = () => {
    for (const id of CASILLAS_CAPAS) {
      const el = $(`#${id}`);
      if (el && el.checked) el.dispatchEvent(new Event('change'));
    }
  };
  const intentar = () => { agregarCapas(); aplicarBase(estado.base); sincronizarCasillas(); };
  m.on('styledata', intentar);
  m.on('style.load', intentar);
  m.on('load', intentar);
  intentar();

  // Y un reintento por RELOJ, que es la red de seguridad de todo lo anterior.
  //
  // `agregarCapas` no hace nada mientras `isStyleLoaded()` sea falso, y el
  // estilo puede pasar a listo SIN emitir ningún evento más: entonces la última
  // llamada llegó demasiado temprano, no hay una siguiente, y el mapa se queda
  // con la base y NINGUNA capa de datos. Sin error, sin aviso, con las casillas
  // ofreciendo encender capas que no existen. Visto el 7-sep-2026 en una
  // pestaña nueva: estilo cargado, los siete GeoJSON en memoria, cero capas.
  // Esperar por CONTENIDO y no por un evento es la misma regla que el proyecto
  // ya aplica en sus pruebas (REGLAS §4.4).
  let intentos = 0;
  const reloj = setInterval(() => {
    intentar();
    if (m.getLayer('pc-circ') || ++intentos > 80) {   // ~20 s
      clearInterval(reloj);
      if (!m.getLayer('pc-circ')) {
        elEstado().textContent = 'El mapa no pudo dibujar las capas de datos. '
          + 'La consulta por dirección y por ubicación funciona igual.';
        // En una pestaña de fondo el mapa arranca tarde: si al final dibuja, el aviso se retira.
        const tarde = () => {
          intentar();
          if (!m.getLayer('pc-circ')) return;
          m.off('idle', tarde);
          if (/^El mapa no pudo/.test(elEstado().textContent)) elEstado().textContent = '';
        };
        m.on('idle', tarde);
      }
    }
  }, 250);
  aplicarBase(baseGuardada());

  const alternar = (id, capa) => $(id).addEventListener('change', (e) => {
    if (m.getLayer(capa)) {
      m.setLayoutProperty(capa, 'visibility', e.target.checked ? 'visible' : 'none');
    }
  });
  // La capa derivada enciende relleno y borde a la vez: el achurado punteado
  // del borde es lo que la distingue de la normativa.
  $('#cap-derivadas').addEventListener('change', (e) => {
    const v = e.target.checked ? 'visible' : 'none';
    for (const c of ['lam-fill', 'lam-line']) {
      if (m.getLayer(c)) m.setLayoutProperty(c, 'visibility', v);
    }
    if (e.target.checked && !estado.laminas) {
      elEstado().textContent = 'Esta capa no está disponible en esta región. Eso no significa que no se inunde.';
    }
  });
  alternar('#cap-puntos', 'pc-circ');
  alternar('#cap-calles', 'calles-circ');
  alternar('#cap-dga', 'dga-fill');
  alternar('#cap-dga', 'dga-line');
  alternar('#cap-tsunami', 'tsu-fill');
  alternar('#cap-tsunami', 'tsu-fin');
  alternar('#cap-estudio', 'est-fill');
  alternar('#cap-estudio', 'est-line');
  alternar('#cap-jrc', 'jrc-fill');
  alternar('#cap-gore', 'gore-fill');
  // La huella observada son dos capas (relleno y borde), así que no puede usar
  // `alternar`, que maneja una sola. Y si la capa no existe, el control lo dice
  // en vez de quedarse mudo: una casilla que no hace nada se lee como visor roto.
  $('#cap-sar').addEventListener('change', (e) => {
    const ver = e.target.checked ? 'visible' : 'none';
    const pintar = () => {
      const capas = ['sar-fill', 'sar-line'].filter((c) => m.getLayer(c));
      for (const c of capas) m.setLayoutProperty(c, 'visibility', ver);
      return capas.length > 0;
    };
    if (!e.target.checked) { pintar(); elEstado().textContent = ''; return; }
    // Las dos razones por las que puede no haber nada que dibujar son distintas
    // y el visor no puede confundirlas: que el dato no exista es información
    // sobre el mundo, que el mapa no haya terminado de cargar es un problema
    // nuestro y se resuelve solo.
    if (!estado.sar) {
      elEstado().textContent =
        'Todavía no hay huella observada por satélite publicada en este visor, ' +
        'así que no hay nada que dibujar. Que no esté observada no significa ' +
        'que no se inunde.';
      return;
    }
    if (!m.isStyleLoaded()) {
      elEstado().textContent = 'Preparando el mapa…';
      // Si mientras tanto se apagó la casilla, pintar ahora dejaría la mancha puesta.
      m.once('idle', () => { if (e.target.checked) pintar(); elEstado().textContent = ''; });
      return;
    }
    elEstado().textContent = pintar()
      ? '' : 'La huella observada no se pudo dibujar en este dispositivo.';
  });
  $('#cap-camp').addEventListener('change', (e) => {
    for (const capa of ['camp-fill', 'camp-line', 'camp-punto']) {
      if (m.getLayer(capa)) {
        m.setLayoutProperty(capa, 'visibility', e.target.checked ? 'visible' : 'none');
      }
    }
  });
  $('#cap-doc').addEventListener('change', (e) => {
    for (const capa of ['doc-fill', 'doc-line', 'doc-punto']) {
      if (m.getLayer(capa)) {
        m.setLayoutProperty(capa, 'visibility', e.target.checked ? 'visible' : 'none');
      }
    }
    if (e.target.checked && !estado.documentadas) {
      elEstado().textContent = 'Esta capa no está disponible en esta región. Eso no significa que no se inunde.';
    }
  });
  $('#cap-propuestas').addEventListener('change', (e) => {
    for (const capa of ['prop-fill', 'prop-line']) {
      if (m.getLayer(capa)) {
        m.setLayoutProperty(capa, 'visibility', e.target.checked ? 'visible' : 'none');
      }
    }
    if (e.target.checked && !estado.propuestas) {
      elEstado().textContent = 'Las zonas de los planes propuestos no se pudieron cargar.';
    }
  });
  // La que toca la persona deja de ser «la que se prendió sola».
  for (const id of CASILLAS_CAPAS) {
    $(`#${id}`).addEventListener('change', (e) => {
      if (e.isTrusted) estado.capasSolas.delete(id);
      pintarLeyenda();
    });
  }
  m.on('idle', pintarLeyenda);
  $('#cap-areas').addEventListener('change', (e) => {
    for (const capa of ['ar-fill', 'ar-line']) {
      if (m.getLayer(capa)) {
        m.setLayoutProperty(capa, 'visibility', e.target.checked ? 'visible' : 'none');
      }
    }
  });
}

/* ---------------------------------------------------------------- comunas */

function renderComunas() {
  const cont = $('#tabla-comunas');
  const top = estado.comunas.comunas.filter((c) => c.puntos_inundacion > 0).slice(0, 12);
  const max = Math.max(1, ...top.map((c) => c.inundacion_riesgo_alto));
  cont.innerHTML = '';
  for (const c of top) {
    const b = document.createElement('button');
    b.className = 'fila-comuna';
    b.type = 'button';
    // La barra codifica la magnitud además del número: en algo que se opera de
    // un vistazo, la forma comunica antes que la cifra.
    b.innerHTML =
      `<span class="n">${esc(c.comuna)}</span>` +
      `<span class="cr">${c.cronicos} crónicos</span>` +
      `<span class="pill p-alto">${c.inundacion_riesgo_alto}</span>` +
      `<span class="barra" aria-hidden="true"><span style="width:${
        Math.round(100 * c.inundacion_riesgo_alto / max)}%"></span></span>`;
    b.setAttribute('aria-label',
      `${c.comuna}: ${c.inundacion_riesgo_alto} puntos críticos de inundación de ` +
      `riesgo alto o muy alto, ${c.cronicos} crónicos`);
    b.addEventListener('click', () => zoomComuna(c));
    cont.appendChild(b);
  }
}

/** Cifras de portada. Se calculan de los datos cargados y no se escriben a mano:
 *  una portada con números fijos empieza a mentir en cuanto cambia el pipeline. */
function renderCifras() {
  const cont = $('#cifras');
  if (!cont) return;
  const cronicos = estado.puntos.features.filter((f) => f.properties.cronico).length;
  const comunasConArea = new Set(
    (estado.areasRiesgo?.features || []).map((f) => f.properties.comuna)).size;
  const porFenomeno = {};
  for (const f of estado.areasRiesgo?.features || []) {
    const t = declaraAgua(f) ? f.properties.tipo_hidrico || 'sin fenómeno declarado' : 'sin_amenaza_declarada';
    porFenomeno[t] = (porFenomeno[t] || 0) + 1;
  }
  const camp = estado.campamentos?.features || [];
  const hogares = camp.reduce((a, f) => a + (f.properties.hogares || 0), 0);
  const datos = [
    { n: estado.puntos.features.length,
      t: 'puntos críticos de inundación registrados por SENAPRED' },
    { n: cronicos, t: 'de ellos aparecen en 3 o más temporadas de invierno' },
    { n: estado.areasRiesgo?.features.length || 0,
      t: `áreas de riesgo de planes reguladores publicadas por el MINVU, en ${comunasConArea} comunas`
        + (comunasConArea ? `: ${desgloseFenomeno(porFenomeno)}` : '') },
  ];
  if (estado.propuestas) {
    datos.push({ n: estado.propuestas.features.length,
      t: 'zonas ligadas al agua en planes propuestos, que todavía no rigen' });
  }
  // Hectáreas con agua observada. Salen del resumen del propio índice SAR, no
  // de un recuento del frontend ni de un número escrito a mano: si el pipeline
  // reprocesa el evento, la portada cambia sola.
  // Con más de una crecida va una cifra por cada una: sumarlas contaría dos veces
  // el mismo potrero.
  for (const c of crecidas()) {
    const ha = Math.round(c.resumen?.hectareas || 0);
    if (ha) {
      datos.push({ n: ha,
        t: `hectáreas donde el satélite vio agua${c.evento?.nombre ? `: ${c.evento.nombre}` : ''}` });
    }
  }
  // La cifra de hogares va sólo si hay dato: es la que le da peso humano al
  // resto, y una cifra en cero acá se leería como "no hay nadie expuesto".
  if (hogares) {
    datos.push({ n: hogares,
      t: `hogares en ${camp.length} campamentos dentro de área de riesgo por inundación` });
  }
  cont.innerHTML = datos.map((d) => `<div class="cifra">
      <span class="cifra-num">${d.n.toLocaleString('es-CL')}</span>
      <span class="cifra-txt">${esc(d.t)}</span>
    </div>`).join('');
}

/** Inventario de portada: qué tenemos, de cuántas comunas y con qué peso legal.
 *  Todo sale de data/inventario.json (script 22). Cada capa va en su propia fila
 *  y no se suman entre sí: una comuna puede estar en varias (REGLAS §1). El peso
 *  legal se dice sólo si el dato lo declara; si no, se dice que no lo declara. */
function renderInventario() {
  const sec = $('#inventario');
  const cuerpo = $('#inventario-cuerpo');
  const inv = estado.inventario;
  if (!sec || !cuerpo || !inv) return;
  const n = (x) => Number(x || 0).toLocaleString('es-CL');
  const lista = (xs) => listaEnEspanol(xs.map((x) => esc(x)));
  const comunas = (k) => `${n(k)} ${k === 1 ? 'comuna' : 'comunas'}`;
  const norm = inv.normativo;
  const conRes = norm.con_resolucion.map((d) =>
    `${esc(d.comuna)} (${esc(d.instrumento)})`);
  const filas = [];
  filas.push(`<li><strong>Área de riesgo de plan regulador, publicada por el MINVU</strong>
    (su dibujo de los planos oficiales, que el MINVU declara información referencial)<strong>:</strong>
    ${n(norm.poligonos)} polígonos en ${n(norm.comunas)} comunas${
      norm.por_fenomeno ? `: ${esc(desgloseFenomeno(norm.por_fenomeno))}` : ''}.
    ${conRes.length ? `En ${conRes.length} el dato trae la resolución publicada en el
    Diario Oficial: ${listaEnEspanol(conRes)}.` : ''}
    ${norm.sin_resolucion_declarada.length ? `En las otras ${norm.sin_resolucion_declarada.length}
    el dato no declara su resolución: ${lista(norm.sin_resolucion_declarada)}.` : ''}</li>`);
  const der = inv.derivado;
  if (der.poligonos) {
    const fila = (ds, titulo, cierre) => {
      if (!ds.length) return;
      const docs = ds.map((d) =>
        `${esc(d.comuna)}, ${esc(d.anio || 'año no declarado')} (${n(d.poligonos)} polígonos, borde
         ±${Number(d.incertidumbre_borde_m).toLocaleString('es-CL')} m)`);
      filas.push(`<li><strong>${titulo}:</strong>
        ${n(ds.reduce((s, d) => s + d.poligonos, 0))} polígonos de ${n(ds.length)}
        ${ds.length === 1 ? 'documento' : 'documentos'}: ${listaEnEspanol(docs)}. ${cierre}</li>`);
    };
    fila(der.documentos.filter((d) => d.rige), 'Planos vigentes que trazamos nosotros desde su imagen',
         'El plan rige; el borde es nuestro, con su error en metros.');
    fila(der.documentos.filter((d) => !d.rige), 'Estudios de riesgo que trazamos nosotros desde sus láminas',
         'No son planes reguladores vigentes y el borde es nuestro, con su error en metros.');
  }
  // Una región sin planos en trámite no trae este recuento.
  const pl = inv.propuestas || {};
  if (pl.poligonos) {
    filas.push(`<li><strong>Zonas ligadas al agua en planes propuestos:</strong>
      ${n(pl.riesgo)} áreas de riesgo y ${n(pl.proteccion)} zonas de protección, en
      ${comunas(pl.comunas)}. Son anteproyectos: no rigen sobre nadie.</li>`);
  }
  if (inv.estudio_rio) {
    filas.push(`<li><strong>Estudio del río ${esc(inv.estudio_rio.rio)} (${esc(inv.estudio_rio.anio)}):</strong> hasta dónde ${inv.estudio_rio.caso ? `pudo llegar la
      crecida de ${esc(inv.estudio_rio.caso)}` : 'llegaría una crecida de 100 años'}, sólo a sus orillas en ${listaEnEspanol(inv.estudio_rio.comunas.map(esc))}. Es un cálculo y no tiene efecto legal.</li>`);
  }
  if (inv.zonas_dga?.comunas) {
    filas.push(`<li><strong>Zonas de un estudio de la DGA:</strong> en ${comunas(inv.zonas_dga.comunas)}, a orillas de
      ${inv.zonas_dga.rios.length} ríos. No es un plan regulador y no declara cómo se trazó.</li>`);
  }
  const dc = inv.documentos;
  const porEstado = dc.por_estado.map((g) =>
    `<li>${n(g.documentos)} ${esc(g.rotulo)}, en ${comunas(g.comunas)}</li>`).join('');
  filas.push(`<li><strong>Documentos de planificación en el catálogo:</strong>
    ${n(dc.documentos)} de ${n(dc.comunas)} comunas${dc.laminas_buscadas === false
      ? '. Todavía no los abrimos para buscar mapas de inundación'
      : `, con ${n(dc.laminas)} láminas de inundación localizadas en ${n(dc.comunas_con_lamina)}`}. Por su estado:
    <ul>${porEstado}</ul></li>`);
  if (inv.sin_cartografia.length) {
    filas.push(`<li><strong>Sin ninguna cartografía de inundación que hayamos encontrado:</strong>
      ${n(inv.sin_cartografia.length)} comunas: ${lista(inv.sin_cartografia)}. Que no haya
      mapa no quiere decir que no se inunde.${
      (inv.sin_cartografia_con_plan_en_geoide || []).length
        ? ` De ellas, ${lista(inv.sin_cartografia_con_plan_en_geoide)} sí tienen su plan
          regulador publicado por el MINVU, pero ese plan no trae área de riesgo por
          inundación.` : ''}</li>`);
  }
  const o = inv.otras_capas;
  filas.push(`<li><strong>Lo que no es un plan:</strong>
    ${n(o.puntos_criticos.puntos)} puntos críticos de SENAPRED en ${n(o.puntos_criticos.comunas)}
    comunas; ${o.campamentos.campamentos
      ? `${n(o.campamentos.campamentos)} campamentos con ${n(o.campamentos.hogares)} hogares en área de riesgo`
      : 'ningún campamento que el catastro del MINVU ubique en área de riesgo por inundación'}; ${
      (o.sar.eventos || [o.sar]).map((s) => `${n(Math.round(s.hectareas_con_agua))} hectáreas donde el
      satélite vio agua sobre ${n(Math.round(s.km2_observados))} km² mirados${
        s.evento ? ` (${esc(s.evento)})` : ''}`).join('; ')};
    ${tiene('gore/amenaza-inundacion.geojson') ? 'el modelo regional del GORE y ' : ''}el modelo global del JRC (${n(o.jrc.periodos_de_retorno)}
    períodos de retorno, a cerca de 1 km).</li>`);
  // La frase de arriba es el resumen que se lee de un vistazo; la lista, el detalle.
  const resumen = [
    `${comunas(norm.comunas)} con área de riesgo del MINVU (${n(conRes.length)} con su resolución en el dato)`,
    der.poligonos ? `${comunas(der.comunas)} con un estudio que trazamos nosotros` : null,
    pl.poligonos ? `${comunas(pl.comunas)} con zonas de agua en un plan propuesto` : null,
    inv.estudio_rio ? `las orillas del río ${esc(inv.estudio_rio.rio)} con un estudio de crecidas` : null,
    inv.zonas_dga?.comunas ? `${comunas(inv.zonas_dga.comunas)} con zonas de un estudio de la DGA` : null,
    inv.sin_cartografia.length ? `${comunas(inv.sin_cartografia.length)} sin ningún mapa` : null,
  ].filter(Boolean);
  cuerpo.innerHTML =
    `<p class="inventario-resumen">${listaEnEspanol(resumen)}.</p>
     <p class="nota">De las ${n(inv.total_comunas)} comunas ${esc(REGION.de)}. Cada línea
      es una fuente distinta y una comuna puede estar en varias: no se suman.</p>
     <ul class="inventario-lista">${filas.join('')}</ul>`;
  sec.classList.remove('oculto');
}

/** Nota del control de la capa B. El evento y las fechas salen del índice del
 *  propio dato y no del HTML: escritas a mano quedarían mintiendo en cuanto se
 *  procese otro evento. Si la capa no está, el panel también lo dice. */
function notaSar() {
  const el = $('#nota-sar');
  if (!el) return;
  if (!estado.sar) {
    el.textContent = 'La huella de inundación observada por satélite todavía no está ' +
      'publicada en este visor. Que no esté observada no significa que no se inunde.';
    return;
  }
  const varias = crecidas().length > 1;
  const lineas = crecidas().map((c, i) => {
    const km2 = c.resumen?.km2;
    const fechas = fechasDePasada(deCrecida(estado.sar.features, c));
    return (varias ? `<span class="tono" style="background:${TONOS_CRECIDA[i % TONOS_CRECIDA.length]}"></span>` : '') +
      `Huella observada${c.evento?.nombre ? ` del ${esc(c.evento.nombre)}` : ''}` +
      (fechas.length ? `, pasadas del ${esc(listaEnEspanol(fechas))}` : '') +
      (km2 ? ` · ${Number(km2).toLocaleString('es-CL', { maximumFractionDigits: 1 })} km² con agua detectada` : '') + '.';
  });
  el.innerHTML = [...lineas, (varias ? 'Son inundaciones distintas y no se suman. ' : '')
    + 'Donde el satélite no pasó no hay huella, y eso no es lo mismo que no inundado.'].join(varias ? '<br>' : ' ');
}

function zoomComuna(c) {
  if (!estado.puntos) return;
  const feats = estado.puntos.features.filter((f) => f.properties.comuna === c.comuna);
  // Temuco y Victoria no tienen puntos fluviales, y con un `return` acá elegirlas
  // no hacía nada: ni mapa ni respuesta, en la comuna más poblada de la región.
  const lim = estado.limites && estado.limites.features
    .find((f) => normalizaTexto(f.properties.comuna) === normalizaTexto(c.comuna));
  const coords = feats.length ? feats.map((f) => f.geometry.coordinates)
    : lim ? lim.geometry.coordinates.flat(lim.geometry.type === 'Polygon' ? 1 : 2) : [];
  const lons = coords.map((x) => x[0]);
  const lats = coords.map((x) => x[1]);
  if (estado.mapa && coords.length) {
    estado.mapa.fitBounds(
      [[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]],
      { padding: 50, maxZoom: 13 });
  }
  // Y además se RESPONDE, no sólo se mueve el mapa.
  //
  // Elegir «Angol» en las sugerencias movía la vista y nada más: quien navega
  // con teclado, quien usa lector de pantalla o quien tiene el mapa caído por
  // WebGL elegía su comuna y no obtenía ninguna ficha.
  //
  // Pero se responde sobre la COMUNA, que es lo que se eligió. Antes se
  // consultaba el centro de la caja de sus registros como si fuera una casa, y
  // ese centro casi nunca tiene un registro cerca: 22 de 30 comunas con
  // registros recibían «Sin registros» (Pucón con 26, Curarrehue con 18). Un
  // veredicto sobre un punto que nadie eligió es un resultado plausible y
  // equivocado (auditoría 15-nov-2026, F-101).
  renderComuna(c, feats);
}

/** La respuesta al elegir una comuna: cuántos registros tiene y qué información
 *  existe, sin veredicto de punto. Para saber de una casa hay que elegir la casa. */
/** Qué se sabe de la comuna, lo más serio primero. «Sin puntos de desborde» se leía «está limpio»
 *  en Talcahuano, donde el tsunami cubre buena parte de la comuna. */
function tituloComuna(n, nCalles, conTsunami) {
  const partes = [conTsunami && 'un tsunami grande podría inundar una parte',
    n && `${n} ${n === 1 ? 'punto' : 'puntos'} donde se desbordó un río o estero`,
    !n && nCalles && `${nCalles} ${nCalles === 1 ? 'punto' : 'puntos'} donde se anegan las calles`].filter(Boolean);
  if (!partes.length) return 'nadie ha reportado desbordes, y eso no significa que no se inunde';
  return partes.length > 1 ? `${partes[0]}, y hay ${partes[1]}` : partes[0];
}

function renderComuna(c, feats) {
  const inv = estadoDeComuna(c.comuna);
  const nombre = inv ? inv.comuna : c.comuna;
  const n = feats.length;
  const cronicos = feats.filter((f) => f.properties.cronico).length;
  if (estado.marcador) { estado.marcador.remove(); estado.marcador = null; }
  estado.precisionPos = null;
  estado.ultimo = null;   // no hay ficha de un punto que compartir

  const deComuna = (f) => normalizaTexto(f.properties.comuna) === normalizaTexto(c.comuna);
  const nCalles = (estado.calles?.features || []).filter(deComuna).length;
  const sinMapa = inv && !inv.poligonos_area_riesgo && !inv.poligonos_vectorizados_por_nosotros;
  const conTsunami = (estado.tsunami?.features || []).some(deComuna);
  const indicios = inv ? [conTsunami && 'el cálculo de tsunami del SHOA',
    inv.estudio_rio && `un estudio de una crecida del río ${esc(inv.estudio_rio)}`,
    inv.zonas_dga && 'una zona de un estudio de la DGA',
    inv.zonas_agua_propuestas && 'las zonas de un plan propuesto, que todavía no rige'].filter(Boolean) : [];
  const otros = inv ? enlacesDeOtros(inv) : '';
  sinSegundaParte();
  const cont = $('#respuesta');
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <h2>${esc(nombre)}: ${tituloComuna(n, nCalles, conTsunami)}</h2>
    </div>
    ${avisoIncompleto()}<p class="por-que">${conTsunami ? `El SHOA calculó hasta dónde entraría el mar en un tsunami muy grande.
      ${estado.mapa ? 'Es la zona azul del mapa. ' : ''}` : ''}${n ? '' : 'El municipio no ha reportado desbordes de ríos o esteros. '}${cronicos
      ? `${cronicos} ${cronicos === 1 ? 'se repite' : 'se repiten'} en 3 o más
         temporadas del Programa Invierno. `
      : ''}${estado.mapa && n ? 'Los desbordes están marcados en el mapa. ' : ''}${nCalles
      ? `Además, el municipio reportó ${nCalles} ${nCalles === 1 ? 'punto' : 'puntos'} donde se anegan las calles con la lluvia.` : ''}</p>
    ${sinMapa ? `<p class="por-que"><strong>No encontramos el mapa de riesgo de inundación del plan regulador de
       ${esc(nombre)}.</strong>${indicios.length ? ` Sí hay ${listaEnEspanol(indicios)}.${estado.mapa ? ' Lo mostramos en el mapa.' : ''}` : ''}</p>` : ''}${otros}
    <p class="aviso-fuerte">Elegiste una comuna, no un lugar: esto no dice si tu
       casa se inunda. Para eso escribe tu dirección, toca el mapa o usa tu
       ubicación. Donde no hay registro <strong>no significa que no se
       inunde</strong>: significa que las fuentes que revisamos
       no lo dicen.</p>
    <div class="acciones">
      <button type="button" id="btn-ver-detalle">Qué información hay para ${esc(nombre)}</button>
    </div>`;
  cont.classList.remove('oculto');
  encender([conTsunami && 'cap-tsunami', nCalles && 'cap-calles',
    ...(sinMapa ? [inv.estudio_rio && 'cap-estudio', inv.zonas_dga && 'cap-dga', inv.zonas_agua_propuestas && 'cap-propuestas'] : [])].filter(Boolean));
  traerRespuesta();
  $('#btn-ver-detalle').addEventListener('click', () => irAPestana('detalle'));

  $('#detalle-ficha').innerHTML = inv
    ? bloqueComuna(inv)
    : `<p class="nota">No tenemos el inventario de ${esc(c.comuna)}.</p>`;
  enlazarBloqueComuna(inv);
}

/* ------------------------------------------------------------------ inicio */

/** Enlaza todos los controles. Se llama ANTES de cargar los datos para que la
 *  interfaz responda desde el primer instante: en una conexión lenta, un botón
 *  que no hace nada durante un minuto se lee como sitio roto. Los manejadores
 *  que necesitan datos comprueban que estén; los que no, funcionan igual. */
function enlazarInterfaz() {
  for (const cual of Object.keys(BASES)) {
    const el = $(`#base-${cual}`);
    if (el) el.addEventListener('change', () => { if (el.checked) aplicarBase(cual); });
  }
  enlazarPestanas();
  const imp = $('#btn-imprimir');
  if (imp) imp.addEventListener('click', () => window.print());
  // También con Ctrl+P. Lo plegado se abre para el papel y después vuelve a como estaba.
  window.addEventListener('beforeprint', () => {
    armarHoja();
    for (const d of document.querySelectorAll('#detalle-ficha details:not([open])')) { d.open = true; d.dataset.papel = '1'; }
  });
  window.addEventListener('afterprint', () => {
    for (const d of document.querySelectorAll('details[data-papel]')) { d.open = false; delete d.dataset.papel; }
  });

  // El enlace a «Cómo leer un mapa» apunta adentro de lo plegado.
  document.addEventListener('click', (e) => {
    if (e.target.closest?.('a[href="#como-leer"]')) $('#sobre-el-visor').open = true;
  });

  // El botón «Buscar» no tenía manejador desde el 25-ago-2026: sólo respondía
  // Enter. Quien toca un botón que no hace nada concluye que el sitio no
  // funciona, y en un celular Enter no es obvio.
  const btnBuscar = $('#btn-buscar');
  if (btnBuscar) btnBuscar.addEventListener('click', () => { cerrarSugerencias(); buscar(); });

  // Sólo «apagar todo». El «encender todo» encimaba diez capas y dejaba un mapa que no se
  // podía leer (auditoría del 26-dic-2026).
  $('#btn-capas-ninguna').addEventListener('click', () => {
    estado.capasSolas.clear();
    for (const id of CASILLAS_CAPAS) {
      const el = $(`#${id}`);
      if (!el || !el.checked) continue;
      el.checked = false;
      el.dispatchEvent(new Event('change'));   // reusa la lógica de cada capa
    }
  });
  $('#btn-ubicacion').addEventListener('click', () => { cerrarSugerencias(); ubicarme(); });

  const campo = $('#q');
  campo.addEventListener('input', pedirSugerencias);
  campo.addEventListener('focus', pedirSugerencias);
  campo.addEventListener('blur', () => setTimeout(cerrarSugerencias, 120));
  campo.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); moverSugerencia(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); moverSugerencia(-1); }
    else if (e.key === 'Escape') { cerrarSugerencias(); }
    else if (e.key === 'Enter') {
      e.preventDefault();
      // Enter con una sugerencia marcada la elige; sin marcar, busca el texto.
      if (SUG.activo >= 0 && SUG.items[SUG.activo]) elegirSugerencia(SUG.items[SUG.activo]);
      else { cerrarSugerencias(); buscar(); }
    }
  });

}


/** Una casilla de algo que la región no tiene no se ofrece: encenderla no haría nada
 *  y se leería como visor roto. Si la capa existe y no bajó, la casilla queda y avisa. */
function esconderCapasQueNoHay() {
  const vacia = {
    'cap-derivadas': !tiene('laminas/vectorizadas.geojson'),
    'cap-propuestas': !tiene('propuestas/zonas-agua.geojson'),
    'cap-sar': !tiene('sar/huella-observada.geojson'),
    'cap-gore': !tiene('gore/amenaza-inundacion.geojson'),
    'cap-doc': !tiene('documentadas/inundaciones-documentadas.geojson'),
    'cap-calles': !tiene('calles-anegadas.geojson'),
    'cap-dga': !tiene('zonas-dga.geojson'),
    'cap-estudio': !tiene('estudio-andalien.geojson') && !tiene('estudio-itata.geojson'),
    'cap-tsunami': !tiene('tsunami-shoa.geojson'),
    'cap-camp': !tiene('campamentos-inundacion.geojson')
      || estado.campamentos?.features.length === 0,
  };
  for (const [id, sin] of Object.entries(vacia)) $(`#${id}`).closest('.chip').hidden = sin;
  for (const g of document.querySelectorAll('.grupo-capas')) {
    g.hidden = ![...g.querySelectorAll('.chip')].some((c) => !c.hidden);
  }
  $('#nota-propuestas').hidden = vacia['cap-propuestas'];
  $('#nota-pesos-legales').hidden = vacia['cap-propuestas'] && vacia['cap-derivadas'];
}

async function inicio() {
  // Con una copia vieja de la página y el programa nuevo, Arranque no existe: no puede botar todo.
  if (typeof Arranque !== 'undefined' && !Arranque.sigue()) return;
  // Los controles se enlazan ANTES de esperar los datos.
  //
  // `cargarDatos` baja del orden de 3,7 MB de GeoJSON. En 3G eso es más de un
  // minuto en que tocar «Buscar» no hacía absolutamente nada y la pantalla no
  // decía nada: el sitio parecía roto justo para quien tiene peor conexión, que
  // es buena parte del público de esto. Ahora el botón responde desde el primer
  // instante, y si los datos aún no están, lo dice.
  enlazarInterfaz();
  // El service worker se registra antes de saber la región: quien duda y se va igual
  // queda con la página para cuando no haya señal.
  registrarServiceWorker();
  REGION = REGIONES[await Region.elegida];
  DATOS = `data/${Region.id}/`;
  document.title = `¿Se inunda donde vivo? ${REGION.nombre}`;
  $('#q').placeholder = `Ej: ${REGION.ejemplo}`;
  elEstado().textContent = 'Cargando los datos de la región…';
  try {
    await cargarDatos();
    elEstado().textContent = '';
  } catch (e) {
    elEstado().textContent = `No se pudieron cargar los datos: ${e.message}`;
    return;
  }
  esconderCapasQueNoHay();
  // Donde el plano en papel es de un plan que rige, pesa lo mismo que el del MINVU: apagado,
  // en Chillán el mapa mostraba menos zonas de riesgo de las que hay.
  $('#cap-derivadas').checked = Boolean(estado.laminas?.features.every((f) => f.properties.efecto_legal));
  // El mapa es secundario: lo que importa es la respuesta. Si el dispositivo no
  // soporta WebGL —gama baja, que es justo el público objetivo— el sitio tiene
  // que seguir funcionando por buscador y por ubicación.
  try {
    iniciarMapa();
  } catch (e) {
    document.querySelector('.mapa-envoltorio').innerHTML =
      '<p class="nota">El mapa no se puede mostrar en este dispositivo, pero la ' +
      'consulta por dirección y por ubicación funciona igual.</p>';
  }
  iniciarZonas({ mapa: estado.mapa, limites: estado.limites,
                 localidades: estado.localidades, region: REGION });
  renderCifras();
  renderInventario();
  renderComunas();
  notaSar();
  ponerEjemplos();
  retomarPendiente();
}

/** Lugares para probar antes de escribir nada: se entiende más con una respuesta a la vista. */
const EJEMPLOS = {
  araucania: [['Angol, en una zona de riesgo', -72.70637, -37.80037], ['Temuco, una calle que se anega', -72.62614, -38.748505]],
  nuble: [['Chillán Viejo, junto al río Chillán', -72.15831, -36.62895], ['Quillón, donde un plan propuesto marca riesgo', -72.4189, -36.7538]],
  biobio: [['Lota Bajo, en la costa', -73.159, -37.093], ['Centro de Concepción', -73.0498, -36.827]],
};
function ponerEjemplos() {
  const el = $('#ejemplos');
  el.innerHTML = `<p>¿Quieres ver cómo funciona? Prueba con un lugar:</p><div class="acciones">${
    EJEMPLOS[Region.id].map(([t], i) => `<button type="button" class="secundario" data-i="${i}">${esc(t)}</button>`).join('')}</div>`;
  el.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (b) consultar(...EJEMPLOS[Region.id][b.dataset.i].slice(1), `Ejemplo: ${b.textContent}`);
  });
  el.hidden = false;
}

inicio();
