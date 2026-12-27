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

const RADIOS = { cercano: 300, medio: 500, contexto: 1500 };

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
  try { return await cargarJSON(DATOS + archivo); } catch { return null; }
}

async function cargarDatos() {
  const [puntos, comunas] = await Promise.all([
    cargarJSON(`${DATOS}puntos-criticos-inundacion.geojson`),
    cargarJSON(`${DATOS}indice-comunas.json`),
  ]);
  // Todo lo demás es opcional: si una capa falta, el sitio funciona igual y lo dice.
  // `estado.puntos` se fija al final: es la señal de que ya se puede consultar, y
  // responder con las capas a medio cargar diría «no cae» de algo que no se miró.
  const [jrc, limites, localidades, gore, pesos, areasRiesgo, planos, laminas, estadoComunas,
    expuesta, inventario, campamentos, documentadas, sar, sarCobertura, sarIndice] = await Promise.all([
    opcional('jrc/rp100.geojson'),
    opcional('territorio/comunas.geojson'),
    opcional('territorio/localidades.json'),
    opcional('gore/amenaza-inundacion.geojson'),
    // Pesos medidos contra inundaciones documentadas (ver modeloValidado()). Sin
    // el archivo ninguna capa de modelo sube el nivel: es la opción conservadora.
    opcional('pesos-capas.json'),
    opcional('areas-riesgo-inundacion.geojson'),
    // Sólo el índice de planos: las imágenes pesan ~900 KB cada una y se cargan
    // cuando hacen falta (ver `mostrarPlano`).
    opcional('planos/indice.json'),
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
  ]);
  Object.assign(estado, { jrc, limites, gore, pesos, areasRiesgo, laminas, expuesta, inventario,
    campamentos, documentadas, sar, sarCobertura, sarIndice, comunas,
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
  return Number.isFinite(i) && i > 0 ? i : BORDE_MINIMO_M;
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

// Zoom mínimo para cargar la imagen de un plano. Por debajo de esto la hoja
// mide menos de 50 px en pantalla —a zoom regional son 9x7 px, invisibles— y
// cargar 23 imágenes de ~870 KB para no mostrar nada es lo peor de los dos
// mundos: el usuario cree que el control no funciona mientras baja 19 MB.
/** Las nueve casillas que encienden capas del mapa. Vive acá arriba porque la
 *  usan dos cosas: el botón «todas / ninguna» y la sincronización que corre
 *  cuando el mapa termina de agregar capas. */
const CASILLAS_CAPAS = ['cap-areas', 'cap-derivadas', 'cap-planos', 'cap-sar',
                        'cap-gore', 'cap-jrc', 'cap-puntos', 'cap-camp', 'cap-doc'];

const ZOOM_MIN_PLANO = 11;
const MAX_PLANOS_SIMULTANEOS = 6;

/** Rectángulos con la extensión de cada plano. Son 23 polígonos: se pueden
 *  mostrar a cualquier zoom y sirven para que se VEA dónde hay plano
 *  disponible, en vez de dejar al usuario adivinando. */
function huellasGeoJSON() {
  return {
    type: 'FeatureCollection',
    features: (estado.planos || []).map((p, i) => {
      const [w, s, e, n] = p.bounds_wgs84;
      return {
        type: 'Feature',
        geometry: { type: 'Polygon', coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] },
        properties: { i, titulo: p.titulo, rmse: p.rmse_loo_m, archivo: p.archivo },
      };
    }),
  };
}

/** Agrega la imagen del plano al mapa. Se carga acá y no al inicio: cada plano
 *  pesa cerca de 1 MB y cargarlos todos volvería inusable el sitio en 3G. */
function mostrarPlano(p) {
  const m = estado.mapa;
  if (!m) return false;
  // Sin guarda `isStyleLoaded()`: en MapLibre 4.7.1 da falso mientras carga
  // cualquier tesela, y si el `moveend` llegaba en ese momento el plano no se
  // agregaba ni se reintentaba (falla intermitente del e2e «plano sobre el
  // mapa [móvil]», 15-nov). Se intenta; si el estilo todavía no acepta capas,
  // se reintenta una vez cuando el mapa queda quieto.
  try {
    return agregarPlano(m, p);
  } catch {
    m.once('idle', () => { try { agregarPlano(m, p); } catch { /* sin estilo: nada que hacer */ } });
    return true;
  }
}

function agregarPlano(m, p) {
  const id = `plano-${p.archivo.replace(/[^\w]/g, '')}`;
  if (m.getLayer(id)) {
    m.setLayoutProperty(id, 'visibility', 'visible');
    return true;
  }
  const [w, s, e, n] = p.bounds_wgs84;
  m.addSource(id, {
    type: 'image',
    // encodeURIComponent por si algún nombre trae caracteres no-ASCII. Los
    // archivos se publican ya normalizados a ASCII (script 10), pero un 404 acá
    // no da error visible: la capa simplemente se ve vacía, que es el peor modo
    // de fallar. Cinturón y tirantes.
    url: `${DATOS}planos/${encodeURIComponent(p.archivo)}`,
    coordinates: [[w, n], [e, n], [e, s], [w, s]],
  });
  // Debajo de los puntos críticos y de las áreas de riesgo: el plano es el
  // fondo documental, no debe tapar las capas de datos.
  const primera = ['ar-fill', 'pc-circ'].find((c) => m.getLayer(c));
  m.addLayer({ id, type: 'raster', source: id,
               paint: { 'raster-opacity': 0.9, 'raster-fade-duration': 200 } }, primera);
  return true;
}

function ocultarPlanos() {
  const m = estado.mapa;
  if (!m) return;
  // Se LIBERAN, no se ocultan. Cada plano es una textura de ~870 KB en memoria
  // de video, y `MAX_PLANOS_SIMULTANEOS` limita cuántos se ven a la vez, no
  // cuántos quedan cargados: al panear la región se llegaban a acumular las 20.
  // El público objetivo son celulares de gama baja, donde eso es la diferencia
  // entre un mapa que anda y una pestaña que el sistema mata.
  //
  // ⚠️ NO se pone `isStyleLoaded()` como guardián.
  //
  // Apagar la capa ocurre justo después de cargar una imagen, que es cuando el
  // estilo está ocupado y `isStyleLoaded()` devuelve false. Con esa guarda la
  // limpieza se saltaba ENTERA y en silencio: no había error, sólo texturas que
  // quedaban vivas para siempre. `getLayer`/`removeLayer` funcionan igual
  // mientras el estilo exista; si todavía no existe, se reintenta al quedar
  // quieto el mapa.
  let listo = true;
  for (const p of estado.planos || []) {
    const id = `plano-${p.archivo.replace(/[^\w]/g, '')}`;
    try {
      if (m.getLayer(id)) m.removeLayer(id);
      if (m.getSource(id)) m.removeSource(id);
    } catch { listo = false; }
  }
  if (!listo) m.once('idle', ocultarPlanos);
}

function planosEnVista() {
  const m = estado.mapa;
  if (!m) return [];
  const b = m.getBounds();
  return (estado.planos || []).filter((p) => {
    const [w, s, e, n] = p.bounds_wgs84;
    return e >= b.getWest() && w <= b.getEast() && n >= b.getSouth() && s <= b.getNorth();
  });
}

/** Carga los planos de la vista, con guardas de zoom y de cantidad. */
function actualizarPlanos(avisar = false) {
  const m = estado.mapa;
  const casilla = $('#cap-planos');
  if (!m || !casilla || !casilla.checked || !m.isStyleLoaded()) return;

  if (m.getZoom() < ZOOM_MIN_PLANO) {
    ocultarPlanos();
    if (avisar) {
      elEstado().textContent =
        'Los recuadros marcan dónde hay plano. Acerca el mapa a uno (o tócalo) ' +
        'para verlo: a esta escala la hoja mide unos pocos píxeles.';
    }
    return;
  }
  const enVista = planosEnVista();
  if (!enVista.length) {
    if (avisar) {
      elEstado().textContent = 'No hay planos de plan regulador en esta zona.';
    }
    return;
  }
  const cargar = enVista.slice(0, MAX_PLANOS_SIMULTANEOS);
  cargar.forEach(mostrarPlano);
  elEstado().textContent = enVista.length > cargar.length
    ? `Mostrando ${cargar.length} de ${enVista.length} planos; acerca más para el resto.`
    : '';
}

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

function evaluar(lon, lat) {
  const cerca = [];
  for (const f of estado.puntos.features) {
    const [flon, flat] = f.geometry.coordinates;
    const d = distancia(lat, lon, flat, flon);
    if (d <= RADIOS.contexto) cerca.push({ f, d });
  }
  cerca.sort((a, b) => a.d - b.d);

  const en = (r) => cerca.filter((c) => c.d <= r);
  const graves = en(RADIOS.cercano)
    .filter((c) => ['Muy Alto', 'Alto'].includes(c.f.properties.nivel));

  // Capa A: áreas de riesgo del plan regulador. Es la única con efecto legal,
  // así que si el punto cae dentro de una, manda sobre el resto.
  const areas = poligonosQueContienen(lon, lat, estado.areasRiesgo);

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
  const gore = poligonosQueContienen(lon, lat, estado.gore);
  const enMancha = dentroDeMancha(lon, lat, estado.jrc);

  // Si no cae dentro de nada, ¿cae en la franja donde el dato ya no distingue?
  const precision = estado.precisionPos || 0;
  let borde = null;
  if (!sar.length && !areas.length && !laminas.length) {
    for (const [capa, fc] of [['normativa', estado.areasRiesgo],
                              ['derivada', estado.laminas],
                              ['observada', estado.sar]]) {
      if (!fc) continue;
      const tope = BORDE_MINIMO_M * 2 + precision;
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
  } else if (areas.length >= 1) {
    nivel = 'alto';
    decide = 'normativa';
    // El fenómeno se nombra acá, no sólo en la pestaña de detalle. Que el río
    // se salga y que el colector no dé abasto son cosas distintas —otra física,
    // otra mitigación y otro servicio a quién reclamarle—, el sitio lo argumenta
    // en todas partes, y el titular seguía llamando «inundación» a los seis
    // polígonos de anegamiento, napa y marejada.
    titulo = `Estás en un área de riesgo por ${fenomenosDe(areas)} del plan regulador`;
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
      ? `Estás en un área de riesgo por ${fenomenoDe(laminas)} del ${instrumentoDe(laminas)}`
      : altas.length
        ? 'Estás dentro de la zona que el estudio de riesgo de tu comuna marcó como inundable'
        : 'Estás en una zona que el estudio de riesgo de tu comuna marcó con peligro medio';
  } else if (graves.length >= 1 || en(RADIOS.cercano).length >= 3) {
    // Los registros graves van ANTES que la banda de borde. Al revés, estar a
    // pocos metros de un polígono BAJABA el nivel: el mismo punto daba «medio»
    // a 0 m del borde y «alto» a 60 m (auditoría 15-nov-2026, F-105). La banda
    // existe para no afirmar de más, no para quitarle peso a lo registrado; si
    // también hay borde, porQue() lo dice igual.
    nivel = 'alto';
    decide = 'registros';
    titulo = 'Tu sector tiene registro de inundaciones';
  } else if (borde) {
    // Ni dentro ni fuera: en la franja donde el borde del dato y la precisión
    // de tu ubicación se superponen. Decir «no» acá sería afirmar de más.
    nivel = 'medio';
    decide = 'borde';
    titulo = 'Estás justo en el borde de un área marcada como inundable';
  } else if (campamentos.length) {
    // El catastro del MINVU ubica este campamento en área de riesgo por
    // inundación, y la ficha lo decía; el titular, en cambio, podía decir «Sin
    // registros» (Temuco, La Ribera: auditoría 15-nov, F-108). No es norma ni
    // medición, así que no sube a alto: queda medio y se nombra.
    nivel = 'medio';
    decide = 'campamento';
    titulo = 'Estás en un campamento que el catastro del MINVU ubica en área de riesgo por inundación';
  } else if (en(RADIOS.medio).length >= 1) {
    nivel = 'medio';
    decide = 'registros';
    titulo = 'Hay registros de inundación cerca';
  } else if ((validado = modeloValidado(gore, enMancha))) {
    // Un modelo cuyo acierto contra inundaciones reales está medido (ver
    // modeloValidado). Va después de los registros a menos de 500 m porque esa
    // capa tiene mayor lift medido (2,26), y antes de los registros lejanos.
    nivel = 'medio';
    decide = 'modelo_validado';
    titulo = 'Un modelo que acertó en inundaciones pasadas marca este punto';
  } else if (cerca.length >= 1) {
    nivel = 'bajo';
    decide = 'lejanos';
    titulo = 'Registros de inundación a cierta distancia';
  } else if (gore.length || enMancha) {
    // No hay registro NI norma, pero un modelo sí dice algo de este punto.
    // «Sin registros en las fuentes consultadas» era falso acá: el modelo
    // regional es una fuente consultada, se muestra en la misma ficha, y a
    // veces clasifica el punto como amenaza máxima. Las capas no se fusionan
    // (REGLAS §1.3), así que el modelo no levanta el nivel — pero el titular
    // deja de negar lo que la ficha de más abajo afirma.
    nivel = 'sindato';
    decide = 'modelo';
    titulo = 'Sin registros observados ni norma, pero un modelo sí marca este punto';
  } else {
    nivel = 'sindato';
    decide = 'nada';
    titulo = 'Sin registros en las fuentes consultadas';
  }

  return { nivel, titulo, decide, validado, precision: estado.precisionPos || null, cerca, areas, sar, coberturaSar, laminas, borde,
           enCoberturaSar: coberturaSar.length > 0,
           planos: planosQueCubren(lon, lat),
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

const ETIQUETA_CAPA = { A_normativo: 'NORMATIVO', A_derivado: 'DERIVADO' };

function bloqueExpuesta(c) {
  const filas = expuestaDeComuna(c.comuna);
  if (!filas.length) return '';
  const n = (x) => x.toLocaleString('es-CL');
  const items = filas.map(({ capa, v }) => {
    const p = v.personas;
    const partes = [`<strong>${cifraCentral(p.reparto)}</strong> personas; entre
      ${n(p.dentro)} y ${n(p.cualquier)} según cómo se cuente.`];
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
function bloqueComuna(c) {
  if (!c) return '';
  const n = (v) => (v === null || v === undefined)
    ? '<span class="incert">sin dato</span>' : v.toLocaleString('es-CL');
  const tiene = [];
  if (c.poligonos_area_riesgo) {
    tiene.push(`${c.poligonos_area_riesgo} polígono(s) de área de riesgo en el
                vectorial público del MINVU`);
  }
  if (c.laminas_localizadas) {
    tiene.push(`${c.laminas_localizadas} lámina(s) de cartografía localizadas
                dentro de ${c.documentos} documento(s) públicos`);
  }
  if (c.planos_georreferenciados) {
    const est = Object.entries(c.planos_por_estado || {})
      .map(([k, v]) => `${v} ${k.toLowerCase()}`).join(', ');
    tiene.push(`${c.planos_georreferenciados} plano(s) ubicados sobre el mapa
                (${esc(est)})`);
  }
  if (c.poligonos_vectorizados_por_nosotros) {
    tiene.push(`${c.poligonos_vectorizados_por_nosotros} polígono(s) que
                convertimos nosotros desde una lámina impresa`);
  }

  return `<div class="evidencia bloque-comuna">
    <h3>Con qué cuenta ${esc(c.comuna)} <span class="etiqueta">INVENTARIO</span></h3>
    <p class="incert">Esto no dice si tu casa se inunda. Dice qué información
       existe para saberlo, y es lo que hace falta para exigir que la haya.</p>
    <ul class="cifras-comuna">
      <li><strong>${n(c.personas)}</strong> habitantes (Censo 2024)</li>
      <li><strong>${n(c.puntos_inundacion)}</strong> puntos donde el municipio
          reportó inundación, <strong>${n(c.puntos_cronicos)}</strong> de ellos
          repetidos en 3 o más temporadas</li>
    </ul>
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
  const l = [`${c.comuna.toUpperCase()} — ¿qué información hay sobre inundaciones?`, ''];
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
function porQue(res) {
  const base = porQueBase(res);
  // Lo que acompaña a la razón principal sin cambiar el nivel. Las capas no se
  // fusionan (REGLAS §1.3): el modelo no sube un registro lejano, pero tampoco
  // se calla. Con un registro a 900 m el resumen hablaba sólo de esa distancia
  // aunque el modelo regional marcara el punto como amenaza máxima (F-110).
  const extra = [];
  if (res.borde && res.decide === 'registros') extra.push(`Además, ${fraseBorde(res)}`);
  if ((res.gore.length || res.enMancha) &&
      ['registros', 'borde', 'lejanos', 'campamento'].includes(res.decide)) {
    extra.push(`Por otra parte, ${fraseModelo(res)}. Un modelo no es un
                registro: dice dónde podría llegar el agua, no dónde llegó.`);
  }
  return [base, ...extra].join(' ');
}

/** Qué borde es. «Un área marcada como inundable» a secas no dice si es norma,
 *  trazado nuestro o agua medida, y eso cambia cuánto pesa. */
const QUE_BORDE = {
  normativa: 'un área de riesgo del plan regulador',
  derivada: 'una zona que la cartografía de un documento oficial marca como inundable (trazado nuestro, desde la lámina impresa)',
  observada: 'una mancha donde el satélite midió agua',
};

function fraseBorde(res) {
  const i = incertidumbreBorde(res.borde.f);
  return `estás a ${metros(res.borde.d)} del borde de
          ${QUE_BORDE[res.borde.capa] || 'un área marcada como inundable'}. Ese
          borde tiene ±${num(i)} m de incertidumbre${
            res.precision ? ` y tu ubicación ±${Math.round(res.precision)} m` : ''},
          así que a esta distancia <strong>adentro y afuera no se distinguen</strong>.`;
}

function metros(d) {
  const n = Math.round(d);
  return `${n} ${n === 1 ? 'metro' : 'metros'}`;
}

function claseGore(c) {
  return { MAXIMA: 'máxima', MEDIA: 'media' }[c] || String(c || '').toLowerCase();
}

function fraseModelo(res) {
  return res.gore.length
    ? `el modelo regional de 2016 clasifica este punto como amenaza
       <strong>${esc(claseGore(res.gore[0].properties.clase))}</strong>`
    : `este punto cae dentro de la mancha que un modelo global calcula para una
       crecida de 100 años`;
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
              por ${esc(fenomenosDe(res.areas))}</strong>.
              ${res.areas[0].properties.estado_plan
                ? `Ese plan está ${esc(res.areas[0].properties.estado_plan)}: pregunta en la
                   Dirección de Obras si ya rige.`
                : 'Es la única fuente con efecto legal.'}`;
    }
    case 'derivada': {
      const p = (res.laminas.find(laminaAlta) || res.laminas[0]).properties;
      const norma = res.laminas.some((f) => f.properties.efecto_legal);
      return `${norma
        ? `El plano del ${esc(instrumentoDe(res.laminas))}${esIntercomunal(res.laminas) ? '' : ' de tu comuna'} marca esta zona como
           <strong>área de riesgo por ${esc(fenomenoDe(res.laminas))}</strong>`
        : `El estudio de riesgo de tu comuna (${esc(p.anio)}) marcó esta zona como
           <strong>${esc(String(p.clase).toLowerCase())}</strong>`}.
        Ese plano está publicado sólo como imagen: la mancha la dibujamos nosotros desde
        la lámina impresa, con ±${esc(num(incertidumbreBorde(res.laminas[0])))} m
        de incertidumbre en el borde.`;
    }
    case 'borde': {
      const t = fraseBorde(res);
      return t.charAt(0).toUpperCase() + t.slice(1);
    }
    case 'registros': {
      const cercanos = res.cerca.filter((c) => c.d <= RADIOS.medio);
      const cronicos = cercanos.filter((c) => c.f.properties.cronico).length;
      return `Hay ${cercanos.length} punto${cercanos.length > 1 ? 's' : ''} donde el
              municipio reportó inundación a menos de 500 metros` +
             (cronicos ? `, y ${cronicos} se ${cronicos > 1 ? 'repiten' : 'repite'}
              temporada tras temporada.` : '.');
    }
    case 'campamento': {
      const c = res.campamentos[0].properties;
      return `El catastro de campamentos del MINVU (${esc(c.anio)}) ubica el
              campamento <strong>${esc(c.nombre)}</strong> dentro de un área de
              riesgo por inundación. Es un catastro, no una norma ni una medición
              del agua.`;
    }
    case 'lejanos':
      return `El registro más cercano de inundación está a
              ${Math.round(res.cerca[0].d)} metros.`;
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
      return `Ninguna de las fuentes consultadas registra inundación en este punto.`;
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
  const certificado = `Pide en ${dom} el <strong>Certificado de Informaciones Previas</strong> del predio`;
  if (norma) {
    return [`${certificado}: debe decir si está en área de riesgo.`,
      `Área de riesgo no es prohibición, pero para construir el permiso exige un
       <strong>estudio fundado</strong> de un especialista. Pregunta si existe antes de
       firmar o de gastar.`];
  }
  const l = [`${certificado}. Si no menciona inundación, <strong>no significa que no se
      inunde</strong>: sólo informa lo que el plan regulador estudió.`,
    `Antes de comprar o arrendar, pregunta a los vecinos si se ha inundado, y al dueño
     <strong>por escrito</strong>: la respuesta queda.`];
  if (c && c.le_falta.length && ['sindato', 'bajo'].includes(res.nivel)) {
    l.push(`En ${esc(c.comuna)} falta información pública. En el detalle hay una solicitud
            lista para pedírsela a la autoridad.`);
  }
  return l;
}

/** Respuesta corta: veredicto, una razón, y el camino a la evidencia. */
function resumen(res, etiqueta, c) {
  const cont = $('#respuesta');
  let html = `
    <div class="veredicto v-${res.nivel}">
      <span class="icono" aria-hidden="true">${ICONO[res.nivel]}</span>
      <h2>${esc(res.titulo)}</h2>
    </div>
    <p class="direccion">📍 ${esc(etiqueta)}</p>
    <p class="por-que">${porQue(res)}</p>`;

  // «Sin registros» es el veredicto que más fácil se lee al revés. La aclaración
  // va pegada al titular, no enterrada — y viaja también en el texto que se
  // comparte por WhatsApp.
  if (res.nivel === 'sindato') {
    html += `<p class="aviso-fuerte">Que no haya registro <strong>no significa que
             acá no se inunde</strong>. Significa que nadie lo ha levantado. En
             comunas con poca capacidad técnica municipal es lo esperable.</p>`;
  }
  html += `<div class="pasos"><h3>Qué puedes hacer ahora</h3>
    <ul><li>${pasos(res, c).join('</li><li>')}</li></ul>
    <p><a href="que-hacer.html#durante">Si el agua ya está subiendo, parte por acá</a></p>
  </div>`;
  html += `<div class="acciones">
    <button type="button" id="btn-ver-detalle">Ver todo el detalle y las fuentes</button>
    <button type="button" class="secundario" id="btn-compartir-corto">Compartir</button>
  </div>`;
  cont.innerHTML = html;
  cont.classList.remove('oculto');
  $('#btn-ver-detalle').addEventListener('click', () => irAPestana('detalle'));
  $('#btn-compartir-corto').addEventListener('click', compartir);
  traerRespuesta();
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

const ICONO = { alto: '⚠️', medio: '⚡', bajo: 'ℹ️', sindato: '❔' };

/* Cómo se nombra cada fenómeno hídrico en pantalla. Sólo se muestra cuando NO
 * es fluvial: el visor es de inundación fluvial, así que lo que hay que
 * advertir es cuando un polígono declara otra cosa. */
/** El fenómeno en dos palabras, para el titular. La versión larga de abajo
 *  explica; ésta sólo tiene que evitar que un anegamiento se lea como desborde. */
const FENOMENO_CORTO = {
  anegamiento: 'anegamiento',
  napa_freatica: 'afloramiento de napa',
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

  let html = `
    <div class="veredicto v-${res.nivel}">
      <span class="icono" aria-hidden="true">${ICONO[res.nivel]}</span>
      <span>${esc(res.titulo)}</span>
    </div>
    <p class="direccion">📍 ${esc(etiqueta)}</p>
    <p class="por-que">${porQue(res)}</p>`;
  // La razón va también acá, no sólo en el resumen. Esta pestaña es la que se
  // copia y se imprime para la Dirección de Obras; con titular de borde traía
  // el titular y, debajo, «no cae dentro» sin distancia ni incertidumbre: quien
  // la leía se quedaba con la frase negativa (auditoría 15-nov-2026, F-100).

  /* --- Capa A: plan regulador. Va primera porque es la única con efecto legal --- */
  html += `<div class="evidencia">
    <h3>Plan Regulador Comunal <span class="etiqueta">A · NORMATIVO</span></h3>`;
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
      if (p.tipo_hidrico && p.tipo_hidrico !== 'fluvial') {
        html += ` <span class="sello sello-anteproyecto">${esc(
          FENOMENO[p.tipo_hidrico] || p.tipo_hidrico)}</span>`;
      }
      if (p.zona) html += ` <span class="incert">(zona ${esc(p.zona)})</span>`;
      if (p.otras_amenazas) {
        html += `<br><span class="incert">También figura por: ${esc(p.otras_amenazas)}.</span>`;
      }
      if (p.nota_fuente) html += `<br><span class="incert">Ojo: ${esc(p.nota_fuente)}</span>`;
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
    html += `</ul><p>Esto <strong>sí tiene efecto legal</strong>: condiciona permisos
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
             <p class="incert">Ojo con lo que esto significa: un área de riesgo
             <strong>no prohíbe construir, condiciona</strong>. La Ordenanza General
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
      ? `<p>Este punto no está en el vectorial que publica el MINVU. Sí está
         dentro de la cartografía de otro documento oficial, que aparece más
         abajo: el organismo todavía no la publica en formato consultable.</p>`
      : bordeA
        ? `<p>Este punto queda a <strong>${metros(bordeA.d)}</strong>
           del borde de ${QUE_BORDE[bordeA.capa]}. Ese borde tiene
           ±${esc(num(incertidumbreBorde(bordeA.f)))} m de incertidumbre${
             res.precision ? ` y tu ubicación ±${Math.round(res.precision)} m` : ''},
           así que a esta distancia <strong>adentro y afuera no se
           distinguen</strong>: no se puede afirmar que quede fuera.</p>`
        : `<p>Este punto no cae dentro de un área de riesgo por inundación
           declarada en el plan regulador.</p>`;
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
          <span class="etiqueta">A · DERIVADO</span></h3>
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
  html += `<div class="evidencia">
    <h3>Huella de inundación observada por satélite
        <span class="etiqueta">B · OBSERVADO</span></h3>`;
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
                 del agua abierta —lisa, devuelve la señal lejos de la antena y por eso
                 se ve negra.</li>`;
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
               <li><strong>Subestima en zona urbana densa</strong> —justo donde vive
                   más gente—: el rebote entre la pared y el suelo inundado mantiene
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

  /* --- El plano original, si lo tenemos georreferenciado --- */
  if (res.planos.length) {
    const p = res.planos[0];
    // El estado de tramitación va en el ENCABEZADO, no en la letra chica: es la
    // diferencia entre «esto rige tu terreno» y «esto es una propuesta», y quien
    // sólo lee el título tiene que enterarse igual.
    const anteproyecto = (p.estado_tramite || '').toLowerCase() === 'anteproyecto';
    html += `<div class="evidencia">
      <h3>El plano de tu comuna
        <span class="sello ${anteproyecto ? 'sello-anteproyecto' : 'sello-vigente'}"
              >${esc(p.estado_tramite || 'estado no declarado')}</span></h3>
      <p>Tenemos el plano del plan regulador que cubre este punto, ubicado sobre el
         mapa a partir de su propia grilla de coordenadas impresa.</p>
      <ul><li><strong>${esc(p.titulo)}</strong><br>
        <span class="incert">${p.puntos_control} puntos de control ·
        ajuste con ${p.rmse_loo_m} m de residuo · ${p.resolucion_m_px} m por píxel</span>
      </li></ul>
      <p class="${anteproyecto ? 'aviso-fuerte' : 'incert'}">
        ${esc(p.estado_tramite_nota || '')}</p>
      <button type="button" class="secundario" id="btn-plano">Ver el plano sobre el mapa</button>
      <p class="incert">Es el documento tal cual, sin retocar. Lo único que hicimos
         fue darle coordenadas.</p></div>`;
  }

  /* --- Capa D: registro municipal --- */
  html += `<div class="evidencia">
    <h3>Registro oficial de puntos críticos <span class="etiqueta">D · OPERACIONAL</span></h3>`;
  if (cercanos.length) {
    html += `<p>Hay <strong>${res.cerca.length}</strong> ${res.cerca.length === 1 ? 'punto crítico registrado' : 'puntos críticos registrados'}
             a menos de ${RADIOS.contexto} m. Los más cercanos:</p><ul>`;
    for (const { f, d } of cercanos) {
      const p = f.properties;
      html += `<li><strong>${Math.round(d)} m</strong> — ${esc(p.causa || 'sin causa declarada')}
        <span class="pill ${CLASE_NIVEL[p.nivel] || ''}">${esc(p.nivel || '?')}</span>
        ${p.sector ? `<br><span class="incert">${esc(p.sector)}</span>` : ''}
        ${p.cronico ? `<br><span class="incert">Registrado en ${p.temporadas_registrado} temporadas — problema crónico</span>` : ''}
        </li>`;
    }
    html += `</ul>`;
    if (cronicos.length) {
      html += `<p><strong>${cronicos.length}</strong> de estos puntos aparece en 3 o más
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

  /* --- Capa C: modelo global --- */
  html += `<div class="evidencia">
    <h3>Modelo global de inundación <span class="etiqueta">C · MODELADO</span></h3>`;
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
  // Segundo modelo, treinta veces más fino y de la propia región. Va en el mismo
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
    html += `<p class="incert">Resolución ~35 m, mucho más fina que el modelo
             global, pero sus clases <strong>no significan un período de retorno</strong>:
             «máxima» no equivale a ningún «cada tantos años». Más detalle espacial,
             menos interpretable. Se contrastó contra los puntos críticos de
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
      <h3>Viviendas en el área de riesgo <span class="etiqueta">D · OPERACIONAL</span></h3>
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
           la mancha, no su borde</strong> — quedar justo afuera no es una buena
           noticia. <a href="#como-leer">Cómo leer un mapa de inundación</a>.</p>`;

  html += `<div class="acciones">
    <button type="button" id="btn-compartir">Compartir esta ficha</button>
    <button type="button" class="secundario" id="btn-centrar">Ver en el mapa</button>
  </div>`;

  cont.innerHTML = html;
  cont.classList.remove('oculto');
  cont.focus();

  estado.ultimo = { res, etiqueta, lon, lat, comuna };
  $('#btn-compartir').addEventListener('click', compartir);
  $('#btn-centrar').addEventListener('click', () =>
    verEnMapa((m) => m.flyTo({ center: [lon, lat], zoom: 14 })));

  enlazarBloqueComuna(comuna);

  const btnPlano = $('#btn-plano');
  if (btnPlano) {
    btnPlano.addEventListener('click', () => {
      const p = res.planos[0];
      btnPlano.disabled = true;
      btnPlano.textContent = 'Cargando el plano…';
      const casilla = $('#cap-planos');
      if (casilla && !casilla.checked) {
        // Se dispara el evento, no sólo se marca la casilla: si no, las huellas
        // no se encienden y el estado del control queda mintiendo.
        casilla.checked = true;
        casilla.dispatchEvent(new Event('change'));
      }
      if (estado.mapa) {
        const [w, s, e, n] = p.bounds_wgs84;
        verEnMapa((m) => {
          m.fitBounds([[w, s], [e, n]], { padding: 30 });
          m.once('moveend', () => mostrarPlano(p));
        });
      }
      const ok = mostrarPlano(p);
      // «Cargado» sería una promesa sobre algo que todavía no ocurre:
      // mostrarPlano agrega la capa, la imagen se baja después. Si esa descarga
      // falla —sin señal, por ejemplo— el mapa avisa por su evento de error y
      // el texto se corrige solo (ver el manejador en crearMapa).
      btnPlano.textContent = ok ? 'Plano agregado al mapa'
                                : 'El mapa no está disponible en este dispositivo';
    });
  }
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
             `Por qué: ${razon}`, ''];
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
    l.push(`El satélite miró este punto${cuando} y no detectó agua.`);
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
  // La aclaración viaja en el texto compartido, no sólo en la pantalla: la
  // ficha se reenvía por WhatsApp y ahí «sin registros» queda solo, sin el
  // contexto que lo matiza.
  // El nivel vive en `estado.ultimo.res.nivel`, no en `estado.ultimo.nivel`:
  // leerlo mal hacía que esta advertencia —la más importante que tiene el
  // sitio— no viajara NUNCA en el texto que se reenvía, justo en el veredicto
  // donde más falta hace. En pantalla sí estaba, así que no se notaba.
  if (estado.ultimo && estado.ultimo.res && estado.ultimo.res.nivel === 'sindato') {
    l.push('', 'OJO: que no haya registro NO significa que acá no se inunde.',
           'Significa que nadie lo ha levantado.');
  }
  l.push('', 'Qué puedes hacer:');
  for (const t of pasos(res, estado.ultimo.comuna)) l.push(`• ${textoPlano(t)}`);
  l.push('', 'Esto NO es información oficial ni un pronóstico.',
         'En emergencia: SENAPRED y tu municipio.',
         `Mira tu propia casa en ${enlaceSitio()}`);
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
    elEstado().textContent = 'Ficha copiada. Ya puedes pegarla en WhatsApp.';
  } catch {
    elEstado().textContent = 'No se pudo copiar automáticamente.';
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
      items[+li.dataset.i].accion();
    });
  });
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
  if (!dentroDeRegion(lon, lat)) {
    renderFuera(etiqueta, lon, lat, precision);
    return;
  }
  const res = evaluar(lon, lat);
  render(res, etiqueta, lon, lat);
  ponerMarcador(lon, lat);
  estado.mapa && estado.mapa.flyTo({ center: [lon, lat], zoom: 14 });
}

/** Respuesta para un punto fuera del prototipo. No dice «sin riesgo»: dice que
 *  este sitio no tiene nada que decir sobre ese lugar, que es distinto. */
async function renderFuera(etiqueta, lon, lat, precision = null) {
  const cont = $('#respuesta');
  $('#detalle-ficha').innerHTML =
    `<p class="nota">El punto que elegiste queda fuera de ${esc(REGION.nombre)}, `
    + 'así que no hay evidencia que mostrar.</p>';
  cont.innerHTML = `
    <div class="veredicto v-fuera">
      <span class="icono" aria-hidden="true">🧭</span>
      <span>Fuera del alcance de este prototipo</span>
    </div>
    <p class="direccion">📍 ${esc(etiqueta)}</p>
    <div class="evidencia">
      <p>Ahora estás viendo <strong>sólo la Región ${esc(REGION.de)}</strong>,
         y el punto que elegiste queda afuera.<span id="fuera-extra"></span></p>
      <p class="incert"><strong>Eso no dice nada sobre el riesgo de ese lugar.</strong>
         No es que no se inunde: es que acá no hay dato para responder. El resto
         de Chile tampoco tiene un mapa nacional de inundaciones — esa es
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
      <span class="icono" aria-hidden="true">🧭</span>
      <h2>Este punto está en la Región ${esc(r.de)}</h2>
    </div>
    <p class="direccion">📍 ${esc(etiqueta)}</p>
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
  const q = $('#q').value.trim();
  if (!q) return;
  if (!Region.id) {
    const l = comoDireccion ? [] : lugares(q, true);
    if (l.length) l[0].accion();
    else elEstado().textContent = 'Primero elige la región, acá arriba. Con eso buscamos la dirección de inmediato.';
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
  const cont = $('#respuesta');
  estado.ultimo = null;
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <span class="icono" aria-hidden="true">🗺️</span><h2>${esc(titulo)}</h2>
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
  const cont = $('#respuesta');
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <span class="icono" aria-hidden="true">🗺️</span>
      <h2>Falta un paso: marca el lugar exacto</h2>
    </div>
    <p class="direccion">📍 ${esc(etiqueta)}</p>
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
  estado.marcador = new maplibregl.Marker({ color: '#4cc2e0' })
    .setLngLat([lon, lat]).addTo(estado.mapa);
}

/** Un tono por crecida, del mismo color de la capa: la más reciente, el de siempre. */
const TONOS_CRECIDA = ['#c9268f', '#f6a5d6', '#6d1048', '#8f7bff'];
const tonoCrecida = () => (crecidas().length < 2 ? TONOS_CRECIDA[0]
  : ['match', ['get', 'evento'],
    ...crecidas().flatMap((c, i) => [c.evento.nombre, TONOS_CRECIDA[i % TONOS_CRECIDA.length]]),
    TONOS_CRECIDA[0]]);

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

  // Que una imagen de plano no llegue tiene que verse. Sin esto, sin señal el
  // botón decía «Plano cargado sobre el mapa» mientras el mapa seguía vacío:
  // el peor modo de falla del proyecto, un resultado plausible y equivocado.
  m.on('error', (ev) => {
    const id = ev && ev.sourceId;
    if (!id || !String(id).startsWith('plano-')) return;
    const btn = $('#btn-plano');
    if (btn) btn.textContent = 'No se pudo cargar la imagen del plano';
    elEstado().textContent =
      'La imagen del plano no se pudo cargar. Si estás sin señal, sólo están '
      + 'los planos que ya habías abierto antes.';
  });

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
        paint: { 'fill-color': '#2f6fb0', 'fill-opacity': 0.35 },
      });
    }
    // Amenaza regional del GORE 2016: mismo tipo de evidencia que el JRC pero a
    // ~35 m en vez de ~1 km. Va justo encima porque es más fina, y en dos tonos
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
      // Sin popup a propósito: tocar la huella tiene que consultar el punto, que
      // es lo que responde "el agua llegó hasta acá el tal día" con toda la ficha
      // detrás. Un globo con menos información sería un peor destino del clic.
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
    if (estado.areasRiesgo) {
      m.addSource('ar', { type: 'geojson', data: estado.areasRiesgo });
      m.addLayer({
        id: 'ar-fill', type: 'fill', source: 'ar',
        paint: { 'fill-color': '#b4453f', 'fill-opacity': 0.32 },
      });
      m.addLayer({
        id: 'ar-line', type: 'line', source: 'ar',
        paint: { 'line-color': '#e5484d', 'line-width': 1.2 },
      });
      m.on('click', 'ar-fill', (e) => {
        const p = e.features[0].properties;
        new maplibregl.Popup({ maxWidth: '300px' }).setLngLat(e.lngLat).setHTML(
          `<strong>${esc(p.clasificacion || 'Área de riesgo')}</strong><br>` +
          `<span style="font-size:.85em">Plan Regulador de ${esc(p.comuna || '')}` +
          (p.zona ? ` · zona ${esc(p.zona)}` : '') + `</span>` +
          (p.usos_prohibidos
            ? `<br><span style="font-size:.8em">Prohibido: ${esc(p.usos_prohibidos)}</span>`
            : '') +
          `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
          `${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}` +
          `</span>`).addTo(m);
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
      m.on('click', 'camp-fill', (e) => {
        const p = e.features[0].properties;
        new maplibregl.Popup({ maxWidth: '290px' }).setLngLat(e.lngLat).setHTML(
          `<strong>${esc(p.nombre)}</strong><br>` +
          `<span style="font-size:.85em">${p.hogares} hogares · ${esc(p.comuna)}<br>` +
          `Área de riesgo: ${esc(p.tipo_riesgo || '')}</span>` +
          `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
          `${esc(p.fuente)}<br>Catastro: ${esc(p.anio)}</span>`).addTo(m);
      });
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
        paint: { 'fill-color': '#1f8a70', 'fill-opacity': 0.16 },
      });
      m.addLayer({
        id: 'doc-line', type: 'line', source: 'doc',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#1f8a70', 'line-width': 1.6 },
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
        paint: { 'circle-radius': 5, 'circle-color': '#1f8a70',
                 'circle-stroke-width': 1.5, 'circle-stroke-color': '#ffffff' },
      });
      for (const capa of ['doc-fill', 'doc-punto']) {
        m.on('click', capa, (e) => {
          // Los círculos se traslapan (en Angol hay cinco villas en 2 km): se
          // listan todos los eventos bajo el toque, no sólo el de encima. Un
          // solo globo aunque el toque caiga en el círculo y en su punto.
          if (capa === 'doc-fill' && m.queryRenderedFeatures(e.point,
            { layers: ['doc-punto'] }).length) return;
          // El área de riesgo o el campamento de abajo abren su globo en el
          // mismo toque (sus manejadores se registraron antes) y quedaban dos
          // globos encimados e ilegibles. Con la capa E encendida y un círculo
          // bajo el dedo, el globo que queda es el de la fuente documentada.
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
    m.addSource('pc', { type: 'geojson', data: estado.puntos });
    m.addLayer({
      id: 'pc-circ', type: 'circle', source: 'pc',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 6, 2.5, 12, 6, 16, 10],
        'circle-color': [
          'match', ['get', 'nivel'],
          'Muy Alto', '#e5484d', 'Alto', '#f07f2b',
          'Medio', '#e8c33c', 'Bajo', '#6bbf59',
          '#8899a0',
        ],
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
          `<strong>${esc(p.sector || 'Punto crítico')}</strong><br>` +
          `${esc(p.causa || '')}<br>Riesgo: <strong>${esc(p.nivel || '?')}</strong><br>` +
          `<span style="font-size:.8em">${esc(p.comuna || '')} · ` +
          `responsable: ${esc(p.responsable || 'no declarado')}</span>` +
          `<hr style="margin:.4em 0"><span style="font-size:.75em">` +
          `${esc(p.fuente || 'fuente no declarada')}<br>` +
          `Temporada: ${esc(p.anio || 'no declarada')}</span>`)
        .addTo(m);
    });
    m.on('mouseenter', 'pc-circ', () => { m.getCanvas().style.cursor = 'pointer'; });
    m.on('mouseleave', 'pc-circ', () => { m.getCanvas().style.cursor = ''; });

    // Huellas de los planos: rectángulos con la extensión de cada hoja.
    if ((estado.planos || []).length) {
      m.addSource('huellas', { type: 'geojson', data: huellasGeoJSON() });
      m.addLayer({
        id: 'huellas-fill', type: 'fill', source: 'huellas',
        layout: { visibility: 'none' },
        paint: { 'fill-color': '#4cc2e0', 'fill-opacity': 0.12 },
      });
      m.addLayer({
        id: 'huellas-line', type: 'line', source: 'huellas',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#4cc2e0', 'line-width': 2, 'line-dasharray': [2, 1] },
      });
      m.on('click', 'huellas-fill', (e) => {
        const i = e.features[0].properties.i;
        const p = estado.planos[i];
        if (!p) return;
        const [w, s, ee, n] = p.bounds_wgs84;
        m.fitBounds([[w, s], [ee, n]], { padding: 25 });
        m.once('moveend', () => { mostrarPlano(p); elEstado().textContent = ''; });
      });
      m.on('mouseenter', 'huellas-fill', () => { m.getCanvas().style.cursor = 'zoom-in'; });
      m.on('mouseleave', 'huellas-fill', () => { m.getCanvas().style.cursor = ''; });
    }

    // Al mover o hacer zoom se recalcula qué planos corresponde cargar.
    m.on('moveend', () => actualizarPlanos(false));

    // Tocar el mapa consulta ese punto: alternativa al buscador cuando la
    // dirección no existe en OSM, que en zonas rurales es lo habitual.
    m.on('click', (e) => {
      // Las capas que abren su propio popup no disparan además la consulta
      // completa: un toque daba dos respuestas a la vez, el popup y la ficha,
      // y la segunda tapaba a la primera. Faltaban las áreas de riesgo y los
      // campamentos, que sí tienen popup desde antes.
      const capas = ['pc-circ', 'huellas-fill', 'ar-fill', 'camp-fill',
                     'doc-fill', 'doc-punto']
        .filter((c) => m.getLayer(c));
      if (m.queryRenderedFeatures(e.point, { layers: capas }).length) return;
      consultar(e.lngLat.lng, e.lngLat.lat,
        `Punto seleccionado (${e.lngLat.lat.toFixed(4)}, ${e.lngLat.lng.toFixed(4)})`);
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
      elEstado().textContent = 'Las láminas vectorizadas no están en esta '
        + 'instalación: corre el script 19 para publicarlas.';
    }
  });
  alternar('#cap-puntos', 'pc-circ');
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
      m.once('idle', () => { pintar(); elEstado().textContent = ''; });
      return;
    }
    elEstado().textContent = pintar()
      ? '' : 'La huella observada no se pudo dibujar en este dispositivo.';
  });
  $('#cap-camp').addEventListener('change', (e) => {
    for (const capa of ['camp-fill', 'camp-line']) {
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
      elEstado().textContent = 'Las inundaciones documentadas no están en esta '
        + 'instalación: corre el script 23 para publicarlas.';
    }
  });
  $('#cap-planos').addEventListener('change', (e) => {
    const ver = e.target.checked ? 'visible' : 'none';
    for (const capa of ['huellas-fill', 'huellas-line']) {
      if (m.getLayer(capa)) m.setLayoutProperty(capa, 'visibility', ver);
    }
    if (!e.target.checked) {
      ocultarPlanos();
      elEstado().textContent = '';
      return;
    }
    if (!m.isStyleLoaded()) {
      // Pedirle al usuario que reintente es trasladarle un problema nuestro:
      // se espera al estilo y se continúa solo.
      elEstado().textContent = 'Preparando el mapa…';
      m.once('idle', () => {
        for (const capa of ['huellas-fill', 'huellas-line']) {
          if (m.getLayer(capa)) m.setLayoutProperty(capa, 'visibility', 'visible');
        }
        actualizarPlanos(true);
      });
      return;
    }
    actualizarPlanos(true);
  });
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
    const t = f.properties.tipo_hidrico || 'sin fenómeno declarado';
    porFenomeno[t] = (porFenomeno[t] || 0) + 1;
  }
  const camp = estado.campamentos?.features || [];
  const hogares = camp.reduce((a, f) => a + (f.properties.hogares || 0), 0);
  const datos = [
    { n: estado.puntos.features.length,
      t: 'puntos críticos de inundación registrados por SENAPRED' },
    { n: cronicos, t: 'de ellos son crónicos: se repiten temporada tras temporada' },
    { n: estado.areasRiesgo?.features.length || 0,
      t: `áreas de riesgo de planes reguladores publicadas por el MINVU, en ${comunasConArea} comunas`
        + (comunasConArea ? `: ${desgloseFenomeno(porFenomeno)}` : '') },
  ];
  if (estado.planos.length) {
    datos.push({ n: estado.planos.length, t: 'planos de plan regulador ubicados sobre el mapa' });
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
  const pl = inv.planos;
  if (pl.planos) {
    const est = Object.entries(pl.por_estado).map(([k, v]) => `${n(v)} ${esc(k.toLowerCase())}`);
    const todosAnte = Object.keys(pl.por_estado).length === 1 && pl.por_estado.Anteproyecto;
    filas.push(`<li><strong>Planos de plan regulador ubicados sobre el mapa:</strong>
      ${n(pl.planos)} planos de ${n(pl.comunas)} comunas${todosAnte
        ? '. Todos son anteproyectos: todavía no rigen sobre nadie.'
        : `: ${listaEnEspanol(est)}.`}</li>`);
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
    pl.planos ? `${comunas(pl.comunas)} con anteproyectos ubicados en el mapa` : null,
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
function renderComuna(c, feats) {
  const inv = estadoDeComuna(c.comuna);
  const nombre = inv ? inv.comuna : c.comuna;
  const n = feats.length;
  const cronicos = feats.filter((f) => f.properties.cronico).length;
  if (estado.marcador) { estado.marcador.remove(); estado.marcador = null; }
  estado.precisionPos = null;
  estado.ultimo = null;   // no hay ficha de un punto que compartir

  const cont = $('#respuesta');
  cont.innerHTML = `
    <div class="veredicto v-comuna">
      <span class="icono" aria-hidden="true">🗺️</span>
      <h2>${esc(nombre)}: ${n ? `${n} ${n === 1 ? 'punto' : 'puntos'} donde el
          municipio reportó inundación` : 'sin puntos de desborde de ríos o esteros reportados'}</h2>
    </div>
    <p class="por-que">${cronicos
      ? `${cronicos} ${cronicos === 1 ? 'se repite' : 'se repiten'} en 3 o más
         temporadas del Programa Invierno. `
      : ''}${estado.mapa && n ? 'Están marcados en el mapa.' : ''}</p>
    <p class="aviso-fuerte">Elegiste una comuna, no un lugar: esto no dice si tu
       casa se inunda. Para eso escribe tu dirección, toca el mapa o usa tu
       ubicación. Donde no hay registro <strong>no significa que no se
       inunde</strong>: significa que nadie lo ha levantado.</p>
    <div class="acciones">
      <button type="button" id="btn-ver-detalle">Qué información hay para ${esc(nombre)}</button>
    </div>`;
  cont.classList.remove('oculto');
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

  // El botón «Buscar» no tenía manejador desde el 25-ago-2026: sólo respondía
  // Enter. Quien toca un botón que no hace nada concluye que el sitio no
  // funciona, y en un celular Enter no es obvio.
  const btnBuscar = $('#btn-buscar');
  if (btnBuscar) btnBuscar.addEventListener('click', () => { cerrarSugerencias(); buscar(); });

  // Encender / apagar todo. Con las capas agrupadas por familia, comparar «lo
  // que dice la norma» contra «lo que se midió» es el gesto más útil del visor,
  // y a mano son siete toques.
  const todas = (encender) => {
    for (const id of CASILLAS_CAPAS) {
      const el = $(`#${id}`);
      if (!el || el.checked === encender || el.closest('.chip').hidden) continue;
      el.checked = encender;
      el.dispatchEvent(new Event('change'));   // reusa la lógica de cada capa
    }
  };
  $('#btn-capas-todas').addEventListener('click', () => todas(true));
  $('#btn-capas-ninguna').addEventListener('click', () => todas(false));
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
      if (SUG.activo >= 0 && SUG.items[SUG.activo]) SUG.items[SUG.activo].accion();
      else { cerrarSugerencias(); buscar(); }
    }
  });

}


/** Una casilla de algo que la región no tiene no se ofrece: encenderla no haría nada
 *  y se leería como visor roto. Si la capa existe y no bajó, la casilla queda y avisa. */
function esconderCapasQueNoHay() {
  const vacia = {
    'cap-derivadas': !tiene('laminas/vectorizadas.geojson'),
    'cap-planos': !tiene('planos/indice.json'),
    'cap-sar': !tiene('sar/huella-observada.geojson'),
    'cap-gore': !tiene('gore/amenaza-inundacion.geojson'),
    'cap-doc': !tiene('documentadas/inundaciones-documentadas.geojson'),
    'cap-camp': !tiene('campamentos-inundacion.geojson')
      || estado.campamentos?.features.length === 0,
  };
  for (const [id, sin] of Object.entries(vacia)) $(`#${id}`).closest('.chip').hidden = sin;
  for (const g of document.querySelectorAll('.grupo-capas')) {
    g.hidden = ![...g.querySelectorAll('.chip')].some((c) => !c.hidden);
  }
  $('#nota-planos').hidden = vacia['cap-planos'];
  $('#nota-pesos-legales').hidden = vacia['cap-planos'] && vacia['cap-derivadas'];
}

async function inicio() {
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
  retomarPendiente();
}

inicio();
