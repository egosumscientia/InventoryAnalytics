"""Funciones puras del núcleo analítico.

No leen archivos, entorno, bases de datos ni frameworks web. Reciben contratos y devuelven
contratos. La implementación usa solo la biblioteca estándar, para que el núcleo pueda
embeberse en FactoryTwin sin incorporar dependencias de datos externas.
"""

import math
import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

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

_MISSING_TEXT = {"", "nan", "<na>", "none"}


def _texto_llano(value: object) -> str:
    texto = unicodedata.normalize("NFKD", str(value))
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", texto).strip().casefold()


def canonical_sku(value: object) -> Optional[str]:
    """
    Identidad SKU sin restricciones de formato.

    Conserva mayúsculas, minúsculas, espacios simples y puntuación; solo normaliza Unicode,
    recorta extremos y colapsa espacios internos. Dos códigos distintos no se fusionan por
    prefijo, longitud ni variantes de formato.
    """
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    texto = unicodedata.normalize("NFC", str(value)).strip()
    if not texto:
        return None
    texto = re.sub(r"\s+", " ", texto)
    return texto or None


def normalize_category(value: object) -> Tuple[str, str]:
    if _is_missing(value):
        etiqueta = CATEGORIA_SIN_DEFINIR
    else:
        etiqueta = re.sub(r"\s+", " ", str(value).strip())
        if not etiqueta or etiqueta.casefold() in _MISSING_TEXT:
            etiqueta = CATEGORIA_SIN_DEFINIR
    return etiqueta, _texto_llano(etiqueta)


def _is_missing(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str):
        return value.strip().casefold() in _MISSING_TEXT
    return False


def _label(value: object, default: str) -> Tuple[str, bool]:
    """Devuelve (etiqueta, faltante)."""
    if _is_missing(value):
        return default, True
    texto = re.sub(r"\s+", " ", str(value).strip())
    if not texto or texto.casefold() in _MISSING_TEXT:
        return default, True
    return texto, False


def _number(value: object) -> Tuple[Optional[float], str]:
    """Devuelve (valor, estado): ok, missing o invalid."""
    if _is_missing(value):
        return None, "missing"
    if isinstance(value, bool):
        return None, "invalid"
    try:
        numero = float(value)
    except (TypeError, ValueError):
        return None, "invalid"
    if not math.isfinite(numero):
        return None, "invalid"
    return numero, "ok"


@dataclass
class _Row:
    codigo: str
    codigo_original: str
    nombre: str
    categoria: str
    categoria_normalizada: str
    ubicacion: str
    cantidad: Optional[float]
    precio: Optional[float]
    valor_total: Optional[float]
    valor_determinable: bool
    identidad_sku_valida: bool = True
    duplicado_clave: bool = False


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


def _validate_clean(clean: CleanInventory) -> None:
    if clean.contract_version != CONTRACT_VERSION:
        raise CoreError(
            CoreErrorCode.INVALID_CONTRACT_VERSION,
            f"Se esperaba contrato {CONTRACT_VERSION}; se recibió {clean.contract_version}.",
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
    report = {
        "filas_entrada": len(en_alcance),
        "registros_fuera_alcance": len(dataset.records) - len(en_alcance),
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

    filas: List[_Row] = []
    declarado = 0.0
    tiene_declarado = False
    for record in en_alcance:
        codigo_original = "" if record.codigo is None else str(record.codigo).strip()
        codigo = canonical_sku(record.codigo)
        if codigo is None:
            report["codigos_invalidos"] += 1
            continue

        nombre, nombre_faltante = _label(record.nombre, NOMBRE_SIN_DEFINIR)
        ubicacion, ubicacion_faltante = _label(record.ubicacion, UBICACION_SIN_DEFINIR)
        categoria, categoria_faltante = normalize_category(record.categoria)
        if nombre_faltante:
            report["nombres_faltantes"] += 1
        if ubicacion_faltante:
            report["ubicaciones_faltantes"] += 1
        if categoria_faltante:
            report["categorias_faltantes"] += 1

        cantidad, estado_cantidad = _number(record.cantidad)
        precio, estado_precio = _number(record.precio)
        if estado_cantidad == "missing":
            report["cantidades_faltantes"] += 1
        elif estado_cantidad == "invalid":
            report["cantidades_invalidas"] += 1
        if cantidad is not None and cantidad < 0:
            report["cantidades_negativas"] += 1
        if estado_precio == "missing":
            report["precios_faltantes"] += 1
        elif estado_precio == "invalid":
            report["precios_invalidos"] += 1
        if precio is not None and precio <= 0:
            report["precios_no_positivos"] += 1

        valor_determinable = (
            cantidad is not None
            and precio is not None
            and cantidad >= 0
            and precio > 0
        )
        valor_total = round(cantidad * precio, 2) if valor_determinable else None
        if valor_total is None:
            report["valor_no_determinable_registros"] += 1

        declarado_valor, estado_declarado = _number(record.valor_total)
        if estado_declarado == "ok" and declarado_valor is not None:
            declarado += declarado_valor
            tiene_declarado = True

        filas.append(
            _Row(
                codigo=codigo,
                codigo_original=codigo_original,
                nombre=nombre,
                categoria=categoria,
                categoria_normalizada=_texto_llano(categoria),
                ubicacion=ubicacion,
                cantidad=cantidad,
                precio=precio,
                valor_total=valor_total,
                valor_determinable=valor_determinable,
            )
        )

    if tiene_declarado:
        report["valor_total_declarado"] = float(declarado)

    # Una sola etiqueta legible por clave normalizada.
    etiquetas: Dict[str, str] = {}
    for fila in filas:
        etiquetas.setdefault(fila.categoria_normalizada, fila.categoria)
    for fila in filas:
        fila.categoria = etiquetas[fila.categoria_normalizada]

    # Identidad: un código con nombres normalizados distintos no es determinable.
    nombres_por_codigo: Dict[str, set] = {}
    for fila in filas:
        nombres_por_codigo.setdefault(fila.codigo, set()).add(
            _texto_llano(fila.nombre)
        )
    codigos_conflicto = {
        codigo for codigo, nombres in nombres_por_codigo.items() if len(nombres) > 1
    }
    report["codigos_con_conflicto"] = len(codigos_conflicto)
    for fila in filas:
        fila.identidad_sku_valida = fila.codigo not in codigos_conflicto
        if not fila.identidad_sku_valida:
            report["registros_conflicto_identidad"] += 1

    # Duplicados de clave: mismo código y ubicación con cantidad/precio distintos.
    firmas: Dict[Tuple[str, str], set] = {}
    for fila in filas:
        firmas.setdefault((fila.codigo, fila.ubicacion), set()).add(
            (fila.cantidad, fila.precio)
        )
    for fila in filas:
        firma = (fila.codigo, fila.ubicacion)
        fila.duplicado_clave = len(firmas[firma]) > 1
        if fila.duplicado_clave:
            report["registros_duplicado_clave"] += 1

    # Duplicados exactos sobre el registro analítico normalizado.
    vistos = set()
    unicos: List[_Row] = []
    for fila in filas:
        clave = (
            fila.codigo,
            fila.nombre,
            fila.categoria,
            fila.ubicacion,
            fila.cantidad,
            fila.precio,
            fila.valor_total,
        )
        if clave in vistos:
            report["duplicados_exactos"] += 1
            continue
        vistos.add(clave)
        unicos.append(fila)
    unicos.sort(key=lambda fila: (fila.codigo, fila.ubicacion))

    limpios = tuple(
        CleanRecord(
            codigo=fila.codigo,
            codigo_original=fila.codigo_original,
            nombre=fila.nombre,
            categoria=fila.categoria,
            categoria_normalizada=fila.categoria_normalizada,
            ubicacion=fila.ubicacion,
            cantidad=fila.cantidad,
            precio=fila.precio,
            valor_total=fila.valor_total,
            valor_determinable=fila.valor_determinable,
            identidad_sku_valida=fila.identidad_sku_valida,
            duplicado_clave=fila.duplicado_clave,
        )
        for fila in unicos
    )

    report["filas_salida"] = len(limpios)
    report["valor_total_recalculado"] = float(
        sum(r.valor_total for r in limpios if r.valor_total is not None)
    )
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
    motivos: List[NonDeterminable] = []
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
        records=limpios,
        report=CleaningReport(**report),
        completeness=completeness,
    )


@dataclass
class _SkuAgg:
    codigo: str
    nombre: str
    categoria: str
    cantidad: float
    precio: float
    valor_total: float
    ubicaciones: Tuple[str, ...]
    n_registros: int


def _aggregate_by_sku(clean: CleanInventory) -> List[_SkuAgg]:
    grupos: Dict[str, List[CleanRecord]] = {}
    for record in clean.records:
        if record.valor_determinable and record.identidad_sku_valida:
            grupos.setdefault(record.codigo, []).append(record)

    agregados: List[_SkuAgg] = []
    for codigo, registros in grupos.items():
        cantidad = sum(r.cantidad for r in registros if r.cantidad is not None)
        valor_total = sum(
            r.valor_total for r in registros if r.valor_total is not None
        )
        n_registros = len(registros)
        precios = [r.precio for r in registros if r.precio is not None]
        if cantidad > 0:
            precio = valor_total / cantidad
        elif precios:
            precio = sum(precios) / len(precios)
        else:
            precio = 0.0
        agregados.append(
            _SkuAgg(
                codigo=codigo,
                nombre=registros[0].nombre,
                categoria=registros[0].categoria,
                cantidad=round(cantidad, 2),
                precio=round(precio, 2),
                valor_total=round(valor_total, 2),
                ubicaciones=tuple(sorted({r.ubicacion for r in registros})),
                n_registros=n_registros,
            )
        )
    agregados.sort(key=lambda item: (-item.valor_total, item.codigo))
    return agregados


def _safe_float(value: object) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    return float(value)


def classify_abc(
    clean: CleanInventory,
    parameters: Optional[AnalysisParameters] = None,
) -> ABCResult:
    _validate_clean(clean)
    parametros = parameters or AnalysisParameters()
    thresholds = ABCThresholds(parametros.abc_a_threshold, parametros.abc_b_threshold)
    total_determinable = sum(
        r.valor_total
        for r in clean.records
        if r.valor_determinable and r.valor_total is not None
    )
    agregados = _aggregate_by_sku(clean)
    if not agregados:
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
            total_valor_determinable=round(float(total_determinable), 2),
            thresholds=thresholds,
            non_determinable=completeness.reasons,
        )

    total = sum(item.valor_total for item in agregados)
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
            total_valor_determinable=round(float(total_determinable), 2),
            thresholds=thresholds,
            non_determinable=completeness.reasons,
        )

    items: List[ABCItem] = []
    acumulado = 0.0
    capital_a = 0.0
    for agregado in agregados:
        participacion = agregado.valor_total / total
        previa = acumulado
        acumulado += participacion
        if previa < parametros.abc_a_threshold:
            clase = "A"
            capital_a += agregado.valor_total
        elif previa < parametros.abc_b_threshold:
            clase = "B"
        else:
            clase = "C"
        items.append(
            ABCItem(
                codigo=agregado.codigo,
                nombre=agregado.nombre,
                categoria=agregado.categoria,
                cantidad=_safe_float(agregado.cantidad),
                precio=_safe_float(agregado.precio),
                valor_total=_safe_float(agregado.valor_total),
                participacion=participacion,
                participacion_acum=acumulado,
                clase_abc=clase,
                ubicaciones=agregado.ubicaciones,
                n_registros=agregado.n_registros,
            )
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
        items=tuple(items),
        capital_a_pct=round(capital_a / total * 100, 2),
        total_valor=round(total, 2),
        total_valor_determinable=round(float(total_determinable), 2),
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
    if stock_scope not in (StockScope.SKU, StockScope.SKU_LOCATION):
        raise CoreError(
            CoreErrorCode.INVALID_PARAMETERS,
            f"Ámbito de stock no soportado: {stock_scope}.",
        )

    grupos: Dict[Tuple[str, ...], List[CleanRecord]] = {}
    for record in clean.records:
        clave = (
            (record.codigo,)
            if stock_scope is StockScope.SKU
            else (record.codigo, record.ubicacion)
        )
        grupos.setdefault(clave, []).append(record)

    items: List[StockItem] = []
    for clave, registros in sorted(grupos.items()):
        codigo = clave[0]
        ubicacion = clave[1] if len(clave) > 1 else None
        identidad_ok = all(r.identidad_sku_valida for r in registros)
        cantidad_valida = all(
            r.cantidad is not None and r.cantidad >= 0 for r in registros
        )
        cantidad_determinable = identidad_ok and cantidad_valida
        cantidad = (
            round(sum(r.cantidad for r in registros), 2)
            if cantidad_determinable
            else None
        )
        valor_valido = all(r.valor_total is not None for r in registros)
        valor_total = (
            round(sum(r.valor_total for r in registros), 2)
            if identidad_ok and valor_valido
            else None
        )
        precios = [r.precio for r in registros if r.precio is not None]
        if cantidad is not None and valor_total is not None and cantidad > 0:
            precio = round(valor_total / cantidad, 2)
        elif cantidad_determinable and not precios:
            precio = None
        elif precios:
            precio = round(sum(precios) / len(precios), 2)
        else:
            precio = None

        ubicaciones: Dict[str, List[CleanRecord]] = {}
        for record in registros:
            ubicaciones.setdefault(record.ubicacion, []).append(record)
        locations = tuple(
            StockLocation(
                ubicacion=loc,
                cantidad=round(sum(r.cantidad for r in sub), 2)
                if all(
                    r.identidad_sku_valida
                    and r.cantidad is not None
                    and r.cantidad >= 0
                    for r in sub
                )
                else None,
                valor_total=round(sum(r.valor_total for r in sub), 2)
                if all(
                    r.identidad_sku_valida and r.valor_total is not None
                    for r in sub
                )
                else None,
                determinable=all(
                    r.identidad_sku_valida
                    and r.cantidad is not None
                    and r.cantidad >= 0
                    for r in sub
                ),
            )
            for loc, sub in sorted(ubicaciones.items())
        )

        determinable = bool(cantidad_determinable)
        agotado = bool(determinable and cantidad == 0.0)
        motivo = None
        if not identidad_ok:
            motivo = "Identidad SKU conflictiva; no se consolida."
        elif not determinable:
            motivo = "Cantidad faltante, inválida o negativa en el ámbito."
        items.append(
            StockItem(
                codigo=codigo,
                nombre=registros[0].nombre,
                categoria=registros[0].categoria,
                ambito=stock_scope,
                ubicacion=ubicacion,
                cantidad=cantidad,
                precio=precio,
                valor_total=valor_total,
                locations=locations,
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
    motivos: List[NonDeterminable] = []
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
        detalle = (
            "Existencia consolidada por SKU igual a 0."
            if stock_scope is StockScope.SKU
            else f"Existencia igual a 0 en la ubicación {item.ubicacion}."
        )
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
        total_valor=round(float(total_valor), 2),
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

    _, clave = normalize_category(categoria)
    en_categoria = [
        r for r in clean.records if r.categoria_normalizada == clave
    ]
    if not en_categoria:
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

    analizables = [
        r for r in en_categoria if r.valor_determinable and r.identidad_sku_valida
    ]
    agrupado: Dict[str, List[CleanRecord]] = {}
    for record in analizables:
        agrupado.setdefault(record.codigo, []).append(record)

    filas: List[Tuple[str, str, str, float, float, float]] = []
    for codigo, registros in agrupado.items():
        cantidad = sum(r.cantidad for r in registros if r.cantidad is not None)
        valor_total = sum(
            r.valor_total for r in registros if r.valor_total is not None
        )
        precios = [r.precio for r in registros if r.precio is not None]
        precio = (
            valor_total / cantidad
            if cantidad > 0
            else (sum(precios) / len(precios) if precios else 0.0)
        )
        filas.append(
            (
                codigo,
                registros[0].nombre,
                registros[0].categoria,
                round(cantidad, 2),
                round(precio, 2),
                round(valor_total, 2),
            )
        )
    filas.sort(key=lambda item: (-item[5], item[0]))
    if top_n is not None and top_n > 0:
        filas = filas[: int(top_n)]

    porcentaje = float(porcentaje_reduccion) / 100.0
    valor_actual = sum(item[5] for item in filas)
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
    valor_total_categoria = sum(
        r.valor_total
        for r in en_categoria
        if r.valor_determinable and r.valor_total is not None
    )
    motivos: List[NonDeterminable] = []
    if total_categoria - len(analizables):
        motivos.append(
            NonDeterminable(
                "CATEGORY_PARTIAL",
                f"{total_categoria - len(analizables)} registro(s) de la categoría sin valor o identidad determinables.",
            )
        )
    completeness = _build_completeness(
        total_categoria,
        len(analizables),
        valor_total_categoria,
        valor_actual,
        motivos,
    )
    items = tuple(
        WhatIfItem(
            codigo=codigo,
            nombre=nombre,
            categoria=categoria_item,
            cantidad=cantidad,
            precio=precio_item,
            valor_total=valor,
        )
        for codigo, nombre, categoria_item, cantidad, precio_item, valor in filas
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
