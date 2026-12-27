# Continuar riesgomapas: prompt para la próxima sesión

## Estado al 27-dic-2026, cierre de la sesión 5: tres regiones publicadas en v47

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

---

Los anteriores están en [`PROXIMA_SESION_HISTORICO.md`](PROXIMA_SESION_HISTORICO.md).
