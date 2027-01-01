"""Tests for PySpark/non-SQL lineage, atomic batch annotations, and UI hot-reload."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from oparel.annotations.contracts import AnnotationFailure
from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.graph.build import build_graph_from_catalog
from oparel.lineage.application import (
    add_manual_hop_use_case,
    add_manual_job_use_case,
    apply_lineage_proposal_use_case,
    build_lineage_use_case,
    next_lineage_task_use_case,
)
from oparel.lineage.contracts import LineageFailure
from oparel.lineage.coverage import write_markers
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig


def _sample_catalog() -> CatalogResult:
    return CatalogResult(
        connector="spark_iceberg",
        source_type="spark_iceberg",
        catalog="bilab",
        dialect="spark",
        objects=(
            CatalogObject(
                namespace="bronze",
                name="orders_cdc",
                kind="table",
                fields=(
                    CatalogField(name="order_id", data_type="bigint", nullable=False, position=1),
                    CatalogField(
                        name="amount", data_type="decimal(18,2)", nullable=True, position=2
                    ),
                ),
            ),
            CatalogObject(
                namespace="gold",
                name="daily_revenue",
                kind="table",
                fields=(
                    CatalogField(name="order_date", data_type="date", nullable=False, position=1),
                    CatalogField(
                        name="daily_rev", data_type="decimal(18,2)", nullable=True, position=2
                    ),
                ),
            ),
        ),
        relationships=(),
    )


class PySparkLineageTests(unittest.TestCase):
    def test_python_write_markers_detect_pyspark_and_ignore_comments(self) -> None:
        code = "\n".join(
            [
                "def build_gold(spark):",
                "    # df.writeTo('ignored.comment').createOrReplace()",
                '    src = spark.table("bilab.bronze.orders_cdc")',
                '    src.writeTo("bilab.gold.daily_revenue").using("iceberg").createOrReplace()',
            ]
        )
        markers = write_markers(code, language="python")
        self.assertEqual(len(markers), 1)
        self.assertEqual(markers[0].operation, "insert")
        self.assertEqual(markers[0].line, 4)

    def test_python_write_markers_ignore_pandas_merge_and_scan_multiline_sql(self) -> None:
        code = "\n".join(
            [
                "def etl(spark, left, right):",
                '    joined = left.merge(right, on="id")',
                '    # spark.sql("INSERT INTO gold.commented SELECT 1")',
                '    spark.sql("""',
                "        INSERT INTO gold.orders SELECT * FROM bronze.orders",
                '    """)',
                '    spark.sql("UPDATE gold.orders SET operation = \'insert\'")',
                '    DeltaTable.forName(spark, "gold.t").alias("t").merge(joined, "t.id=s.id")',
            ]
        )
        markers = write_markers(code, language="python")
        self.assertEqual(
            [(m.operation, m.line) for m in markers],
            [("insert", 5), ("update", 7), ("merge", 8)],
        )

    def test_pyspark_lineage_build_apply_and_revision_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rt = OparelRuntime(root / ".oparel")
            src_file = root / "pyspark_lineage.json"
            v1_code = "\n".join(
                [
                    "def build_gold(spark):",
                    '    src = spark.table("bilab.bronze.orders_cdc")',
                    '    src.writeTo("bilab.gold.daily_revenue").createOrReplace()',
                ]
            )
            payload = {
                "format_version": "oparel.lineage-input.v0.2",
                "source": {"kind": "spark_pyspark", "name": "PySpark ETL", "reference": "etl.py"},
                "workflow": {
                    "external_id": "wf-spark",
                    "name": "PySpark Workflow",
                    "steps": [
                        {
                            "external_id": "step-gold",
                            "name": "build_gold",
                            "definition_id": "def-gold",
                            "depends_on": [],
                        }
                    ],
                },
                "definitions": [
                    {
                        "external_id": "def-gold",
                        "kind": "script",
                        "name": "build_gold",
                        "qualified_name": "jobs.build_gold",
                        "language": "python",
                        "content": v1_code,
                        "source_reference": "etl.py#L1-L3",
                    }
                ],
                "materializations": [
                    {
                        "definition_id": "def-gold",
                        "target": "bilab.gold.daily_revenue",
                        "mode": "table",
                        "source_reference": "etl.py#L3",
                    }
                ],
                "observations": [],
            }
            src_file.write_text(json.dumps(payload), encoding="utf-8")

            built = build_lineage_use_case("spark-etl", source_path=src_file, runtime=rt)
            rev_v1 = built.document.definitions[0].revision
            task = next_lineage_task_use_case("spark-etl", source_path=src_file, runtime=rt)
            self.assertIsNotNone(task)
            assert task is not None
            self.assertIn("insert@3:", task.request.messages[1].content)

            # Hallucinated target not in source lines must still fail closed!
            bad_proposal = {
                "task_id": task.id,
                "definition_id": task.definition_id,
                "analysis": {
                    "summary": "Bad target",
                    "writes": [
                        {
                            "operation": "insert",
                            "target": "bilab.gold.nonexistent_table",
                            "line_start": 3,
                            "line_end": 3,
                            "reason": "hallucinated",
                            "warnings": [],
                            "sources": [],
                        }
                    ],
                    "excluded_writes": [],
                    "observations": [],
                    "warnings": [],
                },
            }
            with self.assertRaises(LineageFailure):
                apply_lineage_proposal_use_case(
                    "spark-etl", source_path=src_file, payload=bad_proposal, runtime=rt
                )

            # Valid PySpark proposal succeeds!
            good_proposal = {
                "task_id": task.id,
                "definition_id": task.definition_id,
                "analysis": {
                    "summary": "PySpark bronze to gold daily revenue",
                    "writes": [
                        {
                            "operation": "insert",
                            "target": "bilab.gold.daily_revenue",
                            "line_start": 3,
                            "line_end": 3,
                            "reason": "Spark writeTo Iceberg gold table",
                            "warnings": [],
                            "sources": [
                                {
                                    "target": "bilab.bronze.orders_cdc",
                                    "role": "business_data",
                                    "via": ["src"],
                                    "line_start": 2,
                                    "line_end": 2,
                                    "reason": "Reads bronze orders",
                                }
                            ],
                        }
                    ],
                    "excluded_writes": [],
                    "observations": [],
                    "warnings": [],
                },
            }
            applied = apply_lineage_proposal_use_case(
                "spark-etl", source_path=src_file, payload=good_proposal, runtime=rt
            )
            self.assertEqual(len(applied.document.write_units), 1)
            self.assertIsNone(
                next_lineage_task_use_case("spark-etl", source_path=src_file, runtime=rt)
            )

            # Editing the PySpark code triggers a new definition revision and re-queues analysis!
            payload["definitions"][0]["content"] = v1_code + "\n    # v2 column added"
            src_file.write_text(json.dumps(payload), encoding="utf-8")
            refreshed = build_lineage_use_case("spark-etl", source_path=src_file, runtime=rt)
            self.assertNotEqual(refreshed.document.definitions[0].revision, rev_v1)
            self.assertIsNotNone(
                next_lineage_task_use_case("spark-etl", source_path=src_file, runtime=rt)
            )


class BatchAnnotationTests(unittest.TestCase):
    def test_edit_batch_atomic_and_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_root = Path(tmp) / ".oparel"
            rt = OparelRuntime(state_root)
            rt.graph_store().save(build_graph_from_catalog("lake", _sample_catalog()))
            client = Oparel(state_root)

            # Atomic failure: second item targets a nonexistent field -> nothing should be saved!
            with self.assertRaises(AnnotationFailure):
                client.annotation.edit_batch(
                    "lake",
                    [
                        {
                            "target": "object:bilab/gold/daily_revenue",
                            "patch": {"description": "Gold daily revenue", "role": "fact"},
                        },
                        {
                            "target": "field:bilab/gold/daily_revenue/does_not_exist",
                            "patch": {"description": "Bad field", "role": "measure"},
                        },
                    ],
                    reason="Atomic rollback check",
                    validate=True,
                )
            cov_before = client.annotation.coverage(graph="lake")
            self.assertEqual(cov_before.annotated, 0)

            # Non-boolean validate value must be rejected!
            with self.assertRaises(AnnotationFailure):
                client.annotation.edit_batch(
                    "lake",
                    [
                        {
                            "target": "object:bilab/gold/daily_revenue",
                            "patch": {"description": "Gold daily revenue", "role": "fact"},
                            "validate": "false",
                        },
                    ],
                    reason="Non-boolean validate check",
                )

            # Valid batch: edits + validates table and both fields in ONE atomic call!
            result = client.annotation.edit_batch(
                "lake",
                [
                    {
                        "target": "object:bilab/gold/daily_revenue",
                        "patch": {
                            "description": "Gold daily revenue mart",
                            "role": "fact",
                            "grain": "One row per order_date",
                        },
                    },
                    {
                        "target": "field:bilab/gold/daily_revenue/order_date",
                        "patch": {"description": "Business date", "role": "date"},
                    },
                    {
                        "target": "field:bilab/gold/daily_revenue/daily_rev",
                        "patch": {"description": "Daily net revenue", "role": "measure"},
                    },
                ],
                reason="Batch annotate gold.daily_revenue",
                validate=True,
            )
            self.assertEqual(len(result.records), 3)
            self.assertTrue(
                all(
                    r.node.annotation and r.node.annotation.state == "validated"
                    for r in result.records
                )
            )
            cov_after = client.annotation.coverage(graph="lake")
            self.assertEqual(cov_after.annotated, 1)


class UIHotReloadTests(unittest.TestCase):
    def test_ui_backend_hot_reloads_new_lineages_and_annotations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_root = Path(tmp) / ".oparel"
            rt = OparelRuntime(state_root)
            rt.graph_store().save(build_graph_from_catalog("lake", _sample_catalog()))
            client = Oparel(state_root)

            backend = OparelUIBackend(UIConfig(graph="lake", auto_reload=True), runtime=rt)
            boot1 = backend.bootstrap()
            self.assertTrue(boot1["hot_reload"])
            fp1 = boot1["state_fingerprint"]
            self.assertEqual(boot1["lineages"], [])

            # No changes yet -> /api/reload reports changed=False
            r0 = backend.read("/api/reload")
            self.assertFalse(r0["changed"])
            self.assertEqual(r0["fingerprint"], fp1)

            # Mutate on disk: add a brand-new lineage document + batch-annotate a table!
            add_manual_job_use_case(
                "spark-flow",
                kind="script",
                job_name="build_gold",
                qualified_name="jobs.build_gold",
                language="python",
                source_reference="etl.py",
                description="PySpark job",
                runtime=rt,
            )
            add_manual_hop_use_case(
                "spark-flow",
                job_reference="jobs.build_gold",
                source="object:bilab/bronze/orders_cdc",
                target="object:bilab/gold/daily_revenue",
                operation="insert",
                role="business_data",
                evidence_reference="etl.py",
                reason="Bronze to Gold",
                runtime=rt,
            )
            client.annotation.edit_batch(
                "lake",
                [
                    {
                        "target": "object:bilab/gold/daily_revenue",
                        "patch": {"description": "Hot-reloaded annotation", "role": "fact"},
                    }
                ],
                reason="Hot-reload test",
                validate=True,
            )

            # Without restarting OparelUIBackend, /api/reload detects the change!
            r1 = backend.read("/api/reload")
            self.assertTrue(r1["changed"])
            self.assertNotEqual(r1["fingerprint"], fp1)
            self.assertIn("spark-flow", r1["lineages"])

            # Next bootstrap immediately serves the new lineage and new annotation!
            boot2 = backend.bootstrap()
            self.assertEqual(boot2["lineages"], ["spark-flow"])
            gold_obj = next(o for o in boot2["objects"] if o["label"] == "gold.daily_revenue")
            self.assertEqual(gold_obj["annotation"]["description"], "Hot-reloaded annotation")


if __name__ == "__main__":
    unittest.main()
