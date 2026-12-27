# Continuar riesgomapas: prompt para la próxima sesión

## Estado al 27-dic-2026, cierre de la sesión 7: v48 publicada

Main en `a1428ee` y el sitio en v48, comprobado: los 55 archivos cambiados son iguales a main. El PR #27 reúne los #24, #25 y #26, que quedaron
unidos. La sesión 7 no trabaja más; sigue la 8. La autorización para trabajar sin consultas venció a las 10:00 del 27-dic-2026.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Auditoría de lo publicado, con dos agentes nuevos | 17 hallazgos confirmados y corregidos | [`HALLAZGOS.md`](auditorias/2026-12-27-datos-publicados/HALLAZGOS.md), `tests/test_auditoria_27dic.py` |
| 36 zonas donde el plan no deja construir | lo dicen el globo, la respuesta y los pasos | antes decían «no prohíbe construir» |
| Respuestas que se contradecían | corregidas | 176 de 4.588 puntos de prueba |
| Registros al otro lado del límite regional | se miran, hasta 1,5 km | `scripts/37_registros_vecinos.py` |
| Río Andalién: Concepción, Penco y Talcahuano | crecida de 100 años, ±15 m contra calles | `scripts/36_estudio_andalien.py`, `tools/auditoria/andalien_corrimiento.py` |
| Pinto | 8 zonas propuestas, 39 ha, ±7 m, no rigen | `scripts/38_pinto_estudio.py` |
| Caída de la línea 255 de la auditoría | era el equipo cargado | la prueba ya no depende de que el navegador dibuje un cuadro |
| Pruebas | pytest 283 de 284 y la restante corregida y pasada aparte; datos sin hallazgos altos en las tres regiones; computador 236 bien, celular 120 bien, regiones 54 bien más el caso «actualizar» repetido, 7 de 7 | |

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire. Sumar a la DOH: los planos 1:2.000 del Andalién | 25-dic |
| 2 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 3 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Guion: `docs/auditorias/2026-12-26-puntos-ciegos/GUION_PRUEBA_CON_PERSONAS.md` | 26-dic |
| 4 | Archivar cinco sesiones terminadas que la app no dejó archivar sola | Sí, a mano: la 3, la 4, «Volcanología riesgomapas documentación», «arreglos de la auditoría del 15-nov» y «Fondo de mapa propio (PMTiles)» | 27-dic |
| 5 | ¿Se muestra la capa de campamentos? | Dejarla apagada, como está, y decidirlo con las pruebas con personas | 27-dic |
| 6 | Pedir permiso al SHOA para publicar sus zonas de tsunami | Sí. Mientras tanto, enlazadas | 27-dic |
| 7 | Si todo lo cercano está «solucionado» según SENAPRED, el nivel baja de alto a medio | De acuerdo: se inundó, pero no es lo mismo que uno pendiente | 27-dic |
| 8 | El estudio del Andalién pone el punto en «Hay señales, pero no es seguro» (nivel medio). ¿De acuerdo? | Sí: es más que un modelo a grandes rasgos y menos que agua medida. Igual que un estudio de riesgo de clase media | 27-dic |

### c. Lo aprendido

- **Una cuadrícula sin números se puede ubicar.** Se deja libre la posición, se busca el calce con las calles y se mira si las líneas caen
  solas en coordenadas redondas. Si caen, datum y lugar quedan demostrados a la vez.
- **Una frase fija miente donde el dato dice otra cosa.** «No prohíbe construir» era cierto en general y falso en 36 zonas cuyo texto lo prohibía.
- **«No» y «no miramos» se confunden fila por fila**, no sólo en el titular.
- Regenerar un script sin sus insumos opcionales borra atributos sin avisar: comparar atributo por atributo contra lo publicado antes de guardar.
- El orden de las reglas en `evaluar()` es una decisión de comunicación: un registro lejano tapaba a un modelo que marcaba el mismo punto.
- **Qué trabó:** la fila de CPU otra vez, y el servidor del MINVU, que cortó conexiones.

### d. Problemas abiertos

- **CONFIRMADO, primero para la 8:** el mapa sólo enciende la capa que puso el titular. En Pinto (-71.88367,-36.69656) la respuesta dice que un plan
  propuesto marca el punto y el mapa no muestra esa zona. Arreglo: que `casillasDeLaRespuesta()` en `web/app.js` sume también las propuestas, el
  estudio del río, la DGA y el modelo cuando la respuesta los nombra. Subir a v49 y repetir las auditorías.
- CONFIRMADO: del Andalién no sabemos qué defensas se construyeron después de 2015. La ficha lo dice. Los paneles 1 y 2, rurales, sólo se
  comprobaron a la vista contra la línea del tren.
- CONFIRMADO: el barrio nuevo de Palomares está dentro de la mancha, y es posterior al estudio: el relleno del terreno pudo cambiarla.
- CONFIRMADO: el 32 reescribe las zonas propuestas de Ñuble. Después hay que correr el 38, o Pinto desaparece. Lo caza `tests/test_auditoria_27dic.py`.
- CONFIRMADO: 128 de las 614 zonas de Biobío y 2 de las 171 de La Araucanía no traen año. PRICH-R: unas 1.800 ha fuera de sus comunas, con aviso.
- CONFIRMADO: `pC_capas_se_entienden.py` se cuelga a veces. No usarlo como aprobación.
- SOSPECHA: Nacimiento, 114 ha sin nombre que no calzan con la ZPR-1. El límite dibujado de Quirihue no calza con los vértices de su ordenanza.
- SOSPECHA: el satélite no ve en ciudad densa ni en ladera, y la tabla de fuentes no lo advierte.
- Sin hacer: Yungay (AR1 mezcla inundación y barro); desembocadura del Itata para Trehuaco (candidato 10 de `MAPAS_ENCONTRADOS.md`).
- Recinto y Las Trancas: las zonas del estudio son más angostas que el error. No publicar.
- Safari en iPhone y Google Earth con los KML nuevos: sin probar.
- Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.

### e. Cerrado, no rehacer

- Los planos firmados de Pinto traen sólo zonificación: el área de riesgo no está dibujada en ellos.
- Los planos del Andalién (anexo III) no están en el repositorio de la DIRPLAN: el registro trae un solo archivo.
- El mapa recortado en las capturas de página completa es de la captura, no del visor.
- Lo cerrado en los bloques anteriores sigue cerrado.

### f. Prompt para la próxima sesión

```
Título: 8 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; que https://mendozavolcanic.github.io/riesgomapas/sw.js responda en v48.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md, que está en main.
3. Pregunta por las decisiones del punto b antes de abrir trabajo nuevo.
4. Parte por el primer punto de d (el mapa no enciende todo lo que la respuesta nombra). Después, por valor: desembocadura del Itata para Trehuaco, la advertencia del satélite en ciudad y ladera, y Yungay si se separan sus láminas.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; subir VERSION en web/sw.js; navegador por la fila de CPU. No enviar solicitudes ni mensajes a terceros.
```

---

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

Los anteriores están en [`PROXIMA_SESION_HISTORICO.md`](PROXIMA_SESION_HISTORICO.md).
