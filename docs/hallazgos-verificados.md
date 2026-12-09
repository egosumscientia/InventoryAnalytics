# Hallazgos verificados estáticamente

**Línea base de los hallazgos:** `e1605f134e2350b664368c91b980eeaf2c417d39`.
**Línea base de la corrección:** `4f41ff6`.
**Método:** en IA-01, lectura del código y contraste con su documentación. En IA-02 se
añadieron pruebas ejecutables y validaciones numéricas independientes; las hipótesis no
comprobadas se marcan como riesgo. Las referencias `archivo:línea` de cada hallazgo
corresponden a la línea base `e1605`; el estado corregido se verifica con
`tests/test_ia02.py` y `tests/test_ia03.py`. IA-03 movió los algoritmos a `inventory_core`;
las líneas antiguas se conservan como evidencia histórica.

| ID | Tema | Severidad | Estado IA-02 |
|---|---|---|---|
| H-01 | Clasificación ABC: límites y semántica del acumulado | Alta | Corregido: regla inclusiva determinista |
| H-02 | ABC a nivel de fila, no de SKU | Alta | Corregido: agregación por código |
| H-03 | Normalización de códigos restrictiva, con colisiones y descarte silencioso | Alta | Corregido IA-03: cualquier código no vacío; conflictos por nombre |
| H-04 | Datos faltantes convertidos en cero y filas descartadas sin métricas | Alta | Corregido IA-03: NaN, conciliación y completitud explícita |
| H-05 | Agotamiento y quiebre sin demanda, lead time ni nivel de servicio | Alta | Corregido IA-03: P25 eliminado; agotado consolidado SKU/ubicación |
| H-06 | Sobre-stock por percentil, sin costo de posesión | Media | Corregido: P75 eliminado |
| H-07 | Rotación inferida por nombre de columna; ausencia equivale a cero | Alta | Corregido: rotación no determinable |
| H-08 | Capital inmovilizado definido por dos percentiles superpuestos | Alta | Corregido: regla eliminada |
| H-09 | Simulación económica lineal y ambigua en el porcentaje | Alta | Corregido: porcentaje único y separación teórica/efectiva |
| H-10 | Umbrales fijos y dispersos, no configurables | Media | Corregido: configuración centralizada |
| H-11 | Persistencia no atómica, sin historial, auditoría ni concurrencia | Alta | Parcial: atomicidad y bloqueo; historial a IA-03 |
| H-12 | Ausencia total de pruebas automatizadas | Alta | Corregido: 53 pruebas |
| H-13 | Superficie de carga y exposición sin autenticación | Media | Parcial: límite en streaming; acceso a IA-03 |
| H-14 | Dependencias web sin versión fijada | Media | Corregido: versiones fijadas |
| H-15 | Taxonomía de categorías no canónica | Media | Parcial: clave normalizada; sin mapa semántico de sinónimos |
| H-16 | Resumen persistido no reproducible desde el repositorio | Media | Parcial: hash, fecha y parámetros; dataset a IA-03/IA-04 |
| H-17 | `valor_total` existente se confía sin recomputar | Baja | Corregido: recálculo obligatorio |

---

## H-01 — Clasificación ABC: límites y semántica del acumulado

**Evidencia:** `scripts/business_analysis.py:51-70`.

**Causa demostrada:** la clase se asigna con la participación acumulada *posterior* al ítem
(`work["participacion_acum"].apply(_asignar_clase)`), y el umbral A es `acumulado <= 0.80`.
Por tanto, el ítem que hace cruzar el 80 % se clasifica como B, no como A. Si un único ítem
representa el 90 % del valor, su acumulado es 0,90 → clase B y `capital_a_pct = 0`. La clase A
nunca supera el 80 % y puede quedar vacía.

**Impacto:** la etiqueta ABC no coincide con la definición habitual "A hasta 80 %" y el KPI
`% capital clase A` subestima sistemáticamente el capital de la clase A.

**Corrección documental propuesta (IA-02):** fijar la convención exacta (incluyente o
excluyente) y demostrarla con casos límite de uno y dos ítems. Cualquier cambio de código
requiere autorización.

---

## H-02 — ABC a nivel de fila, no de SKU

**Evidencia:** `scripts/business_analysis.py:50-58,72-84`; `scripts/data_clean.py:59`.

**Causa demostrada:** se ordenan y clasifican filas. `drop_duplicates()` solo elimina filas
idénticas; un mismo `codigo` con distinta `ubicacion`, nombre, cantidad o precio permanece
como filas separadas. No hay `groupby("codigo")` ni identificador de SKU.

**Impacto:** un SKU distribuido en varias ubicaciones se divide en varias clases y participa
varias veces en el acumulado; el ABC deja de representar ítems. La colisión de códigos de
H-03 agrava el problema.

**Corrección documental propuesta:** definir la unidad de análisis (SKU, lote o
código-ubicación) y su regla de agregación antes de validar ABC.

---

## H-03 — Normalización de códigos restrictiva, con colisiones y descarte silencioso

**Evidencia:** `scripts/data_clean.py:31-41`.

**Causa demostrada:**

1. La expresión `r"(PR?\s?(\d{3,4}))"` exige prefijo `P` o `PR` y entre 3 y 4 dígitos.
   Códigos sin prefijo (`1234`), con dos dígitos (`PR12`) o con otro formato no producen
   coincidencia y la fila se elimina en `dropna(subset=["codigo"])`.
2. `"P 001"`, `"PR001"` y `"pr-001"` colapsan en `PR001`; dos productos distintos pueden
   quedar con el mismo código sin detección.
3. El descarte no genera conteo, log ni reporte de rechazos.

**Impacto:** pérdida silenciosa de registros y fusión accidental de SKU distintos; el valor
total y el ABC se calculan sobre una población sesgada.

**Corrección documental propuesta:** especificar el formato canónico, la política de
colisiones y las métricas de rechazo. No se propone código en IA-01.

---

## H-04 — Datos faltantes convertidos en cero y filas descartadas sin métricas

**Evidencia:** `scripts/data_clean.py:20-25,44-59`.

**Causa demostrada:**

- `cantidad`: `pd.to_numeric(..., errors="coerce").fillna(0)`. Valores como `"N/A"`,
  `"muchos"` o vacío se convierten en 0 y pasan el filtro `>= 0`, indistinguibles de un
  agotado real (`data_clean.py:44-46,56`).
- `precio`: no se imputa; el filtro `precio > 0` elimina nulos, negativos y ceros
  (`data_clean.py:47-49,57`).
- Categorías vacías o `"nan"` se eliminan antes de normalizar (`data_clean.py:20-25`).
- Cantidades negativas se eliminan pese al comentario "mantener signo" (`data_clean.py:46,56`).
- No se contabilizan filas descartadas ni se comparan totales antes/después.

**Impacto:** los faltantes de cantidad inflan artificialmente los agotados; los negativos
desaparecen; no hay trazabilidad de la pérdida de datos ni conciliación del valor.

**Corrección documental propuesta:** política explícita de valores faltantes, reporte de
calidad y conciliación de registros/valor. Requiere decisión del propietario (B-05).

---

## H-05 — Agotamiento y quiebre sin demanda, lead time ni nivel de servicio

**Evidencia:** `scripts/data_analysis.py:36-40,54-60`;
`scripts/business_analysis.py:126-127,175-182`.

**Causa demostrada:** "agotado" es `cantidad == 0`; "riesgo de quiebre" es `cantidad < P25`
del propio conjunto. No intervienen demanda, lead time, stock de seguridad, variabilidad ni
nivel de servicio. Si al menos el 25 % de las filas tiene cantidad 0, `P25 = 0` y ningún
producto cumple `cantidad < 0`: los agotados no generan alerta de quiebre. Los umbrales 10 y
100 de `data_analysis.py` son independientes de los percentiles usados por la API.

**Impacto:** la alerta no estima probabilidad de quiebre ni prioriza por criticidad
operativa; puede omitir exactamente los casos con stock cero.

**Corrección documental propuesta:** definir quiebre, nivel de servicio y horizonte; validar
contra una fuente autorizada. No se implementa en IA-01.

---

## H-06 — Sobre-stock por percentil, sin costo de posesión

**Evidencia:** `scripts/business_analysis.py:126-128,166-173`.

**Causa demostrada:** se marca sobre-stock si `cantidad > P75`, un umbral relativo que
siempre etiqueta aproximadamente el 25 % superior del conjunto, aunque todas las cantidades
sean razonables. No se usa demanda, cobertura en días ni costo de mantenimiento.

**Impacto:** la alerta es inevitable por construcción y no distingue exceso real de
distribución estadística.

**Corrección documental propuesta:** definir exceso en unidades de cobertura (días/meses) y
su fuente; documentar el carácter relativo del percentil.

---

## H-07 — Rotación inferida por nombre de columna; ausencia equivale a cero

**Evidencia:** `scripts/business_analysis.py:93-115`.

**Causa demostrada:** se acepta la primera columna llamada `rotacion`,
`rotacion_mensual`, `ventas_mensuales`, `salidas_mensuales` o `demanda_mensual`, sin verificar
unidad, periodo ni signo. Si no existe, se asigna 0 a todas las filas. No hay serie temporal,
costo de ventas ni cálculo de rotación (ventas / inventario promedio).

**Impacto:** la rotación no se calcula; se toma de un dato externo no validado o se fuerza a
cero, alterando todas las alertas de capital muerto.

**Corrección documental propuesta:** especificar la definición de rotación, periodo, unidades
y fuente de datos; tratar la ausencia como "no determinado", no como cero.

---

## H-08 — Capital inmovilizado definido por dos percentiles superpuestos

**Evidencia:** `scripts/business_analysis.py:128,184-194`.

**Causa demostrada:** se marca `CAPITAL_MUERTO` si `valor_total >= P75(valor)` **y**
`rotacion <= P25(rotacion)`. Sin columna de rotación, todas las rotaciones son 0, `P25 = 0` y
todo ítem del cuartil superior de valor se marca como capital muerto. La condición puede
coincidir con sobre-stock y generar dos alertas para el mismo ítem. No hay antigüedad, fecha
de último movimiento ni obsolescencia.

**Impacto:** la alerta es determinista por construcción en el caso sin rotación y no mide
capital realmente inmovilizado.

**Corrección documental propuesta:** definir capital inmovilizado (días sin movimiento,
obsolescencia, cobertura) y su relación con el valor; documentar la superposición de alertas.

---

## H-09 — Simulación económica lineal y ambigua en el porcentaje

**Evidencia:** `scripts/business_analysis.py:238-248`; `server.py:148-155`.

**Causa demostrada:** `capital_liberado = valor_actual × porcentaje`, con
`porcentaje = entrada/100` solo si la entrada es mayor que 1; si está entre 0 y 1 se usa tal
cual. Así, `0,5` significa 50 %, `1` significa 100 % y `1,5` significa 1,5 %: hay una
discontinuidad en 1. No se modelan demanda, elasticidad, costo de reposición, nivel de
servicio, obsolescencia ni efecto temporal. El resultado no se persiste.

**Impacto:** la estimación puede interpretarse de forma inconsistente y no representa una
decisión económica; es una reducción aritmética del valor.

**Corrección documental propuesta:** fijar una única unidad de entrada (fracción o
porcentaje), documentar los supuestos y separar "capital liberado teórico" de "ahorro".

---

## H-10 — Umbrales fijos y dispersos, no configurables

**Evidencia:** `business_analysis.py:61,63,126-128,132,139-143`;
`data_analysis.py:18-19,185-201`; `server.py:13-14`.

**Causa demostrada:** 80/95 %, 2 %/5 %, P25/P75, 10/100 unidades, 20 MB y la lista de ocho
categorías están codificados. `config.py` solo expone rutas. Los umbrales de
`data_analysis.py` no coinciden con los de la API.

**Impacto:** no hay calibración por negocio ni reproducibilidad de una política; dos rutas
del producto usan criterios distintos.

**Corrección documental propuesta:** inventariar cada umbral, su dueño y su justificación;
definir cuáles deben ser configurables en IA-03.

---

## H-11 — Persistencia no atómica, sin historial, auditoría ni concurrencia

**Evidencia:** `server.py:95-98,118-125`.

**Causa demostrada:** el archivo subido se escribe directamente y sobrescribe el anterior
antes de validarlo; si la carga o limpieza falla, el archivo inválido permanece. El resumen y
la lista de gráficos se escriben con `open(..., "w")` sin escritura temporal ni reemplazo
atómico. No hay base de datos, versión, bloqueo, auditoría ni control de concurrencia.

**Impacto:** pérdida del dataset previo, estados parciales y resultados no reproducibles ante
cargas simultáneas o fallos.

**Corrección documental propuesta:** especificar retención, versionado, atomicidad y
auditoría; su implementación pertenece a una etapa autorizada.

---

## H-12 — Ausencia total de pruebas automatizadas

**Evidencia:** no existen archivos `test_*`, `*_test.py`, `conftest.py`, `pytest.ini`,
`tox.ini` ni directorio de pruebas. `requirements.txt` no incluye framework de pruebas.

**Causa demostrada:** el repositorio no contiene infraestructura de verificación.

**Impacto:** ningún hallazgo puede confirmarse por ejecución; las correcciones futuras no
tienen red de seguridad.

**Corrección documental propuesta:** definir en IA-02/IA-03 la estrategia mínima de pruebas
(casos límite de ABC, códigos, faltantes, what-if, persistencia), sin duplicar la
infraestructura de FactoryTwin.

---

## H-13 — Superficie de carga y exposición sin autenticación

**Evidencia:** `server.py:19-22,69-107`.

**Causa demostrada:** se valida extensión y tamaño, y se sanea el nombre con
`Path(...).name`. No hay autenticación, autorización, antivirus, validación de contenido ni
límite de descompresión para XLSX/ODS. El archivo completo se lee en memoria antes de
comprobar los 20 MB (`server.py:86-93`). `reports/` se sirve como estático.

**Impacto:** cualquiera con acceso a la red puede sobrescribir el dataset y consumir memoria;
los reportes son públicamente accesibles. El riesgo de bombas de descompresión es plausible,
no verificado experimentalmente.

**Corrección documental propuesta:** registrar controles requeridos en el pilar VI y
decidir el modelo de acceso en IA-03.

---

## H-14 — Dependencias web sin versión fijada

**Evidencia:** `requirements.txt:23-26`.

**Causa demostrada:** `fastapi`, `uvicorn`, `jinja2` y `python-multipart` no tienen versión;
el resto está fijado. No hay archivo de bloqueo.

**Impacto:** instalaciones no reproducibles y cambios de comportamiento ajenos al código.

**Corrección documental propuesta:** política de versionado y bloqueo de dependencias para
IA-03/IA-04.

---

## H-15 — Taxonomía de categorías no canónica

**Evidencia:** `data_clean.py:28-29`; `business_analysis.py:222-225`;
`data_analysis.py:185-201`; `reports/latest_summary.json:3`.

**Causa demostrada:** la limpieza solo recorta espacios; el what-if compara en minúsculas y
el gráfico usa una lista blanca de ocho categorías con "Otros" para el resto. El resumen
persistido declara 29 categorías, coherente con valores sueltos del generador ("Varios",
"Otro", palabras aleatorias) que no se consolidan.

**Impacto:** agrupaciones inconsistentes entre ABC, alertas, what-if y gráficos; el what-if
puede no encontrar una categoría que el gráfico sí agrupa.

**Corrección documental propuesta:** definir taxonomía, sinónimos y regla de mapeo antes de
comparar resultados entre rutas.

---

## H-16 — Resumen persistido no reproducible desde el repositorio

**Evidencia:** `reports/latest_summary.json` (834 productos, 29 categorías, valor
`$217.072.510,24`); `.gitignore` excluye `data/*.csv|xlsx|ods`; no existe `data/`.

**Causa demostrada:** el resumen proviene de una ejecución cuyo archivo de entrada no está
versionado; no se registran hash, fecha, versión del código ni parámetros.

**Impacto:** el resultado no es auditable ni reproducible; no puede usarse como línea base
científica.

**Corrección documental propuesta:** exigir procedencia (hash, fecha, configuración) para
todo resultado que se use en validación.

---

## H-17 — `valor_total` existente se confía sin recomputar

**Evidencia:** `scripts/business_analysis.py:37-39`; `scripts/data_clean.py:52`.

**Causa demostrada:** `_ensure_value_columns` conserva `valor_total` si ya existe y solo lo
convierte a numérico. En el flujo del servidor la limpieza recalcula el campo, pero cualquier
llamada directa a las funciones analíticas sobre un `DataFrame` con un `valor_total`
inconsistente propaga el error silenciosamente.

**Impacto:** resultados dependientes del origen; inconsistencia entre valor declarado y
`cantidad × precio`.

**Corrección documental propuesta:** declarar `valor_total` como campo derivado y su regla de
recomputación.

---

## Resumen de causas demostradas

Las diez áreas solicitadas quedan cubiertas: ABC (H-01, H-02), agotamiento (H-04, H-05),
rotación (H-07), capital inmovilizado (H-08), normalización de códigos (H-03), datos
faltantes (H-04), simulación económica (H-09), umbrales (H-10), persistencia (H-11, H-16) y
ausencia de pruebas (H-12).

## Resolución IA-02

La implementación corrige el núcleo analítico y documenta sus límites científicos en la
[matriz de trazabilidad](biblioteca-cientifica/matriz-trazabilidad.md). Evidencia ejecutable:
`tests/test_ia02.py` y `tests/test_ia03.py`, 53 pruebas aprobadas. La lógica científica se
movió a `inventory_core` con contratos v1.0.0; 20 000 filas se procesan en ≈0,8–0,9 s, con pico de ≈18–22 MB. Permanecen fuera del núcleo la autenticación, el
historial, la concurrencia multiproceso y la versión del dataset. No se implementaron
pronóstico, EOQ ni stock de seguridad: son materia de IA-05 y no se anticipan aquí.

## Residuales IA-03

| ID | Residuo | Corrección y evidencia |
|---|---|---|
| R-01 | Restricciones arbitrarias de formato SKU | Se acepta cualquier código no vacío; se normalizan Unicode/espacios y se preservan mayúsculas y puntuación. `test_arbitrary_sku_formats_are_accepted_without_merging_prefixes`; `test_collision_is_detected_when_same_code_has_different_names`. |
| R-02 | Agregaciones parciales presentadas como completas | `status` y `completeness` en todos los resultados; códigos inválidos, identidad conflictiva y valores no determinables producen `partial`. `test_invalid_records_make_result_partial_not_complete`. |
| R-03 | Agotamiento sin ámbito consolidado | `StockScope.SKU` consolida ubicaciones y `StockScope.SKU_LOCATION` evalúa cada una; cantidad faltante o negativa es no determinable. `test_stockout_uses_consolidated_sku_scope`; `test_missing_quantity_makes_stock_not_determinable`; `test_negative_quantity_is_not_a_valid_stock_state`. |
