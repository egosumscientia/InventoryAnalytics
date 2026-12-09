# Catálogo de referencias científicas

**Estado (2026-12-09):** IA-REF-004, IA-REF-005 e IA-REF-006 verificadas y autorizadas por
el encargo del propietario. IA-REF-001, IA-REF-002 e IA-REF-003 siguen pendientes de
adquisición. Se descargaron 11 documentos: 8 PDF de MIT OCW y 3 secciones HTML de OpenStax.
Todos tienen licencia no comercial o carecen de licencia de redistribución; se conservan
únicamente en local y están excluidos de Git. IA-02 usó únicamente IA-REF-004 e IA-REF-005;
OpenStax (IA-REF-006) quedó excluida por su restricción de ingestión en IA.

## Reglas de metadatos

- En las referencias abiertas, edición, año, editorial y licencia se verificaron contra el
  sitio oficial el 2026-12-09.
- "Acceso legítimo" indica la autorización del propietario y la disponibilidad comprobada.
- La cobertura temática se confirmó contra títulos de capítulos, secciones y programas
  oficiales; no se cargaron libros completos en el contexto del agente.
- Los documentos descargados se almacenan en `docs/biblioteca-cientifica/documentos/` y se
  identifican por SHA-256. Ninguno se versiona en Git por su régimen de licencia.
- Los enlaces oficiales se conservan cuando la descarga o el almacenamiento no están
  permitidos.

## IA-REF-001

| Campo | Valor |
|---|---|
| Autor(es) | Silver, Pyke y Thomas |
| Título | *Inventory and Production Management in Supply Chains* |
| Edición | 4.ª |
| Año / editorial / ISBN | Por verificar contra ejemplar autorizado |
| Acceso legítimo | No acreditado |
| Licencia | Protegida; uso sujeto a la licencia del ejemplar |
| Cobertura temática esperada | Gestión de inventario y producción en cadenas de suministro; pronóstico, lotes, modelos estocásticos, niveles de servicio y clasificación de ítems (por confirmar contra índice) |
| Documentos locales | Ninguno |
| Estado | Pendiente de adquisición |

## IA-REF-002

| Campo | Valor |
|---|---|
| Autor(es) | Axsäter |
| Título | *Inventory Control* |
| Edición | 3.ª |
| Año / editorial / ISBN | Por verificar contra ejemplar autorizado |
| Acceso legítimo | No acreditado |
| Licencia | Protegida; uso sujeto a la licencia del ejemplar |
| Cobertura temática esperada | Control de inventarios; políticas de pedido, demanda estocástica, lead times y niveles de servicio (por confirmar contra índice) |
| Documentos locales | Ninguno |
| Estado | Pendiente de adquisición |

## IA-REF-003

| Campo | Valor |
|---|---|
| Autor(es) | Zipkin |
| Título | *Foundations of Inventory Management* |
| Edición | No indicada en el encargo; verificar |
| Año / editorial / ISBN | Por verificar contra ejemplar autorizado |
| Acceso legítimo | No acreditado |
| Licencia | Protegida; uso sujeto a la licencia del ejemplar |
| Cobertura temática esperada | Fundamentos de gestión de inventarios; modelos deterministas y estocásticos, políticas y costos (por confirmar contra índice) |
| Documentos locales | Ninguno |
| Estado | Pendiente de adquisición |

## IA-REF-004 — Hyndman y Athanasopoulos

| Campo | Valor |
|---|---|
| Autor(es) | Rob J. Hyndman y George Athanasopoulos |
| Título | *Forecasting: Principles and Practice* |
| Edición / año | 3.ª edición, 2021 |
| Editorial | OTexts, Melbourne (Australia) |
| ISBN | No declarado en el sitio oficial consultado |
| Procedencia | https://otexts.com/fpp3/ |
| Licencia | No se declara licencia de reutilización en las páginas consultadas; el pie indica © 2012– OTexts. Se trata como todos los derechos reservados, con lectura gratuita en línea. |
| Disponibilidad | Verificada el 2026-12-09: portada y capítulos 5, 8, 9, 10 y 13 responden HTTP 200. |
| Cobertura temática verificada | Pronóstico: gráficos y descomposición (caps. 2–4), toolbox y evaluación (5), regresión (7), suavizado exponencial (8), ARIMA (9), regresión dinámica (10), métodos avanzados (12), problemas prácticos y backtesting (13). |
| Documentos locales | Ninguno: no se localizó autorización de descarga ni redistribución. Se conserva el enlace oficial. |
| SHA-256 | No aplica |
| Estado | Autorizada; consultable en línea; sin copia local. |

## IA-REF-005 — MIT OpenCourseWare

| Campo | Valor |
|---|---|
| Autor(es) | Chris Caplice y Yossi Sheffi (MIT OpenCourseWare) |
| Título | *Logistics Systems* (ESD.260J), Fall 2006 |
| Edición / año | Curso Fall 2006 |
| Procedencia | https://ocw.mit.edu/courses/esd-260j-logistics-systems-fall-2006/pages/lecture-notes/ |
| Licencia | Creative Commons Attribution-NonCommercial-ShareAlike 4.0 (CC BY-NC-SA 4.0), verificada en el pie del sitio. |
| Disponibilidad | Verificada el 2026-12-09; PDF oficiales descargados. |
| Cobertura temática verificada | Segmentación de cadena de suministro (lec. 2); pronóstico de demanda (lec. 3); EOQ y sensibilidad (lec. 7); extensiones de EOQ, descuentos y curvas de intercambio (lec. 8); demanda variable en el tiempo (lec. 9); demanda probabilística y stock de seguridad (lec. 11); costos de backorder, costos implícitos e ítems A y C (lec. 12); MRP y DRP (lec. 15). |
| Documentos locales | 8 PDF en `docs/biblioteca-cientifica/documentos/mit-ocw-esd260j/` (solo local; excluidos de Git). |
| SHA-256 | Véase la tabla siguiente. |
| Estado | Autorizada y consultada; copia local no redistribuible. |

| Archivo local | SHA-256 |
|---|---|
| `lect02-supply-chain-segmentation.pdf` | `e5e84f6cc157835c74d1a82f236c2f31133dbe5475936b2948f0b100ad6d9258` |
| `lect03-demand-forecasting-time-series.pdf` | `ac373291a8ac31573848705bd195ecb86af6a1c603198d5e8c3cf1929ded682a` |
| `lect07-inventory-eoq-level-demand.pdf` | `993304c0da666374bc8c738bf78f835f15fa5fa99afedaacb68727da719f475c` |
| `lect08-inventory-eoq-extensions.pdf` | `c94b17784aa94fde6b8b738e0fae13da3526c21d86b6248574aff955dd6c9b9e` |
| `lect09-inventory-time-varying-demand.pdf` | `5a1820973d288b46630413aea510af639b163e9774e0c5f9a283056da07788c9` |
| `lect11-probabilistic-demand-safety-stock.pdf` | `33ddb6947f1ec82eb86b97731a20c9e333bab0e9179b008d918893139c54622d` |
| `lect12-backorder-costs-abc-items.pdf` | `ffe9d2584425a995ac27e4da00181c6c6b9aaf46ddd3104a87f82aac379d5dd5` |
| `lect15-mrp-drp.pdf` | `89f2ff7dc40f3f1a78061e9f010a917bc247e71e6e1b217632d812f797ef694d` |

## IA-REF-006 — OpenStax, Rice University

| Campo | Valor |
|---|---|
| Autor(es) | Julie Dahlquist y Rainford Knight |
| Título | *Principles of Finance* |
| Edición / año | 1.ª ed., 24 de marzo de 2022; 2.ª ed., 24 de junio de 2026 |
| Editorial | OpenStax, Rice University, Houston (Texas) |
| ISBN | No declarado en las páginas consultadas |
| Procedencia | https://openstax.org/books/principles-finance/pages/6-2-operating-efficiency-ratios · https://openstax.org/books/principles-finance-2e/pages/19-1-what-is-working-capital · https://openstax.org/books/principles-finance-2e/pages/19-5-inventory-management |
| Licencia | CC BY-NC-SA 4.0. El aviso del sitio prohíbe además la ingestión del contenido en modelos de lenguaje o productos generativos sin permiso previo por escrito de OpenStax. |
| Disponibilidad | Verificada el 2026-12-09; secciones HTML oficiales descargadas. |
| Cobertura temática verificada | 6.2: rotación de inventario, días de venta en inventario, ciclo operativo y ciclo de conversión de efectivo. 19.1: capital de trabajo, razones corriente/rápida/efectivo, ciclo de caja y necesidades por industria. 19.5: costos de inventario (mantenimiento, pedido, escasez), beneficios de mantener inventario, valuación a costo o mercado; EOQ y JIT solo se mencionan, sin desarrollarse. |
| Documentos locales | 3 páginas HTML en `docs/biblioteca-cientifica/documentos/openstax-principles-finance/` (solo local; excluidas de Git). |
| SHA-256 | Véase la tabla siguiente. |
| Estado | Autorizada para consulta humana; excluida de IA-02 por la restricción de ingestión en IA generativa. Copia local no redistribuible. |

| Archivo local | SHA-256 |
|---|---|
| `principles-finance-6-2-operating-efficiency-ratios.html` | `9bdbf1c09727809d14307c319afdc6eede1147ed77439b9f8d67541f027b4f39` |
| `principles-finance-2e-19-1-what-is-working-capital.html` | `40f43a02128066be20a96f7ed35ace13c5cebec27540cc53994602a55715517f` |
| `principles-finance-2e-19-5-inventory-management.html` | `35df2838e304b526c359e2444cc5aa5bfec7e1f1e2da36a46b272a05b8bad71a` |

## Cobertura para métodos de IA-02

| Método | Fuente disponible | Dictamen |
|---|---|---|
| M-01 Clasificación ABC por valor | MIT lec. 2, diap. 20–22; lec. 11, diap. 4 | Válida con restricciones: clasifica por valor de existencias, no por consumo anual ni variabilidad de demanda; umbrales configurables. |
| M-02 Umbrales ABC 80/95 | MIT lec. 2, diap. 20 ("arbitrary classifications") | No son constantes científicas; se implementan como convención configurable. |
| M-03 Riesgo de quiebre por P25 | MIT lec. 11, diap. 9–17; lec. 12, diap. 2–6 | La heurística P25 se eliminó: sin demanda, lead time, σL y nivel de servicio el resultado es no determinable. |
| M-04 Sobre-stock por P75 | MIT lec. 7, diap. 11–14; lec. 8, diap. 9; lec. 9, diap. 2–4 | La heurística P75 se eliminó: sin cobertura y costo de posesión el resultado es no determinable. |
| M-05 Rotación | Sin fuente utilizable; OpenStax 6.2 excluida por restricción de IA | No determinable; no se infiere por nombre de columna. Requiere ventas e inventario promedio explícitos y fuente autorizada. |
| M-06 Capital inmovilizado | Sin fuente utilizable | No determinable; requiere antigüedad, días sin movimiento u obsolescencia. |
| M-07 Simulación what-if | MIT lec. 7, diap. 13–15 y 27; lec. 12, diap. 4 | Válida solo como escenario aritmético; separa reducción teórica del valor y recuperación efectiva, que requiere tasa explícita. |
| M-08 Pronóstico de demanda | FPP3 3.ª ed., cap. 5, 8–10 y 13; MIT lec. 3 | No implementado en IA-02; fundamento disponible para IA-05. |
| M-09 Nivel de servicio y stock de seguridad | MIT lec. 11, diap. 9–17 y 20; lec. 12, diap. 2–6 | No implementado en IA-02; fundamento disponible para IA-05. |
| M-10 Normalización de códigos | Sin fuente científica; práctica de ingeniería | IA-03: acepta cualquier código no vacío, preserva identidad y detecta conflictos; no es una validación científica. |
| M-11 Tratamiento de datos faltantes | Sin fuente científica; calidad de datos | IA-03: NaN explícito, conciliación y `status=partial` cuando hay exclusiones. |
| M-12 Persistencia y auditoría | Sin fuente científica; ingeniería de software | IA-03: el núcleo no persiste; atomicidad/procedencia en el adaptador; historial y concurrencia en FactoryTwin. |

**IA-02:** se usaron IA-REF-005 (MIT OCW) e IA-REF-004 (FPP3 en línea). OpenStax
(IA-REF-006) no se usó porque su aviso prohíbe la ingestión en modelos de lenguaje o
productos generativos sin permiso escrito. IA-03 movió los algoritmos validados a
`inventory_core` sin cambios matemáticos; añadió el estado factual de existencias por ámbito
(M-14) y contratos v1.0.0.

**Brecha de valoración económica:** las fuentes utilizables no cubren FIFO, LIFO ni costo
promedio ponderado; OpenStax, que solo menciona costo o mercado, está excluida de IA-02. Se
requiere confirmar la cobertura en IA-REF-001 o autorizar literatura contable adicional.

## Resumen

| ID | Referencia | Licencia | Autorización | Documentos locales | Git |
|---|---|---|---|---|---|
| IA-REF-001 | Silver, Pyke y Thomas, 4.ª ed. | Protegida | Pendiente de adquisición | Ninguno | No |
| IA-REF-002 | Axsäter, 3.ª ed. | Protegida | Pendiente de adquisición | Ninguno | No |
| IA-REF-003 | Zipkin | Protegida | Pendiente de adquisición | Ninguno | No |
| IA-REF-004 | Hyndman y Athanasopoulos, 3.ª ed. | Sin licencia de reutilización; © OTexts | Autorizada; solo en línea | Ninguno | No |
| IA-REF-005 | MIT OCW ESD.260J | CC BY-NC-SA 4.0 | Autorizada | 8 PDF | Excluidos |
| IA-REF-006 | OpenStax *Principles of Finance* | CC BY-NC-SA 4.0 + restricción de ingestión en IA | Autorizada | 3 HTML | Excluidos |

**Restricciones legales:** los documentos de IA-REF-005 e IA-REF-006 no admiten
redistribución comercial ni incorporación a Git; además, OpenStax exige permiso escrito para
ingerir su contenido en modelos de lenguaje o productos generativos. IA-REF-004 no declara
licencia de reutilización. No se adquirió ni utilizó ninguna fuente ilícita.

**Pendientes de adquisición:** IA-REF-001 e IA-REF-002 son prioritarias para umbrales ABC,
políticas de reposición y fórmulas de nivel de servicio; IA-REF-003 para los fundamentos.
La valoración FIFO/LIFO requiere confirmación adicional.
