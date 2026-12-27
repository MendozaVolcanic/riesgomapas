# Traspasos anteriores de riesgomapas

Textuales y completos, el más nuevo arriba. El vigente está en [`PROXIMA_SESION.md`](PROXIMA_SESION.md).

## Histórico. Estado al 27-dic-2026, 07:55, cierre de la sesión 6: v48 lista en rama, sin publicar

Main sigue en `c7424a7` y el sitio en v47. Todo lo nuevo está en `claude/s6-puntos-ciegos-visor`, que ya junta los PR #24, #25 y
#26 y el cierre de la 5. No se abrió su pull request. La sesión 6 no trabaja más: sigue la 7. Nicolás autorizó el 27-dic-2026
trabajar sin consultas hasta las 10:00 de ese día, y unir y publicar lo que pase las pruebas y la revisión.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Puntos ciegos 1 a 4 y 6 a 10 | en la rama | sin verde; calles anegadas en capa propia; el mapa enciende lo que decidió; 180 zonas sin amenaza declarada, aparte; hoja de una página con mapa; KML con color |
| Punto ciego 5, comunas sin mapa | en la rama | cartas del SHOA, tesis de Curanilahue y estudio del Andalién enlazados: `config/mapas_de_otros.yaml` |
| Estilo visual | en la rama | [`2026-12-27-estilo/DECISION.md`](auditorias/2026-12-27-estilo/DECISION.md), con las tres direcciones |
| Zonas de la DGA en Biobío | en la rama | 19 zonas de 17 comunas; Santa Juana, Quilaco, San Rosendo y Quilleco no tenían ninguna. Error ±170 m. No suben el nivel |
| Planes de Quillón y Quirihue | en la rama | 132 zonas, no rigen; error 8,9 m, y 4,9 a 12,4 m |
| pytest | **pasa** | 269 pasan; la que falló (estilo del KML) se corrigió y pasa |
| `auditoria_datos.py` | **pasa** | tres regiones, sin hallazgos altos |
| `auditoria_e2e.py`, celular | 119 bien y 1 hallazgo corregido | contaba 11 descargas y ahora son 13 |
| `auditoria_e2e.py`, computador | **se cayó, no aprobado** | `Timeout 5000ms` en la línea 255, el punto «Auditoría borde» |
| `auditoria_regiones.py` | **no corrió** | esperaba en la fila y se retiró |
| Tres correcciones de texto y leyenda | en la rama, **sin ver en navegador** | se hicieron después de las capturas |
| Auditoría de lo publicado, con agentes nuevos | lanzada y detenida, sin resultado | [`ENCARGOS.md`](auditorias/2026-12-27-datos-publicados/ENCARGOS.md) |
| `ang.html` | borrado, commit propio | en la rama |

Capturas de antes y después: `C:\Users\nmend\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_e9e9879f-8e6a-43da-9173-946d8e7f1eb8\estilo\`
(`antes`, `despues` y `tres_direcciones.png`).

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire | 25-dic |
| 2 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 3 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Guion: `docs/auditorias/2026-12-26-puntos-ciegos/GUION_PRUEBA_CON_PERSONAS.md` | 26-dic |
| 4 | Archivar cinco sesiones terminadas que la app no dejó archivar sola | Sí, a mano: la 3, la 4, «Volcanología riesgomapas documentación», «arreglos de la auditoría del 15-nov» y «Fondo de mapa propio (PMTiles)» | 27-dic |
| 5 | ¿Se muestra la capa de campamentos? Expone a los más vulnerables y no sirve para comprar | Dejarla apagada, como está, y decidirlo con las pruebas con personas | 27-dic |
| 6 | Pedir permiso al SHOA para publicar sus zonas de tsunami | Sí: es lo que más gente cubre en la costa. Mientras tanto, enlazadas | 27-dic |
| 7 | Si todo lo cercano está «solucionado» según SENAPRED, el nivel baja de alto a medio. ¿De acuerdo? | Sí: se inundó, pero no es lo mismo que uno pendiente | 27-dic |

### c. Lo aprendido

- **Mirar la captura sigue encontrando lo que las pruebas aprueban.** En Quilaco la leyenda decía «no hay nada marcado» con la
  mancha a la vista: preguntaba al mapa a medio mover.
- **Una variable de estilo sin definir no da error.** `--acento` no existía y anulaba varias reglas en silencio.
- Un archivo por partes: bajar primero la que trae el índice evita bajar todo.
- Archivar una sesión arrastra a sus laterales terminadas, aunque a esa se le haya negado el permiso.
- **Qué trabó:** la fila de CPU, con unos 20 trabajos de otros proyectos: tres capturas esperaron más de cuatro horas. La fila no
  respeta el orden de llegada. Conviene juntar varias comprobaciones en un trabajo y dejarlo en la fila temprano.

### d. Problemas abiertos

- SOSPECHA: la caída en computador es por el equipo cargado; en celular esa comprobación pasó. Falta repetirla.
- CONFIRMADO: 128 de las 614 zonas de Biobío y 2 de las 171 de La Araucanía no traen año.
- CONFIRMADO: el instrumento `pC_capas_se_entienden.py` se cuelga a veces y su defecto «toque» no está probado. No usarlo como aprobación.
- CONFIRMADO: de PRICH-R, unas 1.800 ha caen en la otra orilla, con aviso. La Resolución 1151 de 2025 modificó el plan en Las Cruces
  y no se encontró un plano corregido.
- CONFIRMADO: Quirihue tiene informe desfavorable de la SEREMI de Vivienda (junio de 2025). Comprobar que la ficha lo diga.
- CONFIRMADO: la DGA no declara la licencia de sus zonas. Se muestran y no se ofrecen para descargar, igual que el modelo regional.
- Sin hacer: Pinto (receta en `planos_nuble.md`) y Yungay, que mezcla inundación con flujos de barro. Concepción, Chiguayante, Lota y
  Curanilahue siguen sin zona propia: tienen enlaces. El Andalién (INH 2015) es el mejor candidato para Concepción.
- Safari en iPhone: sin probar. Google Earth: no se abrió con los KML nuevos.
- Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.
- `D:\tmp_permisos` y `D:\tmp_permisos_dom`: ahora están en `D:\claude\riesgomapas\`; no se usan.

Notas de las laterales (`planos_nuble.md`, `dga_sit449_hallazgos.md`, `zonas_dga_control`):
`C:\Users\nmend\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_2e514d3d-81a4-48f8-ac24-d30351de75be\`.

### e. Cerrado, no rehacer

- Del bloque anterior: Cobquecura ZRI es de río (memoria del plan, página 43). Galvarino dice 1:2.000. La entrega posterior de
  Pitrufquén es el mismo dibujo. Collipulli no suma doble a las personas. La comprobación de planos repetidos ya mira zonas.
- El modelo regional no es de 35 m: el lado mediano mide 364 m, y ninguno de 34.488 mide 70 m o menos.
- Dirección C del estilo (regla de río): parece medir la altura del agua.
- Worktrees de otros proyectos sin uso hace 30 días: ninguno de los 39 registrados cumple. Tabla en `worktrees_viejos.md`, en las notas de la sesión 5.
  La app cuenta 128, casi todos de Goes: esa diferencia no se explicó.

### f. Prompt para la próxima sesión

```
Título: 7 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; que https://mendozavolcanic.github.io/riesgomapas/sw.js responda en v47.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md, en la rama claude/s6-puntos-ciegos-visor. Sigue en ella.
3. Pon ya en la fila de CPU, en segundo plano: auditoria_e2e.py --solo escritorio, --solo movil, auditoria_regiones.py y
   vS_capturas_estilo.py. No toques web/ mientras corren. Entretanto lanza los dos auditores de ENCARGOS.md.
4. Comprueba y arregla lo que encuentren. Mira las capturas como quien va a comprar un terreno.
5. Con todo en verde: pull request, unir, cerrar los PR 24, 25 y 26 si quedaron contenidos, y comprobar el sitio en v48.
6. Después: Andalién para Concepción, Pinto, y lo del punto d. Quita los worktrees propios ya unidos.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; subir VERSION en web/sw.js; navegador por la fila de CPU. No enviar solicitudes ni mensajes a terceros.
Si no alcanza, corta entre dos etapas y /cierre.
```

---

## Histórico. Estado al 27-dic-2026, cierre de la sesión 5: tres regiones publicadas en v47

Main `c7424a7`, sitio en v47, comprobado. La sesión 5 no trabaja más; sigue la 6, que es la coordinadora. Este bloque va en la rama
`claude/cierre-sesion-5`, sobre main. Nicolás autorizó el 27-dic-2026 a trabajar sin consultas hasta las 10:00 de ese día y a unir y
publicar lo que pase las pruebas y la revisión.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Selector de región y uso sin señal por región | publicado | PR #17 |
| Biobío, años de los planes de Ñuble, plano PRICH-R | publicado | PR #21, que junta #18, #19 y #20 |
| Planos de anteproyecto: sólo zonas de agua, vectorizadas | publicado | PR #22, 54 zonas de 6 comunas; los 20 PNG se borraron en el #23 |
| Todas las capas dicen qué son al tocarlas | publicado | `web/globos.js` |
| Auditoría de puntos ciegos y búsqueda de mapas | **en curso** | worktree `puntos-ciegos-2a0c10`, commit local `7edd0f2` **sin subir**; falta la corrida final de su instrumento. Bajó 1,3 GB a `data/raw/levantamiento_2026-12_puntos-ciegos/` |
| Pruebas de lo publicado | pasan | pytest 232; `auditoria_e2e.py` y `auditoria_regiones.py` sin hallazgos en el PR #22 |
| Worktrees viejos | quitados, unos 6,5 GB | queda sólo `puntos-ciegos-2a0c10` |

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire | 25-dic |
| 2 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 3 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. El guion lo deja la auditoría de puntos ciegos | 26-dic |

`ang.html`, en la raíz, es una página de Google Drive guardada por error y nadie la usa: se puede borrar en un commit propio.

### c. Lo aprendido

- **Una prueba en verde no dice que se entienda.** Más de 300 comprobaciones pasaban con 20 mapas de uso de suelo sin leyenda que
  parecían zonas de riesgo. La captura existía y nadie la miró. Regla: toda capa se mira como quien va a comprar un terreno, y en
  el mapa va sólo lo que tiene relación con inundación.
- **El residuo de la grilla no prueba que el plano esté en su lugar.** Dos hojas estaban corridas 24 y 31 m con 0,2 m de residuo.
  Comprobar siempre contra calles que no participaron.
- **Un embalse que se llena se ve igual que una inundación** en el radar: Ralco era 495 de 914 ha en junio de 2023.
- **Al juntar ramas se regeneran los agregados.** El inventario de Biobío decía cero hectáreas con agua y ninguna prueba lo vio.
- `wait_for_function` de Playwright no espera un predicado `async`: usar `esperar()` de `tests/auditoria_regiones.py`.
- Un clic lento puede ser el equipo cargado: se mide contra la versión publicada, alternándolas. El plazo es 20 s.
- Las cachés del navegador son de todo `mendozavolcanic.github.io`: sólo se borran las propias.
- Un archivo de datos nuevo no existe sin señal hasta correr `scripts/30_regiones.py`.
- **Qué trabó:** la fila de CPU, compartida con otros proyectos, y una sesión demasiado larga (más de 600 mil tokens).

### d. Problemas abiertos

- CONFIRMADO: once comunas de Biobío no tienen zona de inundación publicada, entre ellas Concepción, Chiguayante, Lota y Curanilahue.
- CONFIRMADO: en San Pedro de la Paz varias zonas residenciales son «de riesgo» sin que la ordenanza diga de qué; el tipo es el de la
  capa nacional del MINVU y la ficha lo avisa.
- CONFIRMADO: de PRICH-R, unas 1.800 ha caen en la otra orilla, fuera de las dos comunas (van con aviso). La Resolución 1151 de 2025
  modificó el plan en los predios del relleno Las Cruces y no se encontró un plano corregido.
- CONFIRMADO: Pitrufquén tiene una entrega de planos posterior que no está incluida.
- CONFIRMADO: 128 de las 614 zonas de Biobío no traen año. En Collipulli, 5 zonas suman doble en los conteos (ZR-2 y ZR-5 sobre el
  mismo suelo, así las publica el MINVU).
- CONFIRMADO: la escala de Galvarino sale como «62.0» en vez de 1:2.000: faltan comillas en la configuración.
- CONFIRMADO: la comprobación «planos, ninguno duplicado» de `auditoria_datos.py` ya no mira nada, porque no quedan PNG.
- Safari en iPhone: sin probar. «Encender todo» tarda entre 1,7 y 4,3 s en un computador cargado: falta medirlo en un celular barato.
- SOSPECHA: en Cobquecura la zona ZRI podría ser de mar y no de río.
- `D:\tmp_permisos` y `D:\tmp_permisos_dom` son de este proyecto (permisos de edificación, 9-ago) y no se usan; otra sesión ordena `D:\`.

### e. Cerrado, no rehacer

- El datum de PRICH-R es WGS 84: 5 m contra calles, y 431 m si fuera PSAD56.
- El visor nuevo no es más lento que la v43: con el equipo al 100 %, 6,45 s contra 6,65 s en el peor clic.
- Las 5 áreas repetidas de Collipulli no son un error nuestro.
- El MINVU no publica PRICH-R con zonas de inundación: sus capas de ese plan son de 2007.

### f. Prompt para la próxima sesión

```
Título: 6 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; que https://mendozavolcanic.github.io/riesgomapas/sw.js responda en v47.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md (está en claude/cierre-sesion-5). Parte una rama desde ahí.
3. Auditoría de puntos ciegos: recibe su informe, comprueba los hallazgos y arregla primero los que más pueden engañar a alguien.
4. Estilo visual del visor, en computador y celular, sin perder claridad, contraste ni uso sin señal.
5. Mapas que faltan: los que la auditoría encontró, por valor y esfuerzo, partiendo por las comunas sin ninguno.
6. Lo chico del punto d, y ang.html.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; subir VERSION en web/sw.js; navegador por la fila de CPU, en segundo plano, sin tocar web/ mientras corre;
mirar las capturas antes de publicar. No enviar solicitudes ni mensajes a terceros. Si no alcanza, corta entre dos etapas y /cierre.
```

---

## Histórico. Estado al 25-dic-2026, cierre de la sesión 4: archivos por región y datos de Ñuble, unidos; falta el selector

PR #16 unido (aprobado por Nicolás el 25-dic-2026): main `2760390`, sitio en v42, comprobado con ocho direcciones que abren.
El plan para varias regiones ([`PLAN_VARIAS_REGIONES.md`](PLAN_VARIAS_REGIONES.md)) también está aprobado, con dos decisiones
incluidas: un solo visor con selector, y preguntar la región la primera vez. Este bloque va en la rama
`claude/cierre-sesion-4`, un commit sobre main. Nada quedó corriendo. Sigue la sesión 5; la 4 no trabaja más.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Etapa 1: configuración y carpetas por región | hecha | los archivos de datos de La Araucanía se movieron con la misma huella; `config/regiones/`, `scripts/comun.py` |
| Etapa 2: Ñuble, límites y censo | hecha | 21 comunas, 508.206 personas |
| Etapa 2: Ñuble, planes reguladores | hecha | 116 zonas en 7 comunas (74 de anegamiento, 42 de desborde), `scripts/geoide_nuble.py` |
| Etapa 2: Ñuble, puntos críticos | hecha | 379 de desborde |
| Etapa 2: Ñuble, mapa de calles | hecha | 1,6 MB de base y 7,0 MB de detalle |
| Etapa 2: Ñuble, satélite | hecha: 920 ha el 26-jun-2023 y 103 ha el 25-ago-2023, por separado | `web/data/nuble/sar/` |
| Etapa 3: selector y descarga sin señal por región | **diseñada, sin escribir** | `PLAN_VARIAS_REGIONES.md` §8 |
| Cuatro fuentes sin abrir | abiertas | INVENTARIO §1.2f |
| Áreas de riesgo por fenómeno en la portada | hecho | 118 de río, 32 de napa, 19 de anegamiento y 2 de mar; v42 |
| Pruebas | navegador 216 en computador y 110 en celular, sin hallazgos (antes de cambiar el color del borde de la huella y una palabra); pytest 197; `auditoria_datos.py` 158 OK y 1 aviso medio de antes | corridas del 25-dic |

**El visor todavía no ofrece Ñuble.** Los datos están publicables, pero nadie los lee hasta la etapa 3.

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | ¿Quién firma las solicitudes? | Alguien que no trabaje en un organismo público, partiendo por Freire |
| 2 | ¿Borrar `ang.html` de la raíz? | Sí: el visor no lo usa. Mirar antes qué es |
| 3 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos |

### c. Primer paso: ordenar la carpeta principal, una sola vez

La copia principal sigue en la rama `claude/publicar-planos-y-descarga`, ya unida. Los archivos que no van en git están con la
ruta antigua. Al pasarla a main hay que **moverlos, no borrarlos**, y comprobar que el destino no exista:

| De `data/processed/` | A `data/processed/araucania/` |
|---|---|
| `censo/censo-2024-araucania.geojson` | `censo/censo-2024.geojson` |
| `sar/`, `gore/`, `verificacion/`, `auditoria/`, `paquete_*` | mismo nombre |
| `jrc/araucania_rp<N>.tif` | `jrc/rp<N>.tif` |
| `georreferenciado/*.tif` | `georreferenciado/` |

Sin eso, el script 14 baja todo de nuevo. Lo de Ñuble (`censo/` y `sar/`) está sólo en el worktree
`.claude/worktrees/varias-regiones/data/processed/nuble/`: copiarlo a la principal antes de quitar ese worktree. Se puede
regenerar, pero el satélite demora unos 20 minutos.

### d. Lo aprendido

- SENAPRED escribe «Trehuaco» en los puntos y «Treguaco» en su tabla de códigos: la comuna quedaba partida en dos, sin error. Lo
  cazó una prueba que compara las comunas entre fuentes (`tests/test_regiones.py`).
- «193 polígonos de riesgo» no son 193 de inundación: 78 eran de incendio forestal. Mirar la clase antes de anotar un conteo.
- En un worktree falta `data/raw`: se apunta con `RIESGOMAPAS_RAW`. Las pruebas de navegador necesitan `PYTHONIOENCODING=utf-8`
  si la salida va a un archivo; sin eso se caen a mitad de camino.
- Una huella casi vacía puede ser falta de pasadas y no falta de agua: agosto daba 3 ha porque al catálogo le faltan dos fechas de
  la órbita 91. Con `pre_excluir` se usa referencia más antigua sin la pasada de la crecida anterior.
- El arnés `fA_harness_evaluar.js` no cargaba desde que existe `fondo.js`. Arreglado.

### e. Problemas abiertos

- CONFIRMADO: los polígonos de Ñuble no traen año. Hay de dónde sacarlo: PLAN §9.
- CONFIRMADO: `scripts/10_exportar_superposiciones.py` usa dos nombres que no define (`destino_dir`, `reportes`) y se caería al
  correr. Viene de antes; no se tocó.
- CONFIRMADO: al volver a correr el 06 en La Araucanía, los 35 polígonos de Lumaco ganan su dato de trámite ambiental.
- CONFIRMADO: la foto de agosto es del 25 y las evacuaciones fueron el 20 y 21. Esas 103 ha son un mínimo, no la crecida.
- SOSPECHA: que en Cobquecura la zona ZRI sea de río y no de mar. Está en desembocaduras y el plan no lo dice; se siguió la clase
  del MINVU.
- El token de GitHub sigue en `settings.json` y en seis copias. Sólo Nicolás puede revocarlo.
- Safari en iPhone: sin probar.
- CONFIRMADO: la ficha de riesgomapas en `MAPA_WORKSPACE.md` dice que no tiene repositorio ni sitio. Está vieja.

### f. Cerrado, no rehacer

- Las cuatro fuentes de INVENTARIO §1.2f. El análisis del MOP no trae coordenadas: no volver a abrirlo.
- Las «zonas de protección de drenajes» de nueve planes de Ñuble no son área de riesgo. Decidido zona por zona.
- Los polígonos de La Araucanía no cambiaron al moverlos: misma huella en todos.
- Agosto de 2023 con una sola órbita daba 3 ha y era falta de pasadas; con las dos da 103.

### g. Prompt para la próxima sesión

```
Título: 5 Riesgomapas: selector de región
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica: git status -sb; git fetch; git ls-remote origin -h refs/heads/main refs/heads/claude/cierre-sesion-4;
   gh pr list; que el sitio responda en v42.
2. Lee CLAUDE.md, REGLAS.md, el primer bloque de docs/PROXIMA_SESION.md (está en claude/cierre-sesion-4) y
   docs/PLAN_VARIAS_REGIONES.md, sobre todo §4 y §8.
3. Ordena la carpeta principal como dice el punto c. Trabaja en una rama nueva desde claude/cierre-sesion-4.
4. Etapa 3, ya aprobada: selector y descarga sin señal por región, según §8. Correr 29 y 30. La prueba que no puede faltar:
   instalar la versión publicada, guardar una zona, actualizar, cortar la señal y consultar.
5. Después, en este orden: año de los planes de Ñuble (§9), Biobío en otro pull request, digitalizar PRICH-R.
6. Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se toca; sin guiones largos; español de Chile
   con tú; git add por archivo; subir VERSION en web/sw.js; navegador por la fila de CPU, en segundo plano y con
   PYTHONIOENCODING=utf-8. No unir a main sin el sí de Nicolás. No enviar solicitudes.
7. Si no alcanza: corta entre dos etapas y haz /cierre.
```

---

## Histórico. Estado al 25-dic-2026, cierre de la sesión 3: Galvarino y Curarrehue publicados, descargas, y Biobío y Ñuble medidos

El PR #14 está unido (aprobado por Nicolás el 25-dic-2026): main `0de2063`, sitio en v40. Lo de abajo va en el PR #15
(rama `claude/publicar-planos-y-descarga`), unido en este cierre (aprobado por Nicolás el 25-dic-2026): sitio en v41.
Sigue la sesión «4 Riesgomapas: Ñuble y Biobío». La sesión 3 no trabaja más.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Galvarino y Curarrehue en el visor | hecho | `publicar` en `config/planos_escaneados.yaml`; 140 polígonos derivados |
| Clase alta y media, distinto tono | hecho | `web/app.js`, capa `lam-fill` |
| Descarga de polígonos | hecho | `scripts/29_descargas.py`, `tests/test_descargas.py`, página de documentos |
| Tabla de comunas del README | recontada sobre lo fluvial | README |
| Biobío y Ñuble | **sólo medido** | INVENTARIO §1.2f |
| Pruebas | pytest 186; navegador 216 en computador y 110 en celular, sin hallazgos (antes de cambiar el color del borde de la huella y una palabra); `auditoria_datos.py` 158 OK y 1 aviso medio de antes | corridas del 25-dic |

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | ¿Partir por Biobío o por Ñuble? | Ñuble: 21 comunas y un tercio menos de datos que ordenar. Sirve para probar el visor con dos regiones |
| 2 | ¿Un visor con selector de región, o un sitio por región? | Uno solo con selector: cada persona baja sólo su región |
| 3 | ¿Quién firma las solicitudes? | Alguien que no trabaje en un organismo público, partiendo por Freire |

Pendiente que no depende de una decisión, por si la sesión 4 tiene un hueco:
- El visor llama «áreas de inundación» a 171 polígonos que son 118 de río, 32 de napa, 19 de anegamiento y 2 de costa.
- Leer los informes del MOP 2015-2025 de Biobío y Ñuble, y buscar el de La Araucanía, que da 404 con ese nombre.
- `ang.html` en la raíz: borrarlo necesita el sí de Nicolás. Safari en iPhone: sin probar.
- Avisarle a Nicolás del token de GitHub en `settings.json`: no se revisó en esta sesión.

### c. Lo aprendido

- El escritor de KML corre los valores de columna si la tabla trae más campos que nombre y descripción, y no falla: sólo
  avisa. Contar elementos y superficie no lo detecta; hay que comparar atributos.
- Antes de crear una rama después de unir, volver a traer `origin/main`: la copia local quedó un paso atrás.

### d. Problemas abiertos

- CONFIRMADO: los scripts tienen `araucania` escrito en nombres de archivo y límites. Es el primer trabajo para sumar otra región.
- CONFIRMADO: la capa del Gobierno Regional de 2016 no declara licencia. Se muestra, pero no se ofrece para descargar.
- Siguen abiertos los del punto d del bloque anterior, salvo la tabla del README y el tono de las clases.

### e. Prompt para la próxima sesión

```
Título: 4 Riesgomapas: Ñuble y Biobío
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica: git status -sb; git ls-remote origin -h refs/heads/main; gh pr list; pytest repartido en 3 procesos.
2. Lee CLAUDE.md, REGLAS.md, este bloque y docs/INVENTARIO_FUENTES.md §1.2f.
3. Escribe primero el plan para varias regiones: configuración por región, nombres de archivo, límites, fondo de mapa
   (cuánto pesa), selector en el visor y qué baja cada celular. Espera el sí de Nicolás antes de tocar el visor.
4. Después, Ñuble: scripts 16 y 24 (censo y límites), 01, 05, 06, 27 y 14 con las crecidas de junio y agosto de 2023.
   Cada capa con su procedencia; lo que falte se dice, no se rellena.
5. Abre las fuentes sin abrir de §1.2f y anota las que no rindan.
6. Reglas: las de siempre en este traspaso. No unir a main sin el sí de Nicolás. No enviar solicitudes.
```

---

## Histórico. Estado al 25-dic-2026, tercer cierre: solicitudes y huella listas, dos planos nuevos; PR #14 abierto, sin unir

Rama `claude/objetivo-originales-solicitudes`. Main sigue en `c7132e4` y el sitio en v38. Nada quedó corriendo.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Solicitudes por Ley 20.285 | **terminado, ninguna enviada** | `docs/SOLICITUDES_TRANSPARENCIA.md`: 6 organismos, 32 municipios y el encargo para universidades |
| Códigos del Banco de Proyectos | los 14 que se citan, cotejados uno por uno; los otros de `hallazgos_F.json`, no | `cotejo_bip.json` |
| Huella del satélite | **terminado: 4.303 ha**; era 5.082 | `scripts/14_sar_huella_observada.py`; todo el repo corregido |
| Galvarino | ubicado con 12 cruces de calles, error 1,7 m más 1,9 m de borde | `config/planos_escaneados.yaml` |
| Curarrehue, página 30 | ubicado, error 23 m más 10 m de borde: al límite de lo que se acepta (25 m) | igual |
| Vista previa de los planos | lista, **sin publicar** | `python tools/vista_previa_planos.py --servir` |
| Pruebas | pytest 176; navegador 214 y 109 sin hallazgos; celular 0; `auditoria_datos.py` 158 OK y 1 aviso medio de antes | corridas del 25-dic, tarde |
| Service worker | v40 | `web/sw.js` |

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir el PR #14? Vuelve a publicar el sitio | sí / esperar | Unir: corrige una cifra inflada y el estado de cinco planes, y activa los enlaces a las 92 copias |
| 2 | ¿Publicar Galvarino y Curarrehue? | los dos / sólo Galvarino / ninguno | Los dos, después de mirar la vista previa: hoy no hay polígonos para esos pueblos |
| 3 | ¿Publicar Loncoche y Trovolhue? | sí / no | **No. Cambió la recomendación**: el Ministerio ya los publica y el visor ya los muestra |
| 4 | ¿Quién firma y envía las solicitudes? | una persona / estudiantes | Partir por Freire, con alguien que no trabaje en un organismo público |
| 5 | F-104, semáforo único | esperar / rediseñar | Esperar más eventos documentados |

### c. Lo aprendido

Del proyecto:
- **Antes de digitalizar un plano, ver si la capa oficial ya lo trae.** Loncoche y Trovolhue ya estaban. Sirvió de
  comprobación: Trovolhue coincide en 94 % con lo del Ministerio. Loncoche se aparta entre 15 y 72 m (mediana, según el
  polígono), más de lo que declaramos. No se sabe cuál de los dos dibujos está corrido.
- **En Galvarino, el texto y el dibujo no dicen lo mismo.** La norma habla de lo que está bajo la cota 96: 20,6 ha. El
  achurado cubre 12,3 y deja afuera la plaza y varias manzanas. Van las dos zonas, separadas.
- Una lámina de SIG con un solo rótulo por eje se puede ubicar: norte arriba, una escala, y las calles dan el resto.
- El fondo de mapa propio se lee con GDAL (`pyogrio`), sin instalar nada.
- Tres códigos del Banco de Proyectos estaban anotados al organismo equivocado.

Reglas generales del workspace (propuesta para `GUIA_MAESTRA_AUDITORIAS.md`):
- Ampliar la zona de trabajo de un script invalida su caché sin avisar. El 14 empezó a bajar todo de nuevo por 0,1° de
  cordillera agregados el 24-dic; se detuvo antes de pisar nada.
- Una prueba que «termina bien» puede no haber corrido: el pytest con `-n 3` falló al partir y la tarea salió en 0.

### d. Problemas abiertos

- CONFIRMADO: la figura 13 de Curarrehue mide 100 ha de susceptibilidad alta y el texto del estudio dice 146,3. La escala
  calza con el río, las calles y la laguna, así que no se tocó. Puede que el texto cuente un tramo más largo.
- CONFIRMADO: el mapa pinta igual la clase alta y la media de una lámina derivada. En Curarrehue se nota.
- CONFIRMADO: el radar no miró la franja entre 70,90° y 70,83° O. Una corrida normal del script 14 baja todo de nuevo.
- CONFIRMADO: los puntos de drenaje sí se concentran a 1 km de la huella (×1,4), no a 300 m (×0,8). El README ya lo dice.
- CONFIRMADO: la tabla «Comunas con más puntos críticos» del README no calza con `estado-comunas.json` (Temuco 72 contra 0,
  Purén 64 contra 10). Parece ser de antes de acotar a lo fluvial. No se tocó.
- CONFIRMADO: el visor llama 171 «áreas de inundación» a polígonos que son 118 de río, 32 de napa, 19 de anegamiento y 2
  de costa. El README ya lo separa.
- SOSPECHA: que el plan nuevo de Freire esté vigente. Es la primera solicitud a enviar.
- SOSPECHA: cómo figura cada organismo en el Portal de Transparencia. No se comprobó.
- SOSPECHA: Safari en iPhone, y el token de GitHub en `settings.json`. No se miraron.
- `ang.html` sigue en la raíz; borrarla necesita el sí de Nicolás.

### e. Cerrado, no rehacer

- Datum de Loncoche y Trovolhue: PSAD56. Galvarino y Curarrehue van directo contra las calles.
- Diario Oficial de Galvarino: el artículo 3 dice sólo «Zona potencialmente Inundable, bajo la cota 96». La memoria (40 páginas) no se releyó.
- El límite del INE simplificado y el original dan la misma superficie de huella: 4.305 y 4.304 ha.

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main
   refs/heads/claude/objetivo-originales-solicitudes; gh pr list; pytest repartido en 3 procesos (no hay xdist).
2. Lee CLAUDE.md, REGLAS.md, este bloque y docs/SOLICITUDES_TRANSPARENCIA.md.
3. Según lo que Nicolás haya decidido en la tabla b:
   a) Publicar Galvarino y Curarrehue: pasar los campos de tools/vista_previa_planos.py al script 19, que escribe
      web/data/laminas/vectorizadas.geojson; correr 21 y 22; distinguir por color la clase alta de la media.
   b) README: tabla de comunas con más puntos críticos, contra estado-comunas.json.
   c) Si se enviaron solicitudes: anotar las respuestas como dice la sección 5 del documento, sin nombres.
4. Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se toca; sin guiones largos; español de
   Chile con tú; git add por archivo; subir VERSION en web/sw.js; auditoria_datos.py al tocar datos; no unir a main sin
   el sí de Nicolás; no enviar solicitudes ni mensajes.
5. Si no alcanza: corta entre dos ítems y haz /cierre.
```

---

## Histórico. Estado al 25-dic-2026, segundo cierre: PR #14 abierto, sin unir

Rama `claude/objetivo-originales-solicitudes`, que parte de `cierre-25dic`. Main sigue en `c7132e4` y el sitio en v38.
Nada quedó corriendo. Las obras del Banco de Proyectos se consultan por código en
`https://bip.ministeriodesarrollosocial.gob.cl/bip2-consulta/`, sin clave; montos en miles de pesos, sin año de moneda.
Mercado Público no se leyó.

### a. Todo en una pantalla

| Ítem del encargo | Estado | Evidencia |
|---|---|---|
| a) Objetivo principal en README, PROPUESTA y DIFUSION | terminado | commit `802be52`; los tres sin guiones largos |
| b) Copias de originales | terminado: **92 aptas, 21 retenidas** | `docs/auditorias/2026-12-25-levantamiento/REVISION_ORIGINALES.md`, `config/originales_revision.yaml` |
| c) Búsqueda de §1.2d | casi: portal oficial, OCR y tesis cerrados; obras bajadas sin llevar al visor | INVENTARIO §1.2e; `hallazgos_F.json` (221 registros) |
| d) Encargo para universidades y solicitudes | **no empezado** | la materia prima está en el punto e de este bloque |
| e) Georreferenciar | Loncoche y Trovolhue listos, **sin publicar**; falta Curarrehue y apareció Galvarino | `scripts/28_planos_escaneados.py`, commit `c9f869e` |
| f) Huella del satélite dentro de la región | **no empezado** | README sigue diciendo 5.082 ha |
| Pruebas | pytest 165; navegador 214 y 109 sin hallazgos; `auditoria_datos.py` 157 OK y los 2 avisos medios de antes | corridas del 25-dic |
| Service worker | v39, porque cambiaron los datos de planes | `web/sw.js` |

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Publicar copias: **resuelto** | aprobado por Nicolás el 25-dic-2026 | 92 publicadas en la release `originales`, huellas comprobadas. Las 21 retenidas, sólo con enlace. Los enlaces salen en el visor al unir el PR #14 |
| 2 | ¿Unir el PR #14? Vuelve a publicar el sitio | sí / esperar a d), e) y f) | Unir: corrige el estado del plan de cinco comunas y no publica copias ni polígonos nuevos |
| 3 | ¿Publicar los polígonos de Loncoche y Trovolhue? | sí / no | Sí, cuando alguien mire los dos PNG: el borde está dibujado a mano |
| 4 | F-104, semáforo único | esperar / rediseñar | Esperar más eventos documentados |

### c. Lo aprendido

Del proyecto:
- **Una página con texto puede traer una imagen con datos personales.** El filtro leía el encabezado y daba por limpia la
  lista de asistencia. Las 10 copias escaneadas que se iban a mirar no tenían nada; el problema estaba en otras 21.
- **Los planos de los años 80 están en PSAD56 y no lo dicen.** Probar los tres datum contra las calles antes de digitalizar.
- El fondo de mapa propio sirve para comprobar planos sin red: trae las calles de OpenStreetMap.
- «Sólo límite urbano» no significa «sin zona inundable». Hay que leer la ordenanza: así apareció Galvarino.

Reglas generales del workspace (propuestas para `GUIA_MAESTRA_AUDITORIAS.md`):
- Una fuente oficial también se comprueba. El portal del Ministerio enlaza un decreto viejo como acto de inicio de 2026.
- Una aplicación web que da error suele tener una API detrás que responde si se le pide menos.

### d. Problemas abiertos

- CONFIRMADO: 181 de 1.075 huellas del satélite caen fuera de la región; las 5.082 ha están infladas. Además el resumen
  da 50,82 km² y las órbitas suman 57,8: es la unión, no un error.
- CONFIRMADO: la tabla «Comunas con más puntos críticos» del README no calza con `estado-comunas.json` (Temuco 72 contra 0,
  Purén 64 contra 10). Parece ser de antes de acotar a lo fluvial. No se tocó.
- CONFIRMADO: el visor llama 171 «áreas de inundación» a polígonos que son 118 de río, 32 de napa, 19 de anegamiento y 2
  de costa. El README ya lo separa.
- CONFIRMADO: el respaldo de la promulgación de Freire pide cuenta del Ministerio. No se sorteó.
- SOSPECHA: que el plan nuevo de Freire esté vigente. Si lo está, cambia la respuesta para 25.994 personas.
- SOSPECHA: los códigos y montos del Banco de Proyectos. Los trajo un agente desde los datos bajados; no se cotejó ninguno.
- SOSPECHA: Safari en iPhone, y el token de GitHub en `settings.json`. No se miraron.
- `ang.html` sigue en la raíz; borrarla necesita el sí de Nicolás.

### e. Materia prima para las solicitudes (ítem d)

Plazo de 20 días hábiles, Ley 20.285. Una por organismo. No enviar ninguna: sólo dejarlas redactadas.

| A quién | Qué pedir |
|---|---|
| Seremi de Vivienda | Resolución que promulga el plan de **Freire** (29-may-2025) y su publicación; archivos digitales de áreas de riesgo de todos los planes |
| Municipalidad de **Galvarino** | Plano digital de 1995 y referencia de la cota 96; estudio de riesgos del plan que quedó en 2015 |
| Municipalidad de **Teodoro Schmidt** | Los KMZ de su plan de emergencia y el estudio de riesgos del plan rechazado en 2024 |
| Municipalidad de **Saavedra** | Acuerdo del concejo que desiste (feb-2023), y si hay un proceso nuevo |
| DOH, MOP | Estudios hidráulicos de estas iniciativas: 30101997 (Cruces y Loncoche), 30106352 y 20178162 (Cautín urbano), 30370369 (Labranza), 30078294 (Cholchol), 30099413 (Lumaco), 30101720 (plan maestro Purén y Lumaco), 30099387 (Cautín y Traitraico), 40073569 (Comuy) |
| Gobierno Regional | Productos de 40002799 (plan maestro del Cautín), 40043587 y 50001079 (cuenca del Imperial), 20094228 (carta de riesgo de inundación, 1997) |
| Municipalidad de Temuco | 20132924: catastro de sectores inundables de Labranza, 1998 |
| DGA y DOH | Estudio de deslindes y zonas de alto riesgo del Imperial (1995); defensas de 1995 en Lautaro, Galvarino y Nueva Imperial |
| Las diez comunas sin plan | Cualquier estudio de inundación que tengan, y qué dicen hoy sus certificados sobre el tema |

### f. Cerrado, no rehacer

- Las 43 páginas sin texto de las 113 copias: ninguna trae datos de vecinos.
- Datum de Loncoche y Trovolhue: PSAD56. Queda un corrimiento de 17 y 18 m, medido contra calles y descontado; error de
  ubicación 3,4 y 9,0 m, más 6,0 y 4,7 m estimados por dibujar a mano.
- Tesis con mancha ubicada: ninguna en lo que se pudo consultar. Lista de lo que no abrió, en `sin_resultado_E.json`.
- Overpass no respondió esa noche: usar las calles del fondo propio.
- Catripulli ya está en el visor, desde una lámina de 2025.

### g. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main
   refs/heads/claude/objetivo-originales-solicitudes; gh pr list (se espera el 14 abierto); pytest en 3 procesos.
2. Lee CLAUDE.md, REGLAS.md, este bloque, docs/INVENTARIO_FUENTES.md §1.2e y
   docs/auditorias/2026-12-25-levantamiento/REVISION_ORIGINALES.md.
3. Sigue en la misma rama si el PR 14 no está unido; si lo está, rama nueva desde main. En este orden:
   a) d del encargo: docs/SOLICITUDES_TRANSPARENCIA.md con la tabla del punto e redactada, comuna por comuna, y el
      encargo para estudiantes. Antes, cotejar cada código del Banco de Proyectos en su ficha.
   b) f del encargo: recortar la huella al límite regional del INE y corregir el README, la guía y el inventario.
   c) Curarrehue p. 30 (un rótulo por eje: escala desde el río) y Galvarino (cruces de calles, plano 1:2.000).
   d) Con el sí de Nicolás: publicar los polígonos de planos escaneados.
4. Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se toca; sin guiones largos; español de
   Chile con tú; git add por archivo; subir VERSION en web/sw.js; auditoria_datos.py al tocar datos; no unir a main ni
   publicar copias sin el sí de Nicolás; no enviar solicitudes ni mensajes; lo que pide cuenta o verificación humana no
   se sortea.
5. Si no alcanza: corta entre dos ítems y haz /cierre.
```

---

## Histórico. Estado al 25-dic-2026, cierre: todo en main y publicado (v38)

El estado se fijó con trabajo en curso: la sesión del fondo sin señal estaba comprobando el sitio publicado, sin
cambios propios sin guardar. Este traspaso va en la rama `cierre-25dic`, sin unir.

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| PR #11 y #13 | unidos a main, `c7132e4`; aprobado por Nicolás el 25-dic-2026 | `gh pr list --state merged` |
| PR #12, fondo sin señal | cerrado: su contenido entró con el #13 | `git merge-base --is-ancestor` dio sí |
| Sitio publicado | v38, comprobado en navegador contra la dirección real | `vO_buscador.py --base https://mendozavolcanic.github.io/riesgomapas/`: 0 fallas |
| Pruebas antes de unir | pytest 156; e2e 214 y 109 sin hallazgos; `auditoria_datos.py` 157 OK y 2 avisos medios antiguos | corridas del 25-dic |
| Primer despliegue | falló por GitHub (no encontró el paquete recién subido); relanzado a mano, bien | corridas 51728615560 y 51729266834 |
| Salida cruda del levantamiento | rescatada de la carpeta temporal | `docs/auditorias/2026-12-25-levantamiento/` |
| 854 MB de documentos bajados | sólo en disco, fuera de git | `data/raw/levantamiento_2026-12/_busqueda/` |
| Copias de 113 originales (851 MB) | preparadas, **sin publicar** | `scripts/26_fuentes_y_originales.py --preparar CARPETA` |
| GPU en las pruebas de navegador | sin resultado, nada adoptado | `gpu_ensayo.py` no terminó |

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Publicar las 113 copias en una release de GitHub? | sí / sólo las que tienen texto revisable / no | Sí, después de mirar las 10 con páginas escaneadas: el filtro de RUT y correos no las puede leer |
| 2 | ¿Unir `cierre-25dic`? Sólo documentos, pero unir vuelve a publicar el sitio | sí / junto con el próximo PR | Junto con el próximo PR |
| 3 | F-104, semáforo único | esperar / rediseñar | Esperar más eventos documentados |

### c. Pedidos de la sesión que siguen sin respuesta completa

- **Alianza con universidades y estudiantes** para las solicitudes de transparencia: no se diseñó. Existe la materia
  prima (lista de qué pedir en INVENTARIO §1.2d). Falta el encargo para estudiantes y a quién proponérselo.
- **Búsqueda exhaustiva**: no lo fue. Lo pendiente está en INVENTARIO §1.2d.
- **Proyectos en curso**: los planes reguladores están completos; de obras hay sólo dos, de prensa y sin confirmar.
- **Objetivo principal**, decisión de Nicolás del 25-dic-2026: ayudar a quien decide sobre un terreno; conseguir que
  el Estado haga el mapa es la segunda pata. Falta llevarlo al README, a la propuesta y a DIFUSION, que hoy dicen otra cosa.

### d. Lo aprendido

Del proyecto:
- El script 06 y el 25 tienen que escribir en la capa base y en la publicada. Al agregar Lumaco sólo a la publicada,
  el visor y los paquetes contaban distinto; lo vio `auditoria_datos.py`, no pytest. Correrla siempre al tocar datos.
- Si el despliegue falla con «No artifacts named github-pages», relanzar «Publicar el visor». Ya pasó dos veces.

Reglas generales del workspace (propuestas para `GUIA_MAESTRA_AUDITORIAS.md`):
- La salida de un subagente se escribe en la carpeta del proyecto, no en la temporal: un reinicio la puede borrar.
- Un informe delegado se comprueba en la fuente: tres afirmaciones de cuatro informes eran falsas y ninguna lo parecía.
- Un corte de red no es una ausencia. Un script que lo confunde con un 404 borra lo que sí existe.
- Dos ramas que suben la misma versión del service worker se unen sin conflicto y sin efecto.

### e. Problemas abiertos

- CONFIRMADO: 181 de 1.075 huellas del satélite caen fuera de la región; las 5.082 ha del README están infladas.
- CONFIRMADO: JRC y huella del satélite siguen cortados en -70,90; el visor ya llega a -70,80. Franja sin hogares censados.
- CONFIRMADO: `ang.html`, en la raíz, es una página de Drive guardada por error. Borrarla necesita el sí de Nicolás.
- CONFIRMADO: el clic en «Ver el plano» de la e2e sí ocurre; vencía la espera. Quedó en 20 s.
- SOSPECHA: la publicación del plan de Lumaco en el Diario Oficial. No se encontró; puede existir.
- SOSPECHA: el ensayo con GPU se colgó por el envoltorio y no por la GPU. No se investigó.
- SOSPECHA: Safari en iPhone. Nadie probó ahí la descarga de zonas.
- SOSPECHA: el token de GitHub sigue en `settings.json`. No se abrió el archivo en esta sesión.
- Quedan dos carpetas vacías en `.claude/worktrees/` (`guia-reclamar-5bfb5d` y `validacion-historica-177d5c`).

### f. Cerrado, no rehacer

- Comuna por límite del INE: 100 % de 14.044 unidades censales, y SENAPRED coincide en 1.361 de 1.374 puntos.
- Ningún nivel del titular cambió para nadie con el PR #11 (1.003.546 personas evaluadas antes y después).
- MINVU `riesgo_inundacion_IPTs_completo`: 410 polígonos, 0 en la región. SENAPRED `amenaza_desborde_caudal_dga`: sólo Magallanes.
- Drive del Gobierno Regional: 649 entradas recorridas. Ercilla, Los Sauces y Melipeuco tienen sólo límite urbano.
- Tolerancia del límite comunal: se midieron 25, 60, 100, 150 y 250 m, todas con 0 personas mal atribuidas.

### g. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main refs/heads/cierre-25dic;
   gh pr list; python -m pytest tests/ -q (reparte los archivos en 3 procesos: la suite entera es lenta).
2. Lee CLAUDE.md, REGLAS.md, este bloque, docs/INVENTARIO_FUENTES.md §1.2c y §1.2d, y
   docs/auditorias/2026-12-25-levantamiento/README.md.
3. Trabaja en una rama nueva desde cierre-25dic, en este orden:
   a) objetivo principal en README, PROPUESTA y DIFUSION;
   b) revisar las 10 copias con páginas escaneadas y dejar la lista lista para que Nicolás decida publicar;
   c) terminar la búsqueda de §1.2d: portalipt.minvu.cl, tesis, memorias escaneadas con OCR, BIP;
   d) encargo para universidades con las solicitudes de transparencia redactadas por comuna;
   e) georreferenciar Curarrehue (estudio de 2022), Loncoche PR-08 y Trovolhue PR-2;
   f) recalcular la huella del satélite dentro del límite regional.
4. Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se toca; sin guiones largos; español de
   Chile con tú; git add por archivo; subir VERSION en web/sw.js; no unir a main ni publicar copias sin el sí de
   Nicolás; no enviar solicitudes ni mensajes a nadie; los anexos del SEIA piden verificación humana: no sortearla.
5. Si no alcanza: corta entre dos ítems y haz /cierre.
```

## Histórico: estado al 25-dic-2026: planes de las 32 comunas, fuentes y originales, y fondo sin señal, en main

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| PR #11, #12 y #13 juntos | unidos a main con el #13, service worker v38; aprobado por Nicolás el 25-dic-2026 | `gh pr list --state merged` |
| `documentos.html`: estado del plan de las 32 comunas, documentos y dónde buscar | hecho | `config/planes.yaml`, `config/fuentes.yaml`, `config/documentos_nuevos.yaml`, script 26 |
| Lumaco en la capa normativa (35 polígonos) | hecho | script 25; el visor dice que falta comprobar el Diario Oficial |
| Copias de los originales | **preparadas, sin publicar** | 113 archivos, 851 MB: `python scripts/26_fuentes_y_originales.py --preparar CARPETA`, subir a la release `originales` y volver a correr el script |
| Fondo de calles propio y descarga por zona | hecho, sin probar en iPhone | `scripts/27_fondo_mapa.py`, `web/fondo.js` |
| Recuadro este del visor de -70,90 a -70,80 | hecho | prueba en `tests/test_territorio.py`. JRC y huella del satélite siguen cortados en -70,90 hasta que se regeneren (franja sin hogares censados) |

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Publicar las 113 copias en una release pública | Sí, tras mirar los 10 con páginas escaneadas que el filtro de datos personales no puede leer |

### c. Lo aprendido

- **Una búsqueda delegada se verifica mirando la página, no el resumen.** Una de las páginas era un mapa de
  cuencas y no de inundación, y un plan dado por observado estaba calificado favorable.
- **Una caída de red no es un 404**: el script 26 se detiene antes que borrar enlaces a copias que existen.
- Un `Timeout` en un clic no dice que el botón falle: leer el registro completo antes de acusar al visor.

### d. Siguiente

Lo de INVENTARIO §1.2d, y georreferenciar Curarrehue (estudio de 2022), Loncoche PR-08 y Trovolhue PR-2.

### e. Prompt para la próxima sesión

```
Retoma riesgomapas. 1) git fetch; gh pr list; python -m pytest tests/ -q.
2) Lee REGLAS.md, este bloque y docs/INVENTARIO_FUENTES.md §1.2c y §1.2d.
3) Pregunta por las decisiones de la tabla b. No publiques copias sin el sí.
4) Sigue con lo no revisado de §1.2d y con las tres láminas por georreferenciar.
5) Reglas: capas sin fusionar, ningún número sin error, data/raw no se toca, sin guiones largos,
   subir VERSION en web/sw.js.
```

## Histórico: estado al 24-dic-2026: revisión de objetivos; comuna, buscador y pasos, en rama sin unir

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Informe de cumplimiento de objetivos | hecho | `docs/auditorias/2026-12-24-objetivos/INFORME.md` |
| Comuna por límite del INE (`scripts/24_territorio.py`) | en la rama `claude/comuna-y-localidades` | acierto por población de 58,7 % a 100 %; SENAPRED coincide en 1.361 de 1.374 puntos |
| Buscador por localidad, sin señal y sin veredicto de zona | en la rama | `vO_buscador.py`: 15 fallas antes, 0 después |
| Pasos concretos en la respuesta, enlace en lo que se comparte, pie de privacidad corregido | en la rama | mismo instrumento |
| Niveles y reglas del titular | sin cambio para nadie | `objetivos_antes.txt` y `objetivos_despues.txt` |
| Pruebas | pytest 128; e2e 214 y 109 OK, 0 hallazgos; `vM_visor_celular.py` 0 | 24-dic |
| Service worker | v36 | `web/sw.js` |

Comprobado del traspaso anterior: los PR #8, #9 y #10 están en main (`b29a25c`), el sitio publicado es
igual a main y la carpeta principal ya está en main. Las dos carpetas vacías de `.claude/worktrees/` siguen.

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Unir el PR de `claude/comuna-y-localidades` (al unir se publica) | Sí: hoy la solicitud de Temuco sale a nombre de otra comuna |
| 2 | Fondo de mapa propio (PMTiles) | Es lo siguiente: resuelve el mapa sin señal y la política de OSM |
| 3 | F-104, semáforo único | Sin cambio: esperar más eventos |

### c. Lo aprendido

- **Un comentario que dice «el proyecto todavía no tiene ese dato» envejece.** El límite comunal estaba en
  el GPKG del censo desde el 15-nov.
- **F-101 se arregló en un camino de dos**: elegir una comuna ya no daba veredicto, pero escribirla sí.
- Una prueba con coordenadas a mano puede estar fuera del territorio: la e2e consultaba Biobío y Argentina.

### d. Problemas abiertos

- CONFIRMADO: 181 de 1.075 huellas del satélite caen fuera de la región. Las 5.082 ha hay que recalcularlas.
- CONFIRMADO: el fondo del mapa sin señal sólo existe donde ya se navegó.
- CONFIRMADO: `ang.html` en la raíz es una página de Drive guardada por error; borrarla con el sí de Nicolás.
- SOSPECHA: «Ver el plano» en móvil falló una vez por tiempo con tres navegadores a la vez; las dos
  corridas siguientes pasaron. Es la misma prueba inestable anotada el 6-dic.

### e. Prompt para la próxima sesión

```
Retoma riesgomapas. 1) git fetch; gh pr list; python -m pytest tests/ -q.
2) Lee REGLAS.md, este bloque y docs/auditorias/2026-12-24-objetivos/INFORME.md.
3) Si el PR de claude/comuna-y-localidades está unido, comprueba el sitio publicado con
   python tools/auditoria/vO_buscador.py --base https://mendozavolcanic.github.io/riesgomapas/
4) Sigue con el PMTiles propio y con el recálculo de la huella dentro del límite regional.
5) Reglas de siempre: capas sin fusionar, ningún número sin error, data/raw no se toca,
   sin guiones largos, subir VERSION en web/sw.js.
```

## Histórico: estado al 7-dic-2026: los siete PR del 5 y 6-dic están en main

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| PR #1 visor en celular | unido | main |
| PR #2 F-107, F-108, F-109, carrera del plano, inventario GeoIDE | unido | main |
| PR #3 y #5 guía «¿Y ahora qué hago?» y puntos legales | unidos | main |
| PR #4 validación histórica, D1 corregido | unido | main |
| PR #6 capa E de inundaciones documentadas | unido, sw v33 | main |
| PR #7 peso por inferencia | unido, sw v34 | main `a38b645`, verificado en GitHub |
| Cuatro subpuntos legales | **en curso** en la sesión de la guía | rama y PR nuevos, sin unir |
| Pruebas | 121 verdes | pytest sobre main, 6-dic |

Al fijar este estado seguía trabajando la sesión de la guía (subpuntos legales). Su PR puede
aterrizar después de este traspaso.

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | F-104: el semáforo usa un solo color para evidencias distintas | Esperar a tener más eventos documentados: la inferencia del #7 ya es el mecanismo para decidir con datos y hoy no valida ningún modelo |
| 2 | Unir el PR de los cuatro subpuntos legales cuando llegue | Sí, si cada afirmación nueva trae su texto oficial |

### c. Lo aprendido

- **Una validación contra eventos reales se cuenta por conglomerados, no por puntos.** Las cinco
  villas de Angol son un solo desborde. Contadas como cinco, el modelo GORE parecía validarse;
  contadas como uno, su intervalo incluye el azar. Está en la memoria `validacion-historica-tasa-base`.
- **Dos PR que suben la misma versión del service worker se unen sin conflicto y sin efecto**: los
  celulares no bajan lo nuevo. Al unir varios PR del visor, revisar `VERSION` aunque GitHub diga
  que no hay conflicto. Regla para este proyecto.
- **Un control que falla después de un arreglo no siempre es un instrumento roto**: si el visor
  ya no puede producir el defecto, el control se parte en dos (detector sobre un resultado
  fabricado, y el visor real que ya no lo produce).
- Una instrucción general de seguir no basta para unir a main: el clasificador de permisos pide un sí explícito.

### d. Problemas abiertos

- CONFIRMADO: 19 de los 25 eventos de la capa documentadas no tuvieron segundo lector.
- CONFIRMADO: quedan dos carpetas vacías en `.claude/worktrees/` (`guia-reclamar-5bfb5d`,
  `validacion-historica-177d5c`) que Windows no deja borrar mientras esas sesiones estén abiertas.
  Ya no son worktrees de git; se borran al cerrar las sesiones.
- SOSPECHA: la carpeta principal del proyecto está en la rama vieja
  `visor-simple-y-laminas-vectorizadas` (`70a9d6e`), muy atrás de main. No se cambió de rama
  porque la sesión no debía hacerlo. La próxima sesión debería pasarla a main antes de trabajar.

### e. Cerrado, no rehacer

- Toda la deuda del 17-nov salvo F-104. Los instrumentos `fA_zoom_comuna.js` y
  `vC_aldeas_doble_conteo.py` ya responden al estado corregido.
- La validación histórica y la inferencia de pesos: repetir sólo cuando haya más eventos
  independientes, no antes.
- Los worktrees de los PR #1 a #7 están quitados; sus capturas quedaron en
  `data/processed/auditoria/` (visor-celular, capa-documentadas, validacion-historica).

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica: git fetch; git ls-remote origin -h refs/heads/main (a38b645 o posterior);
   gh pr list --repo MendozaVolcanic/riesgomapas --state open; python -m pytest tests/ -q.
   La carpeta principal está en una rama vieja: pásala a main antes de trabajar.
2. Lee docs/PROXIMA_SESION.md (bloque del 7-dic), REGLAS.md, README.md.
3. Si hay un PR abierto de los cuatro subpuntos legales, revísalo y pide el OK de Nicolás.
4. F-104 espera decisión de Nicolás; no lo rediseñes sin ella.
5. Reglas: capas nunca se fusionan; ningún número sin error; auditar no es arreglar;
   data/raw no se toca; sin guiones largos; español de Chile; al unir PR del visor revisa
   la VERSION de web/sw.js aunque no haya conflicto.
6. Cierra con /cierre al llegar al aviso de contexto.
```

## Histórico: estado al 6-dic-2026, noche: peso por inferencia (PR #7) y capa de documentadas (PR #6), ninguno unido

Decisión de Nicolás (6-dic-2026): el peso en el titular sale de la inferencia técnica y científica,
no de una jerarquía escrita a mano, y se aprueba la capa de inundaciones documentadas.
El PR #4 (validación histórica) ya está en main (`434305c`).

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Inferencia del peso de cada capa | hecha; informe en `docs/auditorias/2026-12-06-peso-por-inferencia/INFORME.md` | rama `claude/peso-por-inferencia`, `456da24` y el commit de este traspaso; https://github.com/MendozaVolcanic/riesgomapas/pull/7 |
| Resultado | **ninguna capa de modelo tiene cota inferior del lift sobre 1** con 12 conglomerados (GORE máxima 1,91 [0,54; 2,88]; JRC 5,34 [0,00; 8,45]); sólo «punto crítico a 500 m» 2,26 [1,21; 3,05], que ya sube a medio | `resultados.txt` |
| Sensibilidad | con eventos independientes GORE, GORE máxima y JRC pasarían, y 15 % a 31 % de la región subiría a medio | `sensibilidad_sin_conglomerados.txt` |
| Implementado | `modeloValidado()` en `web/app.js` lee `web/data/pesos-capas.json`; hoy no valida nada y el visor responde igual (censo de 17.074 puntos y 46 eventos idénticos) | `censo_despues.txt`, `eventos_despues.txt` |
| Pruebas PR #7 | pytest 112 verdes; e2e escritorio 212 OK y 0 hallazgos; móvil 108 OK y 0; `vM_visor_celular.py` 0 hallazgos | archivos `e2e_*.txt`, `vM_celular.txt` |
| Capa «inundaciones documentadas» | publicada en su rama por un subagente | https://github.com/MendozaVolcanic/riesgomapas/pull/6, `45d1263`; 25 eventos; pytest 116, e2e 214 y 109 OK según su informe |
| `sw.js` | PR #6 usa v32 y PR #7 usa v33 | el segundo en unirse resuelve el choque de líneas en `sw.js` y sube una versión más |
| Línea base roja de la guarda `--geoide` (da0993b) | incluida en el PR #7 por cherry-pick (`6f8c574`) | |

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir los PR #6 y #7? | sí / pedir cambios | Sí, los dos: el #7 no cambia ninguna respuesta del visor y deja el mecanismo listo |
| 2 | ¿Qué supuesto rige la inferencia? | conglomerados de comuna y año / eventos independientes | Conglomerados: cinco villas en el mismo desborde son un experimento, no cinco |
| 3 | Capa E: ¿verificar las 19 fuentes de los 25 eventos que no tuvieron segundo lector? | ahora / después | Ahora, antes de difundir el visor: son nombres de villas en un mapa público |

### c. Lo aprendido

- **Una probabilidad chica no basta si supone independencia.** GORE máxima tiene P = 0,006 contra el azar, pero su
  intervalo por conglomerados cruza 1. Regla general del workspace: en datos agrupados (villas del mismo río,
  píxeles de la misma escena, eventos del mismo temporal), el intervalo se calcula por conglomerado y el
  conglomerado se declara antes de correr.
- **Cuando los datos no sostienen un peso, se construye el mecanismo y se deja vacío.** Así el peso cambia sin
  tocar código y nadie lo escribe a mano.
- **Una sesión no escribe en el worktree de otra.** El sistema lo bloquea: para una rama nueva desde la propia
  sesión, se cambia la rama del worktree propio.
- **`vA_sondas.js --control` era un verde vacío** (cerrado hoy en el PR #4): un instrumento que acepta argumentos
  desconocidos sin quejarse puede no medir nada.

### d. Problemas abiertos

- CONFIRMADO: la capa E tiene 19 de 25 eventos sin segundo lector y usa centroides de villa, no polígonos.
- CONFIRMADO, según el subagente: en el e2e móvil del PR #6, bloquear los globos de otras capas bajo un círculo
  colgaba «Ver el plano» en 5 de 5 corridas. Lo reemplazó por cerrar los otros globos. No encontró la causa.
- SOSPECHA: la muestra de eventos está sesgada hacia lo urbano (la prensa reporta villas). No se midió.
- Las capturas PNG del PR #6 viven sólo en `.claude/worktrees/capa-documentadas/docs/auditorias/2026-12-06-capa-documentadas/`, porque el `.gitignore` las excluye.

### e. Cerrado, no rehacer

- Con 23 eventos en 12 conglomerados, ningún modelo se valida. No repetir la medición sin agregar eventos nuevos.
- El cambio del PR #7 no altera ninguna respuesta del visor (comprobado sobre el censo y sobre los 46 eventos).

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git ls-remote origin -h refs/heads/main refs/heads/claude/peso-por-inferencia
   refs/heads/claude/capa-documentadas; gh pr view 6 y 7 (estado); python -m pytest tests/ -q.
2. Lee CLAUDE.md, REGLAS.md, este bloque y docs/auditorias/2026-12-06-peso-por-inferencia/INFORME.md.
3. Pregunta a Nicolás por las decisiones 1 a 3. No unas sin su OK. Si se unen los dos PR, el
   segundo necesita resolver web/sw.js y subir VERSION.
4. Luego: verificar con segundo lector las 19 fuentes de la capa E; reunir más eventos de otras
   comunas y años y volver a correr tools/auditoria/vH_inferencia_pesos.js con --pesos
   web/data/pesos-capas.json; quitar los worktrees de los PR ya unidos (git cherry en 0 antes).
5. Reglas: capas nunca se fusionan; ningún número sin error; auditar no es arreglar; data/raw
   no se toca; sin guiones largos; español de Chile.
```

## Histórico: estado al 6-dic-2026, tarde: validación histórica (PR #4, sin unir)

Sesión lateral pedida por Nicolás: poner el visor frente a inundaciones que sí ocurrieron.
Rama `claude/validacion-historica-177d5c`, worktree `.claude/worktrees/validacion-historica-177d5c`.
El estado se fijó sin trabajo en curso propio. **Ojo**: la sesión hermana «riesgomapas-reclamar»
seguía trabajando al cerrar. Si también escribe este archivo, el segundo PR que se una resuelve el
choque dejando los dos bloques. (Pasó: main trajo el PR #3 y el choque se resolvió así.)

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| D1 de `fA_veredicto_censo.js` corregido: `decisor()` lee `r.decide` | hecho, en la rama | `6191f23`; línea base roja en `d1_control_antes.txt`; en el censo, D1 pasa de 475 personas a 0 |
| Instrumento `tools/auditoria/vH_validacion_historica.js` con `--control` | hecho, en la rama | `6d0296d`, `0b1bb90`; 11 casos OK; las 4 mutaciones caen por aserción |
| Instrumento `tools/auditoria/vH_tasa_base_capas.js` con `--control` | hecho, en la rama | `0b1bb90`; 5 casos OK |
| Informe con la tabla de los 46 eventos ubicados | hecho, en la rama | `docs/auditorias/2026-12-06-validacion-historica/INFORME.md` |
| Resultado | de 23 eventos con agua confirmada, el titular da alto o medio en 9 (la tasa base predice 5,0; P = 0,043). Sólo 2 de 23 son estables en su círculo de error. GORE contiene 17 de 23 (base: 42,9 %) | `resultados.txt`, `tasa_base_capas.txt` |
| Capa «inundaciones documentadas» | **propuesta, no publicada** | INFORME §9 |
| PR | https://github.com/MendozaVolcanic/riesgomapas/pull/4, sin CI, MERGEABLE | `gh pr view 4` |
| Pruebas | 107 verdes, tras unir main | `python -m pytest tests/ -q`, con el censo copiado al worktree |
| main | `3444b8d`, sin tocar | `git ls-remote` |

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir el PR #4? | sí / pedir cambios | Sí: no toca el visor, sólo instrumentos e informe |
| 2 | H-02: el modelo GORE estaba en 10 de las 14 omisiones del titular. ¿Sigue sin peso en el titular cuando es la única evidencia? | dejar la regla / que el titular nombre al modelo con un nivel propio | Decidirlo junto con F-104 (semáforo único), no antes. Y antes de decidir, medir los falsos positivos de GORE, porque esta auditoría sólo mide sensibilidad |
| 3 | ¿Publicar la capa E «inundaciones documentadas»? Serían 25 eventos, dibujados como círculos del radio de su error y fuera de `evaluar()` | sí / no / después | Después: primero verificar las 38 fuentes que no tuvieron segundo lector y cambiar los centroides por polígonos de villa |
| 4 | ¿Nombrar las villas en un mapa público como «se inundó»? | sí / sólo el sector | Sí, con la fuente enlazada: la prensa y la autoridad ya lo publicaron |

### c. Lo aprendido

- **Validar contra eventos exige una tasa base.** «GORE marcó 17 de 23» parece fuerte, y lo es
  porque su base es 42,9 %. Pero el mismo número, en una capa que cubre a todos, no diría nada.
  **Regla general del workspace**: todo acierto contra la realidad se compara con lo que daría un
  instrumento que no sabe nada. Aquí es la tasa base por comuna, con la cola Poisson binomial exacta.
  Debería ir a `GUIA_MAESTRA_AUDITORIAS.md` §3b.
- **La ubicación que da la prensa no alcanza para juzgar punto a punto.** Con ±500 m a ±2 km, sólo 2
  de 23 eventos dan el mismo titular en todo su círculo. Lo que sí se puede medir es en qué capa
  estaba la evidencia.
- **Una orden de evacuación no es una inundación.** Por eso el verificador con contexto limpio sacó
  del núcleo 4 de los 10 eventos que revisó. Hay que separar «agua confirmada» de «evacuación» antes
  de contar.
- **La premisa del pedido puede ser falsa.** Junio de 2023 casi no tocó La Araucanía: unos 40
  damnificados según SENAPRED. El pedido listaba el Cautín, el Toltén y el Imperial.
- **El instrumento viejo se equivocaba en dos lugares a la vez.** Contaba 475 personas falsas en D1 y
  124 personas de campamentos como «nada». Si la regla se deduce en vez de leerse, el error es
  silencioso cada vez que la regla cambia.
- **Python en Git Bash lee un heredoc en cp1252.** Con tildes da `SyntaxError`, y si el texto trae
  `\U` lo toma como escape. Los textos largos se escriben con Write y Python los lee del archivo.
  Regla general del workspace.
- `fA_veredicto_censo.py --geoide` necesita un GeoJSON en WGS84. La capa cruda es Esri JSON en
  EPSG:32719 y, sin reproyectar, D6 da 0 sin avisar.

### d. Problemas abiertos

- CONFIRMADO: en Angol 2026 el radar miró las cinco villas inundadas y no vio agua a menos de 500 m.
  SOSPECHA sobre la causa: pasó 2 días después del máximo, y en zona construida hay rebote doble.
- SOSPECHA: la capa D no es independiente de los eventos, porque el Programa Invierno se arma con
  emergencias pasadas. El conjunto no trae la fecha de alta de cada punto.
- 38 de las 48 fuentes no tuvieron segundo lector.

### e. Cerrado, no rehacer

- H-11 arreglado en el arnés, no en el visor: `renderDetalle()` vuelve a correr.
  `fA_detalle_sin_banda.js` da control OK, 552 puntos de borde y 0 sin explicación. `vA_sondas.js`
  corre sus nueve sondas y aborta si recibe un nombre desconocido: antes, `--control` no corría
  nada y salía con 0.
- `fA_veredicto_censo.py --geoide` se cae si la capa no está en WGS84 (vértices fuera del recuadro
  de la región) o no es GeoJSON. Tiene 4 casos en `--control`.
- main (PR #3) ya está unido en la rama. El único choque fue este traspaso.

- Copernicus EMS no tuvo ninguna activación por inundación en La Araucanía (se revisaron las 1.071
  activaciones).
- Junio de 2023 en el Cautín bajo, el Imperial y el Toltén: no hay inundaciones documentadas. Se
  buscó en el reporte de monitoreo de SENAPRED en Wayback (20 actualizaciones, del 22 al 29 de junio).
- 2025, 2019, 2014, 2008 y las marejadas: no se encontró nada confirmable.
- D1 sobre el censo da 0 personas tras el arreglo. El ejemplo de las 475 ya tenía nivel alto.

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main
   refs/heads/claude/validacion-historica-177d5c; gh pr view 4 --json state,mergedAt;
   python -m pytest tests/ -q (en un worktree, copia antes data/processed/censo/ y
   data/processed/sar/2026-07-30_sistema_frontal/terreno.tif del checkout principal).
2. Lee CLAUDE.md, REGLAS.md, este bloque y
   docs/auditorias/2026-12-06-validacion-historica/INFORME.md.
3. Pregunta a Nicolás por el PR #4 y por las decisiones 2 y 3 de la tabla b. No unas sin su OK.
4. Luego: si Nicolás aprueba la capa E, verificar las 38 fuentes sin segundo lector y medir
   con polígonos de villa (H-04); medir falsos positivos de GORE antes de la decisión 2.
5. Reglas: capas nunca se fusionan; ningún número sin error; auditar no es arreglar;
   data/raw no se toca; sin guiones largos; español de Chile.
6. Si no alcanza: /cierre por contexto.
```

## Histórico: estado al 6-dic-2026, tarde: guía ciudadana «¿Y ahora qué hago?» (PR #3, sin unir)

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `docs/GUIA_CIUDADANA.md`: antes, durante y después, y a quién reclamar | hecho, **en rama sin unir** | `5fbf108`; 25 fuentes (leyes en BCN y páginas oficiales), leídas el 6-dic |
| `web/que-hacer.html`, sin JS ni recursos externos, enlazada desde la pestaña «¿Se inunda?» | hecho, en la rama | `995e7a7`; revisada en navegador de escritorio y a 375 px |
| Service worker | **v31**, `que-hacer.html` en el `ARMAZON` | comprobado en navegador: la caché `riesgomapas-v31-app` la contiene |
| `tests/test_guia_ciudadana.py` (enlaces oficiales, [Fn] con fuente y fecha, página offline, en el armazón; 3 controles que fabrican el defecto) | 12 verdes | `python -m pytest tests/test_guia_ciudadana.py -q` |
| Suite completa | 106 verdes, 1 fallo previo | `test_reparto_coincide...`: falta el censo procesado en el worktree |
| PR | https://github.com/MendozaVolcanic/riesgomapas/pull/3, mezclable, sin CI | rama `claude/guia-reclamar-5bfb5d` |
| Trabajo en curso | ninguno | subagente terminado, servidor de vista previa detenido |

### b. Decisiones que esperan a Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir el PR #3? | unir / pedir cambios | Unir después de leer la guía: es texto legal y lo firma el proyecto. Si `deuda-17nov` (PR #2) ya está en main, el conflicto en `sw.js` se resuelve subiendo a la versión siguiente. |
| 2 | Las 5 afirmaciones PENDIENTES DE REVISIÓN HUMANA (al final de la guía) | consultarlas a un abogado / dejarlas fuera | Dejarlas fuera del visor como están; si se consigue una revisión legal, que sea de la guía entera. |
| 3 | ¿Publicar la guía en el sitio también completa (no sólo el resumen)? | sí / no | No por ahora: el resumen apunta al repo; publicarla entera obliga a mantenerla al día cada temporada de lluvias. |

### c. Lo aprendido

- **El servicio XML de Ley Chile funciona sin clave**: `https://www.leychile.cl/Consulta/obtxml?opt=7&idNorma=N` (o `&idLey=N`) entrega el texto vigente; la búsqueda `opt=61&cadena=...` da el `idNorma`. A veces responde «Not Allowed» (1.536 bytes): reintentar con pausa de 8 s. La URL citable es `https://www.bcn.cl/leychile/navegar?idNorma=N`. Regla general del workspace: va a la guía maestra de investigación (propuesta).
- **Cuatro supuestos del encargo eran falsos y la ley los corrigió**: la FIBE no la aplica el municipio (funcionarios acreditados por Desarrollo Social); el SAE está descrito para tsunamis, incendios, erupciones y aluviones, no crecidas; las defensas fluviales son del Director General de Obras Públicas por ley (DFL 850 art. 14 l), ejecutadas por la DOH; los 15 días del amparo corren para el ciudadano, no para el organismo.
- El art. 42 de la Ley 18.575 (falta de servicio) **no rige para municipios**: el art. 21 los excluye del Título II, y la Ley 18.695 art. 152 tiene su propia norma.

### d. Problemas abiertos e hipótesis

- CONFIRMADO: `test_reparto_coincide_con_el_verificador_independiente` falla en el worktree por falta de `data/processed/censo/censo-2024-araucania.geojson` (no versionado). No es de este PR.
- CONFIRMADO: `senapred.cl/alertas` y `portaltransparencia.cl` no se leen con curl (JavaScript y 403); la prueba no comprueba que los enlaces respondan, sólo que sean oficiales.
- SOSPECHA: el Bono de Recuperación citado (sistema frontal de julio de 2026) caducará; la guía lo presenta como ejemplo, pero hay que revisarlo antes de la próxima temporada.
- SOSPECHA: la guía y `docs/PROXIMA_SESION.md` pueden chocar con el PR #2 al unir (ambos tocan `sw.js`, `index.html` y este archivo).

### e. Cerrado, no rehacer

- Las 10 leyes citadas se leyeron en su texto vigente el 6-dic-2026 y los artículos citados se comprobaron uno por uno (copias en el scratchpad de la sesión, no versionadas).
- Las 12 páginas oficiales se verificaron con código HTTP y cita textual; el URL `dga.mop.gob.cl/tramites/denunciar/fiscalizacion/` **no** sirve para denunciar (sólo estadísticas): se usa `como-puedo-realizar-una-denuncia/`. «Portal Contraloría y Tú» no existe.

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: gh pr list (¿PR #2 y #3 siguen abiertos?), git ls-remote origin
   contra main, y la versión de web/sw.js en main.
2. Lee CLAUDE.md, REGLAS.md y este traspaso (docs/PROXIMA_SESION.md).
3. Si Nicolás aprobó el PR #3: únelo después del #2, resolviendo sw.js a la versión siguiente
   a la mayor de las dos; corre python -m pytest tests/ -q.
4. Pendientes de la guía: las 5 afirmaciones PENDIENTES (final de docs/GUIA_CIUDADANA.md)
   sólo se resuelven con texto oficial o revisión legal, nunca de memoria.
5. Sigue con lo abierto del bloque anterior (decisor() de fA_veredicto_censo.js, F-104).
Reglas: capas sin fusionar, ningún número sin su error, sin guiones largos, español de Chile
con tú, rutas absolutas, git add por archivo, no unir a main sin el OK de Nicolás.
Si la sesión no alcanza: /cierre.
```

## Histórico: estado al 6-dic-2026, mañana: deuda del 17-nov pagada en la rama `deuda-17nov`

| Qué | Estado | Evidencia |
|---|---|---|
| Visor en celular (375 px) | PR #1, unido a main el 6-dic | rama `claude/visor-celular-4d3e17`, `742af60` |
| F-107, F-108, F-109, carrera del plano, inventario GeoIDE, dos instrumentos | PR de `deuda-17nov`, sin unir | `b19325e` |
| F-104 (semáforo único) | **decisión de Nicolás** | rediseño, no arreglo |

Medido con `fA_veredicto_censo.js` sobre 17.074 puntos del censo, antes (main) y después:
- D2, clase media que subía a alto: de 662 personas a 0 (Curarrehue).
- D3b, campamento en área de riesgo con «Sin registros»: de 124 a 0 (Temuco, Collipulli).
- D3, campamento sin nivel alto: 341 igual, a propósito: el catastro no es norma ni medición y queda medio.
- D5 sigue en 131.000 porque el instrumento cuenta la exposición, no lee el texto; el texto ya no dice «sí miró este punto».

Abierto:
- CONFIRMADO (código leído): `decisor()` de `fA_veredicto_censo.js` devuelve «banda de borde» si `r.borde` existe aunque el titular lo haya puesto un registro, así que D1 (475) es un falso positivo del instrumento desde que F-105 se arregló. Hay que corregirlo para que lea `r.decide`.
- `test_reparto_coincide_con_el_verificador_independiente` falla sólo en un worktree, porque el censo procesado no está en git.
- Los dos PR tocan `web/app.js` y `web/sw.js`: el segundo en unirse va a necesitar resolver la versión del service worker.
## Histórico: estado al 5-dic-2026: el visor se usa bien desde un celular (PR #1, sin unir)

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Visor adaptado a 375 px | hecho, **en la rama, sin unir** | `49097dd`; PR https://github.com/MendozaVolcanic/riesgomapas/pull/1 |
| Instrumento `tools/auditoria/vM_visor_celular.py` con `--control` | hecho, en la rama | `d429350`; control rojo: los 3 defectos fabricados se denuncian |
| Medición antes y después, con capturas | hecho | `docs/auditorias/2026-12-05-celular/README.md` y un `medidas.json` por corrida |
| Resultado | 375 px: 11 hallazgos antes, 0 después; escritorio: 2 antes, 0 después | mismo instrumento; `--web` apunta a la versión anterior |
| e2e | celular 108 OK y 0 hallazgos; escritorio claro y oscuro 212 OK y 0 hallazgos | `python tests/auditoria_e2e.py --solo movil` y `--solo escritorio`, 5-dic |
| Pruebas | 94 verdes | `python -m pytest tests/ -q`, 5-dic (ver d: el worktree necesita el censo) |
| `sw.js` | v29 | `web/sw.js` |
| Deuda del 17-nov (F-104/107/108/109, carrera de planos, instrumentos, `prc_en_geoide` en el inventario) | **no se tocó** | quedó fuera para que el PR sea sólo del celular |
| Trabajo en curso | ninguno | sin procesos ni servidores al cerrar |

Rama `claude/visor-celular-4d3e17` (worktree `.claude/worktrees/visor-celular-4d3e17`), en
`49097dd` más el commit de este traspaso, verificada contra el remoto. `main` sigue en
`70a9d6e`. La rama vieja `visor-simple-y-laminas-vectorizadas` es igual a main en el remoto.

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir el PR #1 a main? | sí / pedir cambios | Sí: «Ver en el mapa» no funcionaba en ningún tamaño de pantalla y el veredicto quedaba fuera de la vista del celular; e2e en verde en los tres perfiles |
| 2 | En la portada del celular el mapa queda bajo el pliegue (empieza a 855 px, pantalla de 812) | dejarlo / subir el mapa | Dejarlo: la página contesta primero, y tras una consulta veredicto y mapa quedan juntos en pantalla |
| 3 | Guiones largos en textos que se ven en pantalla | limpiar ahora / después | Limpiarlos en un PR propio, junto con la deuda de los documentos del practicante |
| 4 | Las del 17-nov (canales, Los Sauces/Lumaco/Purén, población de B y C, escribir a Sarricolea y Hormazábal) | | siguen abiertas, sin cambios |

### c. Lo aprendido

- **El control rojo cazó al instrumento antes del primer número.** `page.evaluate(js, [a, b])`
  entrega UN argumento: la función `(a, b) => ...` recibía el arreglo en `a` y `b` indefinido, y
  comparaba contra NaN. Pasaba todo. Regla general del workspace (trampa de Playwright): la
  función evaluada se escribe `([a, b]) => ...`. Va a la memoria.
- **El e2e encontró lo que el instrumento eximía**: 15 enlaces de documento de 21 px en
  `documentos.html`. Eximir «enlaces dentro de un `li`» era demasiado: un `li` puede contener un
  control suelto. Sólo se exime el enlace dentro de un párrafo (WCAG 2.5.8).
- **Un botón que mueve algo en otra pestaña no hace nada visible.** «Ver en el mapa» y «Ver el
  plano» viven en la pestaña de detalle y movían el mapa oculto de la otra. Ahora pasan por
  `verEnMapa()`.
- **Una respuesta que se escribe fuera de la pantalla es, para quien busca, ninguna respuesta.**
  `traerRespuesta()` sólo desplaza si el veredicto no se ve, para no hacer saltar el escritorio.
- `auditoria_e2e.py` sirve con un solo hilo; el instrumento nuevo usa `ThreadingHTTPServer`
  porque una conexión colgada de MapLibre bloqueaba la carga entera.
- En Windows, los scripts que imprimen Unicode necesitan `PYTHONIOENCODING=utf-8` (el e2e se
  cae con `UnicodeEncodeError` en cp1252 si no).

### d. Problemas abiertos

- CONFIRMADO: en un worktree, `test_reparto_coincide_con_el_verificador_independiente` falla
  porque `data/processed/censo/` está en `.gitignore`. Con una copia del archivo del checkout
  principal da 94 verdes. No es un defecto del código.
- CONFIRMADO: quedan guiones largos en textos visibles (tras «Mira la mancha, no su borde» y
  tras «con su fecha y su método», entre otros).
- SOSPECHA: no se probó en un celular físico, sólo con emulación de Chromium con toque. El
  teclado virtual y la hoja real de `navigator.share` no se midieron.
- Pendientes del 17-nov, sin tocar: F-104, F-107, F-108, F-109; carrera
  `mostrarPlano`/`isStyleLoaded`; instrumentos `fA_zoom_comuna.js` y `vC_aldeas_doble_conteo.py`
  con `--control`; que el inventario diga cuáles de las 9 comunas «sin ningún mapa» tienen plan
  en GeoIDE (Curacautín, Lautaro, Padre Las Casas, Victoria, según el 17-nov).

### e. Cerrado, no rehacer

- Desborde horizontal a 375 px: no había ni hay (ancho de documento 375 en todas las etapas).
- «Compartir» funciona en celular: entrega la ficha (637 caracteres en la medición).
- Toque y letra en celular: 0 controles bajo 44 px y 0 textos bajo 12 px, en el visor y en el
  catálogo de documentos.
- La vista grande no cambió de aspecto: el bloque táctil sólo aplica bajo 560 px o con
  `pointer: coarse`.

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main
   refs/heads/claude/visor-celular-4d3e17; gh pr view 1 --json state,mergedAt;
   python -m pytest tests/ -q (esperado 94; en un worktree, copia antes
   data/processed/censo/censo-2024-araucania.geojson del checkout principal).
2. Lee CLAUDE.md, REGLAS.md y el bloque del 5-dic de docs/PROXIMA_SESION.md.
3. Pregunta a Nicolás si une el PR #1 (no unir sin su OK).
4. Luego, en orden: F-104/F-107/F-108/F-109; carrera mostrarPlano/isStyleLoaded;
   instrumentos fA_zoom_comuna.js y vC_aldeas_doble_conteo.py con --control;
   que el inventario diga cuáles de las comunas sin mapa tienen plan en GeoIDE.
   En cada cambio del visor: subir VERSION en web/sw.js y correr
   tools/auditoria/vM_visor_celular.py y tests/auditoria_e2e.py
   (con PYTHONIOENCODING=utf-8).
5. Reglas: capas de evidencia nunca se fusionan; ningún número sin error; auditar no es
   arreglar; data/raw no se toca; sin guiones largos; español de Chile.
6. Si no alcanza: /cierre por contexto.
```

## Histórico: estado al 17-nov-2026: GeoIDE rotulado como referencial y la solicitud corregida

### a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| GeoIDE rotulado como «interpretación referencial del MINVU» | hecho, en main | `55b6d0e`; la ficha del punto lo dice bajo «efecto legal»; misma geometría, 136 polígonos |
| Punto 4 de la solicitud por Transparencia | hecho, **solo en la rama** | `4324c5f`; 7 comunas con plan en GeoIDE sin área hídrica ya no reciben «no disponible» |
| Revisión de GeoIDE y visores parecidos | hecho | memoria `geoide-referencial-y-visores-similares.md` |
| Pruebas | 94 verdes | `python -m pytest tests/ -q`, 17-nov |
| Trabajo en curso | ninguno | sin tareas en segundo plano al cerrar |

Rama `visor-simple-y-laminas-vectorizadas`. Main está en `55b6d0e`; la rama va adelante con
`4324c5f` y el commit de este traspaso. **Unir a main pide el OK de Nicolás.**

### b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | ¿Unir `4324c5f` a main? | sí / esperar | Sí: corrige una afirmación falsa en un texto que la gente firma y envía |
| 2 | Población expuesta de las capas B y C | publicar / no | Esperar: el GORE deja 20 a 40 % de la región dentro y pide otro texto (F-305) |
| 3 | Canales: Temuco ARC excluido, Collipulli ZR-3 incluido | igualar en un sentido | Excluir ambos como franja de restricción, salvo que la ordenanza los llame área de riesgo por inundación |
| 4 | Los Sauces, Lumaco, Purén | vectorizar si aparecen láminas | Sí, cuando aparezcan |
| 5 | Escribirles a Sarricolea (U. de Chile) y Hormazábal (Resiliencia Chile) | sí / no | Sí, antes de seguir construyendo; primero revisar a mano las capas de resilienciachile.cl/mapa-alertas |

### c. Lo aprendido

- **«No está publicado» y «está publicado sin eso» son afirmaciones distintas.** Siete comunas
  (Curacautín, Freire, Lautaro, Lonquimay, Padre Las Casas, Pucón, Victoria) tienen su plan
  en GeoIDE sin área de riesgo por inundación. Una solicitud que dice «no se encuentra
  disponible» ahí es falsa y le resta crédito al que firma. Ahora el script 06 escribe
  `data/processed/geoide_prc_por_comuna.json` y bota si GeoIDE trae una capa sin comuna
  asignada; el 19 lo pasa al visor como `prc_en_geoide`. Va a la memoria del proyecto.
- **GeoIDE no es el plano legal.** Su ficha dice «Interpretación de los planos oficiales» y
  licencia «Información referencial». La norma rige; el borde dibujado es del MINVU.
- Regla general del workspace (ya existía, se reafirma): un texto que el usuario envía con su
  firma se verifica contra la fuente igual que un número publicado.

### d. Problemas abiertos

- CONFIRMADO: de las 9 comunas «sin ningún mapa» del inventario, 4 tienen plan en GeoIDE
  (Curacautín, Lautaro, Padre Las Casas, Victoria). No es falso, porque el plan no trae mapa de
  inundación, pero el inventario podría decirlo. No se tocó.
- SOSPECHA: el agregado nacional (services3) también sería una digitalización referencial del
  MINVU; no se verificó qué declara, por eso el aviso sale solo en polígonos de GeoIDE.
- SOSPECHA: las capas del visor de Resiliencia Chile se cruzan con las nuestras; no se pudieron ver.
- Pendientes viejos sin tocar: F-104, F-107, F-108, F-109; carrera `mostrarPlano`/`isStyleLoaded`;
  instrumentos `fA_zoom_comuna.js` y `vC_aldeas_doble_conteo.py`; guiones largos antiguos;
  pedirle al practicante sus polígonos, la tabla del Anexo 1, los .points y el script del cruce.

### e. Cerrado, no rehacer

- Familia 5 (población expuesta, capa A) en main; rótulo referencial de GeoIDE en main.
- La solicitud por Transparencia ya distingue los dos casos (`prc_en_geoide`).
- La pregunta de si el proyecto tiene sentido existiendo GeoIDE está respondida: GeoIDE no tiene visor de
  áreas de riesgo; el aporte es procedencia por capa, error declarado, gente expuesta con rango
  e inventario de lo que falta.

### f. Prompt para la próxima sesión

```
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas).
1. Verifica antes de creer: git status -sb; git ls-remote origin -h refs/heads/main
   refs/heads/visor-simple-y-laminas-vectorizadas; python -m pytest tests/ -q (esperado 94).
2. Lee docs/PROXIMA_SESION.md (bloque del 17-nov), REGLAS.md, README.md.
3. Pregunta a Nicolás si une 4324c5f a main (no unir sin su OK).
4. Luego, en orden: F-104/F-107/F-108/F-109; carrera mostrarPlano/isStyleLoaded;
   instrumentos fA_zoom_comuna.js y vC_aldeas_doble_conteo.py con --control;
   que el inventario diga cuáles de las comunas sin mapa tienen plan en GeoIDE.
5. Reglas: capas de evidencia nunca se fusionan; ningún número sin error; auditar no es
   arreglar; data/raw no se toca; sin guiones largos; español de Chile.
6. Si no alcanza: /cierre al ~50 % de contexto.
```

## Histórico: estado al 16-nov-2026: el visor dice qué tiene y con qué peso legal

A pedido de Nicolás (16-nov-2026: una sección breve con lo que tiene el visor, cuántos
mapas o estudios oficiales, de cuántas comunas y cuántos sin aprobar), la
pestaña «Detalle y fuentes» tiene la sección **«Qué tenemos, y con qué peso»**, con una
frase de resumen y una línea por fuente, sin sumarlas entre sí:

- 13 comunas con área de riesgo del MINVU (GeoIDE), 136 polígonos. Sólo 4 traen en el
  dato su resolución en el Diario Oficial (Angol, Nueva Imperial, Renaico, Toltén); las
  otras 9 se dicen «el dato no declara su resolución», ni aprobadas ni no aprobadas.
- 2 comunas con un estudio que trazamos nosotros (Angol 2013, Curarrehue 2025).
- 20 planos de 6 comunas, todos anteproyectos: «todavía no rigen sobre nadie».
- 354 documentos de 25 comunas, por estado en el registro EAE: 4 de un plan aprobado,
  95 con la EAE terminada (el registro no dice si el plan rige), 99 en tramitación,
  16 desistidos, 140 municipales.
- 9 comunas sin ningún mapa: Cholchol, Curacautín, Ercilla, Lautaro, Los Sauces,
  Melipeuco, Padre Las Casas, Perquenco y Victoria.

Lo calcula `scripts/22_inventario_visor.py` a `web/data/inventario.json`, leyendo sólo
lo que el visor ya publica; los estados EAE van por lista cerrada y uno desconocido cae
en «sin estado declarado». Va con `tests/test_inventario.py` y 3 comprobaciones e2e por
vista. La cifra de portada dejó de decir «con efecto legal», que el dato sólo sostiene
en 4 de 13 comunas.

De paso: el script 19 perdía tres planos de Teodoro Schmidt porque el archivo fuente
dice «Schimdt» (figuraba con 1 de 4). Ahora corrige la errata y se cae si un plano
queda sin comuna.

Pruebas: `pytest` 92 verdes. El e2e dio 318 OK y 0 hallazgos en una corrida; en otras
dos falló por carga lenta de la red (un `goto` a 30 s y «fuga de planos» sin planos
cargados), no por el inventario. La línea base roja del inventario se hizo en el panel
del navegador: sin el JSON, la sección no aparece y el resto de la página sigue.

`main` no se tocó en esta tanda: lo nuevo está sólo en la rama.

## Histórico: estado al 15-nov-2026, más tarde: familia 5 hecha, población expuesta en el visor

La rama se unió a `main` (fast-forward a 12b8b96, con el OK de Nicolás). Después, por
decisión suya de llevar la población al visor, la familia 5. Medición en
`docs/auditorias/2026-11-15/arreglos/familia-5/README.md`.

### Lo que se hizo

- `scripts/21_poblacion_expuesta.py` publica `web/data/poblacion-expuesta.json`
  (16,5 kB, offline): gente dentro de cada capa A por comuna, con los cuatro criterios,
  fracción rural, vulnerabilidad y, en el A derivado, el reparto con el borde movido.
  A normativo por fenómeno, nunca junto (F-302).
- Panel de la comuna y texto que se comparte: cifra central redondeada y siempre el
  rango; aviso si la mayor parte es rural; explicación de por qué es un rango.
  `sw.js` a v25. `ORDEN.md` con la fila 21.
- Angol fluvial: unas 6.600 personas (926 a 25.098). Temuco anegamiento: 16.780.
- Pruebas: `pytest` 86 verdes (7 nuevas en `tests/test_poblacion_expuesta.py`, rojas
  antes; una contrasta con `vC_reparto_independiente.py`).

### Decisiones abiertas

1. **Capas B y C**: no se publicó su población. El GORE pone entre 20 y 40 % de la
   región dentro de su mancha y el radar es 99 % rural; publicarlas pide otro texto.
2. **Criterio de canales** (Temuco ARC frente a Collipulli ZR-3), sigue abierto.
3. **Los Sauces, Lumaco y Purén**: sin ningún mapa. Se pueden vectorizar si aparecen
   láminas con zonas de riesgo en sus documentos (técnica de grilla UTM).

### Prompt para abrir la próxima sesión

> Estoy en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas`. Lee
> `CLAUDE.md`, `REGLAS.md` y la primera sección de `docs/PROXIMA_SESION.md`. Verifica
> la rama contra `origin` y que `pytest` dé 86 verdes. Pregúntame si publico la
> población de las capas B y C, y el criterio de canales. Después, buscar láminas de
> Los Sauces, Lumaco y Purén. Nada de guiones largos, y las capas no se fusionan.

---

## Histórico: estado al 15-nov-2026, cierre: familias 1 y 2 hechas, capa A hídrica desde GeoIDE en toda la región

Decisión de Nicolás (15-nov-2026): hacerlo para toda la región, así que las familias 1 y 2 son
un solo importador. Mediciones en `docs/auditorias/2026-11-15/arreglos/familias-1-2/README.md`.

### Lo que se hizo

- **Script 06**: lo hídrico sale de GeoIDE (`IPT/PRC_Araucania`, baja las 38 capas con
  `outSR=4326`). El tipo de fenómeno sale de una tabla explícita por (capa, ZONA, NOM),
  `ZONAS_GEOIDE`, y lo que suena a agua y no se publica está en `EXCLUIDAS_GEOIDE`. Una
  zona con texto hídrico que no está en ninguna bota el script; también si una zona de
  la tabla desaparece, o si el reemplazo pierde una zona del agregado (salvo las de
  `ZONAS_SUPERADAS`: Nueva Imperial ZR-1, reemplazada por la Res. 111/2025).
- Publicado: 136 polígonos hídricos (antes 65) en 13 comunas. Angol 21, Renaico 20,
  Toltén 21, Nueva Imperial 9: IoU 1,0 contra GeoIDE. Los 65 del agregado quedan de
  respaldo en `data/processed/areas_riesgo_prc_reemplazadas_por_geoide.geojson`.
- Año por polígono: la fecha del Diario Oficial de GeoIDE gana sobre el Atlas (Angol
  2022, Renaico 2023, Nueva Imperial 2025, Nueva Toltén y Villa Boldos 2026). El visor
  muestra «Instrumento: Resolución N del dd/mm/aaaa» (F-111) y ya no dice «el año no
  está declarado» bajo un polígono que lo trae.
- **Lámina del plan de Angol** (54 polígonos): respaldo en `data/processed/laminas/`,
  fuera del visor (`laminas_de_respaldo` en la configuración). El estudio de 2013 sigue.
- F-103: los textos visibles del visor salían del dato (`estado-comunas.json`); Angol
  ya tiene 21 polígonos y sale de la lista de comunas sin vectorial (19 de 32).
  Comentarios de `app.js` corregidos. `sw.js` a v24.
- `tests/auditoria_e2e.py`: dos puntos fijos quedaron obsoletos por el cambio de datos
  (estaban en la lámina retirada y en el borde del ZR-1 viejo); se movieron a puntos
  equivalentes, con la razón en el comentario. No se bajó ninguna exigencia.
- Pruebas: `pytest` 79 verdes (11 nuevas en `tests/test_capa_a_geoide.py`, rojas
  antes); `auditoria_datos.py` 151 OK y los 2 medios de septiembre; `auditoria_e2e.py`
  312 OK, 0 hallazgos.

### Decisiones abiertas que dejó la tabla (no bloquean)

1. **Temuco ARC «restricción canal» (117 ha) y ZE7 «restricción por anegamiento de
   inundación» (84 ha)**: excluidas porque la capa nacional del MINVU no las clasifica
   hídricas. Collipulli ZR-3 «en torno a canales» sí se publica, como antes. Falta un
   criterio único para los canales.
2. **Nueva Imperial**: un polígono de 94 ha tiene ZONA AR-2 y nombre AR-1 (inundable).
   Se clasificó fluvial por el nombre y lleva `nota_fuente`. Lo resuelve la ordenanza.
3. **Loncoche ZR-2A y ZR-2B**: GeoIDE no trae texto; se clasifican por la capa nacional.
4. GeoIDE responde lento: unos 6 minutos, con reintentos, para las 38 capas.

### Pendiente, igual que antes

Familia 5 (población expuesta por comuna, con su rango); F-104, F-107, F-108, F-109;
`mostrarPlano` y `isStyleLoaded`; `fA_zoom_comuna.js`; `vC_aldeas_doble_conteo.py`;
guiones largos viejos; **pedirle al practicante** sus polígonos, la tabla del Anexo 1,
los `.points` y el script del cruce. Y el **merge a `main`**: Nicolás lo dejó para
después de las familias 1 a 4, que ya están; falta su OK.

### Prompt para abrir la próxima sesión

> Estoy en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas`. Lee
> `CLAUDE.md`, `REGLAS.md` y la primera sección de `docs/PROXIMA_SESION.md`. Verifica
> que la rama esté al día con `origin` y que `pytest` dé 79 verdes. Las familias 1 a 4
> de la auditoría del 15-nov están hechas: pregúntame por el merge a `main` y por el
> criterio de canales (Temuco ARC frente a Collipulli ZR-3). Después, familia 5:
> población expuesta por comuna con su rango, nunca un solo número. Nada de guiones
> largos, y las capas no se fusionan.

---

## Histórico: estado al 15-nov-2026, noche: familias 3 y 4 arregladas, Nicolás decidió las cinco

### Decisiones de Nicolás (15-nov-2026, noche)

| # | Pregunta | Decisión |
|---|---|---|
| 1 | Angol | GeoIDE reemplaza y la lámina queda de respaldo: el vectorial oficial (AR-2a y AR-2b, Res. 40/2022) pasa a A normativo; la vectorizada queda trazable en `data/processed`, fuera del visor |
| 2 y 3 | Censo y población al visor | GPKG del INE, población por comuna: fuente fija con sha256; población expuesta precalculada por comuna, con su rango |
| 4 | Tsunami | No entra por ahora y queda anotado: hecho, `docs/INVENTARIO_FUENTES.md` §6a |
| 5 | `main` | Unir después de las familias 1 a 4: faltan la 1 y la 2 |

### Lo que se hizo (commits en la rama, **sin push**)

- **`e4dc07b` Familia 4, censo** (F-300, F-309, F-380, F-308). El script 16 lee el GPKG
  del INE (`Manzanas_CPV24` + `Entidades_CPV24`) y omite `Aldeas_CPV24` solo después de
  comprobar que cada aldea es la suma de sus manzanas «ALDEA» (si no, se cae). Rótulos
  `manzana_urbana` / `manzana_aldea` / `entidad_rural`. Región 1.003.546 personas (antes
  1.021.433); `estado-comunas.json` cambia `personas` en exactamente 19 comunas y ningún
  otro campo; `hogares_agua_de_rio` pasa a `viviendas_agua_de_rio`. Guarda
  `tests/test_censo.py`, 4 rojas antes y verdes después. Rebaja propagada con marca en
  `GUIA_PRACTICANTE.md` y `PRACTICA_PROFESIONAL.md`. Mediciones en
  `docs/auditorias/2026-11-15/arreglos/familia-4/`.
- **`f342ede`** tsunami anotado en el inventario.
- **`906a8c3` Familia 3, veredicto** (F-100, F-101, F-102, F-105, F-106, F-110, F-113;
  hecho por un subagente, verificado aquí). Dos raíces: (1) `porQue`, el detalle y el
  texto compartido decidían por su cuenta; ahora `evaluar` devuelve `decide` y los tres
  lo leen; (2) el visor respondía sobre puntos que nadie eligió. Mediciones: F-101
  «Sin registros» 22 de 30 comunas a 0 (`vA_sondas`); F-105 el mismo punto da alto a 0,
  60 y 120 m (antes medio a 0 m; lo repetí con `vA_borde_no_monotono.js`); F-100 de 532
  de 532 puntos sin explicación a 0; F-102 de 4 FALTA a 0; F-106 la precisión del GPS
  ya no se arrastra. Guarda: 9 comprobaciones nuevas en `tests/auditoria_e2e.py`
  (`auditar_lo_que_dice_el_veredicto`), rojas antes del cambio. `sw.js` a v23.
- Pruebas: `pytest` 68 verdes; `auditoria_datos.py` 151 OK y los 2 hallazgos medios de
  septiembre (años de la capa A, km² de la capa B); `auditoria_e2e.py` 312 OK y 0
  hallazgos en la corrida de verificación (con el código de las dos familias juntas).

### Lo que no se hizo y por qué

1. **Familias 1 y 2 (capa A, GeoIDE)**: ya tienen decisión, no alcanzó la sesión. La 1
   toca `web/app.js` (F-103: cinco textos dicen que Angol no tiene vectorial) y
   `estado-comunas.json` (`le_falta` de Angol dice lo mismo); la 2 toca la capa A
   (Nueva Imperial Res. 111/2025, Renaico, Toltén). Van **de a una**: comparten archivos.
2. **Familia 5, población expuesta por comuna** (decisión 3): no empezada. Publicar el
   rango (reparto por área con el error de borde de cada lámina), nunca un solo número.
3. **F-104, F-107, F-108, F-109**: decisiones de diseño, sin tocar. F-108 (campamentos
   fuera del veredicto, Wenehuen con titular «Sin registros») es la que más pesa.
4. **Falla intermitente del e2e «plano sobre el mapa [móvil]»**: no se repitió en 4
   corridas. La causa está en el visor: `mostrarPlano` no carga mientras
   `map.isStyleLoaded()` es falso, y en MapLibre 4.7.1 eso dura mientras carga
   cualquier tesela; si el `moveend` llega antes, el plano no se agrega ni se reintenta.
   La prueba ahora espera por contenido (hasta 12 s). Arreglo del visor pendiente:
   intentar `addSource` y reintentar en `idle`.
5. `tools/auditoria/fA_zoom_comuna.js` sigue imprimiendo 22: evalúa el centroide, no la
   interfaz. El instrumento que mide el visor real es `vA_sondas.js F101`.
6. `vC_aldeas_doble_conteo.py` se cae con `AttributeError` sobre el censo nuevo porque
   ya no hay aldeas que medir (DataFrame vacío). No se tocó: es la medición de antes.
7. Guiones largos: quedan los de antes (unos 25 en el paquete, 53 en `web/app.js`).
8. **Pedirle al practicante** sus polígonos, la tabla del Anexo 1, los `.points` y el
   script del cruce. Sigue sin hacerse.

### Prompt para abrir la próxima sesión

> Estoy en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas`. Lee
> `CLAUDE.md`, `REGLAS.md`, la primera sección de `docs/PROXIMA_SESION.md` y
> `docs/auditorias/2026-11-15/SINTESIS.md`. Verifica que la rama esté al día con
> `origin` y que `pytest` dé 68 verdes. Las decisiones ya están tomadas (tabla de
> arriba). Haz la familia 1 (Angol: GeoIDE como A normativo, la vectorizada de
> respaldo, F-103 en los textos) y después la 2 (capa A de Nueva Imperial, Renaico y
> Toltén), de a una, con el ciclo de GUIA_MAESTRA_AUDITORIAS.md §6: medición antes y
> después, guarda roja primero, commit por familia. Con eso, pregúntame por el merge a
> `main`. Nada de guiones largos, y las capas no se fusionan.

---

## Histórico: estado al 15-nov-2026, tarde: la auditoría de los tres frentes está hecha y verificada

Los tres frentes que dejó planeados el traspaso de la mañana corrieron en paralelo, cada
uno con su verificador de contexto limpio y del otro modelo. **50 hallazgos de los
auditores, ninguno refutado, y 7 nuevos de los verificadores.** La síntesis por familias, con los IDs finales y la gravedad del verificador,
está en `docs/auditorias/2026-11-15/SINTESIS.md`; empezar por ahí.

Lo que cambia el plan:

1. **Angol: la capa derivada es una copia degradada del vectorial oficial.** GeoIDE
   publica el AR-2a de la Resolución 40/2022 y nuestras láminas cubren el 72 % (faltan
   78,4 ha), sin el AR-2b. No es georreferencia ni otra versión del plan: el contorno
   oficial calza con el achurado. Es el vectorizador, que no ve el achurado sobre fondo
   oscuro, y bajar el umbral no lo arregla. El IoU de 0,20 de septiembre queda explicado
   (plan contra estudio de 2013). Y el visor dice en cinco textos que ese vectorial no
   existe (F-103).
2. **La capa A está vieja o incompleta** en Nueva Imperial (Res. 111/2025), Renaico (falta
   el pueblo) y Toltén (faltan Nueva Toltén y Villa Boldos). GeoIDE lo trae.
3. **El censo cuenta dos veces a 17.887 personas**: las 33 aldeas son 505 manzanas de la
   capa 0. La región suma 1.003.546, no 1.021.433, y el visor muestra habitantes inflados
   en 19 comunas. El GPKG del INE es el mismo dato que el de Esri (17 campos, cero
   diferencias) y trae `TIPO_MZ`, que es lo que revela el duplicado.
4. **La población expuesta depende más del criterio que de la capa**: el AR-2a de Angol va
   de 429 a 22.113 personas; el reparto por área da 4.943, -16/+17 % con el error de borde.
   Publicar por manzana pesaría 0,7 a 6,1 MB con gzip; por comuna, 15 kB.
5. **Veredicto**: elegir comuna responde «Sin registros» en 22 de 30 (F-101), la pestaña de
   detalle contradice al titular de borde (F-100), el texto reenviado no nombra la capa que
   decidió (F-102), la banda de borde rebaja alto a medio (F-105).

Además, hecho hoy:

- Sin guiones largos en `GUIA_PRACTICANTE.md`, `PRACTICA_PROFESIONAL.md` y el script 20
  (`d7d46e5`). **Quedan unos 25** en los `.md` del paquete, que vienen de los textos de
  `fuente` de los scripts 01, 02 y 18 (el rótulo de fuente del MINVU y de SENAPRED, por
  ejemplo) y de `tools/auditoria/revisar_poligonos_provincia.py`. Corregirlos cambia
  `web/data/`, así que va con la regeneración de capas. `web/app.js` tiene 53 y el resto
  del repo unos 2.000.
- Las descargas quedaron en `data/raw/geoide_minvu_araucania/`,
  `data/raw/geoide_minvu_araucania_verif/` y `data/raw/censo_ine_2024_R09/` (111 MB).
- Los recortes de lámina de la verificación B no se versionan (`.gitignore`); se regeneran
  con `tools/auditoria/vB_angol_fondo_oscuro.py`.
- Borrador del mensaje para pedirle los datos al practicante, entregado a Nicolás en el
  chat. **Sigue pendiente pedirle** el GeoPackage con la tabla del Anexo 1, los `.points` y
  el script del cruce.

### Decisiones que son de Nicolás, no tareas

1. **Angol**: ¿la capa oficial de GeoIDE reemplaza a la vectorizada como A normativo, y la
   vectorizada queda como respaldo trazable o se retira? La evidencia apoya reemplazar.
2. **Fuente del censo**: pasar al GPKG del INE (mismo dato, archivo fijo con sha256).
3. **Publicar población al visor**: por comuna precalculada (15 kB) o por manzana recortada
   (0,7 a 6,1 MB), y con qué criterio a la vista (se publica siempre el rango).
4. **Tsunami**: GeoIDE tiene un servicio de inundación por tsunami para cuatro comunas
   costeras (F-208, F-280). riesgomapas es fluvial; ¿entra como capa aparte o no?
5. **Publicar la rama**: sigue sin merge a `main`.

**Decididas por Nicolás el 15-nov-2026, noche**, en la sesión de arreglos:

1. Angol: GeoIDE reemplaza y la lámina queda de respaldo.
2. y 3. Censo: GPKG del INE, población por comuna.
4. Tsunami: no entra por ahora y queda anotado.
5. `main`: unir después de las familias 1 a 4.

### Prompt para abrir la próxima sesión

> Estoy en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas`. Lee
> `CLAUDE.md`, `REGLAS.md`, la primera sección de `docs/PROXIMA_SESION.md` y
> `docs/auditorias/2026-11-15/SINTESIS.md`. Verifica que la rama esté al día con `origin`.
> Las decisiones que tomé sobre la lista «Decisiones que son de Nicolás» son: [completar].
> Con eso, arma un plan por familia contra el código de hoy (GUIA_MAESTRA_AUDITORIAS.md
> §6: un defecto raíz por plan, medición antes y después, test que falle primero) y
> ejecútalo en paralelo donde las familias no toquen los mismos archivos. La familia 3
> (veredicto) toca `web/app.js`; la 1 y la 2 tocan la capa A y `estado-comunas.json`; la 4
> toca los scripts 16 y 19. Nada de guiones largos, y las capas no se fusionan.

---

Lo de abajo es el traspaso anterior. Se conserva entero.

---

## Histórico: estado al 15-nov-2026, mañana: el proyecto despertó con tres novedades que reordenan el plan

El proyecto estuvo dormido dos meses (último commit, 8-sep). Al retomarlo: **64 tests
verdes sin tocar nada** y árbol limpio, así que lo que el traspaso de septiembre afirma
sigue siendo cierto contra el código de hoy.

Lo primero que se hizo fue poner a salvo el trabajo: había **45 commits locales sin
subir** y `origin/main` seguía en el 12 de agosto. Tres meses de trabajo existían solo
en un disco. La rama `visor-simple-y-laminas-vectorizadas` ya está en GitHub con
upstream configurado (132 archivos, 30.394 inserciones), revisada antes de empujar: sin
credenciales, sin archivos sobre 5 MB, y el zip del paquete y el censo correctamente
ignorados. **`main` no se tocó**, así que la decisión de publicar sigue pendiente.

### 1. El practicante entregó su informe, y hay que pedirle los datos

`ANALISIS_MALLECO_FINAL.docx` de Sebastián Ignacio Catalán Mancilla, fechado el
13-nov-2026. Hizo con nuestro paquete exactamente el análisis que a riesgomapas le
falta, y en algunas cosas fue más lejos:

- **Vectorizó siete comunas** (Angol, Collipulli, Los Sauces, Lumaco, Purén, Renaico y
  Traiguén) partiendo de los documentos que `TAREAS.md` le priorizó. Nosotros teníamos
  tres láminas de una sola comuna.
- **Amplió a tres peligros**: remoción en masa, inundación y anegamiento. riesgomapas
  está acotado a inundación fluvial.
- **Calculó población expuesta por reparto de área**: habitantes por la fracción de
  superficie de la manzana que cae dentro de la zona. Resultado: **14.158 de 125.584
  habitantes de poblados (11,3 %)**, y Angol concentra el 73 % (10.387 personas,
  20,1 %). Lumaco es el de mayor porcentaje (44,3 %).
- **Hizo el análisis de sensibilidad que el método exige**, y es la parte más honesta
  del informe: según el criterio, Angol va de 2.175 personas (4 %, solo manzanas
  enteramente dentro) a 28.192 (55 %, cualquier manzana que roce la zona). Eligió el
  reparto por área, 10.387, que coincide con el del punto representativo (10.674).
- Cruzó además establecimientos educacionales, de salud, antenas y red vial, y declaró
  sus límites sin adornos: exposición potencial y no riesgo, sin obras de mitigación,
  y los porcentajes entre comunas no son comparables ni son un ranking.

**Lo que falta y hay que pedirle: los polígonos.** En Descargas solo está el `.docx`.
Sin su base georreferenciada no se puede integrar a riesgomapas ni verificar ninguna de
sus cifras. Pedirle el GeoPackage o los shapefiles con la tabla de atributos del Anexo 1,
y si los tiene, el `.points` de cada georreferenciación y el script de Python del cruce.

**La tensión conceptual que hay que resolver antes de integrar**: él construyó una «base
unificada de peligros» y riesgomapas tiene prohibido fusionar capas de evidencia. No es
contradicción automática, porque cada polígono suyo conserva fuente, año y escala, pero
hay que decidir cómo entra: como capa A derivado con su procedencia por polígono, y
nunca como una capa única de «peligro».

### 2. Angol sí está en el vectorial del MINVU, en otro servidor

Esto corrige una conclusión del proyecto. riesgomapas afirma que Angol no tiene ni un
polígono de área de riesgo en el vectorial del MINVU, y ésa fue la razón de vectorizar
sus láminas a mano. Es cierto para el servicio que usamos
(`services3.arcgis.com/.../prc_riesgo_nacional_visor_P`, el agregado nacional) y **falso
para GeoIDE**, otro servidor del mismo ministerio que el practicante citó en su
bibliografía:

    https://geoide.minvu.cl/server/rest/services/IPT/PRC_Araucania/FeatureServer

38 capas, una por comuna, con capas propias de área de riesgo. Medido el 15-nov:

| Capa | Polígonos | Lo que teníamos |
|---|---:|---:|
| `PRC_Angol_Area_de_riesgo` (29) | 81 | 0 |
| `PRC_Collipulli_Area_de_riesgo` (23) | 68 | 38 |
| `PRC_Renaico_Area_de_riesgo` (31) | 20 | 1 |

Traen `ZONA` (AR-1c, AR-2a), `NOM` («Áreas de Riesgo Inundables o Potencialmente
Inundables», el texto exacto que usamos), `UPERM`, `UPROH`, y los datos del
instrumento: `T_DO` Resolución, `N_DOC` 40, `P_DO` **14/10/2022**.

Tres consecuencias:

1. **Responde la pregunta que quedó abierta el 8-sep.** El plano del PRC de Angol
   declara 2026 (su ordenanza) y no se sabía de qué año era la evidencia. GeoIDE dice
   que el instrumento es la Resolución 40 del 14-10-2022.
2. **Es la validación independiente que faltaba** para los 54 polígonos AR-2a que
   derivamos de las láminas, y el IoU de 0,20 contra el clasificador independiente
   seguía sin explicación. Ahora hay con qué contrastar, geometría contra geometría.
3. **El anti-patrón se generaliza**: ya estaba anotado que un catálogo estatal caído no
   prueba que el dato no exista. La variante nueva es que **un servicio del MINVU no
   son todos los servicios del MINVU**. Hay que barrer `geoide.minvu.cl` completo antes
   de volver a declarar que a una comuna le falta su vectorial.

### 3. El censo por manzana ya está descargado, pero no llega al visor

Nicolás propuso agregar la población por manzana del Censo 2024. Ya está:
`data/processed/censo/censo-2024-araucania.geojson`, que produce
`scripts/16_censo_2024.py`. **17.107 polígonos** (12.381 manzanas urbanas y 4.726
entidades rurales), **1.021.433 personas**, y campos que para inundación valen oro:

`n_fuente_agua_rio` (quien saca agua del río pierde el agua potable, no solo la casa),
`n_viv_hacinadas`, `n_mat_paredes_precarios`, `n_tipo_viv_mediagua`, `n_edad_60_mas`,
`n_edad_0_5`, `n_discapacidad`, `n_jefatura_mujer`, `n_hog_allegados`,
`n_distrib_agua_acarreo`.

**Dos cosas lo frenan.** Pesa **69,8 MB**, y el visor tiene que funcionar offline en un
celular de gama baja, así que hay que decidir qué se publica (agregado por manzana
recortado a las manchas, teselas vectoriales, o precalculado). Y hoy el cruce es solo
**agregado por comuna** en `estado-comunas.json`: dice que Angol tiene 52.605 personas
y 495 hogares con agua de río, pero no cuántos de ellos están **dentro** de la mancha.
Ésa es la brecha de lógica central del visor, y es la misma que el practicante resolvió
para su informe.

Nicolás también pasó la **fuente oficial del INE** en GPKG, que no es la que usamos
(nosotros vamos al servicio de Esri Chile). Responde 200, pesa 40,1 MB y está
actualizada a diciembre de 2025:

    https://storage.googleapis.com/bktdescargascenso2024/Cartografia/GPKG/Cartografia_censo2024_R09.zip

Vale compararlas antes de elegir: la del INE es fuente primaria y la de Esri trae los
microdatos. Descargarla en carpeta propia y vacía, como dato no confiable.

## Lo que sigue pendiente de antes

1. **Regenerar la capa B.** El total ya está bien (5.082 ha, la unión). Lo que exige
   volver a bajar los rásters: `make_valid` al vectorizar (585 de 1.075 polígonos
   inválidos en origen, 0 en lo que se entrega) y medir el enriquecimiento sobre lo
   publicado y no sobre la máscara ráster.
2. **Cuatro polígonos sin año** en la capa A: Loncoche (dos sectores), Nueva Imperial y
   Pucón. Ahora hay dónde buscarlo: GeoIDE trae `P_DO` y `N_DOC` por comuna.
3. **La cola de validación en campo** (C-01 a C-13 del informe del 6-sep).
4. **Publicar**, que sigue siendo decisión y no tarea: falta hosting, gzip, y
   geocodificador y teselas propios. Hoy usa Nominatim y el servidor de OSM, que no
   admiten tráfico de producción.
5. **Deuda de estilo**: los documentos del paquete del practicante tienen guiones
   largos, contra la regla del workspace. `grep -c "—"` tiene que dar 0 en cada `.md`
   antes de entregar, y los `.docx` se regeneran con el script 20.

## Prompt para abrir la próxima sesión

Copiar y pegar todo lo que sigue.

> Estoy en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas`. Lee
> `CLAUDE.md`, `REGLAS.md` y la primera sección de `docs/PROXIMA_SESION.md` (estado al
> 15-nov-2026). Lo que te pedí en la sesión anterior:
>
> 1. Revisar el estado del proyecto y si hay sesiones más nuevas de él.
> 2. Auditar la lógica del visor y ver si se puede mejorar.
> 3. Buscar mejoras en el mismo dashboard y proponer cuáles son los objetivos.
> 4. Analizar si todo esto se hace en esa sesión o en una nueva.
> 5. Agregar la población por manzana censal del último censo:
>    `https://storage.googleapis.com/bktdescargascenso2024/Cartografia/GPKG/Cartografia_censo2024_R09.zip`
> 6. Revisar el informe del practicante que trabajó con nosotros en algo similar, sólo
>    para Malleco: `C:\Users\nmend\Downloads\ANALISIS_MALLECO_FINAL.docx`.
> 7. Avanzar con todo en paralelo si es posible.
>
> Los puntos 1, 3 y 4 ya quedaron respondidos en el traspaso: no hay sesiones más nuevas,
> los objetivos están escritos, y se decidió esta sesión nueva. Verifica que siga siendo
> cierto (`git log`, `git status`, que la rama esté al día con `origin`) y sigue con lo
> demás.
>
> **El plan que quedó listo para ejecutar**, en tres frentes disjuntos y en paralelo con
> subagentes (la sesión anterior no tenía herramienta para abrir sesiones, y los
> subagentes además dan el contexto limpio que la guía exige):
>
> - **Frente A, auditoría de la lógica del veredicto** (Opus). `evaluar()` y los textos de
>   `web/app.js`: qué capas consulta, cómo combina sin fusionar, qué dice cuando no hay
>   dato, la diferencia entre «no se inunda» y «nadie midió», la banda de borde, y si la
>   lógica sigue siendo la correcta ahora que hay población por manzana y vectorial
>   oficial para Angol. Solo audita. IDs F-100 a F-199.
> - **Frente B, GeoIDE del MINVU** (Sonnet, es el más mecánico). Barrer las 38 capas de
>   `geoide.minvu.cl/server/rest/services/IPT/PRC_Araucania/FeatureServer`, inventariar
>   qué hay por comuna y qué es hídrico, y el contraste geometría contra geometría entre
>   los AR-2a de `PRC_Angol_Area_de_riesgo` y nuestros 54 AR-2a derivados de las láminas
>   (IoU, área, desplazamiento). Eso cierra el IoU de 0,20 que quedó sin explicar. No
>   toca la capa A publicada. IDs F-200 a F-299.
> - **Frente C, población expuesta espacial** (Opus, es el más delicado de método). Cruce
>   del censo que ya está en `data/processed/censo/censo-2024-araucania.geojson` contra
>   cada capa de evidencia **por separado**, con los cuatro criterios de sensibilidad del
>   practicante (manzana entera dentro, punto representativo, reparto por área, cualquier
>   intersección), piezas sin traslape, y los campos de vulnerabilidad (agua del río,
>   hacinamiento, mayores de 60, discapacidad). Comparar además la fuente del INE del
>   punto 5 contra la de Esri que usamos, descargándola en carpeta propia y vacía como
>   dato no confiable. No publica al visor. IDs F-300 a F-399.
>
> Reglas para lanzarlos, de `GUIA_MAESTRA_AUDITORIAS.md` (léela antes, §5 sobre todo):
> el bloque de `docs/_prompts/PREAMBULO-AUDITOR.md` se pega **entero** en cada prompt, sin
> resumir; cada frente escribe sus instrumentos en `tools/auditoria/` con nombres que no
> choquen y con `--control`; los informes van a `docs/auditorias/<fecha de hoy>/`; los
> hallazgos los verifica después **otro** agente con contexto limpio, que escribe sus
> caminos de ruptura antes de leer el informe. Usa los modelos que correspondan a cada
> tarea, sin abusar del más caro.
>
> Del practicante: solo dejó el `.docx`, sin polígonos. Recuérdame pedirle el GeoPackage
> con la tabla del Anexo 1, los `.points` y el script del cruce. El informe no se sube al
> repositorio, que es público y el documento es suyo: se lee desde Descargas.
>
> Nada de guiones largos en lo que escribas, y las capas de evidencia no se fusionan.

---

Lo de abajo es el traspaso anterior. Se conserva entero: saber qué se creía antes es
lo que caza los falsos positivos.

---

## Histórico: traspaso del 7-sep-2026

## Estado al 7-sep-2026: el ciclo de arreglo de la auditoría está hecho

**Verde y árbol limpio**: 64 tests · 151 comprobaciones de datos con 2 hallazgos medios
declarados · **285** comprobaciones en navegador real (eran 273; las 12 nuevas son las que
faltaban para que el defecto grande no pudiera volver a pasar).

**Lo que se arregló**, en once commits, cada uno con su medición antes y después. El informe
completo de la auditoría sigue en `docs/auditorias/2026-09-06/INFORME.md` y su numeración F-xx
es la que usan los mensajes de commit.

- **El veredicto miraba cuatro de las siete capas que el visor dibuja** (F-01). La capa
  derivada, el modelo del GORE y el JRC no entraban. Un vecino de Angol dentro del AR-2a de su
  plan regulador vigente leía «no cae dentro de un área de riesgo»: Angol y Curarrehue no
  tienen ni un polígono en el vectorial del MINVU, así que ésa era su única evidencia
  normativa. Ahora entra, con bloque propio, sello «trazado derivado» en texto y los metros de
  incertidumbre del borde.
- **Los cuadros de la leyenda se publicaban como territorio** (F-03): 6,1 y 5,6 ha de «Alto» y
  «Medio» sobre un potrero al sur de Angol. Se declara la caja de leyenda y se excluye.
- **La limpieza por grosor mordía el borde y corría la mancha** (F-04). La apertura con núcleo
  par desplazaba todo 1 px al sureste y se comía el 25 % de «Alto» de Angol. Se cambió por
  apertura por reconstrucción: IoU contra la lámina de 0,70 a 0,84 en Angol y de 0,83 a 0,96 en
  Catripulli, desplazamiento del control sintético de 5,23 m a 0,04 m.
- **Faltaba media Angol** (F-05): el plano del PRC son dos pliegos y sólo estaba vectorizado
  uno. Al cargar el segundo, los tres puntos crónicos «Alto» de SENAPRED que estaban a 1,1-1,3
  km del AR-2a caen **dentro**. RMSE 1,22 m con 4 grados de libertad.
- **Sin señal el service worker servía `index.html` como si fuera un plano** (F-06), y el botón
  decía «Plano cargado». Y **la advertencia «no significa que acá no se inunde» nunca viajaba**
  en el texto que se reenvía (F-07), por leer un campo que no existe.
- **A tres metros del borde el visor decía «sin registros»** (F-09) mientras el sitio pide
  «mira la mancha, no su borde». Hay banda de borde con los dos números, y se usa la precisión
  que informa el GPS.
- La comuna se atribuía por el punto crítico más cercano a cualquier distancia (F-10): Temuco
  salía como Padre Las Casas. Una entrada ausente publicaba un inventario falso en silencio
  (F-12). La capa A tenía un duplicado exacto, tres canales fuera del filtro y un año perdido
  (F-14). La capa B sumaba órbitas que se solapan (F-15).

**Lo que queda pendiente y por qué:**

1. **Regenerar la capa B.** El total ya no está mal: se recalculó la unión sobre la huella
   que está en disco —`tools/auditoria/indice_sar_es_la_union.py`, con su control positivo— y
   el índice publicado declara 5.082 ha en vez de 5.776. Lo que sigue pendiente exige volver a
   bajar los rásters: aplicar `make_valid` al vectorizar (585 de 1.075 polígonos son inválidos,
   sin efecto medido en el visor) y medir el enriquecimiento sobre lo publicado y no sobre la
   máscara ráster.
2. **Cuatro polígonos sin año** en la capa A: Loncoche (dos sectores), Nueva Imperial y Pucón
   no están en el Atlas de CIGIDEN. El año hay que sacarlo del decreto.
3. ~~**El «Medio» de Angol se reconoce mal**~~ — **medido el 8-sep, no era un defecto.** El
   color declarado `(0,114,255)` está a **3,6 unidades RGB** del que la lámina usa de verdad
   `(0,112,252)`; el «Alto», a 4,6. Los 54 de la sospecha original venían de un muestreo que
   confundía la nube de «Alto» con la de «Medio»: son las dos únicas manchas azules de la
   lámina y están a 99 unidades una de otra, así que un radio de búsqueda generoso alrededor
   de «Medio» devuelve el dominante de «Alto», que es siete veces más numeroso.
   `tools/auditoria/color_declarado_vs_lamina.py` asigna cada píxel a la clase declarada más
   cercana ANTES de muestrear, y así ninguna clase puede contestar por otra. El IoU de 0,20
   contra el clasificador independiente sigue abierto, pero ya no se explica por el color.
4. **La cola de validación en campo** (C-01 a C-13 del informe) sigue abierta: son las
   preguntas que sólo se responden mirando el terreno, la ortofoto o el documento.

**El paquete de Malleco para el practicante está generado** con los arreglos ya aplicados:
`data/processed/paquete_malleco/` — 12 capas en un GeoPackage, con la procedencia embebida capa
por capa, las tres láminas derivadas de Angol (150 polígonos) con su `estado_tramite` y su
incertidumbre en metros, y `TAREAS.md` priorizado por comunas con gente y registro de
inundación pero sin cartografía: Los Sauces, Curacautín, Victoria y Ercilla no tienen nada. Se
regenera con `python scripts/20_paquete_practicante.py --provincia Malleco`.

**Lo siguiente es una decisión, no una tarea**: publicar. Falta hosting, gzip, y geocodificador
y teselas propios — hoy usa Nominatim y el servidor de OSM, cuyas políticas no admiten tráfico
de producción.

Lo de abajo es el traspaso anterior (9-ago-2026); sigue vigente como contexto.

---

Estado al **9-ago-2026**. Copiar y pegar la sección de abajo al abrir la próxima
sesión.

---

Estoy trabajando en `Volcanologia/riesgomapas/`: un visor abierto de exposición a
inundaciones para La Araucanía. Lee primero `README.md`,
`docs/INVENTARIO_FUENTES.md` y `docs/PROPUESTA.md`.

## Lo que ya está hecho (no rehacer)

Arquitectura: **cuatro capas de evidencia separadas y etiquetadas** (A normativo /
B observado / C modelado / D operacional), **nunca fusionadas en un índice único**.

| Capa | Estado | Cifras |
|---|---|---|
| **A · Normativo** | ✅ | 63 polígonos de área de riesgo por inundación (MINVU, vectorial abierto) + **24 planos de PRC georreferenciados** desde su grilla UTM impresa, error < 2 m |
| **B · Observado** | ✅ | **5.082 ha** de huella observada —la unión de 3 órbitas que se solapan; su suma daría 5.776— sobre 17.382 km² mirados, **sin ninguna cuenta** |
| **C · Modelado** | ✅ | 6 períodos de retorno del JRC (2016, ~1 km) |
| **D · Operacional** | ✅ | 1.374 puntos críticos SENAPRED, **440 de inundación fluvial** (211 crónicos) + 15 campamentos con 537 hogares en área de riesgo |

Además:

- **Índice de 5.991 documentos** del registro EAE nacional (411 de La Araucanía,
  todos escaneados) + **97 documentos** cosechados de los 32 sitios municipales.
- **Catálogo público** en `web/documentos.html`: **354 documentos, 224 láminas,
  25 comunas**, con enlace directo a la página del PDF (`...#page=13`).
  20 de las 32 comunas tienen al menos una lámina localizada.
- **Frontend estático + PWA offline**, rediseñado: paleta anclada en cartografía
  de riesgo, cifras calculadas de los datos, buscador con sugerencias que
  funcionan sin señal.
- Todo dato publicado lleva **fuente y año pegados a cada geometría**; el año
  nunca se inventa (va «no declarado por la fuente» cuando corresponde).
- **63 tests unitarios** + **273 comprobaciones end-to-end** en navegador real
  (`python tests/auditoria_e2e.py`), sobre escritorio claro, oscuro y celular.
  ⚠️ Al integrar la capa B la auditoría daba **108/108 sin mirarla ni una vez**:
  si se agrega una capa, hay que agregarle comprobaciones o su verde no dice nada.

## La capa B no estaba bloqueada — corrección del 9-ago-2026

Este documento decía que la capa B requería credenciales de Copernicus Data
Space. **Eso era cierto de CDSE, no del dato.** El error de razonamiento vale más
que el dato: se anotó «requiere credenciales» como una propiedad del *producto*
cuando era una propiedad de *un proveedor*. El mismo Sentinel-1 se distribuye por
varios espejos con políticas de acceso distintas.

Las tres piezas, todas verificadas leyendo bytes reales, sin ninguna cuenta:

1. **El catálogo de CDSE responde anónimo.** El endpoint OData
   `catalogue.dataspace.copernicus.eu/odata/v1/Products` contesta consultas sin
   token; sólo la *descarga* exige OAuth. El pipeline usa el STAC de Microsoft
   Planetary Computer, que también es anónimo, porque además entrega los enlaces
   a los assets.
2. **Los píxeles salen por Microsoft Planetary Computer.** La colección
   `sentinel-1-grd` se firma con un token SAS que entrega
   `planetarycomputer.microsoft.com/api/sas/v1/token/sentinel1euwest/s1-grd`
   **sin autenticación**. Los assets `vv`/`vh` son COG: un `Range: bytes=…`
   devuelve una ventana espacial sin bajar la escena de ~1 GB.
3. **La anotación SAFE completa está en el mismo contenedor.** Es lo que permite
   calibrar de verdad: `annotation/calibration/calibration-iw-vv.xml` trae la LUT
   de `sigmaNought`, así que se llega a σ⁰ absoluto y no a números de sensor sin
   unidad.

Salvedades reales: el token SAS **caduca en ~1 hora** —hay que re-firmar dentro
del bucle, no al principio— y hay límite de tasa para anónimos. La colección
`sentinel-1-rtc`, ya corregida por terreno, **sí** exige cuenta: con GRD hay que
hacer la geocodificación uno mismo.

> **Regla que queda**: antes de anotar un dataset como bloqueado por credenciales,
> recorrer los espejos (CDSE, Planetary Computer, AWS Open Data, ASF) y probar una
> **lectura real de bytes**, no la existencia del registro.

### Lo que costó caro, y no hay que volver a pagar

Los dos falsos positivos grandes **no se ven en el total: se ven en la
distribución espacial**. Los dos casi se publican.

1. **Nieve húmeda.** La primera corrida declaró 1.252 km². El 74,7 % caía en la
   franja cordillerana. En banda C la nieve mojada es radiométricamente
   **indistinguible** del agua: ningún umbral la separa, sólo la geomorfología.
2. **El océano.** Después de filtrar la nieve, una órbita seguía declarando
   903 km²: altitud mediana **0 m**, 98 % a menos de 1 km de agua permanente. El
   mar liso en la pasada vespertina contra el mar picado de las referencias
   matinales. Aportaba **871 de esos 903 km²**.

Los dos se descartan con el DEM **Copernicus GLO-30** (pendiente ≤ 5°, altura
entre 0,5 y 1.200 m), que también es COG público sin credenciales.

Tercer error, de otra familia: el umbral de agua se derivaba del **percentil 90**
del agua permanente. Esa cola brillante es agua rugosizada por viento —erosionar
la máscara tres veces no la mueve—, así que el umbral quedaba tan permisivo como
el agua peor comportada de la escena. Va en la **mediana**.

Y uno de infraestructura: con el disco lleno quedó un **GeoTIFF truncado pero
presente**, y la corrida siguiente lo dio por bueno. Ahora la caché se valida
leyendo las esquinas. Ojo: **Windows Storage Sense borra `%TEMP%`** cuando el
disco se llena — se llevó dos logs y el Chromium de Playwright a mitad de sesión.

**Verificación** contra los puntos críticos hídricos de SENAPRED, que no
participaron en la derivación: **×2,8 de enriquecimiento** a 300 m (55/371 contra
390/7.420 al azar), ~8 σ. La cifra era ×1,7 mientras la capa D mezclaba desborde
de cauce con drenaje urbano: los puntos de colector, que el radar no puede ver,
diluían la verificación de nuestra propia capa.

## Lo que sigue, por valor

1. **Georreferenciar el Catastro de Anegamientos de Temuco.** Es el caso que
   motivó el proyecto y el de mayor población afectada. Está en el Estudio de
   Aguas Lluvias, **página 13**, como figura rasterizada sin grilla: requiere
   puntos de control a mano en QGIS y `04_georreferenciar.py`, que ya lee el
   formato `.points`.

2. **OCR de márgenes** para los 25 planos rechazados por grilla vectorizada
   (Purén, Collipulli, PRI Villarrica–Pucón, entre otros). Verificado en Purén:
   la capa de texto del PDF sólo contiene `1976`, `1992` y `2026`; la grilla se
   ve al renderizar pero es dibujo. Habría que renderizar las franjas de margen,
   pasarles OCR y alimentar el mismo `08_georreferenciar_grilla.py`.

3. **Los vacíos comunales — actualizado 24-ago-2026, quedan 11.**

   Dos cosas los redujeron. Ver §6bis y §4.3 del inventario.

   **(a) El cosechador municipal preguntaba por un solo marco legal.** Un
   municipio publica la misma amenaza bajo tres leyes con vocabularios que no
   comparten ni una palabra: plan regulador (Ley General de Urbanismo), **Plan
   Comunal de RRD (Ley 21.364)** y **PACCC (Ley 21.455)**. `12_cosechar_municipios.py`
   sólo tenía el vocabulario del primero. Al agregar los otros dos aparecieron
   **40 documentos**, casi todos de 2024-2026 y por tanto posteriores al registro
   EAE: el índice municipal pasó de 140 a **173 documentos** y de 70 a **80
   láminas**. **Renaico, Villarrica y Lonquimay** ganaron cartografía.

   **Lo mejor: Curarrehue.** Su Plan RRD de diciembre-2025 trae la «Zonificación
   de áreas inundables de Catripulli» —susceptibilidad y riesgo de inundación,
   con grilla UTM impresa, lista para `08_georreferenciar_grilla.py`—. Viene del
   levantamiento de riesgos del PRC: **el estudio del plan regulador llegó antes
   por la vía del plan de desastres que por el registro EAE**. Ése es el patrón a
   explotar, no la excepción.

   **(b) ARClim cubre cinco de las siete comunas sin documento**, incluida
   **Padre Las Casas**. Ver el punto 5.

   - **Sin ningún documento (7)**: Cholchol, Loncoche, Melipeuco,
     **Padre Las Casas**, Perquenco, Ercilla, Los Sauces. De ésas, ARClim cubre
     cinco; **sólo Ercilla y Perquenco quedan sin ninguna fuente**.
   - **Con documentos pero sin cartografía (4)**: Carahue, Lautaro, Curacautín,
     Victoria. El plan de RRD de Lautaro se revisó página a página: es texto y
     tablas, no tiene mapas.

   ⚠️ **Punto ciego confirmado del escáner de láminas**: exige vocabulario
   hídrico en la **capa de texto**. La lámina del PACCC de Collipulli es un PDF
   aparte, A3, con el texto convertido a trazos — cero caracteres extraíbles, así
   que es invisible para el índice. Es justo el formato más valioso. Falta una
   segunda vía que detecte lámina por **geometría de página** (A3/A2 apaisado,
   miles de objetos vectoriales, poco o nada de texto) y no por vocabulario.

   **Padre Las Casas es la prioridad**: 76.000 habitantes, 54 puntos críticos de
   inundación y **38 crónicos —el máximo de la región**— y cero documentos. Su
   PRC rige desde 1984, de cuando era un barrio de Temuco, y por eso nunca pasó
   por el registro EAE; en marzo de 2025 se anunció que tendrá el primero propio.
   Su sitio no expone API de WordPress. La vía realista es **pedirlo al
   municipio** o esperar a que el nuevo PRC entre a EAE.

   Verificado que Melipeuco, Perquenco y Renaico **sí tienen API y miles de
   archivos**, pero ninguno de planificación territorial: no es que el cosechador
   falle, es que no los publican.

4. **Publicar.** Falta decidir hosting (Cloudflare / GitHub Pages), asegurar que
   sirva gzip (1,9 MB en crudo → 397 KB comprimido) y montar geocodificador y
   tiles propios: hoy usa Nominatim y el servidor de teselas de OSM, cuyas
   políticas de uso no admiten tráfico de producción.

5. **Decidir si ARClim entra al visor. Es una decisión, no una tarea.**

   `scripts/17_arclim_desbordes.py` ya deja **46 sitios de desborde de río** de
   La Araucanía en `data/processed/arclim/`, con río asociado, estaciones DGA e
   índices de exposición, vulnerabilidad y riesgo para T=25/50/100 en presente y
   proyectado a 2035-2065. Cubre **26 de 32 comunas**, entre ellas cinco que no
   tienen ni un documento.

   Lo que hay que resolver antes de publicarlo: **es un punto por localidad con
   un índice adimensional, no una mancha de inundación.** El visor existe para
   responder «¿se inunda donde vivo?», y este dato no puede responder eso. Un
   punto rojo sobre el nombre de un pueblo se lee como si lo hiciera. O se
   presenta de una forma que no admita esa lectura, o no entra.

   Y si entra, **hay que agregarle comprobaciones a `auditoria_e2e.py`**: ya pasó
   con la capa B que la auditoría diera 108/108 sin mirarla ni una vez.

   ⚠️ Dos cosas de la fuente, ya verificadas y codificadas en el script: el
   índice de amenaza **presente** es una constante nacional (0,4/0,6/0,8 según el
   período de retorno) y no mide nada local — se excluye; y las rutas de la API
   van **sin barra final**, al revés de lo que dice su documentación.

6. **Vectorizar láminas: funciona, y ya hay dos.** `scripts/18_vectorizar_laminas.py`
   convierte una figura de peligro impresa en polígonos, leyendo su retícula UTM
   rotulada y clasificando los colores de su leyenda. Es la primera vez que el
   proyecto **produce** una capa en vez de recolectarla.

   | Lámina | Resolución | Resultado | Verificación independiente |
   |---|---|---|---|
   | **Angol** — peligro de inundación, Estudio de Riesgo 2013, p30 | 7,74 m/px | 98 polígonos · 208 ha | los 4 puntos SENAPRED «Alto» a **12-37 m** de la mancha; los 3 «Medio», a 636-716 m |
   | **Curarrehue** — Catripulli, Plan RRD dic-2025, p72 | 5,34 m/px | 39 polígonos · 809 ha | **5 de 6** puntos crónicos dentro o a ≤17 m |

   Los puntos de SENAPRED no participan en la derivación, así que esa separación
   valida a la vez la georreferenciación y el contenido. En Angol, 12-37 m son
   1,5 a 5 píxeles de la figura: es el límite de precisión, no error.

   ⚠️ **Van a `data/processed/laminas/`, NO al visor.** Publicarlas es una
   decisión aparte: son producto **derivado** —la geometría la construimos
   nosotros— y no pueden mezclarse con el vectorial del MINVU, que sí tiene
   efecto legal. Si entran, van como capa propia y con comprobaciones propias en
   `auditoria_e2e.py`.

   **Lo que frena a las demás** (censo con `--censo`, índice en
   `data/processed/laminas/_censo_reticulas.json`):

   - **No hay OCR.** `pytesseract` está instalado pero **el binario de tesseract
     no**, así que los rótulos de la grilla se declaran a mano en
     `config/laminas.yaml`. Detectar dónde está la grilla es automático; saber
     qué dice, no. Instalar tesseract abriría el resto de golpe.
   - **Figuras recortadas sin márgenes.** Purén p10 —«Mapa Riesgo de inundación
     a nivel urbano de Purén y Caupolicán», oct-2025— tiene una retícula regular
     preciosa de 6×4 y **ningún rótulo**: la figura está cortada al marco. Sin
     rótulos no hay georreferenciación, y adivinarlos sería inventar coordenadas.
   - **Una lámina marcada por vocabulario de inundación no siempre es de
     inundación.** Teodoro Schmidt p56 se descartó al leer su página: muestra
     «el riesgo actual asociado a las amenazas analizadas» y en inundación va
     «sin discriminar entre los niveles de peligrosidad». Es multiamenaza.
     **Hay que leer el texto alrededor antes de declarar una lámina.**

   ⚠️ Y una trampa que conviene conocer: la lámina de Catripulli **declara mal su
   propio huso** («UTM, Huso 18 Sur» cuando es 19 Sur; con 18 caería en el
   Pacífico, a 77°O). La verificación de alcance regional del script lo detecta
   sola. No confiar en el recuadro de información cartográfica.

## Antes de buscar fuentes nuevas

Leer **§6b del inventario**: ahí están documentadas las que ya se sondearon y
**no rinden**, con lo que se verificó de cada una — DOH (publica 1 documento en su
CMS), catálogo MINVU (bibliotecario, sin archivos), `repositoriodigital.minvu.cl`
y tienda SERNAGEOMIN (DNS no resuelve), GORE Araucanía (403), SEIA (500).

## Advertencias que no hay que perder

- Proyecto **personal/abierto, sin marca institucional SERNAGEOMIN**. Todo el copy
  y los disclaimers están escritos bajo ese supuesto. Cambiarlo obliga a rehacer
  el encuadre legal y a agregar la ficha de transparencia algorítmica
  (Res. CPLT N°372).
- **Ausencia de dato ≠ ausencia de riesgo.** Está dicho en el frontend; mantenerlo.
- **Correr `tests/auditoria_e2e.py` antes de declarar algo arreglado.** Tres de los
  cuatro hallazgos del primer informe de auditoría eran bugs de la propia prueba.
- **Subir `VERSION` en `web/sw.js` en cada cambio del frontend** (hoy va en v21).
  Sin eso el service worker sirve la versión vieja y los arreglos no llegan.
- Al correr un script sobre una sola comuna o un solo archivo, **verificar que
  fusione y no sobrescriba su índice**. Ese error ya ocurrió tres veces y su
  síntoma es mudo.
- Contacto en terreno sin explorar: **Kimün-Ko (UFRO, Temuco)**, que trabaja en
  alertas hidrometeorológicas para la misma región.

## Cómo levantar todo

```bash
python -m http.server 8788 --directory web
```

`data/raw/` pesa ~2,6 GB y `data/processed/sar/` otros ~800 MB de caché; los dos
están fuera de control de versiones y se regeneran con los scripts 01→14. Lo que el visor consume vive en `web/data/` y **sí** está
versionado.
