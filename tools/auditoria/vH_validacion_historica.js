/* vH_validacion_historica.js : ¿acierta el visor en lugares que SÍ se inundaron?
 *
 * POR QUÉ. Todas las auditorías anteriores miden si el visor es coherente
 * consigo mismo (que el titular no contradiga a la ficha, que el borde no rebaje
 * un registro). Ninguna mide si acierta. Este instrumento toma inundaciones
 * documentadas (fecha, lugar, fuente y error de ubicación declarados) y pregunta
 * a cada capa POR SEPARADO qué dice de ese lugar, y al evaluar() real qué titular
 * le da. Las capas no se fusionan ni se promedian: se reporta en cuál estaba la
 * evidencia (REGLAS §1).
 *
 * QUÉ NO MIDE. Un acierto no prueba que el visor «predice»: la capa D (puntos
 * críticos de SENAPRED) se arma en parte con las emergencias de inviernos
 * pasados, así que puede contener el mismo evento que se valida. Por eso cada
 * capa se reporta aparte, y la tasa de aciertos se compara con la tasa base: la
 * fracción de la población de la misma comuna a la que el visor le da el mismo
 * nivel. Un visor que dijera «alto» en todas partes acertaría el 100 %.
 *
 * LA UBICACIÓN TIENE ERROR. Cada evento declara `error_m` (calle ~100 m, sector
 * ~500 m, localidad ~2 km). El titular se evalúa en el punto y en 16 puntos más
 * sobre dos anillos (error/2 y error): si cambia dentro del círculo, el veredicto
 * del evento es «inestable» y se dice, en vez de elegir el punto que convenga.
 *
 * LAS DOS PREGUNTAS DEL INSTRUMENTO
 *  1. Si el visor no acertara nunca (o acertara siempre), ¿se vería? Sí: cada
 *     evento se clasifica desde la salida de evaluar() real (nivel, decide,
 *     capas) y se compara con la tasa base del censo. --control fabrica un
 *     evento dentro del AR-2a de Angol (debe acertar con evidencia en A), uno en
 *     el mar (debe omitir sin evidencia en ninguna capa), y un polígono de radar
 *     sintético que sólo cuenta como acierto de B si la fecha del evento cae en
 *     la ventana del radar.
 *  2. Si el instrumento estuviera muerto, ¿se vería distinto? Sí: el arnés lanza
 *     si una capa no cargó; este script lanza si un evento no trae fuente o
 *     error de ubicación, si evaluar() devuelve una regla desconocida, o si
 *     evalúa menos eventos de los que recibió. --control exige además que un
 *     evento sin `error_m` sea rechazado.
 *
 * Uso: node tools/auditoria/vH_validacion_historica.js EVENTOS.json [--censo PUNTOS.json] [--salida RES.json]
 *      node tools/auditoria/vH_validacion_historica.js --control
 * EVENTOS.json: lista de {id, fecha, comuna, lugar_texto, lon, lat, precision,
 *   error_m, fenomeno, fuente_url, confianza, fuera_region?}. PUNTOS.json: la
 *   salida intermedia de fA_veredicto_censo.py (lon, lat, n, comuna).
 */
'use strict';
const fs = require('fs');
const { cargar } = require('./fA_harness_evaluar.js');

// Ventana en que la capa B pudo observar agua: el sistema frontal del
// 30-jul-2026 y las pasadas Sentinel-1 del 3 y 4 de agosto. Un evento de otra
// fecha no puede ser acierto ni omisión de B: el radar no estaba mirando.
const VENTANA_B = ['2026-07-25', '2026-08-10'];
const REGLAS = new Set(['observada', 'normativa', 'derivada', 'registros', 'borde', 'campamento', 'lejanos', 'modelo_validado', 'modelo', 'nada']);
const NO_INUNDACION = /remoci|aluvi|corte de ruta|amenaza/i;

function clase(nivel) {
  return nivel === 'alto' || nivel === 'medio' ? 'acierta' : nivel === 'bajo' ? 'débil' : 'omite';
}

function desplazar(lon, lat, m, az) {
  const dLat = (m * Math.cos(az)) / 111320;
  const dLon = (m * Math.sin(az)) / (111320 * Math.cos(lat * Math.PI / 180));
  return [lon + dLon, lat + dLat];
}

function fechaInicio(f) { return String(f || '').slice(0, 10); }
function enVentanaB(f) {
  const s = String(f || '');
  const a = s.slice(0, 10), b = (s.split('/')[1] || s).slice(0, 10);
  return !(b < VENTANA_B[0] || a > VENTANA_B[1]);
}

/** Qué dice UNA capa de polígonos: dentro, dentro del círculo de error (a X m),
 *  o nada a menos del error. Usa las funciones del visor, no una copia. */
function capaPoligonal(h, fcExpr, lon, lat, errorM, rotulo) {
  h.ctx.__q = [lon, lat, errorM];
  const dentro = h.run(`(function(){ const fc = ${fcExpr}; if (!fc) return null;
      return poligonosQueContienen(__q[0], __q[1], fc).map((f) => f.properties); })()`);
  if (dentro === null) return { estado: 'sin capa' };
  if (dentro.length) return { estado: 'dentro', props: dentro.map(rotulo) };
  const b = h.run(`(function(){ const b = bordeMasCercano(__q[0], __q[1], ${fcExpr}, __q[2]);
      return b ? { d: b.d, p: b.f.properties } : null; })()`);
  if (b && b.d <= errorM) return { estado: 'en círculo', d: Math.round(b.d), props: [rotulo(b.p)] };
  return { estado: 'fuera' };
}

function medirEvento(h, ev) {
  for (const k of ['id', 'fecha', 'lon', 'lat', 'error_m', 'fuente_url']) {
    if (ev[k] === undefined || ev[k] === null || ev[k] === '') throw new Error(`EVENTO RECHAZADO ${ev.id || '?'}: falta ${k}`);
  }
  const errorM = Number(ev.error_m);
  if (!(errorM > 0)) throw new Error(`EVENTO RECHAZADO ${ev.id}: error_m no es un número positivo`);
  const r = h.evaluar(ev.lon, ev.lat, null);
  if (!REGLAS.has(r.decide)) throw new Error('INSTRUMENTO MUERTO: regla desconocida ' + r.decide);

  // Titular en el círculo de error: centro + 8 rumbos a error/2 y a error.
  const muestras = { acierta: 0, 'débil': 0, omite: 0 };
  const decideCirculo = {};
  for (const m of [0, errorM / 2, errorM]) {
    for (let i = 0; i < (m ? 8 : 1); i++) {
      const [x, y] = desplazar(ev.lon, ev.lat, m, (i * Math.PI) / 4);
      const s = h.evaluar(x, y, null);
      muestras[clase(s.nivel)]++;
      decideCirculo[s.decide] = (decideCirculo[s.decide] || 0) + 1;
    }
  }

  const capas = {
    A_normativo: capaPoligonal(h, 'estado.areasRiesgo', ev.lon, ev.lat, errorM,
      (p) => `${p.comuna || ''} ${p.zona || ''} ${p.tipo_hidrico || ''}`.trim()),
    A_derivado: capaPoligonal(h, 'estado.laminas', ev.lon, ev.lat, errorM,
      (p) => `${p.comuna || ''} ${p.clase || ''} ${p.anio || ''}`.trim()),
    C_gore: capaPoligonal(h, 'estado.gore', ev.lon, ev.lat, errorM, (p) => p.clase),
    C_jrc100: capaPoligonal(h, 'estado.jrc', ev.lon, ev.lat, errorM, () => 'JRC T=100'),
    campamento: capaPoligonal(h, 'estado.campamentos', ev.lon, ev.lat, errorM, (p) => p.nombre),
  };
  if (enVentanaB(ev.fecha)) {
    capas.B_observado = capaPoligonal(h, 'estado.sar', ev.lon, ev.lat, errorM, (p) => p.fecha_observacion);
    capas.B_observado.miro = r.enCoberturaSar;
  } else {
    capas.B_observado = { estado: 'no comparable', nota: `el radar sólo observó ${VENTANA_B.join(' a ')}` };
  }
  // D: el punto crítico más cercano, y cuántos caen dentro del error + 300 m.
  const cerca = r.cerca.map((c) => ({ d: Math.round(c.d), nivel: c.f.properties.nivel, sector: c.f.properties.sector }));
  capas.D_registros = cerca.length
    ? { estado: cerca[0].d <= errorM + 300 ? (cerca[0].d <= errorM ? 'en círculo' : 'a menos de error+300 m') : 'lejos',
        d: cerca[0].d, mas_cercano: cerca[0], n_en_error_mas_300: cerca.filter((c) => c.d <= errorM + 300).length }
    : { estado: 'ninguno a 1,5 km' };

  const conEvidencia = Object.entries(capas)
    .filter(([, v]) => v.estado === 'dentro' || v.estado === 'en círculo')
    .map(([k, v]) => `${k}${v.estado === 'dentro' ? '' : ` (a ${v.d} m)`}`);

  const total = muestras.acierta + muestras['débil'] + muestras.omite;
  return {
    id: ev.id, fecha: ev.fecha, comuna: ev.comuna, lugar: ev.lugar_texto, fenomeno: ev.fenomeno,
    precision: ev.precision, error_m: errorM, confianza: ev.confianza || null, agua: ev.agua || null, fuente_url: ev.fuente_url,
    titular: { nivel: r.nivel, decide: r.decide, titulo: r.titulo, clase: clase(r.nivel) },
    circulo: { ...muestras, total, estable: Math.max(muestras.acierta, muestras['débil'], muestras.omite) === total, decide: decideCirculo },
    capas, con_evidencia: conEvidencia,
  };
}

/** Tasa base: fracción de la población de cada comuna (punto representativo de
 *  cada unidad censal) que recibe cada clase de titular. */
function tasaBase(h, ruta) {
  const pts = JSON.parse(fs.readFileSync(ruta, 'utf8'));
  const porComuna = {};
  for (const p of pts) {
    const c = String(p.comuna || '').toUpperCase();
    const r = h.evaluar(p.lon, p.lat, null);
    porComuna[c] = porComuna[c] || { acierta: 0, 'débil': 0, omite: 0, n: 0 };
    porComuna[c][clase(r.nivel)] += p.n; porComuna[c].n += p.n;
  }
  return porComuna;
}

function normComuna(s) {
  return String(s || '').toUpperCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, ' ').trim();
}

async function principal(ruta, rutaCenso, rutaSalida) {
  const h = await cargar();
  const eventos = JSON.parse(fs.readFileSync(ruta, 'utf8'));
  // Sin coordenada no hay medición: se listan aparte, no se cuentan como omisión.
  const sinCoord = eventos.filter((e) => !e.fuera_region && (e.lon == null || e.lat == null));
  const fuera = eventos.filter((e) => e.fuera_region);
  const dentro = eventos.filter((e) => !e.fuera_region && e.lon != null && e.lat != null);
  const res = dentro.map((e) => medirEvento(h, e));
  if (res.length !== dentro.length) throw new Error('INSTRUMENTO MUERTO: no se midieron todos los eventos');

  let base = null;
  if (rutaCenso) {
    const b = tasaBase(h, rutaCenso);
    base = {};
    for (const [c, v] of Object.entries(b)) base[normComuna(c)] = v;
  }
  for (const x of res) {
    const b = base && base[normComuna(x.comuna)];
    x.tasa_base_comuna = b ? { acierta: +(b.acierta / b.n).toFixed(3), n: b.n } : null;
  }

  const cuenta = (arr) => arr.reduce((o, x) => { o[x.titular.clase] = (o[x.titular.clase] || 0) + 1; return o; }, {});
  // Cuatro grupos que no se mezclan: agua en viviendas o calles según la fuente
  // (la validación propiamente tal), con confianza baja aparte; órdenes de
  // evacuación o aislamiento (la autoridad esperaba agua, la fuente no prueba
  // que llegara); y lo que no es inundación (cortes de ruta, remociones).
  const esInund = (x) => !NO_INUNDACION.test(x.fenomeno || '');
  const evac = (x) => x.agua === 'solo evacuación o aislamiento';
  const grupos = {
    'agua confirmada, confianza no baja': res.filter((x) => esInund(x) && !evac(x) && x.confianza !== 'baja'),
    'agua confirmada, confianza baja': res.filter((x) => esInund(x) && !evac(x) && x.confianza === 'baja'),
    'solo evacuación o aislamiento': res.filter((x) => esInund(x) && evac(x)),
    'no es inundación': res.filter((x) => !esInund(x)),
  };
  console.log(`eventos: ${eventos.length} (${fuera.length} fuera de la región, sólo referencia; ${sinCoord.length} sin coordenada: ${sinCoord.map((e) => e.id).join(', ') || 'ninguno'})`);
  for (const [g, arr] of Object.entries(grupos)) {
    console.log(`\n[${g}] ${arr.length} eventos`);
    if (!arr.length) continue;
    console.log('  titular en el punto:', JSON.stringify(cuenta(arr)));
    console.log('  titular estable en todo el círculo de error:', arr.filter((x) => x.circulo.estable).length, 'de', arr.length);
    const porCapa = {};
    for (const x of arr) for (const c of x.con_evidencia) { const k = c.split(' ')[0]; porCapa[k] = (porCapa[k] || 0) + 1; }
    console.log('  eventos con evidencia por capa (dentro o en el círculo):', JSON.stringify(porCapa));
    const bComp = arr.filter((x) => x.capas.B_observado.estado !== 'no comparable');
    console.log(`  capa B comparable (fecha en la ventana del radar) en ${bComp.length}: ` +
      JSON.stringify(bComp.reduce((o, x) => { const k = `${x.capas.B_observado.estado}, ${x.capas.B_observado.miro ? 'miró' : 'no miró el punto'}`; o[k] = (o[k] || 0) + 1; return o; }, {})));
    if (base) {
      // Hipótesis nula: cada evento acierta con la tasa base de su comuna.
      const conBase = arr.filter((x) => x.tasa_base_comuna);
      const esperado = conBase.reduce((s, x) => s + x.tasa_base_comuna.acierta, 0);
      const observado = conBase.filter((x) => x.titular.clase === 'acierta').length;
      console.log(`  aciertos (alto o medio) ${observado} de ${conBase.length}; esperados con la tasa base de cada comuna: ${esperado.toFixed(1)}`);
    }
  }
  console.log('\nPOR EVENTO');
  for (const x of res) {
    console.log(`  ${x.id} | ${x.fecha} | ${x.comuna} | ${x.fenomeno} | ±${x.error_m} m | ${x.titular.clase} (${x.titular.nivel}, ${x.titular.decide})` +
      ` | ${x.agua || ''} | círculo ${x.circulo.acierta}/${x.circulo.total} acierta | evidencia: ${x.con_evidencia.join(', ') || 'ninguna'}` +
      (x.tasa_base_comuna ? ` | base comuna ${(100 * x.tasa_base_comuna.acierta).toFixed(0)} %` : ''));
  }
  if (rutaSalida) fs.writeFileSync(rutaSalida, JSON.stringify({ eventos: res, fuera_region: fuera, sin_coordenada: sinCoord }, null, 1));
}

async function control() {
  const h = await cargar();
  const casos = [];
  const ev = (o) => ({ id: 'X', fecha: '2023-06-23', comuna: 'X', fenomeno: 'desborde', fuente_url: 'control', error_m: 50, ...o });

  // Positivo: dentro del AR-2a de Angol (caso F-01 de la auditoría del 6-sep).
  const a = medirEvento(h, ev({ lon: -72.6867, lat: -37.78499 }));
  casos.push(['Angol AR-2a acierta', a.titular.clase === 'acierta']);
  casos.push(['Angol AR-2a con evidencia en A', a.con_evidencia.some((c) => c.startsWith('A_'))]);

  // Negativo: el mar frente a Saavedra no tiene capas.
  const m = medirEvento(h, ev({ lon: -73.6, lat: -38.8 }));
  casos.push(['mar omite', m.titular.clase === 'omite']);
  casos.push(['mar sin evidencia en ninguna capa', m.con_evidencia.length === 0]);
  casos.push(['mar: B no comparable fuera de la ventana', m.capas.B_observado.estado === 'no comparable']);

  // B sintético en el mar: cuenta sólo si la fecha cae en la ventana del radar.
  const d = 0.002, lon = -73.6, lat = -38.8;
  h.ctx.__g = { type: 'Polygon', coordinates: [[[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]] };
  h.run(`estado.sar.features.push({type:'Feature',geometry:__g,properties:{fecha_observacion:'2026-08-03'}});`);
  const b1 = medirEvento(h, ev({ lon, lat, fecha: '2026-07-31' }));
  casos.push(['B en ventana: dentro', b1.capas.B_observado.estado === 'dentro']);
  const b2 = medirEvento(h, ev({ lon, lat, fecha: '2023-06-23' }));
  casos.push(['B fuera de ventana: no comparable aunque haya polígono', b2.capas.B_observado.estado === 'no comparable']);
  // Círculo de error: a 300 m del polígono, error 500 m: en círculo e inestable.
  const lon3 = lon + d + 300 / (111320 * Math.cos(lat * Math.PI / 180));
  const b3 = medirEvento(h, ev({ lon: lon3, lat, fecha: '2026-07-31', error_m: 500 }));
  casos.push(['B a 300 m con error 500: en círculo', b3.capas.B_observado.estado === 'en círculo' && Math.abs(b3.capas.B_observado.d - 300) < 15]);
  casos.push(['... y el titular es inestable en el círculo', b3.titular.clase === 'omite' && !b3.circulo.estable]);
  const b4 = medirEvento(h, ev({ lon: lon3, lat, fecha: '2026-07-31', error_m: 100 }));
  casos.push(['B a 300 m con error 100: fuera', b4.capas.B_observado.estado === 'fuera']);
  h.run('estado.sar.features.pop();');

  // Un evento sin error declarado se rechaza.
  let rechazado = false;
  try { medirEvento(h, ev({ lon, lat, error_m: undefined })); } catch (e) { rechazado = /falta error_m/.test(e.message); }
  casos.push(['evento sin error_m rechazado', rechazado]);

  let ok = true;
  for (const [n, v] of casos) { console.log(`  ${v ? 'OK   ' : 'FALLA'} ${n}`); ok = ok && v; }
  console.log(ok ? 'CONTROL: el instrumento distingue acierto, omisión y capa' : 'CONTROL FALLIDO');
  process.exit(ok ? 0 : 1);
}

if (require.main === module) {
  const arg = process.argv.slice(2);
  const opt = (k) => { const i = arg.indexOf(k); return i >= 0 ? arg[i + 1] : null; };
  if (arg.includes('--control')) control().catch((e) => { console.error(e); process.exit(2); });
  else principal(arg[0], opt('--censo'), opt('--salida')).catch((e) => { console.error(e); process.exit(2); });
}

module.exports = { medirEvento, clase };
