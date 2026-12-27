# Estilo del visor: qué fallaba, qué se comparó y por qué quedó así

27-dic-2026, para la v48. Capturas repetibles con `tools/auditoria/vS_capturas_estilo.py`.

## Qué fallaba en la v47

| Qué se veía | Por qué importa |
|---|---|
| Un recuadro verde con «registros a cierta distancia» | Se lee «estás a salvo», y ninguna fuente puede decir eso |
| El mapa bajo cuatro bloques, y a veces sin la mancha que decidió la respuesta | Quien lee «estás en un área de riesgo» no ve dónde |
| Todas las tarjetas con el mismo peso | La respuesta no se distinguía de un enlace |
| La leyenda dentro de un panel cerrado | Manchas y puntos sin saber de qué |
| Emojis como señal de gravedad | Cambian de dibujo en cada celular |
| `--acento` sin definir en la hoja de estilos | La pestaña elegida no se marcaba con su color |

## Tres direcciones

![Tres direcciones](tres_direcciones.jpg)

- **A. Lámina.** El mapa manda y la respuesta va en la viñeta. En celular esconde la respuesta.
- **B. Achurado.** La respuesta manda y el mapa va al lado. **Elegida.**
- **C. Regla de río.** Llama la atención, pero parece medir la altura del agua, que es justo lo que no sabemos.

**Por qué B.** El achurado es como los planes reguladores marcan un área de riesgo. Acá dice cuánto se sabe: tupido donde
hay evidencia, suelto donde hay señales y puntos donde no se sabe. Se distingue sin ver el color y en una hoja en blanco y
negro. No hay un bloque rojo a propósito: se leería como una alerta oficial (REGLAS §7.2).

## Reglas que quedan

1. Nada de verde en una respuesta ni en un punto de inundación. Lo comprueba `auditoria_e2e.py`.
2. Si una capa decide la respuesta, el mapa la enciende sola y la nombra en la leyenda.
3. Cada fuente tiene su línea y no se suman. La marca distingue «no lo marca» de «no puede decirlo».
4. En celular el orden es respuesta, mapa, qué hacer.
5. Una sola página impresa con respuesta, mapa, qué pedir y fuentes; detrás, el respaldo.
