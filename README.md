# InventoryAnalytics

FastAPI web UI to clean and analyze inventory files (CSV/XLSX/ODS), generate KPIs/charts, and expose actionable analytics.

## Features
- Upload, clean, and normalize inventory data (codigo, nombre, categoria, ubicacion, cantidad, precio, valor_total).
- Charts auto-generated: stock distribution and value by category (saved to `reports/`).
- ABC classification aggregated by SKU (canonical code), with configurable thresholds and deterministic boundary rules.
- Factual alerts for zero stock (`AGOTADO`), sorted by economic impact. Risk of stockout, overstock, rotation and immobilized capital are declared not determinable when their required data is absent; they are not estimated.
- What-if simulator: theoretical reduction of inventory value per category, separated from effective capital recovery (which requires an explicit recovery rate); optional top N.
- Dashboard UI shows KPIs, charts, ABC, alert list (filter/pagination), what-if form with instant preview, and KPI de valor agotado.
- Upload validation: admite solo `.csv`, `.xlsx`, `.ods`, limita tamaño durante la lectura (20 MB por defecto), valida y reemplaza el dataset de forma atómica; un archivo inválido no borra el anterior.
- Esquema requerido para procesar: `codigo, nombre, categoria, ubicacion, cantidad, precio`. Si falta alguna columna o el archivo está vacío, responde 400 con mensaje claro.

## Núcleo desacoplado (`inventory_core`)

La lógica científica es una biblioteca pura, sin FastAPI, archivos, entorno, persistencia ni
gráficos. Los adaptadores (`server.py`, `scripts/`) solo traducen formatos.

```python
from inventory_core import (
    CONTRACT_VERSION, InventoryDataset, InventoryRecord, InventoryScope,
    clean_inventory, classify_abc,
)

scope = InventoryScope(tenant_id="tenant", plant_id="plant", location_ids=("L1",))
dataset = InventoryDataset(
    contract_version=CONTRACT_VERSION,
    scope=scope,
    records=(InventoryRecord("SKU-1", "Widget", "Cat A", "L1", 10, 2.0),),
)
result = classify_abc(clean_inventory(dataset))
```

Contratos v1.0.0: `InventoryScope`, `InventoryDataset`, `AnalysisParameters`,
`AnalysisStatus` (`complete`/`partial`/`not_determinable`), `Completeness` y errores
`CoreError` tipados. En `InventoryScope`, `location_ids=None` significa todas las ubicaciones
autorizadas, `()` ninguna y una colección no vacía solo esas ubicaciones. Todo resultado
incluye `status` y `completeness`; una agregación con registros excluidos nunca se presenta
como completa. FactoryTwin aporta `tenant_id`, `plant_id`, propiedad de datos, seguridad,
persistencia y F15; el núcleo no los duplica.

## Configurable paths
- Datos: `INVENTORY_DATA_PATH` (default `data/`).
- Reportes/graficos: `INVENTORY_REPORTS_PATH` (default `reports/`).
- Nombre base del archivo: `INVENTORY_BASE_NAME` (default `inventario`). Puede incluir extensión (`inventario.csv`, `.xlsx`, `.ods`) o solo el nombre base; si no trae extensión, se buscará en ese orden.
- Umbrales: `ABC_A_THRESHOLD` (0,80), `ABC_B_THRESHOLD` (0,95), `SEVERIDAD_ALTA` (0,05), `SEVERIDAD_MEDIA` (0,02), `STOCK_BAJO_UMBRAL` (10), `STOCK_ALTO_UMBRAL` (100), `MAX_UPLOAD_SIZE_BYTES`, `TOP_CATEGORIAS_GRAFICO` (8).

## How to run (dev)
1) Install deps: `pip install -r requirements.txt`
2) Start server: `uvicorn server:app --reload`
3) Open UI: http://localhost:8000/
   - Dashboard (KPIs, charts, ABC, valor agotado, alertas, what-if)
   - Upload page: `/upload`

## API (JSON)
- `GET /analysis/abc?a_threshold=&b_threshold=` -> ABC por SKU + `% capital` en clase A, cobertura y exclusiones.
- `GET /analysis/alerts?top=&ambito=sku|sku_location` -> alertas factuales, ámbito de consolidación y lista `no_determinable`; sin `top` devuelve todas. `sku` consolida ubicaciones; `sku_location` evalúa cada una.
- `GET /analysis/what-if?categoria=...&porcentaje_reduccion=...&top_n=&tasa_recuperacion=` -> reducción teórica del valor y, si se aporta tasa, capital recuperable efectivo (no persiste cambios). `porcentaje_reduccion` siempre es porcentaje: `0,5` = 0,5 %.

## Outputs generated
- Charts: `reports/valor_categoria_real.png`, `reports/stock_analizado_confiable.png`
- Latest KPIs/summary: `reports/latest_summary.json`
- Latest run charts list: `reports/latest_run.txt`

## Notes
- What-if preview en el dashboard usa datos cargados (no modifica archivos ni requiere endpoint nuevo).
- Valor agotado (%) = suma del valor de alertas `AGOTADO` únicas / valor total * 100, calculado en el front.
- No se estiman riesgo de quiebre, sobre-stock, rotación ni capital inmovilizado sin demanda, lead time, nivel de servicio, costo de posesión, ventas e inventario promedio, o antigüedad, según corresponda. La API declara esos resultados en `no_determinable`.
- Pruebas: `python -m unittest discover -s tests -v` (53 pruebas).
- Si `status` es `partial` o `not_determinable`, la API y el dashboard muestran la cobertura y
  los motivos; no se debe interpretar como un agregado completo.
