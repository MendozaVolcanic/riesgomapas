# Levantamiento de fuentes del 25-dic-2026

Salida cruda de cuatro búsquedas delegadas (`ENCARGO.md`), por frente: A planes reguladores, B obras y agua,
C municipios y Gobierno Regional, D SEIA, universidades y geoportales. **Son informes, no veredictos**: lo
comprobado abriendo la fuente es lo que está en `config/planes.yaml` y `config/documentos_nuevos.yaml`.

Errores ya encontrados en estos archivos, corregidos en `config/`:
- Purén figura «observado» en A; el registro ambiental dice calificado de manera favorable (6-oct-2026).
- C señala la página 8 de Teodoro Schmidt como mapa de inundación; es de cuencas. Las buenas son la 9 y la 12.
- D ubica el río Trafampulli en Pucón; por el límite del INE está en Cunco.

Los documentos bajados (442 archivos, 854 MB) están sólo en disco:
`C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas\data\raw\levantamiento_2026-12\_busqueda\`.
`drive_gore_arbol.json` es el árbol completo de la carpeta del Gobierno Regional, con el id de cada archivo.

`gpu_ensayo.py` compara la e2e móvil con CPU y con GPU. **No funcionó**: en su única corrida pasó de 8 minutos
sin terminar el primer brazo. Va como punto de partida, no como instrumento.
