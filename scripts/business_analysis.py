import os
from typing import Dict, List, Optional

import pandas as pd

import config
from config import DATA_PATH
from scripts import data_clean, data_load
from scripts.data_load import SUPPORTED_EXTENSIONS

# Base file name can be overridden to point endpoints to a specific dataset
DEFAULT_BASE_NAME = os.getenv("INVENTORY_BASE_NAME", "inventario")


def load_clean_inventory(base_name: str = DEFAULT_BASE_NAME) -> pd.DataFrame:
    """
    Load and clean the inventory using existing loaders to avoid duplicating logic.
    """
    base_path = DATA_PATH / base_name

    if base_path.suffix.lower() in SUPPORTED_EXTENSIONS:
        actual_path = base_path
    else:
        actual_path = data_load.find_actual_file_path(str(base_path))

    df_raw = data_load.load_data(actual_path)
    return data_clean.data_clean(df_raw)


def _safe_float(value: object) -> Optional[float]:
    if value is None or pd.isna(value):
        return None
    return float(value)


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza tipos y recalcula valor_total; nunca confía en el valor declarado."""
    work = df.copy()
    for col in ("cantidad", "precio"):
        if col not in work.columns:
            raise ValueError(f"Falta la columna requerida: {col}.")
        work[col] = pd.to_numeric(work[col], errors="coerce")

    if "categoria_normalizada" not in work.columns:
        categorias = work["categoria"].map(data_clean.normalizar_categoria)
        work["categoria"] = [item[0] for item in categorias]
        work["categoria_normalizada"] = [item[1] for item in categorias]
    else:
        work["categoria_normalizada"] = work["categoria_normalizada"].fillna("")

    etiquetas = (
        work.drop_duplicates("categoria_normalizada")
        .set_index("categoria_normalizada")["categoria"]
    )
    work["categoria"] = work["categoria_normalizada"].map(etiquetas)

    if "identidad_sku_valida" not in work.columns:
        work["identidad_sku_valida"] = True

    work["valor_determinable"] = (
        work["cantidad"].notna()
        & work["precio"].notna()
        & (work["cantidad"] >= 0)
        & (work["precio"] > 0)
    )
    work["valor_total"] = (work["cantidad"] * work["precio"]).where(
        work["valor_determinable"]
    )
    work["valor_total"] = pd.to_numeric(work["valor_total"], errors="coerce").round(2)
    return work


def _agregar_por_sku(work: pd.DataFrame) -> pd.DataFrame:
    """Agrega registros por código canónico, excluyendo identidad o valor no determinables."""
    validos = work[work["valor_determinable"] & work["identidad_sku_valida"]].copy()
    if validos.empty:
        return pd.DataFrame(
            columns=[
                "codigo",
                "nombre",
                "categoria",
                "cantidad",
                "precio",
                "valor_total",
                "n_registros",
                "ubicaciones",
            ]
        )

    agrupado = (
        validos.groupby("codigo", as_index=False)
        .agg(
            nombre=("nombre", "first"),
            categoria=("categoria", "first"),
            cantidad=("cantidad", "sum"),
            valor_total=("valor_total", "sum"),
            n_registros=("codigo", "size"),
            ubicaciones=("ubicacion", lambda s: sorted(set(str(x) for x in s))),
        )
    )

    precio_promedio = validos.groupby("codigo")["precio"].mean()
    agrupado["precio"] = (
        (agrupado["valor_total"] / agrupado["cantidad"]).where(agrupado["cantidad"] > 0)
    )
    agrupado["precio"] = agrupado["precio"].fillna(
        agrupado["codigo"].map(precio_promedio)
    )
    agrupado["precio"] = agrupado["precio"].round(2)
    agrupado["valor_total"] = agrupado["valor_total"].round(2)
    agrupado["cantidad"] = agrupado["cantidad"].round(2)
    return agrupado


def abc_classification(
    df: pd.DataFrame,
    a_threshold: Optional[float] = None,
    b_threshold: Optional[float] = None,
) -> Dict[str, object]:
    """
    Clasificación ABC por valor, agregada por SKU.

    Convención determinista: un ítem pertenece a A si la participación acumulada *previa*
    es menor que el umbral A; por tanto, el ítem que hace cruzar el 80 % queda incluido en A
    y un único ítem con el 90 % del valor es A. La misma regla se aplica a B.
    """
    a = config.ABC_A_THRESHOLD if a_threshold is None else float(a_threshold)
    b = config.ABC_B_THRESHOLD if b_threshold is None else float(b_threshold)
    if not (0.0 < a < b <= 1.0):
        raise ValueError("Los umbrales ABC deben cumplir 0 < A < B <= 1.")

    work = _prepare(df)
    valor_total_determinable = float(
        work.loc[work["valor_determinable"], "valor_total"].sum()
    )
    excluidos = work[~(work["valor_determinable"] & work["identidad_sku_valida"])]
    valor_excluido = float(excluidos["valor_total"].sum())
    skus_excluidos = int(excluidos["codigo"].nunique()) if not excluidos.empty else 0

    agrupado = _agregar_por_sku(work)
    if agrupado.empty:
        return {
            "detalle": [],
            "capital_a_pct": 0.0,
            "total_valor": 0.0,
            "total_valor_determinable": round(valor_total_determinable, 2),
            "cobertura_valor_pct": 0.0,
            "umbrales": {"a": a, "b": b},
            "skus": 0,
            "registros_excluidos": int(len(excluidos)),
            "skus_excluidos": skus_excluidos,
            "valor_excluido": round(valor_excluido, 2),
            "determinable": False,
            "motivo": "No hay SKU con valor determinable para clasificar.",
        }

    agrupado = agrupado.sort_values(
        ["valor_total", "codigo"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    total = float(agrupado["valor_total"].sum())
    if total <= 0:
        return {
            "detalle": [],
            "capital_a_pct": 0.0,
            "total_valor": 0.0,
            "total_valor_determinable": round(valor_total_determinable, 2),
            "cobertura_valor_pct": 0.0,
            "umbrales": {"a": a, "b": b},
            "skus": int(len(agrupado)),
            "registros_excluidos": int(len(excluidos)),
            "skus_excluidos": skus_excluidos,
            "valor_excluido": round(valor_excluido, 2),
            "determinable": False,
            "motivo": "El valor total clasificable es cero.",
        }

    agrupado["participacion"] = agrupado["valor_total"] / total
    agrupado["participacion_acum"] = agrupado["participacion"].cumsum()
    agrupado["participacion_previa"] = (
        agrupado["participacion_acum"] - agrupado["participacion"]
    )

    def _asignar_clase(previa: float) -> str:
        if previa < a:
            return "A"
        if previa < b:
            return "B"
        return "C"

    agrupado["clase_abc"] = agrupado["participacion_previa"].apply(_asignar_clase)
    capital_a_pct = (
        agrupado.loc[agrupado["clase_abc"] == "A", "valor_total"].sum() / total
    )

    detalle: List[Dict[str, object]] = []
    for row in agrupado.itertuples(index=False):
        detalle.append(
            {
                "codigo": row.codigo,
                "nombre": row.nombre,
                "categoria": row.categoria,
                "cantidad": _safe_float(row.cantidad),
                "precio": _safe_float(row.precio),
                "valor_total": _safe_float(row.valor_total),
                "participacion": _safe_float(row.participacion),
                "participacion_acum": _safe_float(row.participacion_acum),
                "clase_abc": row.clase_abc,
                "ubicaciones": list(row.ubicaciones),
                "n_registros": int(row.n_registros),
            }
        )

    return {
        "detalle": detalle,
        "capital_a_pct": round(float(capital_a_pct) * 100, 2),
        "total_valor": round(total, 2),
        "total_valor_determinable": round(valor_total_determinable, 2),
        "cobertura_valor_pct": round((total / valor_total_determinable) * 100, 2)
        if valor_total_determinable > 0
        else 0.0,
        "umbrales": {"a": a, "b": b},
        "skus": int(len(agrupado)),
        "registros_excluidos": int(len(excluidos)),
        "skus_excluidos": skus_excluidos,
        "valor_excluido": round(valor_excluido, 2),
        "determinable": True,
        "motivo": None,
    }


def generar_alertas(df: pd.DataFrame, top_n: Optional[int] = None) -> Dict[str, object]:
    """
    Alertas factuales. No estima riesgo de quiebre, sobre-stock, rotación ni capital
    inmovilizado cuando faltan los datos científicos necesarios; en ese caso lo declara.
    """
    work = _prepare(df)
    total_valor = float(work.loc[work["valor_determinable"], "valor_total"].sum())
    alertas: List[Dict[str, object]] = []

    def _base_alert(row: pd.Series) -> Dict[str, object]:
        valor = _safe_float(row["valor_total"])
        impacto = None
        if valor is not None and total_valor > 0:
            impacto = valor / total_valor
        if impacto is None:
            severidad = "No determinable"
        elif impacto >= config.SEVERIDAD_ALTA:
            severidad = "Alta"
        elif impacto >= config.SEVERIDAD_MEDIA:
            severidad = "Media"
        else:
            severidad = "Baja"

        return {
            "codigo": row.get("codigo"),
            "nombre": row.get("nombre"),
            "categoria": row.get("categoria"),
            "cantidad": _safe_float(row.get("cantidad")),
            "precio": _safe_float(row.get("precio")),
            "valor_total": valor,
            "impacto_relativo": impacto,
            "severidad": severidad,
            "tipo": "AGOTADO",
            "detalle": "Cantidad registrada igual a 0 (agotado factual).",
            "prioridad_valor": valor if valor is not None else 0.0,
            "recomendacion": (
                "Verificar reposición. No se estima riesgo de quiebre sin demanda, "
                "lead time y nivel de servicio."
            ),
        }

    con_cantidad = work[work["cantidad"].notna() & (work["cantidad"] >= 0)]
    for _, row in con_cantidad.iterrows():
        if float(row["cantidad"]) == 0.0:
            alertas.append(_base_alert(row))

    alertas = sorted(
        alertas,
        key=lambda x: (x["prioridad_valor"], str(x["codigo"])),
        reverse=True,
    )
    if top_n is not None and top_n > 0:
        alertas = alertas[: int(top_n)]

    no_determinable = [
        {
            "tipo": "RIESGO_QUIEBRE",
            "motivo": "Requiere demanda, lead time y nivel de servicio; no están en el esquema.",
        },
        {
            "tipo": "SOBRE_STOCK",
            "motivo": "Requiere cobertura en días y costo de posesión; no están en el esquema.",
        },
        {
            "tipo": "ROTACION",
            "motivo": "Requiere ventas del periodo e inventario promedio explícitos; no se infiere.",
        },
        {
            "tipo": "CAPITAL_INMOVILIZADO",
            "motivo": "Requiere antigüedad o días sin movimiento; no están en el esquema.",
        },
    ]

    return {
        "alertas": alertas,
        "no_determinable": no_determinable,
        "umbrales": {
            "severidad_alta": config.SEVERIDAD_ALTA,
            "severidad_media": config.SEVERIDAD_MEDIA,
            "total_valor": round(total_valor, 2),
        },
        "total_valor": round(total_valor, 2),
    }


def simular_what_if(
    df: pd.DataFrame,
    categoria: str,
    porcentaje_reduccion: float,
    top_n: Optional[int] = None,
    tasa_recuperacion: Optional[float] = None,
) -> Dict[str, object]:
    """
    Escenario aritmético de reducción del valor de existencias.

    `porcentaje_reduccion` se interpreta siempre como porcentaje (0, 100]: 0,5 = 0,5 %.
    La reducción del valor es teórica; el capital efectivamente recuperable solo se calcula
    si se proporciona una tasa de recuperación explícita.
    """
    if porcentaje_reduccion <= 0 or porcentaje_reduccion > 100:
        raise ValueError("porcentaje_reduccion debe estar en (0, 100].")
    if tasa_recuperacion is not None and not (0.0 <= tasa_recuperacion <= 1.0):
        raise ValueError("tasa_recuperacion debe estar en [0, 1].")

    work = _prepare(df)
    _, clave_categoria = data_clean.normalizar_categoria(categoria)
    objetivo = work[
        (work["categoria_normalizada"] == clave_categoria) & work["valor_determinable"]
    ].copy()

    if objetivo.empty:
        return {
            "categoria": categoria,
            "porcentaje_reduccion": float(porcentaje_reduccion),
            "top_n": int(top_n) if top_n else None,
            "reduccion_valor_existencias": 0.0,
            "capital_recuperable_efectivo": None,
            "capital_recuperable_determinable": False,
            "motivo_capital": "No hay SKU de la categoría con valor determinable.",
            "valor_actual_categoria": 0.0,
            "valor_estimado_post": 0.0,
            "detalle": [],
            "mensaje": "Categoría no encontrada o sin valor determinable.",
        }

    agrupado = _agregar_por_sku(objetivo)
    if top_n is not None and top_n > 0:
        agrupado = agrupado.sort_values(
            ["valor_total", "codigo"], ascending=[False, True], kind="mergesort"
        ).head(int(top_n))

    porcentaje = float(porcentaje_reduccion) / 100.0
    valor_actual = float(agrupado["valor_total"].sum())
    reduccion_valor = valor_actual * porcentaje
    valor_post = valor_actual - reduccion_valor

    if tasa_recuperacion is None:
        capital_efectivo = None
        recuperable = False
        motivo_capital = (
            "No se proporcionó una tasa de recuperación; la reducción es solo del "
            "valor teórico de existencias."
        )
    else:
        capital_efectivo = reduccion_valor * float(tasa_recuperacion)
        recuperable = True
        motivo_capital = None

    detalle = [
        {
            "codigo": row.codigo,
            "nombre": row.nombre,
            "categoria": row.categoria,
            "cantidad": _safe_float(row.cantidad),
            "precio": _safe_float(row.precio),
            "valor_total": _safe_float(row.valor_total),
        }
        for row in agrupado.itertuples(index=False)
    ]

    return {
        "categoria": categoria,
        "porcentaje_reduccion": round(float(porcentaje_reduccion), 4),
        "top_n": int(top_n) if top_n else None,
        "reduccion_valor_existencias": round(reduccion_valor, 2),
        "capital_recuperable_efectivo": round(capital_efectivo, 2)
        if capital_efectivo is not None
        else None,
        "capital_recuperable_determinable": recuperable,
        "motivo_capital": motivo_capital,
        "valor_actual_categoria": round(valor_actual, 2),
        "valor_estimado_post": round(valor_post, 2),
        "detalle": detalle,
        "supuestos": (
            "Escenario aritmético sobre el valor de existencias; no modela demanda, "
            "elasticidad, costos, nivel de servicio ni obsolescencia."
        ),
    }
