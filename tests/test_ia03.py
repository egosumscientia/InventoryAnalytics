import io
import json
import time
import tracemalloc
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path

import pandas as pd

from inventory_core import (
    CONTRACT_VERSION,
    AnalysisParameters,
    AnalysisStatus,
    CoreError,
    CoreErrorCode,
    InventoryDataset,
    InventoryRecord,
    InventoryScope,
    StockScope,
    classify_abc,
    clean_inventory,
    generate_alerts,
    simulate_what_if,
    stock_status,
    to_primitive,
)
from scripts import business_analysis, data_clean


def scope(locations=None):
    location_ids = None if locations is None else tuple(locations)
    return InventoryScope(
        tenant_id="tenant-demo",
        plant_id="plant-demo",
        location_ids=location_ids,
    )


def record(codigo, ubicacion="L1", cantidad=1, precio=2, categoria="Cat A", nombre=None):
    return InventoryRecord(
        codigo=codigo,
        nombre=nombre or f"Item {codigo}",
        categoria=categoria,
        ubicacion=ubicacion,
        cantidad=cantidad,
        precio=precio,
    )


def dataset(records, locations=None):
    return InventoryDataset(CONTRACT_VERSION, scope(locations), tuple(records))


class DecouplingTests(unittest.TestCase):
    def test_core_has_no_infrastructure_imports(self):
        core = Path(__file__).resolve().parents[1] / "inventory_core"
        textos = "\n".join(
            path.read_text(encoding="utf-8") for path in core.glob("*.py")
        )
        prohibidos = [
            "import fastapi",
            "from fastapi",
            "import starlette",
            "from starlette",
            "matplotlib",
            "pandas",
            "from scripts",
            "import scripts",
            "import config",
            "from config",
            "os.environ",
            "pathlib",
            "open(",
        ]
        for prohibido in prohibidos:
            self.assertNotIn(prohibido, textos, prohibido)

    def test_contract_version_is_stable_and_serializable(self):
        clean = clean_inventory(dataset([record("SKU-1", cantidad=2, precio=3)]))
        abc = classify_abc(clean)
        stock = stock_status(clean)
        alerts = generate_alerts(clean)
        whatif = simulate_what_if(clean, "Cat A", 10)
        for result in (clean, abc, stock, alerts, whatif):
            self.assertEqual(result.contract_version, CONTRACT_VERSION)
        json.dumps(to_primitive(abc), allow_nan=False)
        json.dumps(to_primitive(whatif), allow_nan=False)

    def test_zero_value_is_not_determinable_and_not_complete(self):
        clean = clean_inventory(dataset([record("SKU-Z", cantidad=0, precio=5)]))
        abc = classify_abc(clean)
        self.assertEqual(abc.status, AnalysisStatus.NOT_DETERMINABLE)
        self.assertFalse(abc.completeness.is_complete)
        self.assertEqual(
            abc.completeness.status, AnalysisStatus.NOT_DETERMINABLE
        )

    def test_scope_is_preserved_and_filtered_explicitly(self):
        ds = dataset(
            [
                record("SKU-1", ubicacion="L1", cantidad=10),
                record("SKU-1", ubicacion="L2", cantidad=5),
            ],
            locations=["L1"],
        )
        clean = clean_inventory(ds)
        self.assertEqual(clean.scope.tenant_id, "tenant-demo")
        self.assertEqual(clean.scope.plant_id, "plant-demo")
        self.assertEqual([r.ubicacion for r in clean.records], ["L1"])
        self.assertEqual(clean.report.registros_fuera_alcance, 1)
        self.assertEqual(len(clean_inventory(ds).records), 1)


class ScopeIsolationTests(unittest.TestCase):
    def test_none_means_all_authorized_locations(self):
        s = scope(None)
        self.assertIsNone(s.location_ids)
        self.assertTrue(s.includes_location("L1"))
        self.assertTrue(s.includes_location("L2"))

    def test_empty_tuple_means_no_locations(self):
        s = scope([])
        self.assertEqual(s.location_ids, ())
        self.assertFalse(s.includes_location("L1"))

    def test_non_empty_collection_is_exclusive(self):
        s = scope(["L1"])
        self.assertEqual(s.location_ids, ("L1",))
        self.assertTrue(s.includes_location("L1"))
        self.assertFalse(s.includes_location("L2"))

    def test_duplicates_are_removed_and_order_preserved(self):
        s = InventoryScope("t", "p", ("L2", "L1", "L2"))
        self.assertEqual(s.location_ids, ("L2", "L1"))

    def test_invalid_location_identifiers_are_rejected(self):
        invalidos = [("",), ("  ",), (None,), (1,), "L1", 123]
        for value in invalidos:
            with self.assertRaises(CoreError) as ctx:
                InventoryScope("t", "p", value)
            self.assertEqual(ctx.exception.code, CoreErrorCode.INVALID_SCOPE)

    def test_empty_scope_does_not_broaden_to_all_locations(self):
        ds = dataset(
            [record("SKU-1", ubicacion="L1", cantidad=10)], locations=[]
        )
        clean = clean_inventory(ds)
        self.assertEqual(clean.records, ())
        self.assertEqual(clean.report.registros_fuera_alcance, 1)
        self.assertEqual(clean.completeness.status, AnalysisStatus.NOT_DETERMINABLE)


class ResidualTests(unittest.TestCase):
    def test_arbitrary_sku_formats_are_accepted_without_merging_prefixes(self):
        clean = clean_inventory(
            dataset(
                [
                    record("P 001", nombre="Uno"),
                    record("P001", ubicacion="L2", nombre="Uno"),
                    record("p-001", ubicacion="L3"),
                    record("PR001", ubicacion="L4"),
                    record("1234", ubicacion="L5"),
                    record("PR12", ubicacion="L6"),
                    record("SKU-42", ubicacion="L7"),
                ]
            )
        )
        codigos = {r.codigo for r in clean.records}
        self.assertEqual(
            codigos,
            {"P 001", "P001", "p-001", "PR001", "1234", "PR12", "SKU-42"},
        )
        self.assertEqual(clean.report.codigos_invalidos, 0)
        self.assertEqual(clean.report.registros_fuera_alcance, 0)

    def test_collision_is_detected_when_same_code_has_different_names(self):
        clean = clean_inventory(
            dataset(
                [
                    record("SKU-1", nombre="Uno"),
                    record("SKU-1", nombre="Dos"),
                    record("SKU-2", cantidad=5),
                ]
            )
        )
        self.assertFalse(all(r.identidad_sku_valida for r in clean.records))
        self.assertEqual(clean.report.codigos_con_conflicto, 1)
        self.assertEqual(clean.completeness.status, AnalysisStatus.PARTIAL)
        stock = {i.codigo: i for i in stock_status(clean).items}
        self.assertFalse(stock["SKU-1"].determinable)
        self.assertIn("Identidad", stock["SKU-1"].motivo)
        self.assertTrue(stock["SKU-2"].determinable)

    def test_invalid_records_make_result_partial_not_complete(self):
        clean = clean_inventory(
            dataset(
                [
                    record("SKU-1", cantidad=10),
                    record("", cantidad=5),
                    record("SKU-2", cantidad=None),
                ]
            )
        )
        abc = classify_abc(clean)
        self.assertEqual(clean.completeness.status, AnalysisStatus.PARTIAL)
        self.assertFalse(clean.completeness.is_complete)
        self.assertLess(clean.completeness.records_coverage_pct, 100.0)
        self.assertEqual(abc.status, AnalysisStatus.PARTIAL)
        self.assertFalse(abc.completeness.is_complete)

    def test_all_valid_records_are_complete(self):
        clean = clean_inventory(
            dataset([record("SKU-1", cantidad=10), record("SKU-2", cantidad=5)])
        )
        abc = classify_abc(clean)
        self.assertEqual(clean.completeness.status, AnalysisStatus.COMPLETE)
        self.assertTrue(abc.completeness.is_complete)
        self.assertEqual(abc.completeness.records_coverage_pct, 100.0)

    def test_stockout_uses_consolidated_sku_scope(self):
        clean = clean_inventory(
            dataset(
                [
                    record("SKU-A", ubicacion="L1", cantidad=10),
                    record("SKU-A", ubicacion="L2", cantidad=0),
                    record("SKU-B", ubicacion="L1", cantidad=0),
                    record("SKU-B", ubicacion="L2", cantidad=0),
                ]
            )
        )
        sku = {i.codigo: i for i in stock_status(clean, StockScope.SKU).items}
        self.assertEqual(sku["SKU-A"].cantidad, 10.0)
        self.assertFalse(sku["SKU-A"].agotado)
        self.assertTrue(sku["SKU-B"].agotado)

        ubicacion = {
            (i.codigo, i.ubicacion): i
            for i in stock_status(clean, StockScope.SKU_LOCATION).items
        }
        self.assertFalse(ubicacion[("SKU-A", "L1")].agotado)
        self.assertTrue(ubicacion[("SKU-A", "L2")].agotado)
        self.assertTrue(ubicacion[("SKU-B", "L1")].agotado)

        alertas_sku = generate_alerts(clean, StockScope.SKU).alerts
        self.assertEqual([a.codigo for a in alertas_sku], ["SKU-B"])
        self.assertEqual(alertas_sku[0].ambito, StockScope.SKU)

        alertas_ubi = generate_alerts(clean, StockScope.SKU_LOCATION).alerts
        self.assertEqual(
            {(a.codigo, a.ubicacion) for a in alertas_ubi},
            {("SKU-A", "L2"), ("SKU-B", "L1"), ("SKU-B", "L2")},
        )
        self.assertTrue(all(a.ambito is StockScope.SKU_LOCATION for a in alertas_ubi))

    def test_negative_quantity_is_not_a_valid_stock_state(self):
        clean = clean_inventory(dataset([record("SKU-N", cantidad=-1)]))
        stock = stock_status(clean, StockScope.SKU)
        item = stock.items[0]
        self.assertFalse(item.determinable)
        self.assertFalse(item.agotado)
        self.assertIsNone(item.cantidad)
        self.assertEqual(stock.status, AnalysisStatus.NOT_DETERMINABLE)

    def test_missing_quantity_makes_stock_not_determinable(self):
        clean = clean_inventory(
            dataset(
                [
                    record("SKU-A", ubicacion="L1", cantidad=10),
                    record("SKU-A", ubicacion="L2", cantidad=None),
                ]
            )
        )
        stock = stock_status(clean, StockScope.SKU)
        item = stock.items[0]
        self.assertFalse(item.determinable)
        self.assertFalse(item.agotado)
        self.assertIsNone(item.cantidad)
        self.assertEqual(stock.status, AnalysisStatus.PARTIAL)


class AdapterEquivalenceTests(unittest.TestCase):
    def _raw(self):
        return pd.DataFrame(
            [
                {
                    "codigo": "P 001",
                    "nombre": "Widget",
                    "categoria": "Cat A",
                    "ubicacion": "L1",
                    "cantidad": 10,
                    "precio": 2,
                },
                {
                    "codigo": "P001",
                    "nombre": "Widget",
                    "categoria": "Cat A",
                    "ubicacion": "L2",
                    "cantidad": 5,
                    "precio": 2,
                },
                {
                    "codigo": "SKU-2",
                    "nombre": "Other",
                    "categoria": "Cat B",
                    "ubicacion": "L1",
                    "cantidad": None,
                    "precio": 10,
                },
            ]
        )

    def test_adapter_matches_core_numerically(self):
        with redirect_stdout(io.StringIO()):
            limpio = data_clean.data_clean(self._raw())
        clean = limpio.attrs["clean_inventory"]
        core_abc = classify_abc(clean)
        adapter_abc = business_analysis.abc_classification(limpio)
        self.assertEqual(core_abc.capital_a_pct, adapter_abc["capital_a_pct"])
        self.assertEqual(core_abc.total_valor, adapter_abc["total_valor"])
        self.assertEqual(core_abc.status.value, adapter_abc["status"])
        core_items = {i.codigo: i for i in core_abc.items}
        adapter_items = {i["codigo"]: i for i in adapter_abc["detalle"]}
        self.assertEqual(set(core_items), set(adapter_items))
        for codigo, item in core_items.items():
            self.assertEqual(item.valor_total, adapter_items[codigo]["valor_total"])
            self.assertEqual(item.clase_abc, adapter_items[codigo]["clase_abc"])

        core_wi = simulate_what_if(clean, "Cat A", 10)
        adapter_wi = business_analysis.simular_what_if(limpio, "Cat A", 10)
        self.assertEqual(
            core_wi.reduccion_valor_existencias,
            adapter_wi["reduccion_valor_existencias"],
        )
        self.assertEqual(core_wi.status.value, adapter_wi["status"])


class ErrorContractTests(unittest.TestCase):
    def test_invalid_scope_is_typed(self):
        with self.assertRaises(CoreError) as ctx:
            InventoryScope(tenant_id="", plant_id="p")
        self.assertEqual(ctx.exception.code, CoreErrorCode.INVALID_SCOPE)

    def test_invalid_contract_version_is_typed(self):
        ds = InventoryDataset("0.0.0", scope(), (record("SKU-1"),))
        with self.assertRaises(CoreError) as ctx:
            clean_inventory(ds)
        self.assertEqual(
            ctx.exception.code, CoreErrorCode.INVALID_CONTRACT_VERSION
        )

        clean = clean_inventory(dataset([record("SKU-1")]))
        invalido = replace(clean, contract_version="0.0.0")
        with self.assertRaises(CoreError) as ctx:
            classify_abc(invalido)
        self.assertEqual(
            ctx.exception.code, CoreErrorCode.INVALID_CONTRACT_VERSION
        )

    def test_invalid_parameters_and_percentages_are_typed(self):
        with self.assertRaises(CoreError) as ctx:
            AnalysisParameters(abc_a_threshold=0.95, abc_b_threshold=0.80)
        self.assertEqual(ctx.exception.code, CoreErrorCode.INVALID_PARAMETERS)

        clean = clean_inventory(dataset([record("SKU-1")]))
        with self.assertRaises(CoreError) as ctx:
            simulate_what_if(clean, "Cat A", 0)
        self.assertEqual(ctx.exception.code, CoreErrorCode.INVALID_PERCENTAGE)
        with self.assertRaises(CoreError) as ctx:
            simulate_what_if(clean, "Cat A", 10, tasa_recuperacion=1.5)
        self.assertEqual(ctx.exception.code, CoreErrorCode.INVALID_RECOVERY_RATE)


class CorePerformanceTests(unittest.TestCase):
    def test_core_time_and_memory(self):
        registros = [
            record(
                f"SKU-{i % 2000}",
                ubicacion=f"L{i % 5}",
                cantidad=(i % 17) if i % 13 else None,
                precio=(i % 11) + 1,
            )
            for i in range(20000)
        ]
        ds = dataset(registros)
        inicio = time.perf_counter()
        with redirect_stdout(io.StringIO()):
            clean = clean_inventory(ds)
            abc = classify_abc(clean)
            stock = stock_status(clean, StockScope.SKU)
        duracion = time.perf_counter() - inicio

        tracemalloc.start()
        with redirect_stdout(io.StringIO()):
            clean_mem = clean_inventory(ds)
            classify_abc(clean_mem)
            stock_status(clean_mem, StockScope.SKU)
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(
            f"\nRendimiento núcleo IA-03: 20000 filas, {duracion:.2f}s de cómputo, "
            f"pico {pico / (1024 * 1024):.1f} MB, {len(abc.items)} SKU, "
            f"{len(stock.items)} estados"
        )
        self.assertLess(duracion, 15.0)
        self.assertLess(pico, 300 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
