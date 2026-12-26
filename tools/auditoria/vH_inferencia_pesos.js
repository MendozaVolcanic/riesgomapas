/* vH_inferencia_pesos.js : ¿cuánto pesa cada capa, medido contra inundaciones reales?
 *
 * POR QUÉ. Nicolás decidió (6-dic-2026) que el peso en el titular salga de
 * una inferencia, no de una jerarquía escrita a mano. La pregunta física es:
 * dado que un lugar está dentro de la capa L, ¿cuánto más probable es que se
 * haya inundado que un lugar cualquiera de la misma comuna? Eso es el «lift»:
 *
 *     lift(L) = aciertos observados de L / aciertos esperados por cobertura
 *
 * donde el esperado de cada evento es la fracción de la población de SU comuna
 * que cae dentro de L (Censo 2024, punto representativo de cada unidad). Con
 * Bayes, lift = P(inundó | en L) / P(inundó): un lift de 1 es una capa que no
 * sabe nada; de 2, una que duplica la probabilidad.
 *
 * INCERTIDUMBRE. Con 23 eventos el intervalo es ancho y se dice. Se calcula por
 * bootstrap de conglomerados (comuna y año): cinco villas de Angol en el mismo
 * desborde no son cinco experimentos. Además se da la probabilidad exacta
 * (Poisson binomial) de ver tantos aciertos si la capa no supiera nada.
 *
 * NO SE AJUSTA CON LO QUE SE VALIDA. La regla propuesta («una capa de modelo
 * cuyo lift tiene cota inferior > 1 puede subir el nivel a medio») se evalúa
 * dejando fuera un conglomerado a la vez: la cota se calcula sin él, y la regla
 * se aplica sólo a sus eventos.
 *
 * QUÉ NO MIDE. Sólo sensibilidad. No hay registro de lugares que NO se
 * inundaron, así que la falsa alarma se aproxima por el costo: cuánta gente de
 * la región cambia de nivel con la regla.
 *
 * LAS DOS PREGUNTAS DEL INSTRUMENTO
 *  1. Si una capa no supiera nada, ¿se vería? Sí: su lift sería ~1 y su cota
 *     inferior < 1. --control fabrica una capa que cubre toda la región (lift
 *     exactamente 1) y una que contiene sólo a los eventos (lift alto, cota > 1).
 *  2. Si el instrumento estuviera muerto, ¿se vería distinto? El arnés lanza si
 *     una capa no cargó; este script aborta si no hay censo en las comunas de
 *     los eventos o si el bootstrap no produce ninguna réplica válida.
 *
 * Uso: node tools/auditoria/vH_inferencia_pesos.js EVENTOS.json PUNTOS_CENSO.json [--salida RES.json] [--semilla N]
 *        [--pesos web/data/araucania/pesos-capas.json] [--costo C_gore_maxima,C_jrc100] [--sin-conglomerados]
 *      node tools/auditoria/vH_inferencia_pesos.js --control EVENTOS.json PUNTOS_CENSO.json
 */
'use strict';
const fs = require('fs');
const { cargar } = require('./fA_harness_evaluar.js');

const norm = (s) => String(s || '').toUpperCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
const nucleo = (e) => !e.fuera_region && e.lon != null && e.agua === 'confirmada por la fuente' &&
  e.confianza !== 'baja' && !/remoci|aluvi|corte de ruta|amenaza/i.test(e.fenomeno || '');

// Capas que se miden, cada una por separado. Una «capa» es una pregunta de sí o
// no sobre un punto, respondida con las funciones del visor.
const CAPAS = {
  A_normativo: 'poligonosQueContienen(x, y, estado.areasRiesgo).length > 0',
  A_derivado: 'poligonosQueContienen(x, y, estado.laminas).length > 0',
  C_gore: 'poligonosQueContienen(x, y, estado.gore).length > 0',
  C_gore_maxima: "poligonosQueContienen(x, y, estado.gore).some((f) => f.properties.clase === 'MAXIMA')",
  C_gore_media: "(function(){ const g = poligonosQueContienen(x, y, estado.gore); return g.some((f) => f.properties.clase === 'MEDIA') && !g.some((f) => f.properties.clase === 'MAXIMA'); })()",
  C_jrc100: 'poligonosQueContienen(x, y, estado.jrc).length > 0',
  D_grave_300: "estado.puntos.features.some((f) => ['Muy Alto', 'Alto'].includes(f.properties.nivel) && distancia(y, x, f.geometry.coordinates[1], f.geometry.coordinates[0]) <= 300)",
  D_cualquiera_500: 'estado.puntos.features.some((f) => distancia(y, x, f.geometry.coordinates[1], f.geometry.coordinates[0]) <= 500)',
};

function preguntar(h, x, y) {
  h.ctx.__p = [x, y];
  const o = {};
  for (const [k, expr] of Object.entries(CAPAS)) o[k] = h.run(`(function(){ const x = __p[0], y = __p[1]; return ${expr}; })()`);
  return o;
}

function coberturaPorComuna(h, pts, comunas) {
  const c = {};
  for (const p of pts) {
    const k = norm(p.comuna);
    if (!comunas.has(k)) continue;
    const r = preguntar(h, p.lon, p.lat);
    c[k] = c[k] || { n: 0, capas: Object.fromEntries(Object.keys(CAPAS).map((q) => [q, 0])) };
    c[k].n += p.n;
    for (const q of Object.keys(CAPAS)) if (r[q]) c[k].capas[q] += p.n;
  }
  for (const k of comunas) if (!c[k] || !c[k].n) throw new Error('INSTRUMENTO MUERTO: sin censo en la comuna ' + k);
  return c;
}

/** Generador pseudoaleatorio con semilla (mulberry32), para que el bootstrap se repita. */
function rng(semilla) {
  let s = semilla >>> 0;
  return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function lift(evs, capa) {
  const obs = evs.filter((e) => e.capas[capa]).length;
  const esp = evs.reduce((s, e) => s + e.base[capa], 0);
  return { obs, esp, lift: esp > 0 ? obs / esp : NaN };
}

function colaPoissonBinomial(ps, obs) {
  let dist = [1];
  for (const p of ps) {
    const nd = new Array(dist.length + 1).fill(0);
    dist.forEach((v, k) => { nd[k] += v * (1 - p); nd[k + 1] += v * p; });
    dist = nd;
  }
  return dist.slice(obs).reduce((s, v) => s + v, 0);
}

/** Bootstrap de conglomerados: intervalo del 95 % del lift. */
function intervalo(evs, capa, B, azar) {
  const grupos = {};
  for (const e of evs) (grupos[e.grupo] = grupos[e.grupo] || []).push(e);
  const g = Object.values(grupos);
  const vals = [];
  for (let b = 0; b < B; b++) {
    const muestra = [];
    for (let i = 0; i < g.length; i++) muestra.push(...g[Math.floor(azar() * g.length)]);
    const l = lift(muestra, capa).lift;
    if (Number.isFinite(l)) vals.push(l);
  }
  if (!vals.length) throw new Error('INSTRUMENTO MUERTO: el bootstrap no produjo réplicas');
  vals.sort((a, b) => a - b);
  const q = (p) => vals[Math.min(vals.length - 1, Math.floor(p * vals.length))];
  return { li: q(0.025), ls: q(0.975), replicas: vals.length };
}

function medir(h, eventos, pts, B, semilla, sinConglomerados = false) {
  const evs = eventos.filter(nucleo).map((e) => ({
    // Conglomerado primario: comuna y año (declarado antes de correr). Con
    // --sin-conglomerados cada evento es su propio grupo: es la sensibilidad
    // a suponer que los eventos son independientes, que no lo son.
    id: e.id, comuna: norm(e.comuna), grupo: sinConglomerados ? e.id : `${norm(e.comuna)} ${String(e.fecha).slice(0, 4)}`,
    capas: preguntar(h, e.lon, e.lat),
    titular: h.evaluar(e.lon, e.lat, null),
  }));
  const cob = coberturaPorComuna(h, pts, new Set(evs.map((e) => e.comuna)));
  for (const e of evs) e.base = Object.fromEntries(Object.keys(CAPAS).map((q) => [q, cob[e.comuna].capas[q] / cob[e.comuna].n]));
  const azar = rng(semilla);
  const tabla = {};
  for (const capa of Object.keys(CAPAS)) {
    const l = lift(evs, capa);
    const ic = intervalo(evs, capa, B, azar);
    tabla[capa] = { ...l, ...ic, p: colaPoissonBinomial(evs.map((e) => e.base[capa]), l.obs) };
  }
  return { evs, tabla, grupos: new Set(evs.map((e) => e.grupo)).size };
}

/** Validación cruzada dejando fuera un conglomerado: ¿la regla, aprendida sin
 *  esos eventos, los habría acertado? Compara contra el titular de hoy. */
function validacionCruzada(evs, B, semilla) {
  const grupos = [...new Set(evs.map((e) => e.grupo))];
  const capasCandidatas = Object.keys(CAPAS).filter((c) => c.startsWith('C_'));
  let hoy = 0, regla = 0;
  const elegidas = {};
  grupos.forEach((g, i) => {
    const ent = evs.filter((e) => e.grupo !== g), prueba = evs.filter((e) => e.grupo === g);
    const azar = rng(semilla + i);
    const validas = capasCandidatas.filter((c) => intervalo(ent, c, B, azar).li > 1);
    for (const c of validas) elegidas[c] = (elegidas[c] || 0) + 1;
    for (const e of prueba) {
      const aciertaHoy = e.titular.nivel === 'alto' || e.titular.nivel === 'medio';
      hoy += aciertaHoy ? 1 : 0;
      regla += (aciertaHoy || validas.some((c) => e.capas[c])) ? 1 : 0;
    }
  });
  return { n: evs.length, pliegues: grupos.length, hoy, regla, elegidas };
}

/** Costo: cuánta gente de TODA la región sube de bajo o sin dato a medio si
 *  la regla se aplica con las capas dadas. Es la cota de la falsa alarma. */
function costo(h, pts, capas) {
  let sube = 0, tot = 0;
  for (const p of pts) {
    tot += p.n;
    if (!capas.length) continue;
    const r = h.evaluar(p.lon, p.lat, null);
    if (r.nivel !== 'bajo' && r.nivel !== 'sindato') continue;
    const q = preguntar(h, p.lon, p.lat);
    if (capas.some((c) => q[c])) sube += p.n;
  }
  return { sube, tot };
}

/** Lo que lee el visor: web/data/araucania/pesos-capas.json. Una capa de modelo queda
 *  «validada» sólo si la cota inferior de su lift supera 1. */
function pesosParaVisor(tabla, n, grupos, semilla) {
  const capas = {};
  for (const [c, t] of Object.entries(tabla)) {
    capas[c] = { aciertos: t.obs, esperados: +t.esp.toFixed(3), lift: +t.lift.toFixed(3),
      ic95: [+t.li.toFixed(3), +t.ls.toFixed(3)], p_sin_saber_nada: +t.p.toFixed(5),
      validada: c.startsWith('C_') ? t.li > 1 : null };
  }
  return { fecha: new Date().toISOString().slice(0, 10), eventos: n, conglomerados: grupos,
    metodo: 'lift = aciertos / esperados por cobertura poblacional de la comuna (Censo 2024); IC 95 % por bootstrap de conglomerados comuna y año; una capa de modelo sube el nivel a medio sólo si la cota inferior supera 1',
    instrumento: 'tools/auditoria/vH_inferencia_pesos.js', semilla, capas };
}

async function principal(rutaEv, rutaCenso, rutaSalida, semilla, sinConglomerados, capasCosto, rutaPesos) {
  const h = await cargar();
  const eventos = JSON.parse(fs.readFileSync(rutaEv, 'utf8'));
  const pts = JSON.parse(fs.readFileSync(rutaCenso, 'utf8'));
  const B = 2000;
  const { evs, tabla, grupos } = medir(h, eventos, pts, B, semilla, sinConglomerados);
  console.log(`núcleo: ${evs.length} eventos en ${grupos} ${sinConglomerados ? 'grupos de un evento (SENSIBILIDAD: supone eventos independientes)' : 'conglomerados (comuna y año)'}; bootstrap ${B} réplicas, semilla ${semilla}`);
  console.log('capa               obs  esperado   lift   IC 95 %           P(>= obs | capa que no sabe nada)');
  for (const [c, t] of Object.entries(tabla)) {
    console.log(`  ${c.padEnd(16)} ${String(t.obs).padStart(3)}  ${t.esp.toFixed(2).padStart(7)}  ${t.lift.toFixed(2).padStart(5)}  [${t.li.toFixed(2)}, ${t.ls.toFixed(2)}]`.padEnd(60) + `${t.p.toFixed(4)}`);
  }
  const vc = validacionCruzada(evs, 1000, semilla);
  console.log(`\nvalidación cruzada dejando fuera un conglomerado (${vc.pliegues} pliegues): el titular de hoy acierta ${vc.hoy} de ${vc.n}; con la regla, ${vc.regla} de ${vc.n}`);
  console.log('  capas que la regla eligió, en cuántos pliegues:', JSON.stringify(vc.elegidas));
  const elegidasTodo = Object.keys(tabla).filter((c) => c.startsWith('C_') && tabla[c].li > 1);
  const cs = costo(h, pts, elegidasTodo);
  console.log(`\ncon todos los eventos, capas de modelo con cota inferior > 1: ${elegidasTodo.join(', ') || 'ninguna'}`);
  console.log(`costo en toda la región: ${cs.sube} de ${cs.tot} personas (${(100 * cs.sube / cs.tot).toFixed(1)} %) pasarían de bajo o sin dato a medio`);
  for (const c of capasCosto) {
    const k = costo(h, pts, [c]);
    console.log(`  si se validara ${c}: ${k.sube} personas (${(100 * k.sube / k.tot).toFixed(1)} %) pasarían de bajo o sin dato a medio`);
  }
  if (rutaPesos) fs.writeFileSync(rutaPesos, JSON.stringify(pesosParaVisor(tabla, evs.length, grupos, semilla), null, 1) + '\n');
  if (rutaSalida) fs.writeFileSync(rutaSalida, JSON.stringify({ tabla, vc, elegidasTodo, costo: cs, eventos: evs.map(({ titular, ...e }) => ({ ...e, nivel: titular.nivel, decide: titular.decide })) }, null, 1));
}

async function control(rutaEv, rutaCenso) {
  const h = await cargar();
  const eventos = JSON.parse(fs.readFileSync(rutaEv, 'utf8'));
  const pts = JSON.parse(fs.readFileSync(rutaCenso, 'utf8'));
  // Capa total: cubre la región entera; su lift tiene que ser exactamente 1.
  CAPAS.X_total = '(x > -74 && x < -70 && y > -40 && y < -37)';
  // Capa oráculo: un círculo de 50 m alrededor de cada evento del núcleo.
  const nuc = eventos.filter(nucleo);
  h.ctx.__ev = nuc.map((e) => [e.lon, e.lat]);
  CAPAS.X_oraculo = '__ev.some(([a, b]) => distancia(y, x, b, a) <= 50)';
  const { tabla } = medir(h, eventos, pts, 500, 7);
  const casos = [
    ['capa total: lift 1', Math.abs(tabla.X_total.lift - 1) < 1e-9],
    ['capa total: cota inferior no supera 1', tabla.X_total.li <= 1 + 1e-9],
    ['capa oráculo: todos los eventos dentro', tabla.X_oraculo.obs === nuc.length],
    ['capa oráculo: cota inferior > 1', tabla.X_oraculo.li > 1],
    ['cola Poisson binomial exacta', Math.abs(colaPoissonBinomial([0.5, 0.5], 2) - 0.25) < 1e-12],
  ];
  let muerto = false;
  try { coberturaPorComuna(h, pts, new Set(['COMUNA QUE NO EXISTE'])); } catch (e) { muerto = /MUERTO/.test(e.message); }
  casos.push(['comuna sin censo: aborta', muerto]);

  // El mecanismo del visor: Villa Damas (Carahue) se inundó en agosto de 2026,
  // está en GORE máxima y hoy el titular dice «sin dato». Sólo si el archivo de
  // pesos valida GORE máxima tiene que subir a medio, nombrando al modelo.
  const [lx, ly] = [-73.188, -38.6965];
  const real = h.run('estado.pesos');
  const fab = (v) => ({ eventos: 23, capas: { C_gore_maxima: { lift: 1.91, ic95: [1.2, 2.9], validada: v } } });
  h.ctx.__pz = fab(true); h.run('estado.pesos = __pz');
  const conPeso = h.evaluar(lx, ly, null);
  h.ctx.__pz = fab(false); h.run('estado.pesos = __pz');
  const sinValidar = h.evaluar(lx, ly, null);
  h.run('estado.pesos = null');
  const sinArchivo = h.evaluar(lx, ly, null);
  h.ctx.__pz = real; h.run('estado.pesos = __pz');
  const hoy = h.evaluar(lx, ly, null);
  casos.push(['visor: GORE máxima validada sube Villa Damas a medio', conPeso.nivel === 'medio' && conPeso.decide === 'modelo_validado' && /1,91/.test(h.porQue(conPeso))]);
  casos.push(['visor: sin validar, no sube', sinValidar.nivel === 'sindato']);
  casos.push(['visor: sin archivo de pesos, no sube', sinArchivo.nivel === 'sindato']);
  casos.push(['visor: con el archivo publicado, hoy no sube (ninguna cota > 1)', real && hoy.nivel === 'sindato']);
  let ok = true;
  for (const [n, v] of casos) { console.log(`  ${v ? 'OK   ' : 'FALLA'} ${n}`); ok = ok && v; }
  console.log(ok ? 'CONTROL: el lift ve una capa que no sabe nada y una que lo sabe todo' : 'CONTROL FALLIDO');
  process.exit(ok ? 0 : 1);
}

const arg = process.argv.slice(2);
const opt = (k, d) => { const i = arg.indexOf(k); return i >= 0 ? arg[i + 1] : d; };
if (arg[0] === '--control') control(arg[1], arg[2]).catch((e) => { console.error(e); process.exit(2); });
else principal(arg[0], arg[1], opt('--salida', null), Number(opt('--semilla', 20261206)), arg.includes('--sin-conglomerados'),
  (opt('--costo', '') || '').split(',').filter(Boolean), opt('--pesos', null)).catch((e) => { console.error(e); process.exit(2); });
