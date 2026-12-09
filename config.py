import os
from pathlib import Path

from inventory_core.contracts import (
    CATEGORIA_OTROS,
    CATEGORIA_SIN_DEFINIR,
    NOMBRE_SIN_DEFINIR,
    UBICACION_SIN_DEFINIR,
)

# Root of the project
BASE_DIR = Path(__file__).resolve().parent


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} debe ser numérico; se recibió {raw!r}.") from exc


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} debe ser entero; se recibió {raw!r}.") from exc


# Allow overriding paths via environment variables for portability
DATA_PATH = Path(os.getenv("INVENTORY_DATA_PATH", BASE_DIR / "data"))
REPORTS_PATH = Path(os.getenv("INVENTORY_REPORTS_PATH", BASE_DIR / "reports"))

# Límites y umbrales configurables (H-10)
ABC_A_THRESHOLD = _env_float("ABC_A_THRESHOLD", 0.80)
ABC_B_THRESHOLD = _env_float("ABC_B_THRESHOLD", 0.95)
if not (0.0 < ABC_A_THRESHOLD < ABC_B_THRESHOLD <= 1.0):
    raise ValueError(
        "Los umbrales ABC deben cumplir 0 < ABC_A_THRESHOLD < ABC_B_THRESHOLD <= 1."
    )

SEVERIDAD_ALTA = _env_float("SEVERIDAD_ALTA", 0.05)
SEVERIDAD_MEDIA = _env_float("SEVERIDAD_MEDIA", 0.02)
if not (0.0 <= SEVERIDAD_MEDIA <= SEVERIDAD_ALTA <= 1.0):
    raise ValueError(
        "Los umbrales de severidad deben cumplir 0 <= SEVERIDAD_MEDIA <= SEVERIDAD_ALTA <= 1."
    )

STOCK_BAJO_UMBRAL = _env_int("STOCK_BAJO_UMBRAL", 10)
STOCK_ALTO_UMBRAL = _env_int("STOCK_ALTO_UMBRAL", 100)
MAX_UPLOAD_SIZE_BYTES = _env_int("MAX_UPLOAD_SIZE_BYTES", 20 * 1024 * 1024)
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".ods"}
TOP_CATEGORIAS_GRAFICO = _env_int("TOP_CATEGORIAS_GRAFICO", 8)
if STOCK_BAJO_UMBRAL < 0 or STOCK_ALTO_UMBRAL < 0:
    raise ValueError("Los umbrales descriptivos de stock no pueden ser negativos.")
if MAX_UPLOAD_SIZE_BYTES <= 0:
    raise ValueError("MAX_UPLOAD_SIZE_BYTES debe ser positivo.")
if TOP_CATEGORIAS_GRAFICO < 1:
    raise ValueError("TOP_CATEGORIAS_GRAFICO debe ser al menos 1.")

# Identidad del adaptador de laboratorio; FactoryTwin aporta su propio ámbito.
LAB_TENANT_ID = os.getenv("INVENTORY_TENANT_ID", "lab")
LAB_PLANT_ID = os.getenv("INVENTORY_PLANT_ID", "lab")
