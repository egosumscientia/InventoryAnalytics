"""Adaptador de laboratorio entre pandas y el núcleo puro.

La limpieza científica vive en `inventory_core`; este módulo solo convierte formatos y
conserva la interfaz existente para la aplicación web.
"""

from typing import List

import pandas as pd

import config
from inventory_core import (
    CONTRACT_VERSION,
    AnalysisParameters,
    CleanInventory,
    InventoryDataset,
    InventoryRecord,
    InventoryScope,
    clean_inventory,
    to_primitive,
)
from inventory_core.core import canonical_sku, normalize_category

_CLEAN_COLUMNS = [
    "codigo",
    "codigo_original",
    "nombre",
    "categoria",
    "categoria_normalizada",
    "ubicacion",
    "cantidad",
    "precio",
    "valor_total",
    "valor_determinable",
    "identidad_sku_valida",
    "duplicado_clave",
]

# Alias de compatibilidad con llamadas de IA-02.
normalizar_codigo = canonical_sku
normalizar_categoria = normalize_category


def _optional(value: object) -> object:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def _records_from_dataframe(df: pd.DataFrame) -> List[InventoryRecord]:
    records: List[InventoryRecord] = []
    for row in df.to_dict(orient="records"):
        codigo = _optional(row.get("codigo"))
        nombre = _optional(row.get("nombre"))
        categoria = _optional(row.get("categoria"))
        ubicacion = _optional(row.get("ubicacion"))
        records.append(
            InventoryRecord(
                codigo="" if codigo is None else str(codigo),
                nombre="" if nombre is None else str(nombre),
                categoria="" if categoria is None else str(categoria),
                ubicacion="" if ubicacion is None else str(ubicacion),
                cantidad=_optional(row.get("cantidad")),
                precio=_optional(row.get("precio")),
                valor_total=_optional(row.get("valor_total")),
            )
        )
    return records


def _parameters() -> AnalysisParameters:
    return AnalysisParameters(
        abc_a_threshold=config.ABC_A_THRESHOLD,
        abc_b_threshold=config.ABC_B_THRESHOLD,
        severity_high=config.SEVERIDAD_ALTA,
        severity_medium=config.SEVERIDAD_MEDIA,
    )


def _to_dataframe(clean: CleanInventory) -> pd.DataFrame:
    filas = [
        {
            "codigo": r.codigo,
            "codigo_original": r.codigo_original,
            "nombre": r.nombre,
            "categoria": r.categoria,
            "categoria_normalizada": r.categoria_normalizada,
            "ubicacion": r.ubicacion,
            "cantidad": r.cantidad,
            "precio": r.precio,
            "valor_total": r.valor_total,
            "valor_determinable": r.valor_determinable,
            "identidad_sku_valida": r.identidad_sku_valida,
            "duplicado_clave": r.duplicado_clave,
        }
        for r in clean.records
    ]
    frame = pd.DataFrame(filas, columns=_CLEAN_COLUMNS)
    frame.attrs["clean_inventory"] = clean
    frame.attrs["cleaning_report"] = to_primitive(clean.report)
    return frame


def data_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Limpieza de laboratorio; delega en el núcleo y mantiene el contrato de DataFrame."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("data_clean espera un pandas.DataFrame.")

    required_cols = {"codigo", "nombre", "categoria", "ubicacion", "cantidad", "precio"}
    missing = required_cols - set(df.columns)
    if missing:
        cols = ", ".join(sorted(missing))
        raise ValueError(f"Faltan columnas requeridas: {cols}.")

    dataset = InventoryDataset(
        contract_version=CONTRACT_VERSION,
        scope=InventoryScope(
            tenant_id=config.LAB_TENANT_ID,
            plant_id=config.LAB_PLANT_ID,
        ),
        records=tuple(_records_from_dataframe(df)),
    )
    clean = clean_inventory(dataset, _parameters())
    result = _to_dataframe(clean)
    report = clean.report

    print("\n=== REPORTE DE LIMPIEZA ===")
    print(f"Filas: {report.filas_entrada} entrada -> {report.filas_salida} salida")
    print(
        "Descartes: "
        f"{report.codigos_invalidos} código inválido, "
        f"{report.duplicados_exactos} duplicado exacto"
    )
    print(f"Filas con valor no determinable: {report.valor_no_determinable_registros}")
    print(f"Valor determinable: ${report.valor_total_recalculado:,.2f}")
    if clean.completeness.status.value != "complete":
        print(
            "Cobertura de registros analizables: "
            f"{clean.completeness.records_coverage_pct:.2f}%"
        )
    return result


__all__ = [
    "data_clean",
    "normalizar_categoria",
    "normalizar_codigo",
]
