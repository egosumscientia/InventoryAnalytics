import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import config
from config import DATA_PATH, REPORTS_PATH
from inventory_core import CoreError
from scripts import business_analysis, data_analysis, data_clean, data_load, persistence

app = FastAPI(title="AI Inventory Management")

# Montajes de estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")
REPORTS_PATH.mkdir(parents=True, exist_ok=True)
app.mount("/reports", StaticFiles(directory=str(REPORTS_PATH)), name="reports")
templates = Jinja2Templates(directory="templates")

# Un solo escritor por proceso; los despliegues multiproceso requieren coordinación externa.
_UPLOAD_LOCK = threading.Lock()
_CHUNK_SIZE = 1024 * 1024


def _load_clean_inventory() -> pd.DataFrame:
    """
    Centraliza la carga/limpieza para reutilizar en los endpoints de analisis.
    """
    try:
        return business_analysis.load_clean_inventory()
    except CoreError as exc:
        raise HTTPException(status_code=400, detail=exc.to_dict())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover - FastAPI maneja la respuesta
        raise HTTPException(
            status_code=500,
            detail=f"Error al preparar datos de inventario: {exc}",
        )


def _resumen_calidad(df: pd.DataFrame) -> dict:
    reporte = df.attrs.get("cleaning_report", {})
    cantidades = pd.to_numeric(df["cantidad"], errors="coerce")
    stock_promedio = cantidades.mean()
    return {
        "Total Productos": int(len(df)),
        "SKUs": int(df["codigo"].nunique()),
        "Categorías": int(df["categoria"].nunique()),
        "Stock Promedio": round(float(stock_promedio), 2)
        if not pd.isna(stock_promedio)
        else None,
        "Valor Total": f"${df['valor_total'].sum():,.2f}",
        "Valor No Determinable (registros)": int(
            df.attrs.get("cleaning_report", {}).get(
                "valor_no_determinable_registros", 0
            )
        ),
        "Calidad de Datos": reporte,
    }


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    charts = [p.name for p in REPORTS_PATH.glob("*.png")] if REPORTS_PATH.exists() else []

    summary_file = REPORTS_PATH / "latest_summary.json"
    if summary_file.exists():
        with open(summary_file, "r", encoding="utf-8") as f:
            summary = json.load(f)
    else:
        summary = {
            "Total Productos": 0,
            "Categorías": 0,
            "Stock Promedio": 0,
            "Valor Total": "$0",
        }

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"summary": summary, "charts": charts},
    )


@app.get("/upload", response_class=HTMLResponse)
def upload_page(request: Request):
    return templates.TemplateResponse(request, "upload.html")


@app.post("/upload", response_class=HTMLResponse)
async def upload_file(request: Request, file: UploadFile):
    DATA_PATH.mkdir(parents=True, exist_ok=True)
    REPORTS_PATH.mkdir(parents=True, exist_ok=True)

    original_name = file.filename or ""
    safe_name = Path(original_name).name  # elimina rutas/../
    ext = Path(safe_name).suffix.lower()

    if not safe_name or safe_name in {".", ".."}:
        raise HTTPException(status_code=400, detail="Nombre de archivo inválido.")
    if ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Extensión no permitida ({ext}). Usa: csv, xlsx u ods.",
        )

    file_path = DATA_PATH / safe_name
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{safe_name}.",
            suffix=ext,
            dir=DATA_PATH,
            delete=False,
        ) as handle:
            temporal = Path(handle.name)
            tamano = 0
            while True:
                chunk = await file.read(_CHUNK_SIZE)
                if not chunk:
                    break
                tamano += len(chunk)
                if tamano > config.MAX_UPLOAD_SIZE_BYTES:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "El archivo supera el límite de "
                            f"{config.MAX_UPLOAD_SIZE_BYTES / (1024 * 1024):.0f} MB."
                        ),
                    )
                handle.write(chunk)
            if tamano == 0:
                raise HTTPException(status_code=400, detail="El archivo está vacío.")
            handle.flush()
            os.fsync(handle.fileno())

        with _UPLOAD_LOCK:
            df = data_load.load_data(temporal)
            df = data_clean.data_clean(df)
            if df.empty:
                raise ValueError(
                    "El archivo no contiene filas con código canónico válido."
                )
            data_analysis.analizar_inventario(df)
            os.replace(temporal, file_path)
            temporal = None

        charts = [p.name for p in REPORTS_PATH.glob("*.png")]
        summary = _resumen_calidad(df)
        summary["Procedencia"] = {
            "archivo": safe_name,
            "sha256": persistence.sha256_file(file_path),
            "fecha_utc": persistence.utc_now_iso(),
            "esquema": "IA-02",
        }
        summary["Umbrales"] = {
            "abc_a": config.ABC_A_THRESHOLD,
            "abc_b": config.ABC_B_THRESHOLD,
            "severidad_alta": config.SEVERIDAD_ALTA,
            "severidad_media": config.SEVERIDAD_MEDIA,
        }

        persistence.atomic_write_text(
            REPORTS_PATH / "latest_run.txt", json.dumps(charts, ensure_ascii=False)
        )
        persistence.atomic_write_json(REPORTS_PATH / "latest_summary.json", summary)

    except HTTPException:
        raise
    except CoreError as exc:
        raise HTTPException(status_code=400, detail=exc.to_dict())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error al procesar el archivo: {exc}")
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()

    return templates.TemplateResponse(
        request,
        "results.html",
        {"filename": safe_name, "summary": summary},
    )


@app.get("/analysis/abc")
def analysis_abc(
    a_threshold: Annotated[float | None, Query(gt=0, lt=1)] = None,
    b_threshold: Annotated[float | None, Query(gt=0, lt=1)] = None,
):
    df = _load_clean_inventory()
    try:
        return business_analysis.abc_classification(
            df, a_threshold=a_threshold, b_threshold=b_threshold
        )
    except CoreError as exc:
        raise HTTPException(status_code=400, detail=exc.to_dict())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/analysis/alerts")
def analysis_alerts(
    top: Annotated[int | None, Query(ge=1)] = None,
    ambito: Annotated[str, Query(pattern="^(sku|sku_location)$")] = "sku",
):
    """
    Devuelve alertas factuales priorizadas. `ambito` distingue SKU consolidado y
    SKU-ubicación. Si no se especifica `top`, devuelve todas.
    """
    df = _load_clean_inventory()
    try:
        return business_analysis.generar_alertas(
            df, top_n=top, stock_scope=ambito
        )
    except CoreError as exc:
        raise HTTPException(status_code=400, detail=exc.to_dict())


@app.get("/analysis/what-if")
def analysis_what_if(
    categoria: Annotated[str, Query(min_length=1)],
    porcentaje_reduccion: Annotated[float, Query(gt=0, le=100)],
    top_n: Annotated[int | None, Query(gt=0, le=1000)] = None,
    tasa_recuperacion: Annotated[float | None, Query(ge=0, le=1)] = None,
):
    df = _load_clean_inventory()
    try:
        return business_analysis.simular_what_if(
            df,
            categoria,
            porcentaje_reduccion,
            top_n=top_n,
            tasa_recuperacion=tasa_recuperacion,
        )
    except CoreError as exc:
        raise HTTPException(status_code=400, detail=exc.to_dict())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
