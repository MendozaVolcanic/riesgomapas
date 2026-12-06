/* vH_tasa_base_capas.js : ¿cuánto del territorio poblado cubre cada capa, y
 * cuántas veces cayó en ella un evento documentado?
 *
 * POR QUÉ. «El modelo GORE marcó 17 de 23 inundaciones» no dice nada si el
 * modelo cubre a casi toda la gente de esas comunas. Este script compara, capa
 * por capa y sin fusionarlas, la fracción de eventos con el punto dentro contra
 * la fracción de la población (punto representativo de cada unidad censal) de
 * las mismas comunas que cae dentro. Además calcula la probabilidad exacta
 * (Poisson binomial) de obtener tantos aciertos del titular si el visor no
 * supiera más que la tasa base de cada comuna.
 *
 * LÍMITE. Supone eventos independientes; varios comparten villa o coordenada
 * (Angol 2026, Lonquimay 2023), así que la probabilidad es optimista.
 *
 * LAS DOS PREGUNTAS DEL INSTRUMENTO
 *  1. Si una capa cubriera todo (o nada), ¿se vería? Sí: la tasa base sale de
 *     poligonosQueContienen() real sobre el censo; una capa que cubre todo da
 *     100 % y su ventaja sobre la base desaparece. --control lo fabrica.
 *  2. Si el instrumento estuviera muerto, ¿se vería distinto? El arnés lanza si
 *     una capa no cargó; este script aborta si no encuentra unidades censales
 *     en las comunas de los eventos o si la población sumada es cero.
 *
 * Uso: node tools/auditoria/vH_tasa_base_capas.js PUNTOS_CENSO.json RESULTADOS.json
 *      node tools/auditoria/vH_tasa_base_capas.js --control PUNTOS_CENSO.json
 *   PUNTOS_CENSO.json: salida --salida de fA_veredicto_censo.py.
 *   RESULTADOS.json: salida --salida de vH_validacion_historica.js.
 */
'use strict';
const fs = require('fs');
const { cargar } = require('./fA_harness_evaluar.js');

const CAPAS = { C_gore: 'estado.gore', C_gore_maxima: 'estado.__goreMax', C_jrc100: 'estado.jrc', A_normativo: 'estado.areasRiesgo', A_derivado: 'estado.laminas' };
const norm = (s) => String(s || '').toUpperCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
const nucleo = (x) => x.agua === 'confirmada por la fuente' && x.confianza !== 'baja' && !/remoci|aluvi|corte de ruta|amenaza/i.test(x.fenomeno || '');

function base(h, pts, comunas) {
  h.run("estado.__goreMax = { type: 'FeatureCollection', features: estado.gore.features.filter((f) => f.properties.clase === 'MAXIMA') }");
  const dentro = Object.fromEntries(Object.keys(CAPAS).map((k) => [k, 0]));
  let tot = 0, n = 0;
  for (const p of pts) {
    if (comunas && !comunas.has(norm(p.comuna))) continue;
    h.ctx.__p = [p.lon, p.lat];
    for (const [k, fc] of Object.entries(CAPAS)) {
      if (h.run(`poligonosQueContienen(__p[0], __p[1], ${fc}).length > 0`)) dentro[k] += p.n;
    }
    tot += p.n; n++;
  }
  if (!n || !tot) throw new Error('INSTRUMENTO MUERTO: ninguna unidad censal en las comunas de los eventos');
  return { n, tot, frac: Object.fromEntries(Object.entries(dentro).map(([k, v]) => [k, v / tot])) };
}

function poissonBinomialCola(ps, obs) {
  let dist = [1];
  for (const p of ps) {
    const nd = new Array(dist.length + 1).fill(0);
    dist.forEach((v, k) => { nd[k] += v * (1 - p); nd[k + 1] += v * p; });
    dist = nd;
  }
  return dist.slice(obs).reduce((s, v) => s + v, 0);
}

async function principal(rutaCenso, rutaRes) {
  const h = await cargar();
  const pts = JSON.parse(fs.readFileSync(rutaCenso, 'utf8'));
  const res = JSON.parse(fs.readFileSync(rutaRes, 'utf8')).eventos.filter(nucleo);
  const b = base(h, pts, new Set(res.map((x) => norm(x.comuna))));
  console.log(`núcleo: ${res.length} eventos con agua confirmada y confianza no baja`);
  console.log(`censo de sus comunas: ${b.n} unidades, ${b.tot} personas`);
  for (const k of Object.keys(CAPAS)) {
    const e = k === 'C_gore_maxima'
      ? res.filter((x) => x.capas.C_gore.estado === 'dentro' && (x.capas.C_gore.props || []).includes('MAXIMA')).length
      : res.filter((x) => x.capas[k] && x.capas[k].estado === 'dentro').length;
    console.log(`  ${k.padEnd(12)} eventos con el punto dentro ${e} de ${res.length} (${(100 * e / res.length).toFixed(0)} %); población dentro ${(100 * b.frac[k]).toFixed(1)} %`);
  }
  const ps = res.filter((x) => x.tasa_base_comuna).map((x) => x.tasa_base_comuna.acierta);
  const mu = ps.reduce((s, p) => s + p, 0), sd = Math.sqrt(ps.reduce((s, p) => s + p * (1 - p), 0));
  const obs = res.filter((x) => x.tasa_base_comuna && x.titular.clase === 'acierta').length;
  const fallos = res.filter((x) => x.titular.clase !== 'acierta');
  const fallosGore = fallos.filter((x) => x.capas.C_gore.estado === 'dentro');
  console.log(`titular débil u omite: ${fallos.length}; con el punto dentro de GORE: ${fallosGore.length} (máxima ${fallosGore.filter((x) => (x.capas.C_gore.props || []).includes('MAXIMA')).length})`);
  console.log(`titular alto o medio: ${obs} de ${ps.length}; nulo (tasa base de cada comuna): media ${mu.toFixed(2)}, desviación ${sd.toFixed(2)}; P(>= ${obs} | nulo) = ${poissonBinomialCola(ps, obs).toFixed(3)}`);
}

async function control(rutaCenso) {
  const h = await cargar();
  const pts = JSON.parse(fs.readFileSync(rutaCenso, 'utf8'));
  // Una capa que cubre toda la región: la base tiene que dar 100 %.
  h.run(`estado.jrc = {type:'FeatureCollection',features:[{type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[[-74,-40],[-70,-40],[-70,-37],[-74,-37],[-74,-40]]]}}]}`);
  const b = base(h, pts, null);
  const casos = [
    ['capa total: base 100 %', Math.abs(b.frac.C_jrc100 - 1) < 1e-9],
    ['capas reales: GORE entre 0 y 100 % exclusivos', b.frac.C_gore > 0 && b.frac.C_gore < 1],
    ['cola Poisson binomial: 1 de 1 con p 0,5 da 0,5', Math.abs(poissonBinomialCola([0.5], 1) - 0.5) < 1e-12],
    ['cola Poisson binomial: 0 de n da 1', Math.abs(poissonBinomialCola([0.2, 0.7], 0) - 1) < 1e-12],
  ];
  let muerto = false;
  try { base(h, pts, new Set(['COMUNA QUE NO EXISTE'])); } catch (e) { muerto = /MUERTO/.test(e.message); }
  casos.push(['sin unidades censales: aborta', muerto]);
  let ok = true;
  for (const [n, v] of casos) { console.log(`  ${v ? 'OK   ' : 'FALLA'} ${n}`); ok = ok && v; }
  console.log(ok ? 'CONTROL: la tasa base ve una capa total y el nulo está bien calculado' : 'CONTROL FALLIDO');
  process.exit(ok ? 0 : 1);
}

const arg = process.argv.slice(2);
if (arg[0] === '--control') control(arg[1]).catch((e) => { console.error(e); process.exit(2); });
else principal(arg[0], arg[1]).catch((e) => { console.error(e); process.exit(2); });
