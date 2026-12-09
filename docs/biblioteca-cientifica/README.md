# Biblioteca científica — InventoryAnalytics

## Propósito

Concentrar las referencias que sustentarán la validación científica del núcleo analítico y
registrar, sin ambigüedad, qué está autorizado, qué se ha consultado y qué falta por verificar.

## Reglas de incorporación

1. Ninguna referencia se considera incorporada hasta que el propietario acredite acceso
   legítimo y autorice su uso.
2. No se copian capítulos, tablas ni ecuaciones protegidas en la documentación. Las copias
   locales de documentos solo se admiten cuando la licencia lo permite y se excluyen de Git
   cuando no autorizan redistribución comercial.
3. No se citan capítulos, secciones ni ecuaciones no consultados. La matriz usa
   "No consultado" mientras no exista autorización.
4. Toda cita deberá indicar edición, año, editorial, ubicación exacta y, cuando corresponda,
   la licencia aplicable.
5. Las fuentes abiertas se citan con su licencia verificada; las fuentes comerciales requieren
   ejemplar legítimo del propietario.
6. La validación científica se declara independiente solo si se contrasta con un conjunto de
   datos, un cálculo o una implementación distintos de los usados para desarrollar la regla.

## Estado

| Documento | Contenido |
|---|---|
| [Catálogo de referencias](catalogo-referencias.md) | IA-REF-001 a IA-REF-006, metadatos, licencias, documentos locales, SHA-256 y cobertura IA-02 |
| [Matriz de trazabilidad](matriz-trazabilidad.md) | Capacidad → fuente → ubicación → hipótesis → unidades → validación |

**Estado global (2026-12-09):** seis referencias catalogadas. IA-REF-004, IA-REF-005 e
IA-REF-006 están verificadas y autorizadas; IA-REF-001, IA-REF-002 e IA-REF-003 siguen
pendientes de adquisición. Hay 11 documentos locales (8 PDF de MIT OCW y 3 secciones HTML de
OpenStax) en `documentos/`, excluidos de Git por licencia no comercial. IA-REF-004 solo está
disponible en línea, sin copia local. La matriz fue actualizada por IA-02 con dictámenes y
evidencia; OpenStax quedó excluida de IA-02 por su restricción de ingestión en IA.
