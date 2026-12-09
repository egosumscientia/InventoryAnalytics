import io
import json
import os
import tempfile
import time
import tracemalloc
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

from inventory_core import CoreError
from scripts import business_analysis, data_clean, persistence


def frame(rows):
    return pd.DataFrame(rows)


def clean(rows):
    with redirect_stdout(io.StringIO()):
        return data_clean.data_clean(frame(rows))


def base_row(**overrides):
    row = {
        "codigo": "P001",
        "nombre": "Widget",
        "categoria": "Cat A",
        "ubicacion": "L1",
        "cantidad": 10,
        "precio": 2,
    }
    row.update(overrides)
    return row


class DataCleanTests(unittest.TestCase):
    def test_code_normalization_is_non_destructive(self):
        df = clean(
            [
                base_row(codigo="P 001"),
                base_row(codigo="p-001", ubicacion="L2"),
                base_row(codigo="PR001"),
                base_row(codigo="1234"),
                base_row(codigo="PR12"),
                base_row(codigo="SKU-42"),
            ]
        )
        # No hay restricciones de prefijo/longitud; solo se eliminan espacios internos.
        self.assertEqual(
            set(df["codigo"]),
            {"P 001", "p-001", "PR001", "1234", "PR12", "SKU-42"},
        )
        self.assertEqual(df.attrs["cleaning_report"]["codigos_invalidos"], 0)
        self.assertEqual(df.attrs["cleaning_report"]["filas_salida"], 6)

    def test_empty_code_is_invalid_and_counted(self):
        df = clean([base_row(codigo="   "), base_row(codigo="P002")])
        self.assertEqual(set(df["codigo"]), {"P002"})
        self.assertEqual(df.attrs["cleaning_report"]["codigos_invalidos"], 1)

    def test_missing_and_negative_quantity_are_not_imputed_to_zero(self):
        df = clean(
            [
                base_row(codigo="P001", cantidad="N/A"),
                base_row(codigo="P002", cantidad=-3),
                base_row(codigo="P003", cantidad=0),
            ]
        )
        report = df.attrs["cleaning_report"]
        p1 = df[df["codigo"] == "P001"].iloc[0]
        p2 = df[df["codigo"] == "P002"].iloc[0]
        self.assertTrue(pd.isna(p1["cantidad"]))
        self.assertFalse(bool(p1["valor_determinable"]))
        self.assertEqual(p2["cantidad"], -3)
        self.assertFalse(bool(p2["valor_determinable"]))
        self.assertEqual(report["cantidades_invalidas"], 1)
        self.assertEqual(report["cantidades_negativas"], 1)
        self.assertEqual(report["valor_no_determinable_registros"], 2)

    def test_missing_category_is_explicit_not_dropped(self):
        df = clean([base_row(categoria=None)])
        self.assertEqual(df.iloc[0]["categoria"], "Sin categoría")
        self.assertEqual(df.attrs["cleaning_report"]["categorias_faltantes"], 1)
        self.assertEqual(len(df), 1)

    def test_exact_duplicates_are_removed_and_counted(self):
        df = clean([base_row(), base_row()])
        self.assertEqual(len(df), 1)
        self.assertEqual(df.attrs["cleaning_report"]["duplicados_exactos"], 1)
        self.assertTrue(df.attrs["cleaning_report"]["conciliacion_filas"])

    def test_duplicate_key_with_different_values_is_flagged(self):
        df = clean([base_row(cantidad=10), base_row(cantidad=11)])
        self.assertEqual(len(df), 2)
        self.assertTrue(bool(df["duplicado_clave"].all()))
        self.assertEqual(
            df.attrs["cleaning_report"]["registros_duplicado_clave"], 2
        )

    def test_code_conflict_marks_identity_not_determinable(self):
        df = clean(
            [
                base_row(nombre="Widget"),
                base_row(nombre="Other", ubicacion="L2"),
            ]
        )
        self.assertFalse(bool(df["identidad_sku_valida"].any()))
        report = df.attrs["cleaning_report"]
        self.assertEqual(report["codigos_con_conflicto"], 1)
        self.assertEqual(report["registros_conflicto_identidad"], 2)

    def test_valor_total_is_always_recomputed(self):
        df = clean([base_row(cantidad=2, precio=3, valor_total=9999)])
        self.assertEqual(df.iloc[0]["valor_total"], 6.0)
        report = df.attrs["cleaning_report"]
        self.assertEqual(report["valor_total_declarado"], 9999.0)
        self.assertEqual(report["valor_total_recalculado"], 6.0)
        self.assertFalse(report["conciliacion_valor"])

    def test_category_normalization(self):
        label, key = data_clean.normalizar_categoria("  Electrónica ")
        self.assertEqual(label, "Electrónica")
        self.assertEqual(key, "electronica")
        _, key2 = data_clean.normalizar_categoria("electronica")
        self.assertEqual(key, key2)

    def test_category_labels_are_unified(self):
        df = clean(
            [
                base_row(codigo="P001", categoria="Electrónica"),
                base_row(codigo="P002", categoria="electronica"),
            ]
        )
        self.assertEqual(set(df["categoria"]), {"Electrónica"})


class AbcTests(unittest.TestCase):
    def test_single_item_over_a_threshold_is_class_a(self):
        df = clean([base_row(cantidad=1, precio=90)])
        result = business_analysis.abc_classification(df)
        self.assertEqual(result["detalle"][0]["clase_abc"], "A")
        self.assertEqual(result["capital_a_pct"], 100.0)

    def test_abc_aggregates_by_sku_across_locations(self):
        df = clean(
            [
                base_row(codigo="P001", ubicacion="L1", cantidad=10, precio=2),
                base_row(codigo="P001", ubicacion="L2", cantidad=5, precio=2),
                base_row(codigo="P002", cantidad=1, precio=10),
            ]
        )
        result = business_analysis.abc_classification(df)
        by_code = {item["codigo"]: item for item in result["detalle"]}
        self.assertEqual(by_code["P001"]["cantidad"], 15.0)
        self.assertEqual(by_code["P001"]["valor_total"], 30.0)
        self.assertEqual(by_code["P001"]["n_registros"], 2)
        self.assertEqual(by_code["P001"]["ubicaciones"], ["L1", "L2"])

    def test_crossing_item_is_included_in_a(self):
        # 50 + 31 cruza el 80 %: el segundo ítem pertenece a A.
        df = clean(
            [
                base_row(codigo="P001", cantidad=50, precio=1),
                base_row(codigo="P002", cantidad=31, precio=1),
                base_row(codigo="P003", cantidad=19, precio=1),
            ]
        )
        result = business_analysis.abc_classification(df)
        classes = {item["codigo"]: item["clase_abc"] for item in result["detalle"]}
        self.assertEqual(classes["P001"], "A")
        self.assertEqual(classes["P002"], "A")
        self.assertEqual(classes["P003"], "B")
        self.assertEqual(result["capital_a_pct"], 81.0)

    def test_abc_matches_independent_manual_calculation(self):
        valores = [("P001", 50.0), ("P002", 31.0), ("P003", 19.0)]
        df = clean(
            [
                base_row(codigo=codigo, cantidad=valor, precio=1)
                for codigo, valor in valores
            ]
        )
        result = business_analysis.abc_classification(df)
        total = sum(valor for _, valor in valores)
        previo = 0.0
        esperado = {}
        for codigo, valor in valores:
            if previo < 0.80:
                esperado[codigo] = "A"
            elif previo < 0.95:
                esperado[codigo] = "B"
            else:
                esperado[codigo] = "C"
            previo += valor / total
        obtenido = {x["codigo"]: x["clase_abc"] for x in result["detalle"]}
        self.assertEqual(obtenido, esperado)
        self.assertAlmostEqual(sum(x["participacion"] for x in result["detalle"]), 1.0)

    def test_ties_are_ordered_by_code(self):
        df = clean(
            [
                base_row(codigo="P002", cantidad=1, precio=10),
                base_row(codigo="P001", cantidad=1, precio=10),
            ]
        )
        result = business_analysis.abc_classification(df)
        self.assertEqual([x["codigo"] for x in result["detalle"]], ["P001", "P002"])

    def test_total_zero_is_not_determinable(self):
        df = clean([base_row(cantidad=0, precio=2)])
        result = business_analysis.abc_classification(df)
        self.assertFalse(result["determinable"])
        self.assertEqual(result["detalle"], [])

    def test_invalid_thresholds_raise(self):
        df = clean([base_row()])
        with self.assertRaises(CoreError):
            business_analysis.abc_classification(df, a_threshold=0.95, b_threshold=0.80)

    def test_identity_conflict_is_excluded_and_counted(self):
        df = clean(
            [
                base_row(nombre="Widget"),
                base_row(nombre="Other", ubicacion="L2"),
                base_row(codigo="P002", cantidad=1, precio=10),
            ]
        )
        result = business_analysis.abc_classification(df)
        self.assertEqual([x["codigo"] for x in result["detalle"]], ["P002"])
        self.assertEqual(result["registros_excluidos"], 2)
        self.assertEqual(result["skus_excluidos"], 1)


class AlertTests(unittest.TestCase):
    def test_only_factual_zero_stock_alerts(self):
        df = clean(
            [
                base_row(codigo="P001", cantidad=0),
                base_row(codigo="P002", cantidad=0),
                base_row(codigo="P003", cantidad=10),
                base_row(codigo="P004", cantidad=20),
            ]
        )
        result = business_analysis.generar_alertas(df)
        self.assertEqual({a["tipo"] for a in result["alertas"]}, {"AGOTADO"})
        self.assertEqual(len(result["alertas"]), 2)
        self.assertEqual(
            {item["tipo"] for item in result["no_determinable"]},
            {"RIESGO_QUIEBRE", "SOBRE_STOCK", "ROTACION", "CAPITAL_INMOVILIZADO"},
        )

    def test_p25_zero_does_not_create_false_break_risk(self):
        df = clean(
            [base_row(codigo=f"P{i:03d}", cantidad=0 if i < 3 else 10) for i in range(1, 7)]
        )
        result = business_analysis.generar_alertas(df)
        self.assertNotIn("RIESGO_QUIEBRE", {a["tipo"] for a in result["alertas"]})


class WhatIfTests(unittest.TestCase):
    def test_percentage_is_always_percent(self):
        df = clean([base_row(categoria="Cat A", cantidad=10, precio=100)])
        expected = {0.5: 5.0, 1: 10.0, 1.5: 15.0}
        for entrada, reduccion in expected.items():
            result = business_analysis.simular_what_if(df, "Cat A", entrada)
            self.assertEqual(result["reduccion_valor_existencias"], reduccion)

    def test_theoretical_reduction_is_separated_from_effective_capital(self):
        df = clean([base_row(categoria="Cat A", cantidad=10, precio=100)])
        sin_tasa = business_analysis.simular_what_if(df, "Cat A", 10)
        self.assertIsNone(sin_tasa["capital_recuperable_efectivo"])
        self.assertFalse(sin_tasa["capital_recuperable_determinable"])
        con_tasa = business_analysis.simular_what_if(
            df, "Cat A", 10, tasa_recuperacion=0.4
        )
        self.assertEqual(con_tasa["reduccion_valor_existencias"], 100.0)
        self.assertEqual(con_tasa["capital_recuperable_efectivo"], 40.0)
        self.assertTrue(con_tasa["capital_recuperable_determinable"])

    def test_category_match_ignores_case_and_accents(self):
        df = clean([base_row(categoria="Electrónica", cantidad=1, precio=100)])
        result = business_analysis.simular_what_if(df, "electronica", 10)
        self.assertEqual(result["valor_actual_categoria"], 100.0)

    def test_top_n_limits_the_scenario(self):
        df = clean(
            [
                base_row(codigo="P001", categoria="Cat A", cantidad=1, precio=100),
                base_row(codigo="P002", categoria="Cat A", cantidad=1, precio=50),
            ]
        )
        result = business_analysis.simular_what_if(df, "Cat A", 10, top_n=1)
        self.assertEqual(result["valor_actual_categoria"], 100.0)
        self.assertEqual(result["reduccion_valor_existencias"], 10.0)

    def test_invalid_percentage_raises(self):
        df = clean([base_row()])
        for value in (0, -1, 101):
            with self.assertRaises(CoreError):
                business_analysis.simular_what_if(df, "Cat A", value)


class PersistenceTests(unittest.TestCase):
    def test_atomic_text_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            text_path = Path(tmp) / "a.txt"
            json_path = Path(tmp) / "a.json"
            persistence.atomic_write_text(text_path, "hola")
            persistence.atomic_write_json(json_path, {"a": 1, "b": None})
            self.assertEqual(text_path.read_text(encoding="utf-8"), "hola")
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), {"a": 1, "b": None})

    def test_atomic_write_replaces_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.txt"
            path.write_text("viejo", encoding="utf-8")
            persistence.atomic_write_text(path, "nuevo")
            self.assertEqual(path.read_text(encoding="utf-8"), "nuevo")

    def test_failed_atomic_write_leaves_no_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "destino"
            target.mkdir()
            with self.assertRaises(OSError):
                persistence.atomic_write_bytes(target, b"x")
            self.assertEqual(list(Path(tmp).glob(".*.tmp")), [])

    def test_sha256_file(self):
        with tempfile.NamedTemporaryFile(delete=False) as handle:
            handle.write(b"abc")
            name = handle.name
        try:
            self.assertEqual(
                persistence.sha256_file(name),
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            )
        finally:
            os.unlink(name)


class ConfigTests(unittest.TestCase):
    def test_requirements_are_pinned(self):
        root = Path(__file__).resolve().parents[1]
        lines = [
            line.strip()
            for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        self.assertTrue(lines)
        self.assertTrue(all("==" in line for line in lines), lines)


class PerformanceTests(unittest.TestCase):
    def test_cleaning_abc_and_alerts_time_and_memory(self):
        filas = 20000
        rows = [
            base_row(
                codigo=f"P{(i % 2000):04d}",
                ubicacion=f"L{i % 5}",
                cantidad=(i % 17) if i % 13 else "N/A",
                precio=(i % 11) + 1,
            )
            for i in range(filas)
        ]
        df = frame(rows)

        inicio = time.perf_counter()
        limpio = clean(rows)
        abc = business_analysis.abc_classification(limpio)
        alertas = business_analysis.generar_alertas(limpio)
        duracion = time.perf_counter() - inicio

        tracemalloc.start()
        limpio_mem = clean(rows)
        business_analysis.abc_classification(limpio_mem)
        business_analysis.generar_alertas(limpio_mem)
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            f"\nRendimiento IA-02: {filas} filas, {duracion:.2f}s de cómputo, "
            f"pico {pico / (1024 * 1024):.1f} MB, {len(abc['detalle'])} SKU, "
            f"{len(alertas['alertas'])} alertas"
        )
        self.assertLess(duracion, 15.0)
        self.assertLess(pico, 300 * 1024 * 1024)
        self.assertGreater(len(abc["detalle"]), 0)


if __name__ == "__main__":
    unittest.main()
