# Auditoría de lo publicado: encargos listos, sin resultado

27-dic-2026. Se lanzaron dos auditores nuevos y se detuvieron a los 8 minutos, al cerrar la sesión 6. **No entregaron nada.**
Lo que alcanzaron a escribir está en `D:\claude\riesgomapas\auditoria_a\` y `auditoria_b\` (44 MB, sin revisar; se puede borrar).
Van sin contarles conclusiones, sólo leen, un proceso a la vez y con tope de 40 minutos.

**A. ¿Las zonas publicadas dicen lo mismo que su fuente?**
1. Biobío: `web/data/biobio/areas-riesgo-inundacion.geojson` contra el servicio del MINVU (capas en `scripts/06_areas_riesgo_prc.py`
   y `scripts/geoide_biobio.py`): cuántas, código, nombre, qué amenaza, y qué quedó fuera. Sobre todo San Pedro de la Paz,
   Talcahuano y la costa.
2. Planes propuestos de La Araucanía y Ñuble contra la leyenda y el dibujo de sus PDF, con Quillón y Quirihue.
3. PRICH-R de Chillán contra su PDF: códigos y ubicación de unas diez zonas.

**B. ¿Lo que se le dice a la persona es verdad?** Unos 30 puntos de las tres regiones, de cada clase de respuesta. Correr
`evaluar`, `porQue`, `pasos`, `filasFuentes` y `textoFicha` en Node, y recalcular aparte con shapely desde los crudos: qué
contiene el punto, distancias, niveles, comuna, años y fechas. Buscar titulares que afirman de más, fuentes que dicen «no»
donde no miraron, frases contradictorias y textos con `undefined`.

Entrega de cada uno: menos de 500 palabras, CONFIRMADO aparte de SOSPECHA, y qué se revisó sin problemas, con números.
Cada hallazgo se comprueba antes de tocar nada.
