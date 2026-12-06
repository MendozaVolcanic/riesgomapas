# El visor en un celular de 375 px: medición del 5-dic-2026

Pedido de Nicolás: que el visor sirva desde el celular, que es desde donde se
va a usar. Se midió antes de tocar nada y se volvió a medir después, a 375 px y
a escritorio, con el mismo instrumento.

## El instrumento

`tools/auditoria/vM_visor_celular.py`, en Chromium real (Playwright), con toque y
pantalla de 375 x 812.

- **Qué mide**: desborde a lo ancho; controles de menos de 44 px; texto de menos
  de 12 px; si después de buscar, de tocar el mapa y de apretar «Ver en el mapa»
  lo que la persona necesita ver queda dentro de la pantalla; si «Compartir»
  entrega la ficha. Nominatim se intercepta con una respuesta fija (centro de
  Temuco), para probar el botón «Buscar» sin depender de la red.
- **Cómo sabría que se equivoca**: `--control` inyecta un botón de 20 px, una
  franja de 600 px y un párrafo de 9 px, y exige que se denuncien los tres.
  La primera versión del instrumento **pasaba todo** porque recibía los umbrales
  como un solo argumento y comparaba contra NaN; el control lo cazó antes de que
  se usara un solo número.

```
python tools/auditoria/vM_visor_celular.py --salida docs/auditorias/2026-12-05-celular/despues
python tools/auditoria/vM_visor_celular.py --control
python tools/auditoria/vM_visor_celular.py --escritorio --web <carpeta del visor anterior>
```

En escritorio los 44 px y 12 px se informan pero no se denuncian: son criterios
de dedo, y la vista grande no se cambió a propósito.

## Lo que se encontró (antes) y cómo quedó (después)

| Qué | Antes, 375 px | Después, 375 px |
|---|---|---|
| Desborde horizontal | ninguno | ninguno |
| Controles bajo 44 px | 15: casillas de capas (40), «Capas del mapa» (36), zoom de MapLibre (29 de ancho), atribución (24), «Por qué es un rango» (20) | 0 |
| Textos bajo 12 px | sellos «vigente/derivado/anteproyecto» (9,4), etiquetas A·B·C (9,9), títulos y pie (11,5) | 0 |
| Veredicto tras «Buscar» | fuera de la pantalla (arriba en 791 px de 812) | en pantalla |
| Veredicto tras tocar el mapa | fuera, 305 px por encima | en pantalla, con el mapa debajo |
| «Ver en el mapa» desde el detalle | no hace nada visible: mueve un mapa oculto | cambia de pestaña, baja al mapa y lo centra |
| «Compartir» | entrega la ficha | entrega la ficha |

«Ver en el mapa» (y «Ver el plano») tampoco funcionaban **en escritorio**: el
mapa vive en la otra pestaña. En `antes-escritorio/` el instrumento da 2
hallazgos (ese y el del toque en el mapa); en `despues-escritorio/`, 0.

La auditoría e2e encontró además, en el catálogo `documentos.html`, 15 enlaces
de documento de 21 px de alto: el instrumento los eximía por estar dentro de un
`li`. Se angostó la exención a enlaces dentro de un párrafo y se agrandaron.

## Qué se cambió

- `web/style.css`: 44 px para lo que se toca en celular y en cualquier pantalla
  táctil (`pointer: coarse`); 12 px mínimos de letra bajo 560 px.
- `web/app.js`: `traerRespuesta()` lleva el veredicto a la pantalla si quedó
  fuera (si ya se ve, no mueve nada); `verEnMapa()` cambia a la pestaña del mapa
  antes de moverlo; «Buscar» suelta el campo para que el celular cierre el
  teclado; la lista de sugerencias ya no se reabre medio segundo después de
  buscar.
- `web/sw.js`: v29.
- `tests/auditoria_e2e.py`: la vista celular exige 44 px y 12 px.

## Resultado

- `vM_visor_celular.py`: 11 hallazgos antes, 0 después; control rojo, los tres
  defectos denunciados.
- `auditoria_e2e.py --solo movil`: 108 OK, 0 hallazgos (antes del arreglo del
  catálogo, 1 hallazgo con 15 enlaces).
- `auditoria_e2e.py --solo escritorio` (claro y oscuro): 212 OK, 0 hallazgos.
- `pytest`: 94 verdes.

Las capturas están reducidas a JPEG de 375 px de ancho para no cargar el repo;
`medidas.json` trae todas las medidas de cada corrida.

## Lo que no se tocó

- En la portada del celular el mapa empieza bajo el pliegue (855 px). Es a
  propósito: la página contesta primero y muestra el mapa después. Tras una
  consulta, veredicto y mapa quedan juntos en pantalla.
- Quedan guiones largos en textos que se ven en pantalla (tras «Mira la mancha,
  no su borde» y tras «con su fecha y su método», entre otros). Es la deuda
  anotada en el traspaso.
