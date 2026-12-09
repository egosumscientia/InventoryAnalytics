# Criterios de aceptación

Cada criterio debe poder verificarse con un artefacto, un comando o una revisión binaria.
"No aplica" no es un resultado aceptable.

## 1. Criterios generales de IA-01

Estos criterios aplican a la etapa documental IA-01. IA-02 autoriza cambios de código
focalizados y se rige por la sección 3.

| ID | Criterio | Verificación |
|---|---|---|
| G-01 | Solo se modifican archivos bajo `docs/` | `git status --porcelain` y `git diff --stat` |
| G-02 | No cambian código, dependencias, interfaz ni persistencia | `git diff --name-only` sin archivos fuera de `docs/` |
| G-03 | No se incorpora contenido protegido | Revisión del catálogo: "Contenido incorporado: Ninguno" |
| G-04 | No se citan capítulos ni ecuaciones no consultados | Matriz con "No consultado" donde falte autorización |
| G-05 | El commit y el push se ejecutan solo dentro de la autorización única de la etapa | `git log -1` y `git status` sincronizados con `origin/main` |
| G-06 | Todo hallazgo tiene evidencia `archivo:línea` y causa demostrada | Revisión de `hallazgos-verificados.md` |

## 2. IA-01 — Recuperación documental

| ID | Criterio verificable | Estado |
|---|---|---|
| IA01-01 | `HEAD` coincide con `e1605f134e2350b664368c91b980eeaf2c417d39` | Cumplido |
| IA01-02 | Árbol limpio al iniciar | Cumplido |
| IA01-03 | Existe `docs/plan-maestro.md` con IA-01 a IA-05 y los seis pilares | Cumplido |
| IA01-04 | Existe inventario de módulos, capacidades, ecuaciones, algoritmos, heurísticas y dependencias | Cumplido |
| IA01-05 | Cada hallazgo solicitado está verificado estáticamente con causa y evidencia | Cumplido |
| IA01-06 | Las cinco referencias están catalogadas con edición, acceso, licencia, cobertura y autorización | Cumplido |
| IA01-07 | La matriz de trazabilidad contiene las diez columnas exigidas | Cumplido |
| IA01-08 | Los bloqueos y decisiones del propietario están registrados | Cumplido |
| IA01-09 | El diff resultante contiene solo documentación | Cumplido |
| IA01-10 | Autorización única de cierre recibida (implementación, validación, commit y push) | Cumplido |
| IA01-11 | No se inició IA-02 | Cumplido |
| IA01-12 | Commit realizado y push sincronizado con `origin/main` | En verificación al cierre |

**Cierre:** IA-01 se acepta cuando IA01-01 a IA01-11 están cumplidos y el push queda
sincronizado con `origin/main`.

## 3. IA-02 — Validación y corrección científica

| ID | Criterio verificable | Estado IA-02 |
|---|---|---|
| IA02-01 | Cada capacidad de la matriz tiene dictamen: válida, válida con restricciones o no válida | Cumplido: 13 capacidades con dictamen |
| IA02-02 | Cada dictamen cita edición, capítulo, sección y ecuación de una fuente autorizada | Cumplido con restricciones: métodos científicos citados; reglas de ingeniería declaradas sin fuente |
| IA02-03 | Hipótesis, unidades y restricciones están escritas y coinciden con el código | Cumplido: matriz y pruebas |
| IA02-04 | Existe validación independiente reproducible con dataset, cálculo y tolerancia declarados | Cumplido: `tests/test_ia02.py` con cálculos manuales y tolerancia exacta |
| IA02-05 | Se cubren casos límite: ABC con un solo ítem, total cero, P25 = 0, porcentaje 0,5/1/1,5, códigos sin prefijo, colisiones, faltantes y negativos | Cumplido: 30 pruebas |
| IA02-06 | Se concilian registros y valor antes/después de la limpieza; toda pérdida está cuantificada | Cumplido: `cleaning_report` y pruebas de conciliación |
| IA02-07 | Cada corrección de código propuesta tiene autorización, prueba de regresión y diff mínimo | Cumplido: autorización IA-02 y pruebas focalizadas |
| IA02-08 | No se introduce una fuente no autorizada ni contenido protegido | Cumplido: solo IA-REF-004/005; OpenStax excluida |
| IA02-09 | El propietario acepta el dictamen y el plan de correcciones | Pendiente de aceptación formal |

**Regla:** sin D-01 a D-06, D-09 y D-11 y la autorización única de IA-02, no se inicia IA-02.
IA-02 fue autorizada el 2026-12-09; D-02 a D-06 se resolvieron en su alcance y D-01, D-09 y
D-11 quedaron parciales según el registro de decisiones.

## 4. IA-03 — Preparación arquitectónica

| ID | Criterio verificable | Estado IA-03 |
|---|---|---|
| IA03-01 | Mapa de componentes con responsabilidades y fronteras | Cumplido: `docs/arquitectura-nucleo.md` |
| IA03-02 | Matriz de no duplicación frente a FactoryTwin, aprobada por su responsable | Parcial: matriz definida; aprobación de FactoryTwin pendiente (D-07) |
| IA03-03 | Contratos de datos con esquema, tipos, unidades, nulos y errores | Cumplido: contratos v1.0.0 |
| IA03-04 | Modelo de seguridad: autenticación, autorización, límites y validación de contenido | Pendiente: pertenece a FactoryTwin/IA-04; el núcleo no accede a datos |
| IA03-05 | Diseño de integridad: atomicidad, versionado, auditoría y concurrencia | Parcial: persistencia atómica en adaptador; historial/concurrencia en FactoryTwin |
| IA03-06 | ADR registrados para cada decisión estructural | Cumplido: ADR-IA03-01 a 03 |
| IA03-07 | Plan de reversión y criterios de migración | Parcial: reversión definida; ejecución en FactoryTwin pendiente |
| IA03-08 | Sin cambios de código de producción en esta etapa | Cumplido: FactoryTwin no modificado |

## 5. IA-04 — Transferencia tecnológica

| ID | Criterio verificable |
|---|---|
| IA04-01 | Conjunto dorado de datos versionado y reproducible |
| IA04-02 | Pruebas de paridad con tolerancia numérica declarada por métrica |
| IA04-03 | Presupuesto de desempeño cumplido: tiempo, memoria y tamaño máximo |
| IA04-04 | Conciliación de datos sin pérdida ni duplicación |
| IA04-05 | Plan de reversión probado |
| IA04-06 | No se duplica infraestructura existente de FactoryTwin |
| IA04-07 | Observabilidad y manejo de errores verificados |
| IA04-08 | Aceptación formal del propietario |

## 6. IA-05 — Ampliación científica en FactoryTwin

| ID | Criterio verificable |
|---|---|
| IA05-01 | Alcance científico autorizado y acotado |
| IA05-02 | Cada modelo cita fuente autorizada y declara hipótesis, unidades y restricciones |
| IA05-03 | Backtesting y validación fuera de muestra reproducibles |
| IA05-04 | Comparación contra línea base con métrica y tolerancia declaradas |
| IA05-05 | Monitoreo de deriva y criterios de retiro del modelo |
| IA05-06 | Revisión científica y aceptación del propietario |

## 7. Criterios por pilar

| Pilar | Criterios verificables |
|---|---|
| I. Corrección técnica y funcional | Sin pérdida silenciosa; invariantes de valor y conteo documentados; todo caso límite cubierto; hallazgos con causa demostrada |
| II. Eficiencia computacional | Complejidad declarada; sin recálculos redundantes; presupuesto de tiempo/memoria medido; sin exploraciones masivas |
| III. Calidad arquitectónica | Separación de responsabilidades; fuente única de verdad; contratos explícitos; sin duplicar FactoryTwin; ADR |
| IV. Validación científica | Fuente autorizada; ubicación exacta; hipótesis y unidades; validación independiente; dictamen aceptado |
| V. Integridad y datos | Escritura atómica; versionado; auditoría; concurrencia; métricas de calidad; conciliación |
| VI. Seguridad y resiliencia | Validación de contenido; límites de recursos; autenticación/autorización definidas; errores controlados; exposición mínima |

## 8. Regla de avance

Ninguna etapa se declara terminada por la existencia de documentos: requiere que sus criterios
estén verificados con evidencia y que el propietario autorice el cierre. La autorización única
de etapa comprende implementación, validación, commit y push.
