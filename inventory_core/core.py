"""Funciones puras del núcleo analítico.

No leen archivos, entorno, bases de datos ni frameworks web. Reciben contratos y devuelven
contratos. Las únicas dependencias externas son pandas y la biblioteca estándar.
"""

import re
import unicodedata
from typing import Iterable, List, Optional, Sequence, Tuple

import pandas as pd

from .contracts import (
    CATEGORIA_SIN_DEFINIR,
    CONTRACT_VERSION,
    NOMBRE_SIN_DEFINIR,
    UBICACION_SIN_DEFINIR,
    ABCItem,
    ABCResult,
    ABCThresholds,
    Alert,
    AlertResult,
    AnalysisParameters,
    AnalysisStatus,
    CleanInventory,
    CleanRecord,
    CleaningReport,
    Completeness,
    CoreError,
    CoreErrorCode,
    InventoryDataset,
    InventoryRecord,
    NonDeterminable,
    StockItem,
    StockLocation,
    StockResult,
    StockScope,
    WhatIfItem,
    WhatIfResult,
)

_REQUIRED_INPUT_COLUMNS = (
    "codigo",
    "nombre",
    "categoria",
    "ubicacion",
    "cantidad",
    "precio",
)

_CLEAN_COLUMNS = (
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
)


def _texto_llano(value: object) -> str:
    texto = unicodedata.normalize("NFKD", str(value))
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", texto).strip().casefold()


def canonical_sku(value: object) -> Optional[str]:
    """
    Identidad SKU sin restricciones de formato.

    Conserva mayúsculas, minúsculas y puntuación; solo normaliza Unicode, recorta extremos
    y elimina espacios internos. Dos códigos distintos no se fusionan por prefijo ni longitud.
    """
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    texto = unicodedata.normalize("NFC", str(value)).strip()
    if not texto:
        return None
    # Colapsa espacios internos, pero no los elimina: evita fusionar identidades distintas.
    texto = re.sub(r"\s+", " ", texto)
    return texto or None


def normalize_category(value: object) -> Tuple[str, str]:
    if value is None:
        etiqueta = CATEGORIA_SIN_DEFINIR
    else:
        try:
            faltante = bool(pd.isna(value))
        except (TypeError, ValueError):
            faltante = False
        if faltante:
            etiqueta = CATEGORIA_SIN_DEFINIR
        else:
            etiqueta = re.sub(r"\s+", " ", str(value).strip())
            if not etiqueta or etiqueta.casefold() in {"nan", "<na>", "none"}:
                etiqueta = CATEGORIA_SIN_DEFINIR
    return etiqueta, _texto_llano(etiqueta)


def _faltantes(serie: pd.Series) -> pd.Series:
    return serie.isna() | serie.astype(str).str.strip().isin(
        ["", "nan", "<NA>", "None"]
    )


def _etiqueta_texto(serie: pd.Series, default: str) -> pd.Series:
    vacios = _faltantes(serie)
    etiquetas = serie.astype(str).str.strip()
    etiquetas = etiquetas.mask(
        etiquetas.str.casefold().isin({"nan", "<na>", "none"}), default
    )
    return etiquetas.mask(vacios, default)


def _records_to_frame(records: Sequence[InventoryRecord]) -> pd.DataFrame:
    filas = [
        {
            "codigo": r.codigo,
            "nombre": r.nombre,
            "categoria": r.categoria,
            "ubicacion": r.ubicacion,
            "cantidad": r.cantidad,
            "precio": r.precio,
            "valor_total": r.valor_total,
        }
        for r in records
    ]
    return pd.DataFrame(
        filas, columns=list(_REQUIRED_INPUT_COLUMNS) + ["valor_total"]
    )


def _clean_records_to_frame(records: Sequence[CleanRecord]) -> pd.DataFrame:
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
        for r in records
    ]
    return pd.DataFrame(filas, columns=list(_CLEAN_COLUMNS))


def _not_determinable(
    completeness: Completeness, reason: NonDeterminable
) -> Completeness:
    return Completeness(
        status=AnalysisStatus.NOT_DETERMINABLE,
        is_complete=False,
        total_records=completeness.total_records,
        analyzed_records=completeness.analyzed_records,
        excluded_records=completeness.excluded_records,
        records_coverage_pct=completeness.records_coverage_pct,
        value_coverage_pct=completeness.value_coverage_pct,
        reasons=tuple(completeness.reasons) + (reason,),
    )


def _build_completeness(
    total_records: int,
    analyzed_records: int,
    total_value: Optional[float],
    analyzed_value: Optional[float],
    reasons: Iterable[NonDeterminable],
) -> Completeness:
    total = max(0, int(total_records))
    analyzed = max(0, min(int(analyzed_records), total))
    excluidos = total - analyzed
    cobertura_registros = (analyzed / total * 100.0) if total else 0.0
    cobertura_valor = None
    if total_value is not None and total_value > 0 and analyzed_value is not None:
        cobertura_valor = max(0.0, min(100.0, analyzed_value / total_value * 100.0))
    motivos = tuple(reasons)
    if analyzed == 0:
        estado = AnalysisStatus.NOT_DETERMINABLE
    elif excluidos > 0 or (cobertura_valor is not None and cobertura_valor < 99.999):
        estado = AnalysisStatus.PARTIAL
    else:
        estado = AnalysisStatus.COMPLETE
    return Completeness(
        status=estado,
        is_complete=estado is AnalysisStatus.COMPLETE,
        total_records=total,
        analyzed_records=analyzed,
        excluded_records=excluidos,
        records_coverage_pct=round(cobertura_registros, 2),
        value_coverage_pct=round(cobertura_valor, 2)
        if cobertura_valor is not None
        else None,
        reasons=motivos,
    )


def clean_inventory(
    dataset: InventoryDataset,
    parameters: Optional[AnalysisParameters] = None,
) -> CleanInventory:
    """Limpieza pura, sin imputación de cantidades ni descarte silencioso."""
    if dataset.contract_version != CONTRACT_VERSION:
        raise CoreError(
            CoreErrorCode.INVALID_CONTRACT_VERSION,
            f"Se esperaba contrato {CONTRACT_VERSION}; se recibió {dataset.contract_version}.",
        )
    _ = parameters or AnalysisParameters()

    en_alcance = [
        r for r in dataset.records if dataset.scope.includes_location(r.ubicacion)
    ]
    registros_fuera_alcance = len(dataset.records) - len(en_alcance)
    work = _records_to_frame(en_alcance).copy()
    declarado_original = pd.to_numeric(work["valor_total"], errors="coerce")

    report = {
        "filas_entrada": int(len(work)),
        "registros_fuera_alcance": int(registros_fuera_alcance),
        "codigos_invalidos": 0,
        "duplicados_exactos": 0,
        "filas_salida": 0,
        "codigos_con_conflicto": 0,
        "registros_conflicto_identidad": 0,
        "registros_duplicado_clave": 0,
        "categorias_faltantes": 0,
        "nombres_faltantes": 0,
        "ubicaciones_faltantes": 0,
        "cantidades_faltantes": 0,
        "cantidades_invalidas": 0,
        "cantidades_negativas": 0,
        "precios_faltantes": 0,
        "precios_invalidos": 0,
        "precios_no_positivos": 0,
        "valor_total_declarado": None,
        "valor_total_recalculado": 0.0,
        "valor_no_determinable_registros": 0,
        "conciliacion_filas": False,
        "conciliacion_valor": False,
    }

    work["codigo_original"] = work["codigo"].astype(str).str.strip()
    work["codigo"] = work["codigo"].map(canonical_sku)
    report["codigos_invalidos"] = int(work["codigo"].isna().sum())
    work = work.dropna(subset=["codigo"]).copy()

    report["categorias_faltantes"] = int(_faltantes(work["categoria"]).sum())
    categorias = work["categoria"].map(normalize_category)
    work["categoria"] = [item[0] for item in categorias]
    work["categoria_normalizada"] = [item[1] for item in categorias]
    etiquetas = (
        work.drop_duplicates("categoria_normalizada")
        .set_index("categoria_normalizada")["categoria"]
    )
    work["categoria"] = work["categoria_normalizada"].map(etiquetas)

    report["nombres_faltantes"] = int(_faltantes(work["nombre"]).sum())
    report["ubicaciones_faltantes"] = int(_faltantes(work["ubicacion"]).sum())
    work["nombre"] = _etiqueta_texto(work["nombre"], NOMBRE_SIN_DEFINIR)
    work["ubicacion"] = _etiqueta_texto(work["ubicacion"], UBICACION_SIN_DEFINIR)

    cantidad_raw = work["cantidad"]
    precio_raw = work["precio"]
    work["cantidad"] = pd.to_numeric(cantidad_raw, errors="coerce")
    work["precio"] = pd.to_numeric(precio_raw, errors="coerce")

    faltante_cantidad = _faltantes(cantidad_raw)
    faltante_precio = _faltantes(precio_raw)
    report["cantidades_faltantes"] = int(faltante_cantidad.sum())
    report["cantidades_invalidas"] = int(
        (~faltante_cantidad & work["cantidad"].isna()).sum()
    )
    report["cantidades_negativas"] = int((work["cantidad"] < 0).sum())
    report["precios_faltantes"] = int(faltante_precio.sum())
    report["precios_invalidos"] = int(
        (~faltante_precio & work["precio"].isna()).sum()
    )
    report["precios_no_positivos"] = int((work["precio"] <= 0).sum())

    valor_determinable = (
        work["cantidad"].notna()
        & work["precio"].notna()
        & (work["cantidad"] >= 0)
        & (work["precio"] > 0)
    )
    work["valor_determinable"] = valor_determinable
    work["valor_total"] = (work["cantidad"] * work["precio"]).where(
        valor_determinable
    )
    work["valor_total"] = work["valor_total"].round(2)

    if declarado_original.notna().any():
        report["valor_total_declarado"] = float(declarado_original.sum())

    nombres_norm = work["nombre"].map(_texto_llano)
    nombres_por_codigo = (
        pd.DataFrame({"codigo": work["codigo"], "nombre": nombres_norm})
        .groupby("codigo")["nombre"]
        .nunique()
    )
    codigos_conflicto = set(nombres_por_codigo[nombres_por_codigo > 1].index)
    work["identidad_sku_valida"] = ~work["codigo"].isin(codigos_conflicto)
    report["codigos_con_conflicto"] = len(codigos_conflicto)
    report["registros_conflicto_identidad"] = int(
        (~work["identidad_sku_valida"]).sum()
    )

    firma = work["cantidad"].astype(str) + "|" + work["precio"].astype(str)
    work["_firma_clave"] = firma
    grupos = work.groupby(["codigo", "ubicacion"], dropna=False)
    work["duplicado_clave"] = grupos["_firma_clave"].transform("nunique") > 1
    report["registros_duplicado_clave"] = int(work["duplicado_clave"].sum())
    work = work.drop(columns=["_firma_clave"])

    subset_duplicados = [
        "codigo",
        "nombre",
        "categoria",
        "ubicacion",
        "cantidad",
        "precio",
        "valor_total",
    ]
    antes_dedup = len(work)
    work = work.drop_duplicates(subset=subset_duplicados, keep="first").copy()
    report["duplicados_exactos"] = int(antes_dedup - len(work))

    work = work.sort_values(["codigo", "ubicacion"]).reset_index(drop=True)
    report["filas_salida"] = int(len(work))
    report["valor_total_recalculado"] = float(work["valor_total"].sum())
    report["valor_no_determinable_registros"] = int((~work["valor_determinable"]).sum())
    report["conciliacion_filas"] = (
        report["filas_entrada"]
        == report["filas_salida"]
        + report["codigos_invalidos"]
        + report["duplicados_exactos"]
    )
    report["conciliacion_valor"] = bool(
        report["valor_total_declarado"] is None
        or abs(report["valor_total_declarado"] - report["valor_total_recalculado"])
        < 0.01
    )

    limpios: List[CleanRecord] = []
    for row in work.itertuples(index=False):
        limpios.append(
            CleanRecord(
                codigo=row.codigo,
                codigo_original=row.codigo_original,
                nombre=row.nombre,
                categoria=row.categoria,
                categoria_normalizada=row.categoria_normalizada,
                ubicacion=row.ubicacion,
                cantidad=None
                if pd.isna(row.cantidad)
                else float(row.cantidad),
                precio=None if pd.isna(row.precio) else float(row.precio),
                valor_total=None
                if pd.isna(row.valor_total)
                else float(row.valor_total),
                valor_determinable=bool(row.valor_determinable),
                identidad_sku_valida=bool(row.identidad_sku_valida),
                duplicado_clave=bool(row.duplicado_clave),
            )
        )

    total_unicos = report["filas_entrada"] - report["duplicados_exactos"]
    analizables = sum(
        1 for r in limpios if r.identidad_sku_valida and r.valor_determinable
    )
    valor_total = sum(
        r.valor_total
        for r in limpios
        if r.valor_determinable and r.valor_total is not None
    )
    valor_analizable = sum(
        r.valor_total
        for r in limpios
        if r.identidad_sku_valida
        and r.valor_determinable
        and r.valor_total is not None
    )
    motivos = []
    if report["codigos_invalidos"]:
        motivos.append(
            NonDeterminable(
                "INVALID_SKU",
                f"{report['codigos_invalidos']} registro(s) sin código canónico.",
            )
        )
    if report["registros_conflicto_identidad"]:
        motivos.append(
            NonDeterminable(
                "IDENTITY_CONFLICT",
                f"{report['registros_conflicto_identidad']} registro(s) con identidad SKU conflictiva.",
            )
        )
    if report["valor_no_determinable_registros"]:
        motivos.append(
            NonDeterminable(
                "VALUE_NOT_DETERMINABLE",
                f"{report['valor_no_determinable_registros']} registro(s) sin cantidad/precio válidos.",
            )
        )

    completeness = _build_completeness(
        total_unicos, analizables, valor_total, valor_analizable, motivos
    )
    return CleanInventory(
        contract_version=CONTRACT_VERSION,
        scope=dataset.scope,
        records=tuple(limpios),
        report=CleaningReport(**report),
        completeness=completeness,
    )


def _validate_clean(clean: CleanInventory) -> None:
    if clean.contract_version != CONTRACT_VERSION:
        raise CoreError(
            CoreErrorCode.INVALID_CONTRACT_VERSION,
            f"Se esperaba contrato {CONTRACT_VERSION}; se recibió {clean.contract_version}.",
        )


def _frame_clean(clean: CleanInventory) -> pd.DataFrame:
    frame = _clean_records_to_frame(clean.records)
    for columna in ("cantidad", "precio", "valor_total"):
        frame[columna] = pd.to_numeric(frame[columna], errors="coerce")
    return frame


def _aggregate_by_sku(frame: pd.DataFrame) -> pd.DataFrame:
    validos = frame[
        frame["valor_determinable"] & frame["identidad_sku_valida"]
    ].copy()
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
    agrupado = validos.groupby("codigo", as_index=False).agg(
        nombre=("nombre", "first"),
        categoria=("categoria", "first"),
        cantidad=("cantidad", "sum"),
        valor_total=("valor_total", "sum"),
        n_registros=("codigo", "size"),
        ubicaciones=("ubicacion", lambda s: sorted(set(str(x) for x in s))),
    )
    precio_promedio = validos.groupby("codigo")["precio"].mean()
    agrupado["precio"] = (
        (agrupado["valor_total"] / agrupado["cantidad"]).where(
            agrupado["cantidad"] > 0
        )
    )
    agrupado["precio"] = agrupado["precio"].fillna(
        agrupado["codigo"].map(precio_promedio)
    )
    agrupado["precio"] = agrupado["precio"].round(2)
    agrupado["valor_total"] = agrupado["valor_total"].round(2)
    agrupado["cantidad"] = agrupado["cantidad"].round(2)
    return agrupado


def _safe_float(value: object) -> Optional[float]:
    if value is None or pd.isna(value):
        return None
    return float(value)


def classify_abc(
    clean: CleanInventory,
    parameters: Optional[AnalysisParameters] = None,
) -> ABCResult:
    _validate_clean(clean)
    parametros = parameters or AnalysisParameters()
    frame = _frame_clean(clean)
    agrupado = _aggregate_by_sku(frame)
    thresholds = ABCThresholds(parametros.abc_a_threshold, parametros.abc_b_threshold)

    total_determinable = sum(
        r.valor_total
        for r in clean.records
        if r.valor_determinable and r.valor_total is not None
    )
    total_determinable = float(total_determinable)

    if agrupado.empty:
        motivo = NonDeterminable(
            "NO_CLASSIFIABLE_SKU",
            "No hay SKU con identidad y valor determinables para clasificar.",
        )
        completeness = _not_determinable(clean.completeness, motivo)
        return ABCResult(
            contract_version=CONTRACT_VERSION,
            scope=clean.scope,
            status=AnalysisStatus.NOT_DETERMINABLE,
            completeness=completeness,
            items=(),
            capital_a_pct=0.0,
            total_valor=0.0,
            total_valor_determinable=round(total_determinable, 2),
            thresholds=thresholds,
            non_determinable=completeness.reasons,
        )

    agrupado = agrupado.sort_values(
        ["valor_total", "codigo"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    total = float(agrupado["valor_total"].sum())
    if total <= 0:
        motivo = NonDeterminable(
            "ZERO_CLASSIFIABLE_VALUE",
            "El valor total clasificable es cero.",
        )
        completeness = _not_determinable(clean.completeness, motivo)
        return ABCResult(
            contract_version=CONTRACT_VERSION,
            scope=clean.scope,
            status=AnalysisStatus.NOT_DETERMINABLE,
            completeness=completeness,
            items=(),
            capital_a_pct=0.0,
            total_valor=0.0,
            total_valor_determinable=round(total_determinable, 2),
            thresholds=thresholds,
            non_determinable=completeness.reasons,
        )

    agrupado["participacion"] = agrupado["valor_total"] / total
    agrupado["participacion_acum"] = agrupado["participacion"].cumsum()
    agrupado["participacion_previa"] = (
        agrupado["participacion_acum"] - agrupado["participacion"]
    )

    def _clase(previa: float) -> str:
        if previa < parametros.abc_a_threshold:
            return "A"
        if previa < parametros.abc_b_threshold:
            return "B"
        return "C"

    agrupado["clase_abc"] = agrupado["participacion_previa"].apply(_clase)
    capital_a_pct = (
        agrupado.loc[agrupado["clase_abc"] == "A", "valor_total"].sum() / total
    )

    items = tuple(
        ABCItem(
            codigo=row.codigo,
            nombre=row.nombre,
            categoria=row.categoria,
            cantidad=_safe_float(row.cantidad),
            precio=_safe_float(row.precio),
            valor_total=_safe_float(row.valor_total),
            participacion=_safe_float(row.participacion),
            participacion_acum=_safe_float(row.participacion_acum),
            clase_abc=row.clase_abc,
            ubicaciones=tuple(row.ubicaciones),
            n_registros=int(row.n_registros),
        )
        for row in agrupado.itertuples(index=False)
    )

    completeness = clean.completeness
    if completeness.is_complete and total < total_determinable - 0.01:
        completeness = _build_completeness(
            completeness.total_records,
            completeness.analyzed_records,
            total_determinable,
            total,
            completeness.reasons,
        )
    return ABCResult(
        contract_version=CONTRACT_VERSION,
        scope=clean.scope,
        status=completeness.status,
        completeness=completeness,
        items=items,
        capital_a_pct=round(float(capital_a_pct) * 100, 2),
        total_valor=round(total, 2),
        total_valor_determinable=round(total_determinable, 2),
        thresholds=thresholds,
        non_determinable=completeness.reasons,
    )


def stock_status(
    clean: CleanInventory,
    stock_scope: StockScope = StockScope.SKU,
    parameters: Optional[AnalysisParameters] = None,
) -> StockResult:
    _validate_clean(clean)
    _ = parameters or AnalysisParameters()
    frame = _frame_clean(clean)
    if frame.empty:
        return StockResult(
            contract_version=CONTRACT_VERSION,
            scope=clean.scope,
            stock_scope=stock_scope,
            status=AnalysisStatus.NOT_DETERMINABLE,
            completeness=clean.completeness,
            items=(),
            non_determinable=clean.completeness.reasons,
        )

    if stock_scope is StockScope.SKU:
        claves = ["codigo"]
    elif stock_scope is StockScope.SKU_LOCATION:
        claves = ["codigo", "ubicacion"]
    else:
        raise CoreError(
            CoreErrorCode.INVALID_PARAMETERS, f"Ámbito de stock no soportado: {stock_scope}."
        )

    items: List[StockItem] = []
    for clave, grupo in frame.groupby(claves, dropna=False, sort=True):
        if isinstance(clave, tuple):
            codigo = str(clave[0])
            ubicacion = str(clave[1]) if len(clave) > 1 else None
        else:
            codigo = str(clave)
            ubicacion = None
        nombre = str(grupo["nombre"].iloc[0])
        categoria = str(grupo["categoria"].iloc[0])
        identidad_ok = bool(grupo["identidad_sku_valida"].all())
        cantidad_valida = bool(
            grupo["cantidad"].notna().all() and (grupo["cantidad"] >= 0).all()
        )
        cantidad_determinable = bool(identidad_ok and cantidad_valida)
        cantidad = float(grupo["cantidad"].sum()) if cantidad_determinable else None
        valor_determinable = bool(
            identidad_ok and grupo["valor_total"].notna().all()
        )
        valor_total = float(grupo["valor_total"].sum()) if valor_determinable else None
        precio = None
        if cantidad is not None and valor_total is not None and cantidad > 0:
            precio = round(valor_total / cantidad, 2)
        elif cantidad_determinable and not grupo["precio"].notna().all():
            precio = None
        else:
            precio = _safe_float(grupo["precio"].mean())
        ubicaciones = tuple(
            StockLocation(
                ubicacion=str(loc),
                cantidad=float(sub["cantidad"].sum())
                if sub["identidad_sku_valida"].all()
                and sub["cantidad"].notna().all()
                and (sub["cantidad"] >= 0).all()
                else None,
                valor_total=float(sub["valor_total"].sum())
                if sub["identidad_sku_valida"].all()
                and sub["valor_total"].notna().all()
                else None,
                determinable=bool(
                    sub["identidad_sku_valida"].all()
                    and sub["cantidad"].notna().all()
                    and (sub["cantidad"] >= 0).all()
                ),
            )
            for loc, sub in grupo.groupby("ubicacion", sort=True)
        )
        determinable = bool(cantidad_determinable)
        agotado = bool(determinable and cantidad == 0.0)
        motivo = None
        if not identidad_ok:
            motivo = "Identidad SKU conflictiva; no se consolida."
        elif not determinable:
            motivo = "Cantidad faltante o inválida en el ámbito."
        items.append(
            StockItem(
                codigo=codigo,
                nombre=nombre,
                categoria=categoria,
                ambito=stock_scope,
                ubicacion=ubicacion,
                cantidad=cantidad,
                precio=precio,
                valor_total=valor_total,
                locations=ubicaciones,
                determinable=determinable,
                agotado=agotado,
                motivo=motivo,
            )
        )

    total_unicos = clean.report.filas_entrada - clean.report.duplicados_exactos
    analizables = sum(
        1
        for r in clean.records
        if r.identidad_sku_valida
        and r.cantidad is not None
        and r.cantidad >= 0
    )
    motivos = []
    if clean.report.codigos_invalidos:
        motivos.append(
            NonDeterminable(
                "INVALID_SKU",
                f"{clean.report.codigos_invalidos} registro(s) sin código canónico.",
            )
        )
    if clean.report.registros_conflicto_identidad:
        motivos.append(
            NonDeterminable(
                "IDENTITY_CONFLICT",
                f"{clean.report.registros_conflicto_identidad} registro(s) con identidad SKU conflictiva.",
            )
        )
    sin_cantidad = sum(
        1 for r in clean.records if r.identidad_sku_valida and r.cantidad is None
    )
    if sin_cantidad:
        motivos.append(
            NonDeterminable(
                "QUANTITY_NOT_DETERMINABLE",
                f"{sin_cantidad} registro(s) sin cantidad válida.",
            )
        )
    negativas = sum(
        1
        for r in clean.records
        if r.identidad_sku_valida and r.cantidad is not None and r.cantidad < 0
    )
    if negativas:
        motivos.append(
            NonDeterminable(
                "NEGATIVE_QUANTITY",
                f"{negativas} registro(s) con cantidad negativa.",
            )
        )
    completeness = _build_completeness(
        total_unicos, analizables, None, None, motivos
    )
    return StockResult(
        contract_version=CONTRACT_VERSION,
        scope=clean.scope,
        stock_scope=stock_scope,
        status=completeness.status,
        completeness=completeness,
        items=tuple(items),
        non_determinable=completeness.reasons,
    )


def generate_alerts(
    clean: CleanInventory,
    stock_scope: StockScope = StockScope.SKU,
    top_n: Optional[int] = None,
    parameters: Optional[AnalysisParameters] = None,
) -> AlertResult:
    _validate_clean(clean)
    parametros = parameters or AnalysisParameters()
    stock = stock_status(clean, stock_scope=stock_scope, parameters=parametros)
    total_valor = sum(
        r.valor_total
        for r in clean.records
        if r.valor_total is not None and r.valor_determinable
    )
    total_valor = float(total_valor)

    alertas: List[Alert] = []
    for item in stock.items:
        if not item.agotado:
            continue
        impacto = None
        if item.valor_total is not None and total_valor > 0:
            impacto = item.valor_total / total_valor
        if impacto is None:
            severidad = "No determinable"
        elif impacto >= parametros.severity_high:
            severidad = "Alta"
        elif impacto >= parametros.severity_medium:
            severidad = "Media"
        else:
            severidad = "Baja"
        if stock_scope is StockScope.SKU:
            detalle = "Existencia consolidada por SKU igual a 0."
        else:
            detalle = f"Existencia igual a 0 en la ubicación {item.ubicacion}."
        alertas.append(
            Alert(
                tipo="AGOTADO",
                ambito=stock_scope,
                ubicacion=item.ubicacion,
                codigo=item.codigo,
                nombre=item.nombre,
                categoria=item.categoria,
                cantidad=item.cantidad,
                precio=item.precio,
                valor_total=item.valor_total,
                impacto_relativo=impacto,
                severidad=severidad,
                detalle=detalle,
                prioridad_valor=item.valor_total or 0.0,
                recomendacion=(
                    "Verificar reposición. No se estima riesgo de quiebre sin demanda, "
                    "lead time y nivel de servicio."
                ),
            )
        )

    alertas.sort(
        key=lambda a: (a.prioridad_valor, a.codigo, a.ubicacion or ""),
        reverse=True,
    )
    if top_n is not None and top_n > 0:
        alertas = alertas[: int(top_n)]

    no_determinable = list(stock.non_determinable) + [
        NonDeterminable(
            "RIESGO_QUIEBRE",
            "Requiere demanda, lead time y nivel de servicio; no están en el esquema.",
            ("demanda_lead_time", "lead_time", "nivel_servicio"),
        ),
        NonDeterminable(
            "SOBRE_STOCK",
            "Requiere cobertura en días y costo de posesión; no están en el esquema.",
            ("cobertura_dias", "costo_posesion"),
        ),
        NonDeterminable(
            "ROTACION",
            "Requiere ventas del periodo e inventario promedio explícitos; no se infiere.",
            ("ventas_periodo", "inventario_promedio"),
        ),
        NonDeterminable(
            "CAPITAL_INMOVILIZADO",
            "Requiere antigüedad o días sin movimiento; no están en el esquema.",
            ("dias_sin_movimiento",),
        ),
    ]
    # Deduplicar por código conservando el orden.
    vistos = set()
    unicos = []
    for motivo in no_determinable:
        if motivo.code not in vistos:
            vistos.add(motivo.code)
            unicos.append(motivo)

    return AlertResult(
        contract_version=CONTRACT_VERSION,
        scope=clean.scope,
        stock_scope=stock_scope,
        status=stock.status,
        completeness=stock.completeness,
        alerts=tuple(alertas),
        non_determinable=tuple(unicos),
        total_valor=round(total_valor, 2),
        severity_high=parametros.severity_high,
        severity_medium=parametros.severity_medium,
    )


def simulate_what_if(
    clean: CleanInventory,
    categoria: str,
    porcentaje_reduccion: float,
    top_n: Optional[int] = None,
    tasa_recuperacion: Optional[float] = None,
    parameters: Optional[AnalysisParameters] = None,
) -> WhatIfResult:
    _validate_clean(clean)
    _ = parameters or AnalysisParameters()
    if porcentaje_reduccion <= 0 or porcentaje_reduccion > 100:
        raise CoreError(
            CoreErrorCode.INVALID_PERCENTAGE,
            "porcentaje_reduccion debe estar en (0, 100].",
        )
    if tasa_recuperacion is not None and not (0.0 <= tasa_recuperacion <= 1.0):
        raise CoreError(
            CoreErrorCode.INVALID_RECOVERY_RATE,
            "tasa_recuperacion debe estar en [0, 1].",
        )

    frame = _frame_clean(clean)
    _, clave = normalize_category(categoria)
    en_categoria = frame[frame["categoria_normalizada"] == clave].copy()
    if en_categoria.empty:
        vacio = _build_completeness(
            0,
            0,
            None,
            None,
            (
                NonDeterminable(
                    "CATEGORY_NOT_FOUND",
                    f"No hay registros para la categoría {categoria!r}.",
                ),
            ),
        )
        return WhatIfResult(
            contract_version=CONTRACT_VERSION,
            scope=clean.scope,
            status=AnalysisStatus.NOT_DETERMINABLE,
            completeness=vacio,
            categoria=categoria,
            porcentaje_reduccion=float(porcentaje_reduccion),
            top_n=int(top_n) if top_n else None,
            reduccion_valor_existencias=0.0,
            capital_recuperable_efectivo=None,
            capital_recuperable_determinable=False,
            motivo_capital="No hay SKU de la categoría con valor determinable.",
            valor_actual_categoria=0.0,
            valor_estimado_post=0.0,
            items=(),
            supuestos="Escenario aritmético; no modela demanda, costos ni nivel de servicio.",
            non_determinable=vacio.reasons,
        )

    analizable = en_categoria[
        en_categoria["valor_determinable"] & en_categoria["identidad_sku_valida"]
    ]
    agrupado = _aggregate_by_sku(en_categoria)
    if top_n is not None and top_n > 0:
        agrupado = agrupado.sort_values(
            ["valor_total", "codigo"], ascending=[False, True], kind="mergesort"
        ).head(int(top_n))

    porcentaje = float(porcentaje_reduccion) / 100.0
    valor_actual = float(agrupado["valor_total"].sum())
    reduccion = valor_actual * porcentaje
    valor_post = valor_actual - reduccion
    if tasa_recuperacion is None:
        capital = None
        recuperable = False
        motivo_capital = (
            "No se proporcionó una tasa de recuperación; la reducción es solo del "
            "valor teórico de existencias."
        )
    else:
        capital = reduccion * float(tasa_recuperacion)
        recuperable = True
        motivo_capital = None

    total_categoria = len(en_categoria)
    analizados = len(analizable)
    valor_total_categoria = float(
        en_categoria.loc[en_categoria["valor_determinable"], "valor_total"].sum()
    )
    motivos = []
    if total_categoria - analizados:
        motivos.append(
            NonDeterminable(
                "CATEGORY_PARTIAL",
                f"{total_categoria - analizados} registro(s) de la categoría sin valor o identidad determinables.",
            )
        )
    completeness = _build_completeness(
        total_categoria,
        analizados,
        valor_total_categoria,
        valor_actual,
        motivos,
    )

    items = tuple(
        WhatIfItem(
            codigo=row.codigo,
            nombre=row.nombre,
            categoria=row.categoria,
            cantidad=_safe_float(row.cantidad),
            precio=_safe_float(row.precio),
            valor_total=_safe_float(row.valor_total),
        )
        for row in agrupado.itertuples(index=False)
    )

    return WhatIfResult(
        contract_version=CONTRACT_VERSION,
        scope=clean.scope,
        status=completeness.status,
        completeness=completeness,
        categoria=categoria,
        porcentaje_reduccion=round(float(porcentaje_reduccion), 4),
        top_n=int(top_n) if top_n else None,
        reduccion_valor_existencias=round(reduccion, 2),
        capital_recuperable_efectivo=round(capital, 2)
        if capital is not None
        else None,
        capital_recuperable_determinable=recuperable,
        motivo_capital=motivo_capital,
        valor_actual_categoria=round(valor_actual, 2),
        valor_estimado_post=round(valor_post, 2),
        items=items,
        supuestos=(
            "Escenario aritmético sobre el valor de existencias; no modela demanda, "
            "elasticidad, costos, nivel de servicio ni obsolescencia."
        ),
        non_determinable=completeness.reasons,
    )
