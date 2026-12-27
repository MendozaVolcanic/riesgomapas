# Auditoría de lo publicado: hallazgos y qué se hizo

27-dic-2026, sesión 7. Dos auditores de sólo lectura sobre la v48 en rama. Cada hallazgo se comprobó antes de tocar.
Todos se confirmaron. Pruebas: `tests/test_auditoria_27dic.py`. Scripts en `D:\claude\riesgomapas\auditoria_a7\` y `auditoria_b7\`.

## B. Lo que se le dice a la persona (88 puntos dirigidos y 4.500 sorteados por población)

| # | Hallazgo | Estado |
|---|---|---|
| B1 | Con un registro entre 500 m y 1,5 km dice «ninguna fuente marca este punto» y después que un modelo o un plan propuesto sí. 157 de 1.500 puntos en La Araucanía | corregido: la propuesta y el modelo van antes que el registro lejano, y la distancia se dice aparte. En 4.588 puntos cambiaron 176 respuestas por esto |
| B2 | Los registros de la región vecina no se miran y se niegan: -72.425516,-37.804734 (Mulchén) tiene uno a 55 m, en Collipulli | corregido: `scripts/37_registros_vecinos.py`. Biobío ganó 24 registros de desborde y 15 de calles; La Araucanía 5; Ñuble 3. No cubre las regiones que el visor no tiene |
| B3 | «No» donde no se miró: detalle de comuna sin mapa, plan fuera de su área, estudio de la DGA en comunas que no cubre | corregido en la tabla y en el detalle. Dónde termina el área de cada plan no lo sabemos: la tabla lo advierte |
| B4 | La franja de borde se corta en 20 m aunque el error sea de 24 o 33 m | corregido: el tope sale del mayor error de cada capa |
| B5 | Quirihue y Quillón no dicen en qué está su trámite (Quirihue: informe desfavorable) | corregido |
| B6 | Lumaco: «esto sí tiene efecto legal» junto a «pregunta si ya rige» | corregido: dice que no sabemos si ya rige |
| B7 | En el borde, la tabla dice «no marca este punto» | corregido: «no se distingue si está adentro» |
| B8 | El detalle declara ±10 m para el satélite; la fuente, unos 50 m | corregido: media celda, ±25 m |
| B9 | Quirihue AR3: «área de riesgo» que «no es un área de riesgo» (85 zonas) | corregido: «faja de protección de un cauce», con la explicación del código AR3 |
| B10 | Campamento: el titular lo dice y la tabla no lo trae | corregido |
| B11 | PRICH-R fuera de sus comunas: el aviso sale sólo en el detalle | corregido: el aviso va en la respuesta |

## A. Las zonas contra su fuente

| # | Hallazgo | Estado |
|---|---|---|
| A1 | «No prohíbe construir» en 36 zonas cuyo propio texto lo prohíbe (Cañete ZR-1, Cobquecura ZRI, Negrete ZR-1, Santa Bárbara R1 y R2, Coelemu S19) | corregido: el globo, la respuesta, los pasos y el detalle citan la frase del plan |
| A2 | «Usos prohibidos: los no mencionados como permitidos», y la lista de permitidos no se muestra (421 zonas) | corregido |
| A3 | Igual que B9 | corregido con B9 |
| A4 | Tomé ZRes 2 y Santa Bárbara R2 dicen inundación; GeoIDE las llama deslizamiento y laderas | corregido: 8 zonas, la respuesta dice que las dos capas se contradicen |
| A5 | Cañete ZR-2 sale «no dice de qué»; la capa nacional la llama inundable | corregido |
| A6 | Tres hojas se movieron 24 a 31 m respecto de su cuadrícula y la ficha no lo dice | corregido |

Sin problemas: 614 de 614 zonas de Biobío calzan con el servicio del MINVU en código, nombre y forma; 186 zonas propuestas sin faltas ni
sobras contra sus leyendas; 10 zonas de PRICH-R; 4.581 puntos recalculados aparte sin una diferencia en qué zona los contiene.

Sospechas sin resolver: Nacimiento, 114 ha sin nombre que no calzan con la ZPR-1; el límite dibujado de Quirihue no calza con los
vértices de su ordenanza (mediana 98 m); el satélite no ve en ciudad densa ni en ladera y la tabla no lo advierte.
