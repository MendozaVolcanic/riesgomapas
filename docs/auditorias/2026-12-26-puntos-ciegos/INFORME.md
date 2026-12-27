# Puntos ciegos: lo que las pruebas no ven

26 y 27-dic-2026. Se recorrió la v46 (`654d9c5`) en Chromium, en 375 y 1.280 px, en las tres regiones, y se volvió a comprobar sobre la **v47**. Es una
auditoría: **no se cambió nada del visor.** Los planos de plan regulador quedaron fuera, porque los vio otra sesión.

El visor carga bien, y su texto es honesto cuando se lee entero. El problema está en lo que se entiende **sin leer**: el color, el titular y el mapa dicen a veces algo distinto de la ficha.

Capturas (no van en git): `C:\Users\nmend\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_e9e9879f-8e6a-43da-9173-946d8e7f1eb8\capturas\`

## Los diez que más cambian una decisión, por daño

### 1. El verde se lee como «estás a salvo»

Una persona consulta el centro de Concepción y recibe un recuadro **verde**: «Registros de inundación a cierta distancia». Sólo significa que el registro más cercano
está entre 500 y 1.500 m. El aviso «no significa que no se inunde» sale cuando no hay ningún registro, pero **no** en el verde. Concepción
no tiene ninguna zona de inundación publicada en el visor.

- **Alcance:** recibe verde el 38 % de la gente en Biobío, el 38 % en Ñuble y el 23 % en La Araucanía.
- **Captura:** `H01_concepcion_verde.png`. **Medida:** `tools/auditoria/pC_quien_ve_verde.py`.
- **Propuesta:** gris, como «sin registros», con el mismo aviso. Dejar el verde fuera del visor: ninguna de sus fuentes puede decir que un lugar es seguro.

### 2. Calla el agua de las calles, y dice que nadie la registra

Parado sobre un punto que SENAPRED marca **«Muy Alto»** por colapso de colectores en Temuco, el visor responde «Ninguna de las fuentes consultadas registra inundación en este punto»
y agrega que «nadie lo ha levantado». Es falso: SENAPRED lo registra y el visor lo filtra, porque se limita a ríos y esteros. En ninguna parte de la respuesta dice que lo filtró.

| Comuna | Puntos de colectores y calles anegadas en SENAPRED | Puntos que muestra el visor |
|---|---:|---:|
| Concepción | 131 | 15 |
| Temuco | 72 | 0 |
| Talcahuano | 15 | 0 |

- **Alcance:** el 21 % de la gente en Biobío, el 18 % en La Araucanía y el 8 % en Ñuble recibe verde o «sin registros» teniendo uno de esos puntos a menos de 300 m.
- **Captura:** `H02_temuco_colector.png`. **Medida:** el mismo instrumento.
- **Propuesta:** no mezclarlos con el desborde (REGLAS §1.4), pero mostrarlos como capa propia: «Calles que se anegan con la lluvia». Mientras tanto, decir en la respuesta:
  «A 120 m hay un punto de calles anegadas; este visor sólo evalúa ríos y esteros».

### 3. El mapa contradice a la respuesta

El titular dice «Estás en un área de riesgo por anegamiento» y el marcador aparece **fuera** de las manchas rojas. La respuesta salió de una capa que
parte apagada. Pasa cuando deciden el satélite, las zonas dibujadas por el proyecto o los modelos. Quien confía en el mapa concluye que se salvó por poco.

- **Captura:** `H03_mapa_contradice.png` (Chillán Viejo) y `H03b_satelite_sin_mancha.png` (río Lebu).
- **Propuesta:** al responder, encender la capa que decidió y nombrarla sobre el mapa.

### 4. San Pedro de la Paz: cerros enteros «con riesgo de inundación»

La ordenanza llama áreas de riesgo a zonas residenciales **sin decir de qué**. La capa nacional les pone inundación, incendio forestal y remoción en masa. El titular
dice sólo «inundación»; la duda está en letra chica, en la segunda pestaña. Al tocar la zona, el globo la titula «ZH-10 Zona residencial» y tampoco avisa.

- **Alcance:** 153 de los 256 polígonos de la comuna. El visor publica «unas 17.100 personas» en riesgo por río o estero; sin esas zonas son **unas 2.400**.
- **Captura:** `H04_san_pedro_cerros.png`.
- **Propuesta:** titular «Área de riesgo del plan regulador. La ordenanza no dice de qué amenaza», otro color, y sacar esas zonas de la cuenta de personas.
  Puede quitarle valor a una casa sin motivo.

### 5. Dice «sin mapa» en comunas donde el mapa existe

Once comunas de Biobío figuran sin ninguna cartografía. Hay mapa abierto para ocho: Lota, Santa Juana, Quilaco, San Rosendo, Quilleco, Chiguayante, Concepción y Curanilahue. También para Quillón,
Quirihue, Pinto, Trehuaco y Lautaro. El caso más serio es **Lota Bajo**: la carta de tsunami del SHOA la cubre en buena parte, con zonas de más de 2 m de agua, y el visor no la menciona.

- **Captura:** `H05_lota_tsunami_shoa.png`. **Lista completa:** [`MAPAS_ENCONTRADOS.md`](MAPAS_ENCONTRADOS.md).
- **Propuesta:** enlazar ya las cartas del SHOA en la ficha de cada comuna costera. La carta prohíbe reproducirla, así que sus zonas no se pueden publicar sin permiso.

### 6. El modelo regional no tiene el detalle que promete

La casilla dice «Modelo regional (~35 m)» y la ficha, «mucho más fina que el modelo global». En pantalla son bloques angulosos que cortan Angol en diagonal.
Los lados de esos polígonos miden **364 m** de mediana, y **ninguno** mide 70 m o menos. El defecto viene de la fuente: el archivo que se descargó ya es así.

- **Alcance:** toda La Araucanía. Además esta capa puede subir la respuesta a nivel medio.
- **Captura:** `H06_modelo_angol.png`. **Medida:** `tools/auditoria/pC_detalle_real_modelo_regional.py`.
- **Propuesta:** quitar «~35 m» de la casilla y de la ficha, decir «bordes gruesos, de cientos de metros», y no dejarlo ver a escala de calle.

### 7. Un plan que rige se presenta como dibujo nuestro, y parte apagado

En Chillán y Chillán Viejo, las zonas del plan intercomunal **vigente** están en la casilla «Láminas que vectorizamos», con el sello «derivado». Quien la lee entiende que es un borrador
del proyecto. Bajo la misma casilla van estudios sin efecto legal, como los de Angol y Curarrehue. La nota dice además que va «achurada y no rellena», y en el mapa va rellena.

- **Captura:** `H07_chillan_plan_vigente_como_lamina.png`.
- **Propuesta:** separar por lo que son. «Plan intercomunal, vigente», encendida al inicio, y «Estudios de riesgo, no obligan». Que el dibujo es del proyecto va en la ficha.

### 8. Los puntos tienen cinco colores y la leyenda muestra uno

En el mapa hay rojo, naranja, amarillo, **verde** y gris. La leyenda muestra un círculo naranja. El verde es riesgo «Bajo», pero sigue siendo un lugar donde hubo desborde. El gris es
«Solucionado», y cuenta igual que los demás: en Larqui Poniente (Bulnes) la respuesta dice «Hay 6 puntos donde el municipio reportó inundación», y los seis están solucionados.

- **Alcance:** todas las regiones; 17 puntos solucionados en Ñuble y 12 en Biobío.
- **Captura:** `H08_puntos_verdes_y_grises.png`.
- **Propuesta:** leyenda con los cinco, una sola gama sin verde, y decir «solucionados según SENAPRED» en la respuesta.

### 9. La hoja para llevar a la municipalidad no trae mapa

El sitio la recomienda para la Dirección de Obras o para quien vende. Son **siete páginas**, sin mapa ni fecha de la consulta. La primera se repite casi entera en la segunda, y las últimas tres
hablan del proyecto, no del terreno.

- **Captura:** `H09_hoja_impresa.pdf`.
- **Propuesta:** una página con respuesta, mapa, coordenadas, fecha, fuentes y qué pedir. El resto, como anexo.

### 10. Las descargas para Google Earth no se distinguen entre sí

Siete de los doce archivos KML no traen ningún color: Google Earth usa entonces su estilo por omisión, que según la norma KML es relleno blanco opaco, y tapa la foto. Los otros cinco llevan todos el **mismo borde rojo**, sea plan
vigente, plan propuesto, satélite o trazado nuestro. Las zonas se llaman «CHILLÁN, ARA» o «2023-08-25, 83D», y la carpeta, `a_plan_regulador`.

- **Sin comprobar:** no se abrió Google Earth; se leyó el archivo.
- **Propuesta:** un color por capa, igual al del visor, semitransparente, y nombres en palabras.

## Capa por capa

| Capa | ¿Se sabe qué es? | ¿Con qué se confunde? | ¿Sirve para decidir sobre un terreno? |
|---|---|---|---|
| Área de riesgo del plan regulador | A medias: en Biobío no tiene explicación junto a la casilla | Con «prohibido construir», y con inundación donde es ladera (4) | **Sí, la más útil** |
| Láminas que vectorizamos | **No.** «Vectorizamos» y «derivado» son palabras nuestras. La nota dice «achurada y no rellena» y en el mapa va rellena | Con una capa de menor valor legal: en Chillán es un plan **vigente** (7) | Sí. Llamarla «Zonas que dibujamos desde planos en papel» y encenderla al inicio donde rige |
| Huella observada por satélite | Sí | Con el máximo de la crecida. Buena parte cae en islas y orillas del río: ver Nacimiento (`biobio-375/nacimiento_cap-sar.png`) | Sí, como prueba de que llegó agua. Decir «al menos hasta acá» |
| Inundaciones documentadas | Sí, la mejor explicada | El círculo parece la extensión del agua, aunque la nota lo aclara. En Nueva Imperial un círculo **verde** tapa la ciudad entera (`araucania-375/imperial_todas.png`) | Sí |
| Modelo regional | No tiene explicación | Con un mapa de detalle (6) | Poco a escala de sitio |
| Modelo global 100 años (~1 km) | No: «100 años» se lee como «falta mucho» | Con el río del fondo: azul sobre celeste | **Sobra a escala de sitio.** Es útil de lejos |
| Puntos críticos SENAPRED | A medias: no dice qué es un punto crítico | Con seguridad, por el verde (8) | Sí |
| Campamentos en área de riesgo | Sí | Con una zona de riesgo: es gente, no agua | **No para comprar.** Sirve a la funcionaria. Además expone a los más vulnerables: conviene decidir si va |

## Lo demás que se vio

| Qué | Evidencia | Propuesta |
|---|---|---|
| Encender una capa sin nada en la vista no avisa | Modelo global en Chillán, satélite en San Pedro: mapa igual | «Acá no hay nada de esta capa. La más cercana está a 12 km» |
| El detalle es largo: 800 a 1.300 palabras por consulta, unas cinco pantallas de celular | `personas-*/medidas.json` | Una línea por fuente, y el resto plegado |
| Con todo encendido, Angol no se lee: seis capas encimadas | `araucania-1280/angol_todas.png` | Quitar «Encender todo» |
| Los documentos llevan nombre de archivo: «IACr PRM Concepción», «5154 250 R0 (VERSION 5) 1-250» | `personas-*/documentos_comuna.png` | Decir qué es: «Informe ambiental corregido» |
| En Chiguayante los diez documentos dicen «todavía no abrimos este documento», y ninguno es de la comuna: son del plan metropolitano | Igual | Decirlo una vez, arriba |
| La leyenda de las crecidas queda lejos de su casilla, bajo los botones | `biobio-375/01_panel_capas.png` | Ponerla junto a la casilla |
| Ñuble y Biobío comparan con «el de 35 m de La Araucanía», que nadie de ahí conoce y que no es de 35 m | Ficha | Quitar la comparación |
| «Concepción: 15 puntos donde el municipio reportó inundación», cuando reportó además 131 de calles anegadas | Ver 2 | «15 de ríos y esteros» |

## Ya resuelto en la v47

- Tocar una zona roja respondía con un código y no ofrecía consultar el punto. Ahora dice «Área de riesgo del Plan Regulador» y trae el botón «¿Se inunda este punto?».
- Tocar el satélite, los modelos o las láminas no decía qué era la mancha. Ahora cada una se presenta.
- Los planos a color ya no están, y con ellos una falla que encontró el instrumento: apagarlos mientras el mapa cargaba dejaba sus recuadros a la vista.

## Mapas que faltaban

La lista, con enlace, método, efecto legal y licencia, está en [`MAPAS_ENCONTRADOS.md`](MAPAS_ENCONTRADOS.md). Lo principal:

- **Trece comunas** que el visor muestra sin zona tienen al menos un mapa abierto (las nombra el punto 5).
- **Siguen sin nada:** Padre Las Casas (80.384 personas), San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío. En las tres últimas no se buscó aparte.
- **Primer paso:** bajar el anexo SIG de la DGA (7,1 GB). Puede traer en vectorial las zonas de nueve comunas. Es una sospecha: no se abrió.
- **Pedir por transparencia:** el plan maestro de Talcahuano, San Pedro y Chiguayante (2002), el de Temuco y Padre Las Casas completo, y el diagnóstico de San Carlos.

## Para que no vuelva a pasar

`tools/auditoria/pC_capas_se_entienden.py` toma las capas **del mapa**, no de una lista: una capa nueva entra sola. A cada una le exige casilla, que se pueda apagar, nombre en palabras,
explicación, una muestra por cada color y respuesta al tocarla.

**Probado a medias, y se cuelga.** Resultado sobre la v47, 27-dic-2026:

| Corrida | Resultado |
|---|---|
| Con `--control`, La Araucanía | Denunció **5 de 6** defectos fabricados: leyenda, nombre, explicación, apagar y casilla. **«Toque» no está probado**: el defecto fabricado no servía en la v47; se corrigió y la corrida nueva no terminó |
| Biobío | Terminó: 5 fallas. Puntos sin explicación y con cuatro colores sin muestra; sin explicación, áreas del plan, modelo global y campamentos |
| La Araucanía y Ñuble | **Sin resultado:** cortadas a los 600 s. En el control de La Araucanía aparecieron, además, el verde de «Zonas de agua en planes propuestos» sin muestra, y el modelo regional sin explicación y con un tono sin muestra |

No se sabe por qué se cuelga: pasó en tres de las cuatro últimas corridas, con el computador muy cargado. Hasta resolverlo, un «SIN DATO» no es un «OK», y lo que diga de «toque» no
sirve para dar por bueno un arreglo.

**Lo que no puede juzgar**, y por eso hay un [guion para probarlo con 3 a 5 personas](GUION_PRUEBA_CON_PERSONAS.md):

- De los diez de arriba, el instrumento sólo ve el 8. El 1, el 2 y el 3 pasan todas sus exigencias.
- Aprueba «Láminas que vectorizamos», porque son palabras. No sabe que nadie las entiende.
- No sabe si un color tranquiliza, si un texto se lee ni si una capa sobra.

## Qué no se miró

- **Google Earth** (pedía un permiso que nadie estaba para dar) y **Safari en iPhone**.
- El buscador de direcciones con direcciones reales: las consultas se hicieron por comuna o por punto.
- La guía «¿Y ahora qué hago?», salvo su enlace, y el modo sin señal.
- Personas reales: los cuatro perfiles los recorrió quien audita, no son una prueba con usuarios.
- Los porcentajes salen de 2.000 lugares por región, sorteados según el Censo 2024: su error es de unos 2 puntos.

## Cómo repetirlo

```bash
python tools/auditoria/pC_recorrido_capturas.py --region biobio --salida CARPETA --ancho 375
python tools/auditoria/pC_personas.py --region biobio --salida CARPETA --ancho 1280
python tools/auditoria/pC_quien_ve_verde.py --procesados RUTA/data/processed
python tools/auditoria/pC_detalle_real_modelo_regional.py --control
python tools/auditoria/pC_capas_se_entienden.py --control
```
