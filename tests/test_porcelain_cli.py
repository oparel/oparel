"""Tests for Oparel Porcelain CLI commands and persistent active scope."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from oparel.active_scope import (
    ActiveScopeFailure,
    clear_active_scope,
    resolve_active_scope,
    save_active_scope,
)
from oparel.cli import main
from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.graph.build import build_graph_from_catalog
from oparel.lineage.application import add_manual_hop_use_case, add_manual_job_use_case
from oparel.runtime import OparelRuntime
from oparel.workspaces.application import (
    create_workspace_use_case,
    define_workspace_system_use_case,
)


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


def _run_cli(
    argv: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with (
        mock.patch.dict(os.environ, env or {}, clear=False),
        contextlib.chdir(cwd) if cwd is not None else contextlib.nullcontext(),
        contextlib.redirect_stdout(stdout),
        contextlib.redirect_stderr(stderr),
    ):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class PorcelainCLITests(unittest.TestCase):
    def test_default_help_is_compact_and_help_all_lists_categories(self) -> None:
        code, out, _ = _run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("Everyday commands (Porcelain):", out)
        self.assertIn("oparel --help-all", out)
        self.assertLess(len(out.splitlines()), 25)

        code_all, out_all, _ = _run_cli(["--help-all"])
        self.assertEqual(code_all, 0)
        self.assertIn("Catalog, Sources & Workspaces:", out_all)
        self.assertIn("Lineage, Semantics & Modeling:", out_all)
        self.assertIn("workspace", out_all)

    def test_active_scope_use_status_ask_explore_and_annotate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_root = Path(tmp) / ".oparel"
            rt = OparelRuntime(state_root)
            rt.graph_store().save(build_graph_from_catalog("lake", _sample_catalog()))
            rt.graph_store().save(build_graph_from_catalog("crm", _sample_catalog()))
            create_workspace_use_case("enterprise", runtime=rt)
            define_workspace_system_use_case(
                "enterprise", "warehouse", graph_names=("lake", "crm"), runtime=rt
            )
            add_manual_job_use_case(
                "etl",
                kind="script",
                job_name="build_gold",
                qualified_name="jobs.build_gold",
                language="python",
                source_reference="etl.py",
                description="Build daily revenue mart",
                runtime=rt,
            )
            add_manual_hop_use_case(
                "etl",
                job_reference="jobs.build_gold",
                source="lake:bronze.orders_cdc",
                target="lake:gold.daily_revenue",
                operation="insert",
                role="business_data",
                evidence_reference="etl.py#L10",
                reason="Aggregates bronze orders into gold daily revenue",
                runtime=rt,
            )

            workdir = Path(tmp)

            # Auto-detect single workspace
            scope = resolve_active_scope(runtime=rt)
            self.assertIsNotNone(scope)
            assert scope is not None
            self.assertEqual(
                (scope.kind, scope.name, scope.source),
                ("workspace", "enterprise", "auto"),
            )

            # `oparel use lake` persists graph scope
            code, out, err = _run_cli(["use", "lake", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["active"]["name"], "lake")

            # `oparel use enterprise` switches to workspace scope
            code, out, err = _run_cli(["use", "enterprise", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["active"]["kind"], "workspace")

            # `oparel status` aggregates graphs, annotations, and lineages
            code, out, err = _run_cli(["status", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            status = json.loads(out)
            self.assertEqual(status["active_scope"]["name"], "enterprise")
            self.assertEqual(status["totals"]["graphs"], 2)
            self.assertEqual(status["totals"]["objects"], 4)
            self.assertEqual(status["totals"]["lineages"], 1)

            # `oparel ask` combines search + context + optional lineage trace
            code, out, err = _run_cli(
                ["ask", "daily revenue", "--system", "warehouse", "--trace", "--format", "json"],
                cwd=workdir,
            )
            self.assertEqual(code, 0, err)
            ask_data = json.loads(out)
            self.assertGreaterEqual(len(ask_data["hits"]), 1)
            self.assertEqual(ask_data["scope"]["name"], "enterprise")

            code, _, _ = _run_cli(
                ["ask", "daily revenue", "--system", "unknown-sys", "--format", "json"],
                cwd=workdir,
            )
            self.assertEqual(code, 2)

            # `oparel explore` lists objects and inspects one object with lineage
            code, out, err = _run_cli(["explore", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["total"], 4)

            code, out, err = _run_cli(
                ["explore", "lake:gold.daily_revenue", "--format", "json"], cwd=workdir
            )
            self.assertEqual(code, 0, err)
            detail = json.loads(out)
            self.assertEqual(detail["object"]["label"], "gold.daily_revenue")
            self.assertEqual(len(detail["fields"]), 2)
            self.assertTrue(any("orders_cdc" in u for u in detail["lineage"]["upstream"]))

            # `oparel annotate status` + `next` + `batch`
            code, out, err = _run_cli(["annotate", "status", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["missing"], 4)

            code, out, err = _run_cli(["annotate", "next", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["count"], 4)

            batch_file = Path(tmp) / "batch.json"
            batch_file.write_text(
                json.dumps(
                    [
                        {
                            "target": "object:bilab/gold/daily_revenue",
                            "patch": {"description": "Daily revenue mart", "role": "fact"},
                        }
                    ]
                ),
                encoding="utf-8",
            )
            code, out, err = _run_cli(
                [
                    "annotate",
                    "batch",
                    "--graph",
                    "lake",
                    "--input",
                    str(batch_file),
                    "--reason",
                    "Porcelain batch test",
                    "--validate",
                    "--format",
                    "json",
                ],
                cwd=workdir,
            )
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["count"], 1)

            # `oparel explore --system` filters workspace systems and rejects unknown ones
            code, out, err = _run_cli(
                ["explore", "--system", "warehouse", "--format", "json"], cwd=workdir
            )
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["total"], 4)

            code, _, _ = _run_cli(
                ["explore", "--system", "nonexistent", "--format", "json"], cwd=workdir
            )
            self.assertEqual(code, 2)

            # `oparel ui` without explicit graph/workspace adopts active scope
            with mock.patch("oparel.ui.server.run_ui", return_value=0) as mock_ui:
                code, _, err = _run_cli(["ui", "--no-open"], cwd=workdir)
                self.assertEqual(code, 0, err)
                mock_ui.assert_called_once()
                self.assertEqual(mock_ui.call_args.kwargs["workspace"], "enterprise")

            # Ambiguous short name reports other_matches; typo suggests closest object
            code, out, err = _run_cli(["explore", "daily_revenue", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            amb = json.loads(out)
            self.assertGreaterEqual(len(amb["other_matches"]), 1)

            code, _, err = _run_cli(["explore", "daily_revneue"], cwd=workdir)
            self.assertEqual(code, 2)
            self.assertIn("Did you mean:", err)

            # `oparel status` groups by system by default and lists all graphs with --verbose
            code, out, err = _run_cli(["status"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertIn("Systems (1;", out)
            code, out_v, err = _run_cli(["status", "--verbose"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertIn("Graphs:", out_v)

            # Clear saved scope
            self.assertTrue(clear_active_scope(rt))
            with self.assertRaises(ActiveScopeFailure):
                save_active_scope(kind="graph", name="does-not-exist", runtime=rt)

    def test_ask_small_limits_and_relative_scores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rt = OparelRuntime(root / ".oparel")
            rt.graph_store().save(build_graph_from_catalog("lake", _sample_catalog()))
            create_workspace_use_case("estate", runtime=rt)
            define_workspace_system_use_case(
                "estate", "analytics", graph_names=("lake",), runtime=rt,
            )
            for scope in (["--workspace", "estate"], ["--graph", "lake"]):
                for limit in (1, 2):
                    with self.subTest(scope=scope, limit=limit):
                        args = ["ask", "daily revenue", *scope, "--limit", str(limit)]
                        code, out, err = _run_cli([*args, "--format", "json"], cwd=root)
                        self.assertEqual(code, 0, err)
                        result = json.loads(out)
                        self.assertGreater(len(result["hits"]), 0)
                        self.assertLessEqual(len(result["hits"]), limit)
                        self.assertLessEqual(result["context_objects"], limit)
            code, out, err = _run_cli(["ask", "daily revenue", "--limit", "1"], cwd=root)
            self.assertEqual(code, 0, err)
            self.assertIn("relative to the top hit", out)

    def test_auto_and_status_use_searchable_graphs_and_validate_the_model(self) -> None:
        from dataclasses import replace

        from oparel.retrieval.contracts import RetrievalFailure
        from tests.test_retrieval import LOCAL_EMBEDDING, _FakeEmbedding

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rt = OparelRuntime(root / ".oparel")
            graph = build_graph_from_catalog("lake", _sample_catalog())
            empty = build_graph_from_catalog("empty", replace(_sample_catalog(), objects=()))
            for item in (graph, empty):
                rt.graph_store().save(item)
            create_workspace_use_case("estate", runtime=rt)
            define_workspace_system_use_case(
                "estate", "analytics", graph_names=("lake", "empty"), runtime=rt,
            )
            model = root / "test.gguf"
            model.write_bytes(b"first model")
            rt.retrieval_index().build(graph, embedder=_FakeEmbedding(), model_path=model)
            code, out, err = _run_cli(["status", "--format", "json"], cwd=root)
            self.assertEqual(code, 0, err)
            status = json.loads(out)
            self.assertEqual(status["totals"]["graphs"], 2)
            self.assertEqual(
                status["retrieval"], {"indexed_graphs": 1, "total_graphs": 1, "vector_ready": True}
            )
            args = ["ask", "nonmatchingterm", "--model", str(model), "--limit", "1"]
            with mock.patch(LOCAL_EMBEDDING, return_value=_FakeEmbedding()):
                code, out, err = _run_cli([*args, "--format", "json"], cwd=root)
            self.assertEqual(code, 0, err)
            result = json.loads(out)
            self.assertEqual((result["mode"], result["fallback_from"]), ("vector", "lexical"))
            self.assertEqual(len(result["hits"]), 1)

            failure = RetrievalFailure("embedding_failed", "Unable to load model.")
            with mock.patch(LOCAL_EMBEDDING, side_effect=failure):
                code, out, err = _run_cli([*args, "--format", "json"], cwd=root)
                self.assertEqual(code, 0, err)
                self.assertEqual(json.loads(out)["mode"], "lexical")
                self.assertIn("embedding_failed", json.loads(out)["warnings"][0])
                code, _, err = _run_cli([*args, "--mode", "vector"], cwd=root)
                self.assertEqual(code, 2)
                self.assertIn("embedding_failed", err)

            model.write_bytes(b"replacement model")
            code, out, err = _run_cli(["status", "--format", "json"], cwd=root)
            self.assertEqual(code, 0, err)
            self.assertFalse(json.loads(out)["retrieval"]["vector_ready"])
            with mock.patch(LOCAL_EMBEDDING) as factory:
                code, out, err = _run_cli(args, cwd=root)
                self.assertEqual(code, 0)
                self.assertIn("model_mismatch", err)
                factory.assert_not_called()

    def test_trace_text_reports_hidden_origins_and_json_keeps_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rt = OparelRuntime(root / ".oparel")
            rt.graph_store().save(build_graph_from_catalog("lake", _sample_catalog()))
            add_manual_job_use_case(
                "etl", kind="script", job_name="aggregate", qualified_name="jobs.aggregate",
                language="python", source_reference="etl.py", description="Aggregate daily sales",
                runtime=rt,
            )
            for i in range(10):
                add_manual_hop_use_case(
                    "etl", job_reference="jobs.aggregate", source=f"raw.sales_{i}",
                    target="lake:gold.daily_revenue", operation="insert", role="business_data",
                    evidence_reference="etl.py#L10", reason="Daily aggregation", runtime=rt,
                )
            args = ["ask", "daily revenue", "--trace", "--limit", "1"]
            code, out, err = _run_cli(args, cwd=root)
            self.assertEqual(code, 0, err)
            self.assertIn("(+5 more)", out)
            code, out, err = _run_cli([*args, "--format", "json"], cwd=root)
            self.assertEqual(code, 0, err)
            trace = next(iter(json.loads(out)["traces"].values()))
            self.assertEqual(len(trace["upstream"]), 10)
            code, out, err = _run_cli(["explore", "gold.daily_revenue"], cwd=root)
            self.assertEqual(code, 0, err)
            self.assertIn("(+2 more)", out)

    def test_explore_and_ask_without_lineage_and_namespace_and_rejected_coverage(self) -> None:
        from oparel.annotations.application import (
            decide_annotation_use_case,
            edit_annotation_use_case,
        )

        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            rt = OparelRuntime(workdir / ".oparel")
            # Build graph with duplicate short names across bronze and gold schemas, NO lineage!
            catalog = CatalogResult(
                connector="spark_iceberg",
                source_type="spark_iceberg",
                catalog="bilab",
                dialect="spark",
                objects=(
                    CatalogObject(
                        namespace="bronze",
                        name="orders",
                        kind="table",
                        fields=(
                            CatalogField(name="id", data_type="bigint", nullable=False, position=1),
                        ),
                    ),
                    CatalogObject(
                        namespace="gold",
                        name="orders",
                        kind="table",
                        fields=(
                            CatalogField(name="id", data_type="bigint", nullable=False, position=1),
                        ),
                    ),
                ),
                relationships=(),
            )
            rt.graph_store().save(build_graph_from_catalog("fresh", catalog))

            # Explore & ask --trace must succeed even when zero lineage documents exist
            code, out, err = _run_cli(
                ["explore", "orders", "--namespace", "gold", "--format", "json"], cwd=workdir
            )
            self.assertEqual(code, 0, err)
            detail = json.loads(out)
            self.assertEqual(detail["object"]["label"], "gold.orders")
            self.assertEqual(detail["other_matches"], [])
            self.assertEqual(detail["lineage"], {"upstream": [], "downstream": []})

            code, out, err = _run_cli(
                ["ask", "orders", "--trace", "--format", "json"], cwd=workdir
            )
            self.assertEqual(code, 0, err)
            self.assertGreaterEqual(len(json.loads(out)["hits"]), 1)

            # Rejected annotation must not count as annotated in status/annotate coverage
            edit_annotation_use_case(
                "fresh",
                "object:bilab/gold/orders",
                {"description": "Temporary", "role": "fact"},
                reason="seed",
                runtime=rt,
            )
            decide_annotation_use_case(
                "fresh",
                "object:bilab/gold/orders",
                state="rejected",
                reason="not valid",
                runtime=rt,
            )
            code, out, err = _run_cli(["annotate", "status", "--format", "json"], cwd=workdir)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["annotated"], 0)


if __name__ == "__main__":
    unittest.main()
