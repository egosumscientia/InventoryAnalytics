# Matriz de trazabilidad científica

**Estado:** IA-02 ejecutada sobre `4f41ff6`; IA-03 ejecutada sobre `953b3d6`.
**Núcleo:** los algoritmos validados se movieron a `inventory_core` sin cambios matemáticos;
contratos v1.0.0. El núcleo no accede a archivos, entorno, persistencia ni presentación.
Las fuentes utilizadas son IA-REF-005 (MIT OCW ESD.260J, CC BY-NC-SA 4.0) y
IA-REF-004 (FPP3, 3.ª ed., solo en línea). OpenStax (IA-REF-006) se excluyó de IA-02 por su
restricción expresa de ingestión en modelos de lenguaje o productos generativos.

**Convención de umbrales:** los cortes 80/95 no son constantes científicas. MIT OCW, lec. 2,
diapositiva 20, califica las clases ABC como "arbitrary classifications"; por tanto se
implementan como parámetros configurables (valores por defecto 80/95).

**Taxonomía de categorías:** la limpieza unifica mayúsculas, espacios y acentos, pero no
aplica un mapa semántico de sinónimos. La consolidación de categorías equivalentes requiere
una decisión del propietario y no se inventa en IA-02.

**Otros umbrales:** los cortes de severidad (2 %/5 %) y las referencias descriptivas de stock
(10/100 unidades) son convenciones configurables, no constantes científicas ni resultados de
las fuentes consultadas.

| ID | Capacidad | Fuente y ubicación | Ecuación / regla | Hipótesis | Unidades | Restricciones | Validación independiente | Dictamen |
|---|---|---|---|---|---|---|---|---|
| M-01 | Clasificación ABC por valor, agregada por SKU | IA-REF-005, lec. 2, diap. 20–22; lec. 11, diap. 4 | `valor_sku = Σ(cantidad × precio)`; `participacion = valor_sku / Σ valor_sku`; clase A si la participación acumulada previa `< a`; B si `< b`; C en otro caso | El valor de existencias es un proxy económico de impacto; el código canónico identifica el SKU | Moneda; % acumulado | No usa consumo anual ni variabilidad de demanda; los umbrales son convención; los SKU con identidad conflictiva se excluyen y se cuantifican | `tests/test_ia02.py::AbcTests` (un ítem 90 % → A; 50+31+19 → A = 81 %; agregación L1+L2; empates por código) | Válida con restricciones |
| M-02 | Umbrales ABC 80/95 | IA-REF-005, lec. 2, diap. 20; sin umbral fijo en la fuente | `a` y `b` configurables por entorno o por llamada; validación `0 < a < b ≤ 1` | Los cortes son una convención de negocio, no una ley universal | % | Requieren calibración del propietario; la fuente no prescribe 80/95 | `test_invalid_thresholds_raise`; `test_crossing_item_is_included_in_a` | Válida como convención configurable; no constante científica |
| M-03 | Riesgo de quiebre por P25 | IA-REF-005, lec. 11, diap. 9–17; lec. 12, diap. 2–6 | `s = xL + kσL`; `SS = kσL`; `CSL = P[xL ≤ s]`; `P2 = 1 − E[US]/Q` | Requiere demanda durante el lead time, error de pronóstico y nivel de servicio o costo de escasez | Unidades; %; moneda | El esquema no contiene `xL`, `σL`, lead time ni nivel de servicio; la heurística P25 se eliminó | `test_only_factual_zero_stock_alerts`; `test_p25_zero_does_not_create_false_break_risk` | Heurística P25 no válida; no determinable en IA-02. Fundamento disponible para IA-05 |
| M-04 | Sobre-stock por P75 | IA-REF-005, lec. 7, diap. 11–14 y 27; lec. 8, diap. 9; lec. 9, diap. 2–4 | Costo total relevante = orden + posesión (lec. 7, diap. 11 y 14); la fuente no define un umbral de sobre-stock | El exceso requiere cobertura y costo de posesión, no un percentil del propio conjunto | Moneda; unidades; tiempo | El esquema no contiene costo de posesión ni cobertura; la heurística P75 se eliminó | `test_only_factual_zero_stock_alerts` | Heurística P75 no válida; no determinable |
| M-05 | Rotación | Sin fuente utilizable: OpenStax 6.2 excluida por restricción de IA; MIT y FPP3 no definen rotación | No validada; no se infiere por nombre de columna | No determinable sin ventas del periodo e inventario promedio explícitos | Veces/periodo | Requiere fuente autorizada y datos; se eliminó el supuesto de rotación cero | `test_p25_zero_does_not_create_false_break_risk` (no se emiten alertas de rotación) | No determinable; no implementada |
| M-06 | Capital inmovilizado | Sin fuente utilizable | No validada; se eliminó la regla P75(valor) ∧ P25(rotación) | Requiere antigüedad, días sin movimiento u obsolescencia | Moneda; tiempo | Sin esos datos el resultado no es determinable | `test_only_factual_zero_stock_alerts` | No válida; no determinable |
| M-07 | Simulación what-if | IA-REF-005, lec. 7, diap. 13–15 y 27; lec. 12, diap. 4 | `reduccion_valor_existencias = valor_actual × (porcentaje/100)`; `capital_recuperable = reduccion × tasa_recuperacion` | Es un escenario aritmético, no un óptimo económico; la tasa de recuperación debe aportarse | Moneda; % | No modela demanda, elasticidad, costos, nivel de servicio ni obsolescencia; sin tasa, la recuperación efectiva es no determinable | `test_percentage_is_always_percent` (1000: 0,5 % → 5; 1 % → 10; 1,5 % → 15); `test_theoretical_reduction_is_separated_from_effective_capital` (10 % → 100; 40 % → 40); `test_top_n_limits_the_scenario` | Válida con restricciones como escenario aritmético |
| M-08 | Pronóstico de demanda | IA-REF-004, FPP3 3.ª ed., cap. 5 (toolbox y evaluación), caps. 8–10 y 13; IA-REF-005, lec. 3 | No implementada en IA-02 | Requiere serie temporal y backtesting | — | Fuera del alcance de IA-02; fundamento disponible para IA-05 | No aplica | No implementada; fuera de IA-02 |
| M-09 | Nivel de servicio y stock de seguridad | IA-REF-005, lec. 11, diap. 9–17 y 20; lec. 12, diap. 2–6 | `SS = kσL`; `s = xL + SS`; `CSL = 1 − P[stockout]`; `P2 = 1 − E[US]/Q` | Requiere demanda, lead time, variabilidad y objetivo de servicio o costo | Unidades; %; moneda | No implementada; no se anticipa IA-05 | No aplica | No implementada; fundamento disponible para IA-05 |
| M-10 | Normalización de códigos | Sin fuente científica; práctica de ingeniería de datos | Acepta cualquier código no vacío; normaliza Unicode, recorta y colapsa espacios; preserva mayúsculas, puntuación y variantes de formato; no fusiona P001/PR001; conflictos de nombre excluidos y contados | El código canónico preserva identidad y evita fusiones silenciosas | — | Regla de ingeniería, no validada científicamente; no hay maestro de SKU | `test_arbitrary_sku_formats_are_accepted_without_merging_prefixes`; `test_collision_is_detected_when_same_code_has_different_names` | Válida con restricciones; no científica |
| M-11 | Tratamiento de datos faltantes | Sin fuente científica; política de calidad de datos | Faltantes e inválidos → `NaN`, sin imputación a cero; valor solo si `cantidad ≥ 0` y `precio > 0`; conteo, conciliación y `status=partial` si hay exclusiones | La ausencia no equivale a agotado ni a cantidad cero | Unidades; moneda | Política de ingeniería; requiere revisión del propietario | `test_missing_and_negative_quantity_are_not_imputed_to_zero`; `test_invalid_records_make_result_partial_not_complete` | Válida con restricciones |
| M-12 | Persistencia y auditoría | Sin fuente científica; ingeniería de software | El núcleo no persiste; el adaptador usa escritura temporal + `os.replace`, bloqueo de proceso y resumen con SHA-256/fecha | Un archivo reemplazado atómicamente no deja estado parcial en el proceso | — | Sin historial ni concurrencia multiproceso; corresponde a FactoryTwin/IA-04 | `PersistenceTests` (escritura atómica, reemplazo, limpieza de temporales, SHA-256) | Parcial; historial y concurrencia a FactoryTwin/IA-04 |
| M-13 | Valoración económica | IA-REF-005, lec. 7, diap. 14 (`v`, `r`); lec. 8, diap. 9 (costos de orden y posesión); sin FIFO/LIFO en la fuente | `valor_total = cantidad × precio`, siempre recalculado | Es una identidad aritmética, no un método de valoración contable | Moneda | No cubre FIFO, LIFO ni costo promedio ponderado; no distingue precio de costo o venta; OpenStax excluida | `test_valor_total_is_always_recomputed` (declarado 9999 → calculado 6) | Válida solo como identidad aritmética; valoración contable no determinable |
| M-14 | Agotamiento factual por ámbito | IA-REF-005, lec. 7, diap. 11 (clasificación de inventario); lec. 11, diap. 12–15 (concepto de stockout y demanda durante lead time) | `existencia_ambito = Σ cantidad` sobre registros con identidad y cantidad determinables; `agotado = existencia_ambito == 0`; ámbito `SKU` o `SKU_LOCATION` | Es un hecho de existencia cero, no una probabilidad de quiebre | Unidades | No estima riesgo de quiebre; una cantidad faltante o negativa hace el estado no determinable; el ámbito debe ser explícito | `test_stockout_uses_consolidated_sku_scope`; `test_missing_quantity_makes_stock_not_determinable`; `test_negative_quantity_is_not_a_valid_stock_state` | Válida como hecho; no válida como riesgo |

## Evidencia de ejecución

- `python -m unittest discover -s tests -v`: 47 pruebas aprobadas (30 de IA-02 + 17 de IA-03).
- Rendimiento medido: 20 000 filas, ≈0,8–0,9 s de cómputo, pico ≈18–22 MB, 2 000 SKU.
- Los rangos de páginas anteriores son diapositivas del PDF oficial de MIT OCW; FPP3 se
  verificó en línea y no se descargó.

**Seis pilares:** I) correcciones con causa y prueba; II) rendimiento medido; III) núcleo puro
con contratos v1.0.0 y adaptadores sin duplicar FactoryTwin; IV) fuentes y ecuaciones citadas;
V) conciliación, completitud explícita y escritura atómica en el adaptador; VI) límite de
carga en streaming y acceso pendiente en FactoryTwin/IA-04.
