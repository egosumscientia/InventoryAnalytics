# Arquitectura del núcleo analítico — IA-03

**Línea base:** `953b3d68e0b6432630ca6526de97506ba4ee36f0`.
**Estado:** núcleo desacoplado y validado; integración en FactoryTwin no ejecutada.
**Contrato:** `inventory_core.contracts.CONTRACT_VERSION = "1.0.0"`.

## 1. Mapa de componentes

| Componente | Responsabilidad | Dependencias permitidas |
|---|---|---|
| `inventory_core/contracts.py` | Contratos tipados y versionados: ámbito, registros, parámetros, resultados, errores, completitud y valores no determinables | Biblioteca estándar |
| `inventory_core/core.py` | Funciones puras: limpieza, ABC, estado de existencias, alertas y what-if | Biblioteca estándar y `contracts` |
| `scripts/data_clean.py` | Adaptador de laboratorio DataFrame → núcleo → DataFrame | pandas, `config`, núcleo |
| `scripts/business_analysis.py` | Adaptador de laboratorio núcleo → diccionarios de la API | pandas, `config`, núcleo |
| `server.py` | Adaptador HTTP FastAPI y carga de archivos | FastAPI, adaptadores |
| `scripts/data_analysis.py` | Presentación: impresión y gráficos | matplotlib, pandas |
| `scripts/persistence.py` | Persistencia atómica de archivos | sistema de archivos |
| `config.py` | Configuración del laboratorio (rutas, umbrales, identidad `lab`) | entorno, etiquetas de `contracts` |

El núcleo no importa FastAPI, Starlette, matplotlib, pandas, `config`, `scripts`, `pathlib` ni
lee variables de entorno; solo usa la biblioteca estándar. La prueba `test_core_has_no_infrastructure_imports` lo verifica.

## 2. Contratos

- `InventoryScope(tenant_id, plant_id, location_ids)`: ámbito industrial explícito; el
  núcleo no lo infiere. `None` = todas las ubicaciones previamente autorizadas; `()` =
  ninguna; colección no vacía = exclusivamente esas ubicaciones. Los identificadores no
  string o vacíos se rechazan con `INVALID_SCOPE`; los duplicados se eliminan preservando
  el orden.
- `InventoryDataset(contract_version, scope, records)`: entrada inmutable; una versión
  distinta produce `CoreErrorCode.INVALID_CONTRACT_VERSION`.
- `InventoryRecord`: código, nombre, categoría, ubicación, cantidad, precio y valor
  declarado opcional. El valor declarado solo se usa para conciliación; nunca para calcular.
- `AnalysisParameters`: umbrales ABC y de severidad; no hay constantes ocultas ni entorno.
- `AnalysisStatus`: `complete`, `partial`, `not_determinable`.
- `Completeness`: cobertura de registros y valor, excluidos y motivos tipados.
- `CoreError`: códigos `INVALID_SCOPE`, `INVALID_PARAMETERS`, `INVALID_CONTRACT_VERSION`,
  `INVALID_PERCENTAGE`, `INVALID_RECOVERY_RATE`, `EMPTY_DATASET`.
- Resultados: `ABCResult`, `StockResult`, `AlertResult`, `WhatIfResult`; todos incluyen
  `contract_version`, `scope`, `status`, `completeness` y `non_determinable`.
- Unidades: cantidades en unidades, precios/valores en moneda, porcentajes en 0–100.

## 3. Correcciones residuales de IA-03

1. **Identificación SKU:** se acepta cualquier código no vacío. Solo se normaliza Unicode,
   extremos y se colapsan espacios internos; se preservan mayúsculas, minúsculas, espacios
   simples y puntuación. No se fusionan prefijos, longitudes ni variantes de formato. Dos
   registros con el mismo código y nombres distintos se marcan como identidad conflictiva y
   se excluyen de agregaciones.
2. **Agregaciones parciales:** toda exclusión por código inválido, identidad conflictiva,
   cantidad/precio no determinable o fuera de ámbito produce `status=partial` y cobertura
   explícita. La API y el dashboard muestran la advertencia; nunca se presenta como completo.
3. **Agotamiento:** se calcula sobre existencias consolidadas con ámbito explícito.
   `StockScope.SKU` suma todas las ubicaciones del ámbito; `StockScope.SKU_LOCATION` evalúa
   cada código-ubicación. Una cantidad faltante o negativa hace el estado no determinable; no
   se emite riesgo de quiebre sin demanda, lead time y nivel de servicio. Un ámbito `()` no
   se convierte en "todas las ubicaciones": excluye todos los registros y produce
   `not_determinable`; la prueba `test_empty_scope_does_not_broaden_to_all_locations` lo
   verifica.

## 4. Frontera con FactoryTwin

| Capacidad | Núcleo | FactoryTwin |
|---|---|---|
| Limpieza, ABC, estado de existencias, alertas, what-if | Implementa | Consume resultados |
| `tenant_id`, `plant_id`, ubicaciones | Recibe y preserva en el contrato | Aporta identidad y ámbito |
| Propiedad y acceso a datos | No accede | Propietario |
| Persistencia, historial, auditoría, concurrencia | No implementa | Propietario |
| Autenticación/autorización | No implementa | Propietario |
| Optimización F15 | No implementa ni duplica | Propietario |
| Interfaz web | No implementa | Propietario |

La integración prevista es una biblioteca embebida: FactoryTwin construye `InventoryDataset`
con sus registros ya acotados, invoca las funciones puras y persiste los resultados. No se
modificó ni se importó código de FactoryTwin.

## 5. Decisiones (ADR)

- **ADR-IA03-01:** núcleo puro + adaptadores. La lógica científica no conoce transporte,
  archivos, entorno, persistencia ni presentación.
- **ADR-IA03-02:** contratos de dataclasses inmutables y versionados. Un cambio incompatible
  incrementa la versión mayor; los adaptadores traducen.
- **ADR-IA03-03:** ámbito explícito y no duplicación. El núcleo recibe `tenant_id`,
  `plant_id` y ubicaciones; FactoryTwin conserva propiedad, seguridad, persistencia y F15.

## 6. Validación y límites

- 53 pruebas aprobadas: independencia, contratos, errores tipados, equivalencia adaptador →
  núcleo, residuos y rendimiento.
- Rendimiento medido: 20 000 filas en ≈0,2–0,3 s de cómputo, pico ≈17–22 MB.
- Limitaciones: no hay contrato ni acceso aprobado de FactoryTwin (D-07/B-07); no hay dataset
  real; autenticación, historial y concurrencia multiproceso pertenecen a FactoryTwin/IA-04.
  No se añadieron modelos científicos nuevos ni se modificó la biblioteca; M-14 es un hecho
  de existencia cero, no un modelo de riesgo.
- Reversión: el adaptador HTTP puede retirarse sin tocar el núcleo; la integración no requiere
  migración de datos porque el núcleo no persiste.
