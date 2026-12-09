# Matriz de trazabilidad científica

**Regla:** una fila solo puede completar capítulo, sección y ecuación cuando la fuente esté
autorizada y efectivamente consultada. En el estado actual todas las celdas de ubicación
permanecen como "No consultado" y no se inventa ninguna referencia.

**Columnas:** capacidad implementada → fuente candidata → capítulo → sección → ecuación →
hipótesis → unidades → restricciones → validación independiente → estado.

| ID | Capacidad | Fuente candidata | Capítulo | Sección | Ecuación | Hipótesis documentada | Unidades | Restricciones | Validación independiente | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| M-01 | Clasificación ABC por valor | IA-REF-001, IA-REF-002, IA-REF-003 | No consultado | No consultado | No consultado | La contribución al valor total es un proxy válido de criticidad | % y moneda | Sin demanda, criticidad operativa ni horizonte; clasifica filas, no SKU | Pendiente IA-02: dataset distinto y cálculo independiente | Bloqueada por B-01 |
| M-02 | Umbrales ABC 80/95 | IA-REF-001, IA-REF-002 | No consultado | No consultado | No consultado | Los cortes 80/95 son adecuados para el negocio | % acumulado | Fijos; no calibrados; convención del ítem que cruza el umbral sin definir | Pendiente IA-02: análisis de sensibilidad | Bloqueada por B-01 y B-06 |
| M-03 | Riesgo de quiebre por P25 | IA-REF-001, IA-REF-002, IA-REF-003 | No consultado | No consultado | No consultado | El cuartil inferior de existencias aproxima riesgo de quiebre | unidades | Sin demanda, lead time, stock de seguridad ni nivel de servicio | Pendiente IA-02: contraste con cálculo de punto de reorden | Bloqueada por B-01, B-03 |
| M-04 | Sobre-stock por P75 | IA-REF-001, IA-REF-002 | No consultado | No consultado | No consultado | El cuartil superior de existencias indica exceso | unidades | Relativo al conjunto; sin costo de posesión ni cobertura en días | Pendiente IA-02: cobertura y costo | Bloqueada por B-01, B-05 |
| M-05 | Rotación | IA-REF-001, IA-REF-002 | No consultado | No consultado | No consultado | Las salidas/ventas mensuales representan la rotación | unidades/periodo; veces/periodo | Sin serie temporal ni inventario promedio; ausencia tratada como 0 | Pendiente IA-02: reconstrucción con datos de ventas | Bloqueada por B-01, B-02 |
| M-06 | Capital inmovilizado | IA-REF-001, IA-REF-002 | No consultado | No consultado | No consultado | Valor alto + rotación baja identifica capital muerto | moneda; veces/periodo | Percentiles del propio conjunto; sin antigüedad ni obsolescencia | Pendiente IA-02: definición de días sin movimiento | Bloqueada por B-01, B-04 |
| M-07 | Simulación what-if | IA-REF-001, IA-REF-002 | No consultado | No consultado | No consultado | Reducir el valor en x % libera exactamente ese capital | moneda; % | Lineal; sin demanda, elasticidad, costos, nivel de servicio ni tiempo | Pendiente IA-02: modelo económico explícito | Bloqueada por B-01, B-05 |
| M-08 | Pronóstico de demanda | IA-REF-004 | No consultado | No consultado | No consultado | No implementado | — | Requiere serie temporal y backtesting | Pendiente IA-05 | No implementada |
| M-09 | Nivel de servicio y stock de seguridad | IA-REF-001, IA-REF-002, IA-REF-003 | No consultado | No consultado | No consultado | No implementado | %; unidades | Requiere demanda, lead time y variabilidad | Pendiente IA-02/IA-05 | No implementada |
| M-10 | Normalización de códigos | Sin fuente científica asignada; práctica de ingeniería de datos | No aplica | No aplica | No aplica | Un identificador canónico es requisito de identidad del SKU | — | Regla `P/PR` + 3-4 dígitos; colisiones y descartes silenciosos | Pendiente IA-02: auditoría de identificadores | Requiere decisión B-06 |
| M-11 | Tratamiento de datos faltantes | Sin fuente científica asignada; práctica de calidad de datos | No aplica | No aplica | No aplica | Imputar cantidad 0 no altera el análisis | unidades | Convierte faltantes en agotados; descarta precios inválidos | Pendiente IA-02: conciliación y métricas | Requiere decisión B-05 |
| M-12 | Persistencia y auditoría | Sin fuente científica asignada; ingeniería de software | No aplica | No aplica | No aplica | El último archivo y resumen son suficientes como estado | — | Sin atomicidad, versión, historial ni concurrencia | Pendiente IA-03 | Requiere decisión B-09 |

## Criterios de cierre de la matriz

Una fila pasa a "Validada" solo si:

1. La fuente está autorizada y consultada (D-01).
2. Se registran edición, capítulo, sección y ecuación exactos.
3. La hipótesis, unidades y restricciones están escritas y son coherentes con el código.
4. Existe una validación independiente reproducible: datos distintos, cálculo o
   implementación de contraste y tolerancia declarada.
5. El propietario acepta el dictamen.

Ninguna fila cumple hoy los cinco criterios.
