# Peso de cada capa por inferencia, no por jerarquía fija

Informe del 6-dic-2026. Decisión de Nicolás (6-dic-2026): el peso en el titular sale de la
inferencia técnica y científica, no de una jerarquía escrita a mano. Rama `claude/peso-por-inferencia`. Continúa la validación histórica
(`docs/auditorias/2026-12-06-validacion-historica/INFORME.md`, hallazgo H-02).

## 1. Conclusión en una pantalla

| Pregunta | Respuesta | Evidencia |
|---|---|---|
| ¿Alguna capa de modelo acierta, de forma demostrable, más que el azar? | **No, con los datos de hoy.** Con 23 eventos en 12 conglomerados, ninguna cota inferior del lift supera 1 | `resultados.txt` |
| ¿Y si los eventos fueran independientes? | GORE, GORE máxima y JRC superarían 1. **La conclusión depende de ese supuesto**, y el supuesto es falso: las cinco villas de Angol son un solo desborde del Rehue | `sensibilidad_sin_conglomerados.txt` |
| ¿Qué capa sí tiene cota sobre 1? | «Punto crítico a menos de 500 m»: 2,26 [1,21; 3,05]. Esa capa ya sube el nivel a medio hoy | `resultados.txt` |
| ¿Cambió el titular? | **No.** Se implementó el mecanismo: el titular lee los pesos de un archivo que produce la inferencia. Hoy ese archivo no valida ningún modelo y el visor responde igual | `censo_despues.txt`, `eventos_despues.txt` |
| ¿Cuánto costaría validar GORE máxima? | 152.545 personas (15,2 % de la región) pasarían de bajo o sin dato a medio. GORE completo: 31,3 %. JRC: 1,1 % | `resultados.txt` |

**Los datos no alcanzan para sostener un peso nuevo, así que no se inventa.** El mecanismo queda listo para que el
peso cambie cuando haya más eventos, y sólo si lo sostienen.

## 2. El fenómeno y la pregunta

Un modelo de amenaza dice dónde **podría** llegar el agua. Para darle peso en el titular hay que saber si, donde lo
dice, el agua llegó más que en otras partes. La pregunta física es: **dado que un lugar está dentro de la capa L,
¿cuánto más probable es que se haya inundado que un lugar cualquiera de su misma comuna?**

Eso es el **lift**:

    lift(L) = aciertos observados de L / aciertos esperados por cobertura

El esperado de cada evento es la fracción de la población de su comuna que cae dentro de L (Censo 2024, punto
representativo de cada una de las 17.074 unidades). Por Bayes, lift = P(inundó | dentro de L) / P(inundó). Un lift
de 1 es una capa que no sabe nada; uno de 2 duplica la probabilidad. Se compara dentro de la misma comuna para que
una capa no gane sólo por estar donde vive la gente.

## 3. Método

1. **Eventos**: los 23 del núcleo de la validación histórica: agua en viviendas o calles según la fuente, confianza
   no baja y dentro de la región. Las evacuaciones, los cortes de ruta y las remociones quedan fuera.
2. **Capas, cada una por separado** (REGLAS §1.3): A normativo, A derivado, GORE (completo, sólo máxima y sólo
   media), JRC con período de retorno de 100 años, punto crítico grave a menos de 300 m, y cualquier punto crítico
   a menos de 500 m. Cada capa se consulta con las funciones del visor, no con una copia.
3. **Incertidumbre**: bootstrap de conglomerados con 2.000 réplicas y semilla fija (20261206). El conglomerado es
   la comuna y el año, **declarado antes de correr**: cinco villas de Angol en el mismo desborde no son cinco
   experimentos. Además se calcula la probabilidad exacta (Poisson binomial) de ver tantos aciertos si la capa no
   supiera nada.
4. **Regla propuesta**: una capa de **modelo** sube el nivel a «medio» sólo si la cota inferior de su lift supera
   1. Es el criterio más simple que no depende de un umbral elegido a mano: exige que la capa supere al azar aun en
   el extremo pesimista del intervalo.
5. **Sin ajustar con lo que se valida**: la regla se evalúa dejando fuera un conglomerado a la vez. La cota se
   calcula sin ese conglomerado y la regla se aplica sólo a sus eventos.
6. **Costo**: como no hay registro de lugares que **no** se inundaron, la falsa alarma no se puede medir. Se
   aproxima por cuánta gente de toda la región cambiaría de nivel.

## 4. Números, con su error

Conglomerados de comuna y año (primario). 23 eventos en 12 conglomerados.

| Capa | Aciertos | Esperados | Lift | IC 95 % | P(≥ aciertos) si la capa no sabe nada |
|---|---|---|---|---|---|
| A normativo | 2 | 1,06 | 1,89 | [0,00; 2,95] | 0,29 |
| A derivado | 2 | 0,13 | 15,4 | [0,00; 18,5] | 0,007 |
| C GORE, completo | 17 | 11,03 | 1,54 | [0,79; 2,03] | 0,009 |
| C GORE, clase máxima | 12 | 6,28 | 1,91 | [0,54; 2,88] | 0,006 |
| C GORE, sólo clase media | 5 | 4,75 | 1,05 | [0,00; 2,27] | 0,54 |
| C JRC, T = 100 años | 5 | 0,94 | 5,34 | [0,00; 8,45] | 0,0008 |
| D, punto crítico grave a 300 m | 5 | 0,64 | 7,76 | [0,00; 14,0] | 0,0002 |
| D, cualquier punto crítico a 500 m | 9 | 3,99 | **2,26** | **[1,21; 3,05]** | 0,010 |

Validación cruzada, dejando fuera un conglomerado (12 pliegues): el titular de hoy acierta 9 de 23; con la regla,
también 9 de 23, porque la regla no eligió ninguna capa en ningún pliegue.

**Sensibilidad** (cada evento como su propio grupo, es decir, suponiendo independencia): GORE 1,54 [1,11; 1,97],
GORE máxima 1,91 [1,20; 2,68], JRC 5,34 [2,00; 8,62]. La regla elegiría las tres en los 23 pliegues y acertaría 19
de 23, pero 31,5 % de la población de la región subiría a medio.

**Cómo leer las dos columnas que parecen contradecirse.** La probabilidad exacta de la última columna supone
eventos independientes; por eso es tan chica para GORE máxima (0,006). El bootstrap de conglomerados no lo supone,
y su intervalo cruza 1. Las dos son correctas para su supuesto. El que corresponde a la física es el de
conglomerados: un mismo río desbordado inunda varias villas a la vez.

**Límite del método.** Con 12 conglomerados, el bootstrap por percentiles es tosco. Que la cota inferior dé 0,00 en
varias capas significa que hay réplicas sin ningún acierto, no que el lift real pueda ser 0. Un intervalo más fino
(por ejemplo, un modelo jerárquico) no cambiaría la conclusión: hay pocos eventos independientes.

## 5. Qué haría falsa esta inferencia

- **Si los eventos fueran independientes**, GORE máxima y JRC quedarían validados (sección 4). Habría que mostrar
  que las villas de un mismo desborde no comparten causa, y la física dice que sí la comparten.
- **Si la muestra estuviera sesgada hacia lo urbano**, que lo está, porque la prensa reporta villas y no potreros,
  el lift de las capas que cubren lo urbano (A, D) estaría inflado y el de los modelos rurales subestimado. El
  sesgo no se midió.
- **Si D fuera circular**: los puntos críticos se arman con emergencias pasadas, así que el lift de D puede incluir
  los mismos eventos (validación histórica, H-06). Por eso D no se usa para validar nada nuevo: su peso actual no
  se toca.
- **Si cambia el insumo**: con más eventos de otras comunas y años, los intervalos se angostan y la regla puede
  validar un modelo sin que nadie toque el código. Esa es la intención.

## 6. Cómo se traduce al titular, sin fusionar capas

- **Qué se implementó.** `modeloValidado()`, en `web/app.js`, lee `web/data/pesos-capas.json`. Si una capa de
  modelo que contiene el punto tiene `validada: true` (cota inferior sobre 1), el titular pasa a «medio» con la
  regla `modelo_validado`: «Un modelo que acertó en inundaciones pasadas marca este punto». El porqué dice cuántos
  eventos, el lift y su intervalo.
- **Qué capa se nombra.** Si hay varias validadas, la de mayor lift: el titular nombra una capa, con su etiqueta y
  su error, y no promedia nada.
- **En qué lugar de la cascada.** Después de los registros a menos de 500 m, porque esa capa tiene mayor lift
  medido (2,26), y antes de los registros lejanos.
- **Sin el archivo** no se valida nada. Es la opción conservadora, y el archivo queda offline en `sw.js` (v33)
  para que sin señal se responda igual que con señal.
- **Lo que no se tocó.** Ni el orden de A, B y D ni el nivel «alto» de esas capas. Los datos no lo sostienen en
  ninguna dirección: A normativo tiene 2 aciertos y su intervalo va de 0 a 2,95. El efecto legal del plan
  regulador es un hecho jurídico, no un dato de desempeño, y no se puede medir con esta muestra.

Hoy el archivo dice `validada: false` en todas las capas de modelo, así que el visor responde exactamente igual
(sección 7).

## 7. Antes y después

| Medición | Antes | Después |
|---|---|---|
| `fA_veredicto_censo.js` sobre 17.074 puntos | `../2026-12-06-validacion-historica/d1_censo_despues.txt` | `censo_despues.txt`: idéntico |
| `vH_validacion_historica.js` sobre 46 eventos | `../2026-12-06-validacion-historica/resultados.txt` | `eventos_despues.txt`: idéntico |
| Control del mecanismo | n/a | `control.txt`: con GORE máxima validada, Villa Damas (Carahue, inundada el 3-ago-2026) pasa de «sin dato» a medio; sin validar o sin archivo, no cambia; con el archivo publicado, no cambia |
| Mutación: `evaluar()` valida sin mirar el archivo | n/a | `mutacion_valida_todo.txt`: 2 casos caen por aserción |

## 8. Decisión que espera Nicolás

La regla quedó como la pidió: el peso sale de la medición. Lo que queda por decidir es el supuesto, y está a la
vista:

| Opción | Qué pasa | Recomendación |
|---|---|---|
| Conglomerados de comuna y año (lo implementado) | Ningún modelo sube hoy; sube solo cuando haya más eventos independientes | **Ésta.** Es la física del fenómeno y no sube a 15 % a 31 % de la región a medio con 12 eventos independientes |
| Eventos independientes | GORE máxima y JRC suben a medio hoy; 15 % a 31 % de la región cambia de nivel | No: cuenta cinco veces el mismo desborde |
| Reunir más eventos | Con fuentes de otras comunas y años (municipios, Diario Oficial, SENAPRED) los intervalos se angostan | Sí, como siguiente paso. La capa «inundaciones documentadas» (PR #6) es el insumo natural |

## 9. Reproducir

```bash
python tools/auditoria/fA_veredicto_censo.py --geoide GEOIDE_CAPA29_WGS84.geojson --salida PUNTOS.json
node tools/auditoria/vH_inferencia_pesos.js --control docs/auditorias/2026-12-06-validacion-historica/eventos.json PUNTOS.json
node tools/auditoria/vH_inferencia_pesos.js docs/auditorias/2026-12-06-validacion-historica/eventos.json PUNTOS.json \
     --salida RES.json --pesos web/data/pesos-capas.json --costo C_gore_maxima,C_jrc100,C_gore
node tools/auditoria/vH_inferencia_pesos.js docs/auditorias/2026-12-06-validacion-historica/eventos.json PUNTOS.json --sin-conglomerados
```

El instrumento declara sus dos preguntas en el encabezado. `--control` comprueba seis cosas: que una capa que
cubre toda la región da lift 1, que una capa que contiene sólo los eventos tiene cota inferior mayor que 1, que la
cola Poisson binomial es exacta, que aborta si una comuna no tiene censo, y los cuatro casos del mecanismo del visor.
