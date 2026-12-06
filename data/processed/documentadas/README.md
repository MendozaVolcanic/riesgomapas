# Inundaciones documentadas: insumo

`eventos.json` es copia byte a byte del archivo
`docs/auditorias/2026-12-06-validacion-historica/eventos.json` de la rama
`claude/validacion-historica-177d5c` (último cambio en el commit `0b1bb90`; la rama
estaba en `cee735e` al copiarlo, el 6-dic-2026). SHA-256:
`6b7a83ff4f2a9018aacc81483ec5e7f2650e88cf3487205507a11078900eaf87`.

## Qué es

48 eventos de inundación en La Araucanía (2021 a 2026) reunidos por dos
investigadores desde notas de prensa y documentos de la autoridad, para la
validación histórica del visor. Cada evento trae la URL de su fuente, una
paráfrasis de lo que la fuente dice, la coordenada que se obtuvo geocodificando el
lugar nombrado (la consulta y el resultado van en `geocodificacion`) y el error de
ubicación en metros (`error_m`), que depende de la precisión del lugar nombrado:
500 m un sector, 2 a 3 km una localidad, 10 km una comuna entera.

## Cuidados

- **No es un mapa de amenaza.** Dice que una fuente registró agua en un sector en
  una fecha. No dice hasta dónde llegó el agua ni que vaya a volver.
- **La coordenada no es del agua, es del lugar nombrado.** El círculo de
  `error_m` es la manera honesta de dibujarla.
- **Sólo 10 de los 48 tuvieron un segundo lector** (`verificacion_independiente`):
  5 confirmadas y 5 parciales, ninguna refutada. La clasificación de los otros 38
  sale de la paráfrasis del investigador. Ver §5 del informe de la validación
  histórica.
- El campo `agua` separa lo que la fuente confirma (agua en viviendas o calles)
  de las órdenes de evacuación o aislamiento y de los eventos que no aplican
  (cortes de ruta, remociones). Sólo lo primero llega al visor.

## Quién lo usa

`scripts/23_inundaciones_documentadas.py`, que publica
`web/data/documentadas/inundaciones-documentadas.geojson`. El archivo no se edita a
mano: si un evento cambia, se corrige en la fuente de la validación y se vuelve a
copiar.
