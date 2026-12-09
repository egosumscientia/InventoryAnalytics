# Inventario de capacidades — InventoryAnalytics

> Documento histórico de IA-01. El estado corregido y desacoplado de IA-02/IA-03 está en
> [arquitectura del núcleo](arquitectura-nucleo.md) y en la
> [matriz de trazabilidad](biblioteca-cientifica/matriz-trazabilidad.md).

**Línea base:** `e1605f134e2350b664368c91b980eeaf2c417d39`
**Método:** inspección estática de los 18 archivos versionados (1.468 líneas). No se ejecutó
la aplicación ni se procesaron datos externos.

## 1. Mapa de módulos

| Módulo | Rol | Líneas | Entradas / salidas |
|---|---|---|---|
| `server.py` | API FastAPI, rutas HTML, carga de archivos, persistencia de resumen | 155 | HTTP, archivos CSV/XLSX/ODS, JSON, HTML |
| `config.py` | Rutas configurables por entorno | 9 | Variables `INVENTORY_DATA_PATH`, `INVENTORY_REPORTS_PATH` |
| `scripts/data_load.py` | Carga multiformato y búsqueda por extensión | 104 | Ruta → `DataFrame` |
| `scripts/data_clean.py` | Validación, normalización de códigos, limpieza numérica | 71 | `DataFrame` → `DataFrame` limpio |
| `scripts/business_analysis.py` | ABC, alertas y simulación what-if | 262 | `DataFrame` → diccionarios |
| `scripts/data_analysis.py` | Análisis descriptivo y gráficos | 236 | `DataFrame` → consola y PNG |
| `utils/fake_inventory_gen.py` | Generador de datos sintéticos con errores | 130 | Archivos CSV/XLSX/ODS |
| `templates/dashboard.html` | Interfaz de KPIs, ABC, alertas y what-if | 343 | HTML/JS |
| `templates/upload.html`, `results.html`, `base.html` | Carga y resultados | 58 | HTML |
| `static/css/styles.css` | Estilos | 29 | CSS |
| `reports/latest_summary.json`, `latest_run.txt` | Persistencia del último resumen | 5 / 0 | JSON / texto |

## 2. Capacidades implementadas

| ID | Capacidad | Implementación | Estado |
|---|---|---|---|
| C-01 | Carga de CSV, XLSX y ODS con búsqueda de extensión alternativa | `scripts/data_load.py:9-104` | Implementada |
| C-02 | Validación de columnas requeridas y categorías no vacías | `scripts/data_clean.py:13-25` | Implementada |
| C-03 | Normalización de códigos con patrón `P/PR` + 3-4 dígitos | `scripts/data_clean.py:31-38` | Implementada, restrictiva |
| C-04 | Limpieza numérica y cálculo de `valor_total` | `scripts/data_clean.py:44-52` | Implementada |
| C-05 | Clasificación ABC por contribución al valor | `scripts/business_analysis.py:43-90` | Implementada |
| C-06 | Alertas de sobre-stock, riesgo de quiebre y capital muerto con severidad | `scripts/business_analysis.py:118-208` | Implementada, heurística |
| C-07 | Simulación what-if de liberación de capital por categoría | `scripts/business_analysis.py:211-262` | Implementada, lineal |
| C-08 | Análisis descriptivo: stock bajo/excesivo, agotados, promedios, extremos | `scripts/data_analysis.py:36-91` | Implementada con umbrales fijos |
| C-09 | Gráficos PNG de distribución de stock y valor por categoría | `scripts/data_analysis.py:95-236` | Implementada |
| C-10 | API JSON `/analysis/abc`, `/analysis/alerts`, `/analysis/what-if` | `server.py:133-155` | Implementada |
| C-11 | Carga web con límite de 20 MB y extensiones permitidas | `server.py:69-130` | Implementada |
| C-12 | Persistencia de último resumen y lista de gráficos | `server.py:118-125` | Implementada, no atómica |
| C-13 | Generación de inventario sintético con ~10 % de errores | `utils/fake_inventory_gen.py:27-130` | Implementada, fuera de la app |
| C-14 | KPI de capital en riesgo calculado en el navegador | `templates/dashboard.html:244`; `README.md:39` | Implementada en front-end |

## 3. Ecuaciones implementadas

| ID | Expresión | Ubicación | Observación |
|---|---|---|---|
| E-01 | `valor_total = cantidad × precio` | `scripts/data_clean.py:52`; `scripts/data_analysis.py:183`; `scripts/business_analysis.py:38` | Redondeo a 2 decimales en limpieza |
| E-02 | `participacion = valor_total / Σ valor_total` | `scripts/business_analysis.py:57` | Falla controlada si el total es ≤ 0 |
| E-03 | `participacion_acum = Σ participacion` | `scripts/business_analysis.py:58` | Acumulado sobre filas ordenadas por valor |
| E-04 | `capital_a_pct = Σ valor_total(A) / Σ valor_total × 100` | `scripts/business_analysis.py:68-70` | Clase asignada por acumulado posterior al ítem |
| E-05 | Umbrales ABC: A ≤ 0,80; B ≤ 0,95; C resto | `scripts/business_analysis.py:60-65` | Fijos, no configurables |
| E-06 | `impacto_relativo = valor_total / Σ valor_total` | `scripts/business_analysis.py:138` | Severidad Alta ≥ 5 %, Media ≥ 2 %, Baja resto |
| E-07 | Percentiles P25/P75 de `cantidad`, `valor_total` y rotación | `scripts/business_analysis.py:126-132` | Umbrales relativos al conjunto |
| E-08 | `capital_liberado = valor_actual_categoria × porcentaje` | `scripts/business_analysis.py:246-248` | Sin elasticidad ni costos |
| E-09 | `valor_estimado_post = valor_actual − capital_liberado` | `scripts/business_analysis.py:248` | Reducción lineal |
| E-10 | `stock_promedio = mean(cantidad)` | `server.py:114` | Resumen del último procesamiento |

No existen ecuaciones de cantidad económica de pedido, stock de seguridad, punto de reorden,
nivel de servicio, pronóstico, costo de mantenimiento, costo de pedido, lead time ni políticas
`(s,S)`/`(Q,r)`.

## 4. Algoritmos y heurísticas

| ID | Algoritmo / heurística | Ubicación | Supuesto implícito |
|---|---|---|---|
| H-01 | Orden descendente por valor y acumulación de participación para ABC | `business_analysis.py:51-67` | La contribución al valor representa criticidad |
| H-02 | Clase según acumulado posterior al ítem que cruza el umbral | `business_analysis.py:60-65` | El ítem que cruza 80 % no pertenece a A |
| H-03 | Búsqueda de columna de rotación entre cinco nombres candidatos | `business_analysis.py:97-108` | El nombre de columna identifica la semántica |
| H-04 | Rotación 0 cuando no hay columna de ventas/rotación | `business_analysis.py:110-115` | Todo el inventario es candidato a capital muerto |
| H-05 | Alertas por comparación con percentiles del propio conjunto | `business_analysis.py:126-194` | P25/P75 son umbrales operativos válidos |
| H-06 | Categoría normalizada por `strip().lower()` solo en what-if | `business_analysis.py:222-225` | No hay taxonomía canónica |
| H-07 | Lista blanca fija de ocho categorías para el gráfico; el resto → "Otros" | `data_analysis.py:185-201` | Taxonomía cerrada y estática |
| H-08 | Descarte de filas duplicadas exactas, preservando ubicaciones distintas | `data_clean.py:59` | Un código puede repetirse por ubicación |

## 5. Parámetros y umbrales

| ID | Parámetro | Valor | Ubicación | Configurable |
|---|---|---|---|---|
| U-01 | Límite de clase A | 80 % | `business_analysis.py:61` | No |
| U-02 | Límite de clase B | 95 % | `business_analysis.py:63` | No |
| U-03 | Severidad alta | ≥ 5 % del valor total | `business_analysis.py:139` | No |
| U-04 | Severidad media | ≥ 2 % del valor total | `business_analysis.py:141` | No |
| U-05 | Percentiles de alerta | 25 y 75 | `business_analysis.py:126-128,132` | No |
| U-06 | Stock bajo / excesivo (análisis descriptivo) | 10 / 100 unidades | `data_analysis.py:18-19` | No |
| U-07 | Tamaño máximo de carga | 20 MB | `server.py:13` | No |
| U-08 | Extensiones permitidas | `.csv`, `.xlsx`, `.ods` | `server.py:14`; `data_load.py:6` | No |
| U-09 | `top_n` de what-if y alertas | ≤ 1.000 en API | `server.py:152` | Parcial |

## 6. Dependencias

**Ejecución:** `pandas==2.2.3`, `numpy==2.2.4`, `matplotlib==3.10.1`, `openpyxl==3.1.5`,
`odfpy==1.4.1`, `defusedxml==0.7.1`, `fastapi`, `uvicorn`, `jinja2`, `python-multipart`.

**Generación sintética:** `Faker==37.1.0`.

**Observaciones:** las cuatro dependencias web (`fastapi`, `uvicorn`, `jinja2`,
`python-multipart`) no tienen versión fijada (`requirements.txt:23-26`); el resto está fijado.
No hay archivo de bloqueo ni grupo de dependencias de desarrollo/pruebas.

## 7. Persistencia e interfaz

- **Datos de entrada:** archivo único en `DATA_PATH` (por defecto `data/`), sobrescrito en cada
  carga (`server.py:95-98`).
- **Salidas:** PNG en `REPORTS_PATH`, `latest_summary.json` y `latest_run.txt`
  (`server.py:118-125`); `reports/` se expone como estático (`server.py:21`).
- **Estado:** no hay base de datos, historial, versionado, bloqueo, transacción ni auditoría.
- **API:** tres endpoints JSON de solo lectura analítica y dos rutas HTML; no hay autenticación.
- **Front-end:** consume ABC, alertas y what-if; el capital en riesgo se calcula en el cliente.

## 8. Capacidades ausentes

No implementadas: pruebas automatizadas, validación de esquema más allá de columnas requeridas,
métricas de calidad de datos, deduplicación por SKU, taxonomía canónica de categorías,
pronóstico de demanda, lead time, stock de seguridad, punto de reorden, nivel de servicio,
costos de posesión/pedido, políticas de reposición, escenarios multi-eslabón, backtesting,
autenticación, autorización, auditoría, persistencia transaccional y concurrencia.

## 9. Conclusión

El sistema es un prototipo analítico descriptivo con una cadena funcional
carga → limpieza → métricas → API/UI. Las capacidades científicas se limitan a ABC basado en
valor, alertas por percentiles y un what-if lineal; no constituyen todavía un sistema de
gestión de inventario validado.
