# Plan maestro — InventoryAnalytics

**Repositorio:** `egosumscientia/InventoryAnalytics`
**Línea base:** `e1605f134e2350b664368c91b980eeaf2c417d39`
**Fecha de formulación:** 2026-12-09
**Estado global:** IA-01 cerrada; IA-02 aceptada; IA-03 ejecutada el 2026-12-09 sobre
`953b3d6` con 53 pruebas aprobadas; IA-04 no iniciada.

## 1. Propósito

Formalizar las bases documentales, científicas y arquitectónicas necesarias para recuperar
InventoryAnalytics y transferir posteriormente su núcleo analítico a FactoryTwin, sin duplicar
la infraestructura de destino ni introducir cambios funcionales no autorizados.

Este plan es exclusivamente documental. No autoriza modificaciones de código, dependencias,
interfaz ni persistencia.

## 2. Línea base verificada

| Comprobación | Resultado |
|---|---|
| Commit `HEAD` | `e1605f134e2350b664368c91b980eeaf2c417d39` |
| Rama | `main` |
| Árbol de trabajo al inicio | Limpio (`git status --porcelain` sin salida) |
| Archivos versionados | 18, excluyendo `.git` |
| Pruebas automatizadas | No existen |
| Directorio `docs/` previo | No existía |
| Directorio `data/` | No existe en el clon; las rutas se configuran por entorno |

## 3. Etapas

### IA-01 — Recuperación documental

- **Objetivo:** reconstruir el inventario técnico y científico verificable del estado actual.
- **Alcance:** únicamente `docs/`.
- **Entregables:** este plan, inventario de capacidades, hallazgos verificados, criterios de
  aceptación, registro de bloqueos y biblioteca científica (catálogo y matriz de trazabilidad).
- **Criterios:** véase [criterios de aceptación](criterios-aceptacion.md), sección IA-01.
- **Autorización y entrega:** autorización única del propietario del 2026-12-09; comprende
  implementación documental, validación, commit y push.
- **Estado:** ejecutada; cierre con commit y push en curso.

### IA-02 — Validación y corrección científica

- **Objetivo:** contrastar cada ecuación, hipótesis y heurística con fuentes autorizadas y
  demostrar su validez, unidades, supuestos y límites.
- **Alcance:** correcciones documentales y correcciones funcionales mínimas con evidencia,
  solo si la autorización única de la etapa las comprende.
- **Entregables:** matriz de trazabilidad completa; fichas de validación; casos límite;
  dictamen por capacidad; correcciones mínimas justificadas.
- **Criterios:** véase [criterios de aceptación](criterios-aceptacion.md), sección IA-02.
- **Autorización y entrega:** una sola autorización del propietario cubre implementación,
  validación, commit y push de la etapa.
- **Dependencias:** B-01 a B-06 y B-11.
- **Estado:** ejecutada el 2026-12-09 sobre `4f41ff6`; 30 pruebas aprobadas. El dictamen y
  los límites reales están en la matriz; la aceptación formal del propietario queda pendiente.

### IA-03 — Preparación arquitectónica

- **Objetivo:** definir la frontera entre el núcleo analítico recuperado y FactoryTwin.
- **Alcance:** arquitectura objetivo, contratos de datos, interfaces, seguridad y resiliencia.
- **Entregables:** mapa de componentes, ADR, contratos de entrada/salida, matriz de
  responsabilidades y plan de no duplicación.
- **Criterios:** véase [criterios de aceptación](criterios-aceptacion.md), sección IA-03.
- **Autorización y entrega:** una sola autorización del propietario cubre implementación,
  validación, commit y push de la etapa.
- **Dependencias:** B-07 y B-09.
- **Estado:** ejecutada el 2026-12-09 sobre `953b3d6`; núcleo puro y contratos v1.0.0 en
  [arquitectura del núcleo](arquitectura-nucleo.md). La aprobación de FactoryTwin (D-07)
  sigue pendiente y no se modificó su código.

### IA-04 — Transferencia tecnológica

- **Objetivo:** trasladar el núcleo validado a FactoryTwin con equivalencia funcional demostrada.
- **Alcance:** migración, pruebas de paridad, desempeño, reversión y aceptación.
- **Entregables:** plan de migración, conjunto dorado de datos, pruebas de paridad,
  presupuesto de desempeño, plan de reversión y acta de aceptación.
- **Criterios:** véase [criterios de aceptación](criterios-aceptacion.md), sección IA-04.
- **Autorización y entrega:** una sola autorización del propietario cubre implementación,
  validación, commit y push de la etapa.
- **Dependencias:** IA-02 e IA-03 aceptadas; infraestructura de FactoryTwin disponible.
- **Estado:** no iniciada.

### IA-05 — Ampliación científica en FactoryTwin

- **Objetivo:** extender el núcleo con nuevos modelos científicamente validados.
- **Alcance:** pronóstico, políticas de inventario, niveles de servicio, costos y escenarios
  multi-eslabón, solo tras validación y autorización.
- **Entregables:** especificación científica, backtesting, validación fuera de muestra,
  monitoreo y criterios de promoción.
- **Criterios:** véase [criterios de aceptación](criterios-aceptacion.md), sección IA-05.
- **Autorización y entrega:** una sola autorización del propietario cubre implementación,
  validación, commit y push de la etapa.
- **Dependencias:** IA-04 aceptada; alcance definido en la autorización única de IA-05.
- **Estado:** no iniciada.

### Modelo de autorización y entrega por etapa

1. Cada etapa recibe una única autorización del propietario. Esa autorización comprende la
   implementación, la validación, el commit y el push de la etapa; no se requieren
   ratificaciones separadas por artefacto ni por commit.
2. La autorización fija el alcance y las restricciones. Toda ampliación requiere una nueva
   autorización.
3. El cierre de etapa incluye commit en `main`, push a `origin/main` y verificación de
   sincronización (`HEAD` = `origin/main`).
4. No se inicia la etapa siguiente hasta que la anterior esté cerrada y aceptada.
5. IA-01 quedó autorizada el 2026-12-09 para implementación documental, validación, commit y
   push; no incluye cambios funcionales ni IA-02.

## 4. Pilares obligatorios

| Pilar | Exigencia | Evidencia mínima |
|---|---|---|
| I. Corrección técnica y funcional | Causas demostradas, sin pérdida silenciosa de datos, invariantes verificables | Hallazgos con `archivo:línea`, casos límite y pruebas de regresión |
| II. Eficiencia computacional | Complejidad y memoria acotadas, sin recálculos ni exploraciones redundantes | Análisis de complejidad, presupuesto de tiempo/memoria, medición |
| III. Calidad arquitectónica | Separación carga/limpieza/análisis/transporte, una sola fuente de verdad, sin duplicar FactoryTwin | ADR, mapa de componentes, contratos e interfaces |
| IV. Validación científica integral | Fuente autorizada, edición, sección, ecuación, hipótesis, unidades y validación independiente | Matriz de trazabilidad y fichas de validación |
| V. Integridad, persistencia y gestión de datos | Escrituras atómicas, versionado, auditoría, concurrencia y calidad medible | Diseño de persistencia, controles y pruebas |
| VI. Seguridad y resiliencia | Validación de entrada, límites de recursos, manejo de errores y exposición controlada | Análisis de riesgos, controles y pruebas de abuso |

## 5. Reglas de gobernanza

1. Cada etapa se rige por una única autorización del propietario que cubre implementación,
   validación, commit y push.
2. Todo cambio de código, dependencia, interfaz o persistencia debe estar comprendido en la
   autorización de la etapa; IA-01 no autoriza cambios funcionales.
3. Las fuentes protegidas no se incorporan sin acceso legítimo y permiso. No se citan
   capítulos ni ecuaciones no consultados.
4. Los diagnósticos deben ser focalizados, con causa demostrada y corrección mínima.
5. Se prohíben exploraciones masivas, pruebas redundantes, refactorizaciones no solicitadas
   y ampliaciones de alcance.
6. El commit y el push forman parte del cierre de cada etapa autorizada y se verifican contra
   `origin/main`.
7. Ante un bloqueo que exija ampliar el alcance, el trabajo se detiene y se reporta.

## 6. Mapa documental

- [Inventario de capacidades](inventario-capacidades.md)
- [Hallazgos verificados](hallazgos-verificados.md)
- [Criterios de aceptación](criterios-aceptacion.md)
- [Bloqueos y decisiones](bloqueos-decisiones.md)
- [Biblioteca científica](biblioteca-cientifica/README.md)
- [Catálogo de referencias](biblioteca-cientifica/catalogo-referencias.md)
- [Matriz de trazabilidad científica](biblioteca-cientifica/matriz-trazabilidad.md)

## 7. Estado de la entrega IA-01

Los documentos anteriores constituyen la entrega. El árbol de trabajo contiene únicamente
archivos bajo `docs/`; no se modificó código, dependencias, interfaz ni persistencia. El
cierre autorizado comprende commit y push a `origin/main`, con verificación de sincronización.
