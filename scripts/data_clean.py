import re
import unicodedata
from typing import Optional, Tuple

import pandas as pd

from config import (
    CATEGORIA_SIN_DEFINIR,
    NOMBRE_SIN_DEFINIR,
    UBICACION_SIN_DEFINIR,
)

CODIGO_PATTERN = re.compile(r"^(?:P|PR)?\d{3,4}$")
_CODIGO_LIMPIEZA = re.compile(r"[\s\-_]+")


def _texto_llano(value: object) -> str:
    """Devuelve una clave sin acentos, en minúsculas y con espacios colapsados."""
    texto = unicodedata.normalize("NFKD", str(value))
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", texto).strip().casefold()


def normalizar_codigo(value: object) -> Optional[str]:
    """
    Normaliza el formato del código sin fusionar prefijos distintos.

    - Acepta P + 3-4 dígitos, PR + 3-4 dígitos, o 3-4 dígitos sin prefijo.
    - Elimina espacios, guiones y guiones bajos.
    - Conserva la diferencia entre P001 y PR001.
    - Devuelve None si el código no cumple el formato canónico.
    """
    if pd.isna(value):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    codigo = _CODIGO_LIMPIEZA.sub("", str(value).strip().upper())
    if not codigo or not CODIGO_PATTERN.fullmatch(codigo):
        return None
    return codigo


def normalizar_categoria(value: object) -> Tuple[str, str]:
    """Devuelve (etiqueta legible, clave normalizada para comparar)."""
    if pd.isna(value):
        etiqueta = CATEGORIA_SIN_DEFINIR
    else:
        etiqueta = re.sub(r"\s+", " ", str(value).strip())
        if not etiqueta or etiqueta.casefold() in {"nan", "<na>", "none"}:
            etiqueta = CATEGORIA_SIN_DEFINIR
    return etiqueta, _texto_llano(etiqueta)


def _etiqueta_texto(serie: pd.Series, default: str) -> pd.Series:
    vacios = serie.isna() | serie.astype(str).str.strip().isin(["", "nan", "<NA>", "None"])
    etiquetas = serie.astype(str).str.strip()
    etiquetas = etiquetas.mask(etiquetas.str.casefold().isin({"nan", "<na>", "none"}), default)
    etiquetas = etiquetas.mask(vacios, default)
    return etiquetas


def _faltantes(serie: pd.Series) -> pd.Series:
    return serie.isna() | serie.astype(str).str.strip().isin(["", "nan", "<NA>", "None"])


def data_clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpieza no destructiva con reporte cuantificado.

    Política:
    - Solo se descartan filas sin código canónico o duplicados exactos; ambos se cuentan.
    - Cantidades y precios faltantes/inválidos se conservan como NaN y se declaran no
      determinables para valoración; no se imputan a cero.
    - Las cantidades negativas se conservan y se excluyen de la valoración.
    - valor_total siempre se recalcula como cantidad × precio.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("data_clean espera un pandas.DataFrame.")

    report = {
        "filas_entrada": int(len(df)),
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

    required_cols = {"codigo", "nombre", "categoria", "ubicacion", "cantidad", "precio"}
    missing = required_cols - set(df.columns)
    if missing:
        cols = ", ".join(sorted(missing))
        raise ValueError(f"Faltan columnas requeridas: {cols}.")

    work = df.copy()
    work["codigo_original"] = work["codigo"].astype(str).str.strip()

    # Códigos: normalización no destructiva y descarte contabilizado.
    work["codigo"] = work["codigo"].map(normalizar_codigo)
    report["codigos_invalidos"] = int(work["codigo"].isna().sum())
    work = work.dropna(subset=["codigo"]).copy()

    # Categorías: no se eliminan; los vacíos se identifican explícitamente.
    report["categorias_faltantes"] = int(_faltantes(work["categoria"]).sum())
    categorias = work["categoria"].map(normalizar_categoria)
    work["categoria"] = [item[0] for item in categorias]
    work["categoria_normalizada"] = [item[1] for item in categorias]
    # Una sola etiqueta legible por clave normalizada, para que ABC, alertas, what-if y
    # gráficos agrupen igual.
    etiquetas = (
        work.drop_duplicates("categoria_normalizada")
        .set_index("categoria_normalizada")["categoria"]
    )
    work["categoria"] = work["categoria_normalizada"].map(etiquetas)

    # Textos: se conservan; los vacíos se etiquetan y se cuentan.
    report["nombres_faltantes"] = int(_faltantes(work["nombre"]).sum())
    report["ubicaciones_faltantes"] = int(_faltantes(work["ubicacion"]).sum())
    work["nombre"] = _etiqueta_texto(work["nombre"], NOMBRE_SIN_DEFINIR)
    work["ubicacion"] = _etiqueta_texto(work["ubicacion"], UBICACION_SIN_DEFINIR)

    # Numéricos: NaN explícito, nunca cero por imputación.
    cantidad_raw = work["cantidad"]
    precio_raw = work["precio"]
    work["cantidad"] = pd.to_numeric(cantidad_raw, errors="coerce")
    work["precio"] = pd.to_numeric(precio_raw, errors="coerce")

    faltante_cantidad = _faltantes(cantidad_raw)
    faltante_precio = _faltantes(precio_raw)
    report["cantidades_faltantes"] = int(faltante_cantidad.sum())
    report["cantidades_invalidas"] = int((~faltante_cantidad & work["cantidad"].isna()).sum())
    report["cantidades_negativas"] = int((work["cantidad"] < 0).sum())
    report["precios_faltantes"] = int(faltante_precio.sum())
    report["precios_invalidos"] = int((~faltante_precio & work["precio"].isna()).sum())
    report["precios_no_positivos"] = int((work["precio"] <= 0).sum())

    valor_determinable = (
        work["cantidad"].notna()
        & work["precio"].notna()
        & (work["cantidad"] >= 0)
        & (work["precio"] > 0)
    )
    work["valor_determinable"] = valor_determinable
    work["valor_total"] = (work["cantidad"] * work["precio"]).where(valor_determinable)
    work["valor_total"] = work["valor_total"].round(2)

    if "valor_total" in df.columns:
        declarado = pd.to_numeric(df["valor_total"], errors="coerce")
        report["valor_total_declarado"] = float(declarado.sum())

    # Identidad de SKU: un código con nombres distintos no tiene identidad demostrable.
    nombres_norm = work["nombre"].map(_texto_llano)
    nombres_por_codigo = (
        pd.DataFrame({"codigo": work["codigo"], "nombre": nombres_norm})
        .groupby("codigo")["nombre"]
        .nunique()
    )
    codigos_conflicto = set(nombres_por_codigo[nombres_por_codigo > 1].index)
    work["identidad_sku_valida"] = ~work["codigo"].isin(codigos_conflicto)
    report["codigos_con_conflicto"] = len(codigos_conflicto)
    report["registros_conflicto_identidad"] = int((~work["identidad_sku_valida"]).sum())

    # Duplicados de clave: mismo código y ubicación con cantidades/precios distintos.
    firma = work["cantidad"].astype(str) + "|" + work["precio"].astype(str)
    work["_firma_clave"] = firma
    grupos = work.groupby(["codigo", "ubicacion"], dropna=False)
    work["duplicado_clave"] = grupos["_firma_clave"].transform("nunique") > 1
    report["registros_duplicado_clave"] = int(work["duplicado_clave"].sum())
    work = work.drop(columns=["_firma_clave"])

    # Duplicados exactos sobre el registro analítico ya normalizado.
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
        or abs(report["valor_total_declarado"] - report["valor_total_recalculado"]) < 0.01
    )

    work.attrs["cleaning_report"] = report

    print("\n=== REPORTE DE LIMPIEZA ===")
    print(f"Filas: {report['filas_entrada']} entrada -> {report['filas_salida']} salida")
    print(
        "Descartes: "
        f"{report['codigos_invalidos']} código inválido, "
        f"{report['duplicados_exactos']} duplicado exacto"
    )
    print(f"Filas con valor no determinable: {report['valor_no_determinable_registros']}")
    print(f"Valor determinable: ${report['valor_total_recalculado']:,.2f}")

    return work
