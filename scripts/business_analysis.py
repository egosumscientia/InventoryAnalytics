"""Adaptador de laboratorio entre pandas y el núcleo puro.

Los algoritmos científicos viven en `inventory_core`. Este módulo conserva la interfaz
pública usada por la API y el dashboard, y traduce contratos tipados a diccionarios.
"""

import os
from typing import Dict, Optional

import pandas as pd

import config
from config import DATA_PATH
from inventory_core import (
    AnalysisParameters,
    CleanInventory,
    CoreError,
    CoreErrorCode,
    StockScope,
    classify_abc,
    generate_alerts,
    simulate_what_if,
    to_primitive,
)
from scripts import data_clean, data_load
from scripts.data_load import SUPPORTED_EXTENSIONS

DEFAULT_BASE_NAME = os.getenv("INVENTORY_BASE_NAME", "inventario")


def load_clean_inventory(base_name: str = DEFAULT_BASE_NAME) -> pd.DataFrame:
    """Carga y limpia el inventario del adaptador de laboratorio."""
    base_path = DATA_PATH / base_name
    if base_path.suffix.lower() in SUPPORTED_EXTENSIONS:
        actual_path = base_path
    else:
        actual_path = data_load.find_actual_file_path(str(base_path))
    df_raw = data_load.load_data(actual_path)
    return data_clean.data_clean(df_raw)


def _parameters(
    a_threshold: Optional[float] = None, b_threshold: Optional[float] = None
) -> AnalysisParameters:
    return AnalysisParameters(
        abc_a_threshold=config.ABC_A_THRESHOLD
        if a_threshold is None
        else float(a_threshold),
        abc_b_threshold=config.ABC_B_THRESHOLD
        if b_threshold is None
        else float(b_threshold),
        severity_high=config.SEVERIDAD_ALTA,
        severity_medium=config.SEVERIDAD_MEDIA,
    )


def _clean_from_df(df: pd.DataFrame) -> CleanInventory:
    clean = df.attrs.get("clean_inventory")
    if isinstance(clean, CleanInventory):
        return clean
    limpiado = data_clean.data_clean(df)
    return limpiado.attrs["clean_inventory"]


def _no_determinable_dicts(result) -> list:
    return [
        {
            "tipo": motivo.code,
            "motivo": motivo.message,
            "requeridos": list(motivo.required_inputs),
        }
        for motivo in result.non_determinable
    ]


def abc_classification(
    df: pd.DataFrame,
    a_threshold: Optional[float] = None,
    b_threshold: Optional[float] = None,
) -> Dict[str, object]:
    clean = _clean_from_df(df)
    result = classify_abc(clean, _parameters(a_threshold, b_threshold))
    detalle = [
        {
            "codigo": item.codigo,
            "nombre": item.nombre,
            "categoria": item.categoria,
            "cantidad": item.cantidad,
            "precio": item.precio,
            "valor_total": item.valor_total,
            "participacion": item.participacion,
            "participacion_acum": item.participacion_acum,
            "clase_abc": item.clase_abc,
            "ubicaciones": list(item.ubicaciones),
            "n_registros": item.n_registros,
        }
        for item in result.items
    ]

    excluidos = [
        r
        for r in clean.records
        if not (r.identidad_sku_valida and r.valor_determinable)
    ]
    return {
        "detalle": detalle,
        "capital_a_pct": result.capital_a_pct,
        "total_valor": result.total_valor,
        "total_valor_determinable": result.total_valor_determinable,
        "cobertura_valor_pct": result.completeness.value_coverage_pct,
        "umbrales": {"a": result.thresholds.a, "b": result.thresholds.b},
        "skus": len(result.items),
        "registros_excluidos": result.completeness.excluded_records,
        "skus_excluidos": len({r.codigo for r in excluidos}),
        "valor_excluido": round(
            sum(
                r.valor_total
                for r in excluidos
                if r.valor_total is not None
            ),
            2,
        ),
        "determinable": result.status.value != "not_determinable",
        "motivo": None
        if result.status.value != "not_determinable"
        else "; ".join(m.message for m in result.non_determinable) or None,
        "status": result.status.value,
        "completeness": to_primitive(result.completeness),
        "contract_version": result.contract_version,
        "scope": to_primitive(result.scope),
    }


def _coerce_stock_scope(value) -> StockScope:
    if isinstance(value, StockScope):
        return value
    try:
        return StockScope(str(value))
    except ValueError as exc:
        raise CoreError(
            CoreErrorCode.INVALID_PARAMETERS,
            f"Ámbito de stock no soportado: {value!r}.",
        ) from exc


def generar_alertas(
    df: pd.DataFrame,
    top_n: Optional[int] = None,
    stock_scope=StockScope.SKU,
) -> Dict[str, object]:
    clean = _clean_from_df(df)
    result = generate_alerts(
        clean,
        stock_scope=_coerce_stock_scope(stock_scope),
        top_n=top_n,
        parameters=_parameters(),
    )
    alertas = [
        {
            "tipo": alerta.tipo,
            "ambito": alerta.ambito.value,
            "ubicacion": alerta.ubicacion,
            "codigo": alerta.codigo,
            "nombre": alerta.nombre,
            "categoria": alerta.categoria,
            "cantidad": alerta.cantidad,
            "precio": alerta.precio,
            "valor_total": alerta.valor_total,
            "impacto_relativo": alerta.impacto_relativo,
            "severidad": alerta.severidad,
            "detalle": alerta.detalle,
            "prioridad_valor": alerta.prioridad_valor,
            "recomendacion": alerta.recomendacion,
        }
        for alerta in result.alerts
    ]
    return {
        "alertas": alertas,
        "no_determinable": _no_determinable_dicts(result),
        "umbrales": {
            "severidad_alta": result.severity_high,
            "severidad_media": result.severity_medium,
            "total_valor": result.total_valor,
        },
        "total_valor": result.total_valor,
        "status": result.status.value,
        "completeness": to_primitive(result.completeness),
        "stock_scope": result.stock_scope.value,
        "contract_version": result.contract_version,
        "scope": to_primitive(result.scope),
    }


def simular_what_if(
    df: pd.DataFrame,
    categoria: str,
    porcentaje_reduccion: float,
    top_n: Optional[int] = None,
    tasa_recuperacion: Optional[float] = None,
) -> Dict[str, object]:
    clean = _clean_from_df(df)
    result = simulate_what_if(
        clean,
        categoria,
        porcentaje_reduccion,
        top_n=top_n,
        tasa_recuperacion=tasa_recuperacion,
        parameters=_parameters(),
    )
    detalle = [
        {
            "codigo": item.codigo,
            "nombre": item.nombre,
            "categoria": item.categoria,
            "cantidad": item.cantidad,
            "precio": item.precio,
            "valor_total": item.valor_total,
        }
        for item in result.items
    ]
    mensaje = None
    if result.status.value == "not_determinable":
        mensaje = (
            "Categoría no encontrada o sin valor determinable."
            if any(m.code == "CATEGORY_NOT_FOUND" for m in result.non_determinable)
            else "Sin valor determinable para la categoría."
        )
    return {
        "categoria": result.categoria,
        "porcentaje_reduccion": result.porcentaje_reduccion,
        "top_n": result.top_n,
        "reduccion_valor_existencias": result.reduccion_valor_existencias,
        "capital_recuperable_efectivo": result.capital_recuperable_efectivo,
        "capital_recuperable_determinable": result.capital_recuperable_determinable,
        "motivo_capital": result.motivo_capital,
        "valor_actual_categoria": result.valor_actual_categoria,
        "valor_estimado_post": result.valor_estimado_post,
        "detalle": detalle,
        "supuestos": result.supuestos,
        "mensaje": mensaje,
        "status": result.status.value,
        "completeness": to_primitive(result.completeness),
        "no_determinable": _no_determinable_dicts(result),
        "contract_version": result.contract_version,
        "scope": to_primitive(result.scope),
    }
