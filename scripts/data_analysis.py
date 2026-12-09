import matplotlib

matplotlib.use("Agg")  # backend sin GUI para servidores y pruebas
import matplotlib.pyplot as plt
import pandas as pd

import config
from config import REPORTS_PATH
from scripts import data_clean


def analizar_inventario(df: pd.DataFrame) -> None:
    """
    Análisis principal para columnas:
    codigo, nombre, cantidad, precio, categoria, ubicacion, valor_total
    """
    print("\n=== ANÁLISIS AVANZADO DE INVENTARIO ===")

    # --- Análisis de Stock ---
    print("\n--- Análisis de Stock ---")
    stock_bajo(df, umbral=config.STOCK_BAJO_UMBRAL)
    stock_alto(df, umbral=config.STOCK_ALTO_UMBRAL)
    promedio_stock_categoria(df)
    productos_sin_stock(df)

    # --- Análisis Económico ---
    print("\n--- Análisis Económico ---")
    valor_total_categoria(df)
    productos_mas_costosos(df, n=5)
    valor_min_max(df)

    # --- Visualizaciones ---
    print("\n--- Visualizaciones ---")
    grafico_distribucion_stock(df)
    grafico_valor_categoria(df)


# ========== FUNCIONES DE ANÁLISIS ==========
def stock_bajo(df: pd.DataFrame, umbral: int) -> None:
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    bajo = df[cantidades.notna() & (cantidades < umbral)][
        ["codigo", "nombre", "cantidad"]
    ]
    print(f"\nProductos con menos de {umbral} unidades (referencia descriptiva):")
    print(bajo.to_string(index=False))


def stock_alto(df: pd.DataFrame, umbral: int) -> None:
    """
    Referencia descriptiva por unidades. No clasifica sobre-stock: para eso se requieren
    cobertura en días y costo de posesión.
    """
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    alto = df[cantidades.notna() & (cantidades > umbral)][
        ["codigo", "nombre", "cantidad"]
    ]
    print(f"\nProductos con más de {umbral} unidades (referencia descriptiva):")
    print(alto.to_string(index=False))


def promedio_stock_categoria(df: pd.DataFrame) -> None:
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    promedio = df.assign(_cantidad=cantidades).groupby("categoria")["_cantidad"].mean().round(1)
    print("\nPromedio de unidades por categoría:")
    print(promedio.to_string())


def productos_sin_stock(df: pd.DataFrame) -> None:
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    sin_stock = df[cantidades.notna() & (cantidades == 0)][["codigo", "nombre"]]
    if not sin_stock.empty:
        print(
            "\nRegistros con cantidad 0 (vista por ubicación; "
            "el agotamiento consolidado se evalúa en las alertas):"
        )
        print(sin_stock.to_string(index=False))
    else:
        print("\nNo hay productos agotados en el inventario.")


def valor_total_categoria(df: pd.DataFrame) -> None:
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    precios = pd.to_numeric(df["precio"], errors="coerce")
    valor = (cantidades * precios).where(
        cantidades.notna() & precios.notna() & (cantidades >= 0) & (precios > 0)
    )
    total = valor.groupby(df["categoria"]).sum()
    print("\nValor total del inventario por categoría:")
    print(total.to_string())


def productos_mas_costosos(df: pd.DataFrame, n: int) -> None:
    precios = pd.to_numeric(df["precio"], errors="coerce")
    validos = df[precios.notna() & (precios > 0)].copy()
    validos["_precio"] = precios[validos.index]
    costosos = validos.nlargest(n, "_precio")[["codigo", "nombre", "_precio"]]
    costosos = costosos.rename(columns={"_precio": "precio"})
    print(f"\nTop {n} productos más costosos:")
    print(costosos.to_string(index=False))


def valor_min_max(df: pd.DataFrame) -> None:
    precios = pd.to_numeric(df["precio"], errors="coerce")
    validos = df[precios.notna() & (precios > 0)]
    if validos.empty:
        print("\nProducto más económico:")
        print("Sin datos disponibles")
        print("\nProducto más costoso:")
        print("Sin datos disponibles")
        return

    idx_min = precios[validos.index].idxmin()
    idx_max = precios[validos.index].idxmax()
    min_valor = df.loc[idx_min][["codigo", "nombre", "precio"]]
    max_valor = df.loc[idx_max][["codigo", "nombre", "precio"]]
    print("\nProducto más económico:")
    print(min_valor.to_string())
    print("\nProducto más costoso:")
    print(max_valor.to_string())


# ========== VISUALIZACIONES ==========
def grafico_distribucion_stock(df: pd.DataFrame) -> None:
    """
    Histograma de distribución de stock con configuración auto-contenida.
    """
    plt.figure(figsize=(12, 7), dpi=120, facecolor="white")

    # Limpieza de datos robusta
    df = df.copy()
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce")
    datos = df[df["cantidad"].notna() & (df["cantidad"] >= 0)]["cantidad"]

    if datos.empty:
        print("⚠ Datos insuficientes para generar histograma de stock (0 registros válidos).")
        return

    # Configuración manual de estilo
    plt.rcParams.update(
        {
            "axes.facecolor": "white",
            "axes.edgecolor": "0.3",
            "axes.grid": True,
            "grid.alpha": 0.3,
            "grid.linestyle": ":",
            "font.family": "sans-serif",
        }
    )

    # Histograma
    n_bins = min(15, len(datos.unique()))
    plt.hist(
        datos,
        bins=n_bins,
        color="#3498db",
        edgecolor="#ecf0f1",
        alpha=0.85,
        linewidth=1.5,
    )

    # Líneas de referencia
    mediana = datos.median()
    q75 = datos.quantile(0.75)

    plt.axvline(
        mediana,
        color="#e74c3c",
        linestyle="--",
        linewidth=1.5,
        label=f"Mediana ({mediana:.0f} uds)",
    )
    plt.axvline(
        q75,
        color="#f39c12",
        linestyle=":",
        linewidth=1.5,
        label=f"75% Percentil ({q75:.0f} uds)",
    )

    plt.title(
        "Distribución de Stock\nAnálisis Cuantitativo",
        fontsize=14,
        pad=20,
        color="#2c3e50",
        fontweight="bold",
    )
    plt.xlabel("Unidades en Stock", fontsize=12, labelpad=10, color="#2c3e50")
    plt.ylabel("Número de Productos", fontsize=12, labelpad=10, color="#2c3e50")

    legend = plt.legend(frameon=True, facecolor="white")
    for text in legend.get_texts():
        text.set_color("#2c3e50")

    REPORTS_PATH.mkdir(parents=True, exist_ok=True)
    filepath = REPORTS_PATH / "stock_analizado_confiable.png"
    plt.savefig(filepath, bbox_inches="tight", dpi=300)
    plt.close()

    print(f"✅ Gráfico generado en:\n{filepath.absolute()}")


def grafico_valor_categoria(df: pd.DataFrame) -> None:
    """
    Barras horizontales con valor total por categoría, filtrando valores inválidos.
    """
    plt.figure(figsize=(12, 7), dpi=120)

    df = df.copy()
    df["precio"] = pd.to_numeric(df["precio"], errors="coerce")
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce")
    df["valor_total"] = (df["cantidad"] * df["precio"]).where(
        df["cantidad"].notna()
        & df["precio"].notna()
        & (df["cantidad"] >= 0)
        & (df["precio"] > 0)
    )

    pares = df["categoria"].map(data_clean.normalizar_categoria)
    df["_categoria_clave"] = [item[1] for item in pares]
    df["_categoria_etiqueta"] = [item[0] for item in pares]

    resumen = (
        df.dropna(subset=["valor_total"])
        .groupby("_categoria_clave")
        .agg(
            valor_total=("valor_total", "sum"),
            etiqueta=("_categoria_etiqueta", lambda s: s.mode().iloc[0]),
        )
        .sort_values("valor_total", ascending=False)
    )
    resumen = resumen[resumen["valor_total"] > 0]
    if resumen.empty:
        print("No hay valores determinables para graficar por categoría.")
        plt.close()
        return

    top = resumen.head(config.TOP_CATEGORIAS_GRAFICO).copy()
    resto = resumen.iloc[config.TOP_CATEGORIAS_GRAFICO:]
    if not resto.empty:
        valor_resto = float(resto["valor_total"].sum())
        existente = top.index[top["etiqueta"] == config.CATEGORIA_OTROS]
        if len(existente) > 0:
            top.loc[existente[0], "valor_total"] += valor_resto
        else:
            otros = pd.DataFrame(
                {
                    "valor_total": [valor_resto],
                    "etiqueta": [config.CATEGORIA_OTROS],
                },
                index=["__otros__"],
            )
            top = pd.concat([top, otros])

    datos = top.set_index("etiqueta")["valor_total"].sort_values()

    ax = datos.plot(
        kind="barh",
        color="#2ca02c",
        edgecolor="white",
        alpha=0.8,
        width=0.85,
    )

    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"${x / 1000:,.1f}K"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )
    )

    plt.title("Valor Real por Categoría (miles USD)", pad=20, fontweight="bold")
    plt.xlabel("Valor Total (USD)", labelpad=10)
    plt.grid(axis="x", linestyle=":", alpha=0.3)
    plt.tight_layout()

    filepath = REPORTS_PATH / "valor_categoria_real.png"
    plt.savefig(filepath, bbox_inches="tight", dpi=300, facecolor="white")
    plt.close()

    print(f"✅ Gráfico de categorías guardado en: {filepath.absolute()}")
