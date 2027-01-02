"""`oparel demo`: one command builds a whole estate, and everything in it is real."""

from __future__ import annotations

import json
import shutil
import sqlite3
from contextlib import chdir, closing, redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from oparel.cli import main
from oparel.demo import DemoEstate, DemoFailure
from oparel.demo.pipeline import PackagedAnalyzer, definition, scripts
from oparel.sdk import Oparel, open_demo
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig

REPORTS = (
    "customer_segments", "margin_by_product", "purchasing", "receivables", "returns_watch",
    "sales_overview", "stock_alerts",
)


class DemoEstateTests(TestCase):
    """One estate for all tests that only read it; building it takes a few seconds."""

    temporary: TemporaryDirectory[str]
    estate: DemoEstate
    oparel: Oparel

    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.estate = open_demo(Path(cls.temporary.name) / "demo")
        cls.oparel = Oparel(cls.estate.state_root)

    def test_the_estate_is_complete(self) -> None:
        self.assertTrue(self.estate.created)
        self.assertEqual(
            (self.estate.systems, self.estate.tables, self.estate.scripts, self.estate.measures),
            (7, 64, 12, 9),
        )
        # Every graph but the reports can be read again from its database.
        for name in self.oparel.source.list():
            self.assertEqual(self.oparel.source.check(name).config_status, "resolved")
            self.oparel.source.refresh_graph(name, name)

    def test_every_script_has_an_analysis_that_fits(self) -> None:
        for name, content in scripts().items():
            with self.subTest(name=name):
                source = definition(name, content)
                self.assertTrue(
                    PackagedAnalyzer().analyze(source).complete,
                    "The script was changed: run tools/demo_lineage.py.",
                )
                changed = definition(name, content.replace("SELECT", "SELECT DISTINCT", 1))
                self.assertFalse(PackagedAnalyzer().analyze(changed).complete)

    def test_every_loaded_column_is_explained(self) -> None:
        for graph in ("staging", "warehouse", "marts"):
            for node in self.oparel.graph.load(graph).nodes:
                if node.type == "table":
                    with self.subTest(table=node.label):
                        mapping = self.oparel.lineage.columns(f"{graph}.{node.label}")
                        self.assertNotIn("open", mapping.to_dict())

    def test_every_report_column_leads_to_a_source_system(self) -> None:
        graph = self.oparel.graph.load("reports")
        for node in graph.nodes:
            if node.type != "field":
                continue
            parent = graph.node_by_id()[str(node.metadata["object_id"])].label
            reference = f"reports.{parent}.{node.label}"
            with self.subTest(column=reference):
                trace = self.oparel.lineage.upstream(
                    reference, lineages=self.oparel.lineage.list(),
                    graphs=self.oparel.graph.list(),
                )
                systems = {origin.reference.split(".")[0] for origin in trace.origins}
                # The calendar comes from the script itself and has no source.
                self.assertLessEqual(systems, {"shop", "erp", "finance", "warehouse"})
                self.assertFalse([item for item in trace.warnings if "nresolved" in item])

    def test_the_gap_in_the_exchange_rates_is_the_only_finding(self) -> None:
        digest = self.oparel.observe.digest(workspace="retail", as_of=self.estate.as_of)
        self.assertEqual({item.object_id for item in digest.anomalies}, {
            "object:finance/main/exchange_rates", "object:warehouse/main/fact_sales",
        })
        trace = self.oparel.lineage.trace(
            "finance.exchange_rates", lineages=self.oparel.lineage.list(),
            graphs=self.oparel.graph.list(), direction="down",
        )
        reached = {hop.target.reference for hop in trace.downstream}
        self.assertIn("warehouse.main.fact_sales", reached)
        self.assertIn("reports.main.sales_overview", reached)

    def test_something_is_left_to_confirm(self) -> None:
        coverage = self.oparel.annotation.coverage(workspace="retail").to_dict()
        self.assertGreater(json.dumps(coverage).count("draft"), 0)
        states = {item.state for item in self.oparel.lineage.reviews("nightly_load")}
        self.assertEqual(states, {"draft", "validated"})

    def test_the_browser_opens_on_it(self) -> None:
        backend = OparelUIBackend(
            UIConfig(workspace="retail", editable=True, anomaly=True), runtime=self.oparel.runtime)
        page = backend.bootstrap()
        self.assertEqual(len(list(page["objects"])), self.estate.tables)
        self.assertFalse(
            [node["label"] for node in page["lineage_flows"]["nodes"] if node["kind"] == "asset"],
            "Every table that a script names is a table of a graph.",
        )

    def test_the_rows_are_the_same_everywhere(self) -> None:
        """Random numbers must not depend on the platform; the finding would move with them."""
        rows = sha256()
        folder = self.estate.directory / "databases"
        for name in ("shop", "erp", "finance"):
            with closing(sqlite3.connect(folder / f"{name}.sqlite")) as connection:
                tables = connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name")
                for (table,) in tables.fetchall():
                    for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid"):
                        rows.update(repr(row).encode())
        self.assertEqual(rows.hexdigest()[:16], "ca267ef1d7aefa2b")

    def test_revenue_is_the_same_in_every_layer(self) -> None:
        def total(database: str, query: str) -> float:
            path = self.estate.directory / "databases" / f"{database}.sqlite"
            with closing(sqlite3.connect(path)) as connection:
                return float(connection.execute(query).fetchone()[0])

        sales = total("warehouse", "SELECT SUM(net_revenue) FROM fact_sales")
        self.assertGreater(sales, 1_000_000)
        for table in ("sales_monthly", "product_performance"):
            self.assertAlmostEqual(
                total("marts", f"SELECT SUM(net_revenue) FROM {table}"), sales, places=0)


class OpenDemoTests(TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def _demo(self, *arguments: str) -> tuple[int, str]:
        output = StringIO()
        with chdir(self.root), redirect_stdout(output), redirect_stderr(output):
            code = main(["demo", *arguments])
        return code, output.getvalue()

    def test_one_command_and_its_second_call(self) -> None:
        with patch("oparel.ui.server.run_ui", return_value=0) as browser:
            code, first = self._demo("--no-open", "--port", "0")
        self.assertEqual(code, 0, first)
        folder = self.root / "oparel-demo"
        self.assertEqual(
            {item.name for item in folder.iterdir()}, {".oparel", "databases", "etl", "model"})
        self.assertIn("7 systems, 64 tables", first)
        self.assertIn("cd oparel-demo\n", first)
        options = browser.call_args.kwargs
        self.assertEqual(options["workspace"], "retail")
        self.assertEqual(options["runtime"].root, folder / ".oparel")
        self.assertFalse(options["open_browser"])

        note = "Checked with the shop team."
        Oparel(folder / ".oparel").annotation.edit(
            "shop", "main.promotions", {"description": note}, reason="Asked them.")
        (folder / "notes.txt").write_text("mine", encoding="utf-8")
        code, second = self._demo("--no-ui")
        self.assertEqual(code, 0, second)
        self.assertIn("Found a synthetic retail company", second)
        self.assertEqual(self._description(folder), note)

        # A moved demo reads the databases next to it.
        folder = folder.rename(self.root / "moved")
        code, moved = self._demo("--no-ui", "--dir", "moved")
        self.assertEqual(code, 0, moved)
        self.assertEqual(Oparel(folder / ".oparel").source.refresh_graph("erp", "erp").status,
                         "unchanged")
        folder = folder.rename(self.root / "oparel-demo")

        code, again = self._demo("--no-ui", "--reset")
        self.assertEqual(code, 0, again)
        self.assertNotEqual(self._description(folder), note)
        self.assertEqual((folder / "notes.txt").read_text(encoding="utf-8"), "mine")

        # A build that was interrupted left no counts behind and starts over.
        marker = folder / ".oparel" / "demo.json"
        marker.write_text(json.dumps({"counts": None, "demo": "retail"}), encoding="utf-8")
        shutil.rmtree(folder / "databases")
        code, repaired = self._demo("--no-ui")
        self.assertEqual(code, 0, repaired)
        self.assertIn("Created a synthetic retail company", repaired)

    def _description(self, folder: Path) -> str:
        record = Oparel(folder / ".oparel").annotation.show("shop", "main.promotions")
        annotation = record.node.annotation
        assert annotation is not None
        return annotation.description

    def test_a_folder_with_other_files_is_left_alone(self) -> None:
        (self.root / "work" / ".oparel").mkdir(parents=True)
        (self.root / "work" / ".oparel" / "active.json").write_text("{}", encoding="utf-8")
        for arguments in (("--dir", "work"), ("--dir", "work", "--reset")):
            with self.subTest(arguments=arguments):
                code, output = self._demo(*arguments, "--no-ui")
                self.assertEqual(code, 2)
                self.assertIn("demo_directory_in_use", output)
                self.assertIn("--dir", output)
        self.assertEqual(
            [item.name for item in (self.root / "work").rglob("*")], [".oparel", "active.json"])

    def test_the_sdk_reports_the_same_failure(self) -> None:
        (self.root / "file").write_text("", encoding="utf-8")
        with self.assertRaises(DemoFailure) as raised:
            open_demo(self.root / "file")
        self.assertEqual(raised.exception.code, "demo_directory_in_use")
