# ¿Cumple el visor sus objetivos? 24-dic-2026

Base medida: `b29a25c`, igual a lo publicado en https://mendozavolcanic.github.io/riesgomapas/
(cinco archivos comparados por hash). Instrumentos: `tools/auditoria/vO_objetivos.js` (el `evaluar()`
real sobre 14.044 unidades censales con población, 1.003.546 personas) y
`tools/auditoria/vO_buscador.py` (navegador a 375 px, con y sin señal).

## Objetivos y resultado

| # | Objetivo | De dónde sale | Antes | Después |
|---|---|---|---|---|
| 1 | Que la institución que corresponde se haga cargo: documentar el vacío y pedirlo por ley | DIFUSION §0b, README | **No se cumplía**: comuna equivocada para 311.856 personas (31,1 %) y ninguna para 102.108 (10,2 %). En Temuco, 94,4 % mal | 100 % de las unidades censales en su comuna |
| 2 | Responder «¿se inunda donde vivo?» sin afirmar de más | README, REGLAS §7.1 | **Fallaba al escribir un pueblo**: «Pucón» y Buscar daban el veredicto de un punto cualquiera | Pide marcar el lugar; no hay veredicto de zona |
| 3 | Funcionar sin señal | README regla 6 | **A medias**: los datos sí, el buscador no encontraba ni la comuna | 32 comunas y 3.922 localidades sin red. El fondo del mapa sigue dependiendo de lo ya visto |
| 4 | Servir antes de comprar o construir | `index.html` | **A medias**: decía qué hay, no qué hacer | Pasos según la evidencia, con la municipalidad nombrada |
| 5 | Evidencia separada, con fuente, año y error | REGLAS §1 | Se cumple (e2e, 214 comprobaciones) | Igual: ningún nivel ni regla cambió para nadie |
| 6 | No registrar nada de la persona | REGLAS §7.5 | **El pie era falso**: la dirección viajaba a Nominatim mientras se escribía (H-108, abierto desde septiembre) | Sólo va la dirección que se pide buscar, y el pie lo dice |
| 7 | Cobertura | README | 58,5 % de la gente recibe «sin dato»; 38,0 % no tiene nada en ninguna fuente | Igual: es falta de datos, no del visor |

## Otros defectos corregidos

- Elegir «Temuco» o «Victoria» en las sugerencias no hacía nada.
- Una dirección exacta avisaba «no se encontró ese número»: Nominatim llama `place` a una casa con
  número y el visor no lo reconocía. Ahora se usa `place_rank`.
- Un punto de Los Ríos o de Biobío dentro del recuadro recibía una respuesta como si fuera de la región.
- El texto que se comparte no llevaba el enlace al visor.
- El autocompletado contra Nominatim, que su política prohíbe, ya no existe.

## Por qué no se responde sobre una localidad

En las 236 localidades con más de una unidad censal viven 714.756 personas. El 37,1 % tiene otro nivel
que el centro de su localidad, y 45.984 están en nivel alto donde el centro no lo está.

## Límites de esta medición

- Los puntos del censo y el límite comunal son del mismo INE. El contraste independiente es SENAPRED:
  1.361 de sus 1.374 puntos caen en la comuna que declaran; los 13 restantes caen en la comuna vecina.
- Cada unidad censal se evalúa en un punto. En una entidad rural grande, eso no representa a todas las casas.
- El límite publicado se corre hasta 141 m por la simplificación. No sirve para resolver un deslinde.
- Nominatim encontró 13 de 25 localidades de más de 100 habitantes elegidas al azar. Es una muestra chica.
- No hay evidencia de que alguna solicitud por Ley 20.285 se haya enviado: el objetivo 1 se mide en lo
  que el visor entrega, no en lo que un organismo contestó.

## Abierto

1. **Fondo del mapa sin señal y política de OSM.** El visor está publicado y usa las teselas de OSM y
   Esri. La salida es un PMTiles propio (DIFUSION §3).
2. **181 de las 1.075 huellas del satélite están fuera de La Araucanía** (unas 772 de 5.768 ha, contando
   solapes). Las 5.082 ha del README se presentan como dato de la región: hay que recalcularlas.
3. `ang.html`, en la raíz, es una página de Google Drive guardada por error. Nadie la usa.
