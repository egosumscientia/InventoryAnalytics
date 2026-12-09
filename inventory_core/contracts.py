"""Contratos tipados y versionados del núcleo analítico.

El núcleo no lee archivos, variables de entorno, bases de datos ni frameworks web.
Todas las unidades son explícitas: cantidades en unidades, precios y valores en moneda,
participaciones y coberturas en porcentaje (0-100).
"""

from dataclasses import asdict, dataclass, is_dataclass
from enum import Enum
from typing import Any, Dict, Optional, Tuple

CONTRACT_VERSION = "1.0.0"

CATEGORIA_SIN_DEFINIR = "Sin categoría"
NOMBRE_SIN_DEFINIR = "Sin nombre"
UBICACION_SIN_DEFINIR = "Sin ubicación"
CATEGORIA_OTROS = "Otros"


class AnalysisStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    NOT_DETERMINABLE = "not_determinable"


class StockScope(str, Enum):
    SKU = "sku"
    SKU_LOCATION = "sku_location"


class CoreErrorCode(str, Enum):
    INVALID_CONTRACT_VERSION = "invalid_contract_version"
    INVALID_SCOPE = "invalid_scope"
    INVALID_PARAMETERS = "invalid_parameters"
    EMPTY_DATASET = "empty_dataset"
    INVALID_PERCENTAGE = "invalid_percentage"
    INVALID_RECOVERY_RATE = "invalid_recovery_rate"


class CoreError(Exception):
    """Error tipado del núcleo, independiente del transporte HTTP."""

    def __init__(
        self,
        code: CoreErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "details": self.details,
        }


@dataclass(frozen=True)
class InventoryScope:
    """
    Ámbito industrial explícito. No se infiere del contenido de los registros.

    - ``location_ids=None``: todas las ubicaciones previamente autorizadas.
    - ``location_ids=()``: ninguna ubicación.
    - Colección no vacía: exclusivamente las ubicaciones indicadas.
    """

    tenant_id: str
    plant_id: str
    location_ids: Optional[Tuple[str, ...]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.tenant_id, str) or not self.tenant_id.strip():
            raise CoreError(CoreErrorCode.INVALID_SCOPE, "tenant_id es obligatorio.")
        if not isinstance(self.plant_id, str) or not self.plant_id.strip():
            raise CoreError(CoreErrorCode.INVALID_SCOPE, "plant_id es obligatorio.")
        object.__setattr__(self, "tenant_id", self.tenant_id.strip())
        object.__setattr__(self, "plant_id", self.plant_id.strip())

        if self.location_ids is None:
            return
        if not isinstance(self.location_ids, (tuple, list, set, frozenset)):
            raise CoreError(
                CoreErrorCode.INVALID_SCOPE,
                "location_ids debe ser None o una colección de identificadores.",
            )
        ubicaciones = []
        vistas = set()
        for raw in self.location_ids:
            if not isinstance(raw, str):
                raise CoreError(
                    CoreErrorCode.INVALID_SCOPE,
                    f"Identificador de ubicación inválido: {raw!r}.",
                )
            limpio = raw.strip()
            if not limpio:
                raise CoreError(
                    CoreErrorCode.INVALID_SCOPE,
                    "Los identificadores de ubicación no pueden estar vacíos.",
                )
            if limpio not in vistas:
                vistas.add(limpio)
                ubicaciones.append(limpio)
        object.__setattr__(self, "location_ids", tuple(ubicaciones))

    def includes_location(self, location: str) -> bool:
        if not isinstance(location, str):
            raise CoreError(
                CoreErrorCode.INVALID_SCOPE,
                f"Ubicación inválida: {location!r}.",
            )
        if self.location_ids is None:
            return True
        return location.strip() in self.location_ids


@dataclass(frozen=True)
class InventoryRecord:
    codigo: str
    nombre: str
    categoria: str
    ubicacion: str
    cantidad: Optional[float]
    precio: Optional[float]
    # Valor declarado por el origen; el núcleo siempre lo recalcula y solo lo usa para
    # conciliación. No se confía en él para cálculos.
    valor_total: Optional[float] = None


@dataclass(frozen=True)
class InventoryDataset:
    contract_version: str
    scope: InventoryScope
    records: Tuple[InventoryRecord, ...]


@dataclass(frozen=True)
class AnalysisParameters:
    abc_a_threshold: float = 0.80
    abc_b_threshold: float = 0.95
    severity_high: float = 0.05
    severity_medium: float = 0.02

    def __post_init__(self) -> None:
        if not (0.0 < self.abc_a_threshold < self.abc_b_threshold <= 1.0):
            raise CoreError(
                CoreErrorCode.INVALID_PARAMETERS,
                "Los umbrales ABC deben cumplir 0 < A < B <= 1.",
            )
        if not (0.0 <= self.severity_medium <= self.severity_high <= 1.0):
            raise CoreError(
                CoreErrorCode.INVALID_PARAMETERS,
                "Los umbrales de severidad deben cumplir 0 <= media <= alta <= 1.",
            )


@dataclass(frozen=True)
class NonDeterminable:
    code: str
    message: str
    required_inputs: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Completeness:
    status: AnalysisStatus
    is_complete: bool
    total_records: int
    analyzed_records: int
    excluded_records: int
    records_coverage_pct: float
    value_coverage_pct: Optional[float]
    reasons: Tuple[NonDeterminable, ...] = ()


@dataclass(frozen=True)
class CleaningReport:
    filas_entrada: int
    registros_fuera_alcance: int
    codigos_invalidos: int
    duplicados_exactos: int
    filas_salida: int
    codigos_con_conflicto: int
    registros_conflicto_identidad: int
    registros_duplicado_clave: int
    categorias_faltantes: int
    nombres_faltantes: int
    ubicaciones_faltantes: int
    cantidades_faltantes: int
    cantidades_invalidas: int
    cantidades_negativas: int
    precios_faltantes: int
    precios_invalidos: int
    precios_no_positivos: int
    valor_total_declarado: Optional[float]
    valor_total_recalculado: float
    valor_no_determinable_registros: int
    conciliacion_filas: bool
    conciliacion_valor: bool


@dataclass(frozen=True)
class CleanRecord:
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
    identidad_sku_valida: bool
    duplicado_clave: bool


@dataclass(frozen=True)
class CleanInventory:
    contract_version: str
    scope: InventoryScope
    records: Tuple[CleanRecord, ...]
    report: CleaningReport
    completeness: Completeness


@dataclass(frozen=True)
class ABCThresholds:
    a: float
    b: float


@dataclass(frozen=True)
class ABCItem:
    codigo: str
    nombre: str
    categoria: str
    cantidad: Optional[float]
    precio: Optional[float]
    valor_total: Optional[float]
    participacion: Optional[float]
    participacion_acum: Optional[float]
    clase_abc: str
    ubicaciones: Tuple[str, ...]
    n_registros: int


@dataclass(frozen=True)
class ABCResult:
    contract_version: str
    scope: InventoryScope
    status: AnalysisStatus
    completeness: Completeness
    items: Tuple[ABCItem, ...]
    capital_a_pct: float
    total_valor: float
    total_valor_determinable: float
    thresholds: ABCThresholds
    non_determinable: Tuple[NonDeterminable, ...] = ()


@dataclass(frozen=True)
class StockLocation:
    ubicacion: str
    cantidad: Optional[float]
    valor_total: Optional[float]
    determinable: bool


@dataclass(frozen=True)
class StockItem:
    codigo: str
    nombre: str
    categoria: str
    ambito: StockScope
    ubicacion: Optional[str]
    cantidad: Optional[float]
    precio: Optional[float]
    valor_total: Optional[float]
    locations: Tuple[StockLocation, ...]
    determinable: bool
    agotado: bool
    motivo: Optional[str]


@dataclass(frozen=True)
class StockResult:
    contract_version: str
    scope: InventoryScope
    stock_scope: StockScope
    status: AnalysisStatus
    completeness: Completeness
    items: Tuple[StockItem, ...]
    non_determinable: Tuple[NonDeterminable, ...] = ()


@dataclass(frozen=True)
class Alert:
    tipo: str
    ambito: StockScope
    ubicacion: Optional[str]
    codigo: str
    nombre: str
    categoria: str
    cantidad: Optional[float]
    precio: Optional[float]
    valor_total: Optional[float]
    impacto_relativo: Optional[float]
    severidad: str
    detalle: str
    prioridad_valor: float
    recomendacion: str


@dataclass(frozen=True)
class AlertResult:
    contract_version: str
    scope: InventoryScope
    stock_scope: StockScope
    status: AnalysisStatus
    completeness: Completeness
    alerts: Tuple[Alert, ...]
    non_determinable: Tuple[NonDeterminable, ...]
    total_valor: float
    severity_high: float
    severity_medium: float


@dataclass(frozen=True)
class WhatIfItem:
    codigo: str
    nombre: str
    categoria: str
    cantidad: Optional[float]
    precio: Optional[float]
    valor_total: Optional[float]


@dataclass(frozen=True)
class WhatIfResult:
    contract_version: str
    scope: InventoryScope
    status: AnalysisStatus
    completeness: Completeness
    categoria: str
    porcentaje_reduccion: float
    top_n: Optional[int]
    reduccion_valor_existencias: float
    capital_recuperable_efectivo: Optional[float]
    capital_recuperable_determinable: bool
    motivo_capital: Optional[str]
    valor_actual_categoria: float
    valor_estimado_post: float
    items: Tuple[WhatIfItem, ...]
    supuestos: str
    non_determinable: Tuple[NonDeterminable, ...] = ()


def to_primitive(value: Any) -> Any:
    """Convierte contratos a estructuras JSON-serializables, sin dependencias web."""
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {
            clave: to_primitive(valor) for clave, valor in asdict(value).items()
        }
    if isinstance(value, dict):
        return {str(k): to_primitive(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_primitive(v) for v in value]
    return value
