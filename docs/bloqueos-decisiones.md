# Bloqueos y decisiones del propietario

IA-01 se completó dentro del alcance documental. Se eliminaron los bloqueos exclusivamente
administrativos, absorbidos por la autorización única por etapa. Subsisten los bloqueos
técnicos, científicos, legales y de seguridad demostrados.

## 1. Bloqueos

| ID | Bloqueo | Impacto | Etapa afectada | Acción requerida |
|---|---|---|---|---|
| B-01 | IA-REF-001, IA-REF-002 e IA-REF-003 no están autorizadas ni se acreditó acceso legítimo; IA-REF-004, IA-REF-005 e IA-REF-006 fueron autorizadas y verificadas el 2026-12-09 | Las referencias comerciales siguen sin poder citarse; la validación completa de umbrales ABC, reposición, nivel de servicio y valoración permanece bloqueada | IA-02 | Adquirir ejemplares legítimos (D-01) |
| B-02 | No hay definición de demanda, ventas, costo de ventas ni periodo de rotación | Rotación y capital muerto no pueden validarse | IA-02 | Definir fuente y semántica (D-02) |
| B-03 | No hay política de nivel de servicio, lead time ni definición de quiebre | La alerta de quiebre no tiene interpretación operativa | IA-02 | Definir política (D-03) |
| B-04 | No hay definición de capital inmovilizado, obsolescencia ni antigüedad | La alerta de capital muerto es solo heurística | IA-02 | Definir criterio (D-04) |
| B-05 | No hay política para faltantes, negativos, moneda e impuestos | La limpieza y el what-if no pueden validarse económicamente | IA-02 | Definir política (D-05) |
| B-06 | No hay identidad canónica de SKU ni taxonomía de categorías | ABC y agrupaciones pueden mezclar o dividir ítems | IA-02 | Definir identidad y taxonomía (D-06) |
| B-07 | No hay acceso ni contrato de interfaz con FactoryTwin | No puede demostrarse la no duplicación ni la transferencia | IA-03, IA-04 | Designar responsable y contrato (D-07) |
| B-09 | No se definió dónde vivirán pruebas, persistencia y observabilidad | Riesgo de duplicar infraestructura de FactoryTwin | IA-02 a IA-04 | Decidir propietario de infraestructura (D-09) |
| B-11 | No se identificó el dataset que produjo `reports/latest_summary.json` | No hay línea base reproducible | IA-02 | Aportar dataset y procedencia (D-11) |

Los identificadores B-08, B-10 y B-12 se retiraron por ser exclusivamente administrativos;
la autorización única de cada etapa cubre la implementación, validación, commit y push, y el
alcance de IA-05 se fija al autorizar esa etapa.

## 2. Decisiones solicitadas

| ID | Decisión | Opciones | Recomendación documental | Estado |
|---|---|---|---|---|
| D-01 | Autorización de referencias | (a) autorizar las cinco con acceso legítimo; (b) autorizar solo las abiertas; (c) sustituir referencias | Autorizadas IA-REF-004/005/006 (2026-12-09); solicitar adquisición de IA-REF-001 y IA-REF-002 | Parcial |
| D-02 | Fuente de demanda/rotación | (a) ventas históricas; (b) salidas de almacén; (c) ninguna, declarar no determinado | (a) con periodo y unidades explícitos | Pendiente |
| D-03 | Política de quiebre | (a) nivel de servicio objetivo; (b) punto de reorden con lead time; (c) solo alerta descriptiva | (a) o (b) antes de llamar "riesgo" a la alerta | Pendiente |
| D-04 | Capital inmovilizado | (a) días sin movimiento; (b) cobertura excesiva; (c) obsolescencia declarada | (a) con umbral autorizado | Pendiente |
| D-05 | Datos faltantes y economía | (a) descartar con reporte; (b) imputar con regla; (c) marcar no determinado; moneda e impuestos | (c) para cantidad; (a) para precio inválido | Pendiente |
| D-06 | Identidad de SKU y categorías | (a) código canónico único; (b) código + ubicación; (c) lote | (a) para ABC; (b) para stock físico | Pendiente |
| D-07 | Frontera con FactoryTwin | (a) núcleo como servicio; (b) biblioteca embebida; (c) ETL previo | Depende de la arquitectura de FactoryTwin | Pendiente |
| D-09 | Infraestructura de pruebas/persistencia | (a) reutilizar FactoryTwin; (b) infraestructura local temporal | (a) para evitar duplicación | Pendiente |
| D-11 | Dataset de validación | (a) aportar dataset real anonimizado; (b) usar generador sintético; (c) ambos | (c), con el real como referencia | Pendiente |

D-08, D-10 y D-12 se retiraron por ser decisiones exclusivamente administrativas: la
autorización única de etapa comprende correcciones, commit y push, y el alcance de IA-05 se
fija al autorizar esa etapa.

## 3. Condiciones de parada

- Si una decisión exige ampliar el alcance documental, el trabajo se detiene y se reporta.
- Si se autoriza una fuente, se registra la autorización y se consulta únicamente la sección
  pertinente; no se incorpora el documento completo.
- Si la autorización de etapa incluye corregir código, cada corrección requiere hallazgo,
  causa y prueba de regresión.
- El commit y el push forman parte de la autorización única de la etapa; no requieren una
  decisión separada.

## 4. Estado

D-01 está parcialmente resuelta: IA-REF-004, IA-REF-005 e IA-REF-006 fueron autorizadas y
verificadas el 2026-12-09. D-02 a D-07, D-09 y D-11 permanecen pendientes. IA-01 fue
autorizada el 2026-12-09 y se cierra con commit y push a `origin/main`.
