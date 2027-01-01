"""Static analyzers over a large source: T-SQL write coverage and per-definition results."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from oparel.lineage.analysis_application import (
    run_lineage_analysis_use_case,
    run_static_lineage_use_case,
)
from oparel.lineage.analyzers import StaticLineageAnalysisResult
from oparel.lineage.core import join_definitions, reference_present, split_by_definition
from oparel.lineage.coverage import possible_writes, write_markers
from oparel.lineage.source import SourceDefinition
from oparel.sdk import Oparel


def _markers(sql: str, language: str = "tsql") -> list[tuple[int, str]]:
    return [(item.line, item.operation) for item in write_markers(sql, language=language)]


class TsqlWriteCoverageTests(TestCase):
    def test_branches_of_a_merge_are_not_writes_of_their_own(self) -> None:
        sql = (
            "MERGE dbo.T AS t USING dbo.S AS s ON s.k = t.k\n"
            "WHEN MATCHED THEN\n"
            "  UPDATE SET a = s.a\n"
            "WHEN NOT MATCHED THEN\n"
            "  INSERT (k, a) VALUES (s.k, s.a)\n"
            "WHEN NOT MATCHED BY SOURCE THEN\n"
            "  DELETE;\n"
            "DELETE FROM dbo.U"
        )
        self.assertEqual(_markers(sql), [(1, "merge"), (8, "delete")])

    def test_a_write_after_then_in_procedural_sql_still_counts(self) -> None:
        self.assertEqual(
            _markers("IF full_load THEN\n  DELETE FROM t;\nEND IF;", "plsql"), [(2, "delete")],
        )

    def test_update_statistics_changes_no_rows(self) -> None:
        self.assertEqual(_markers("UPDATE STATISTICS dbo.T"), [])

    def test_select_into_over_several_lines(self) -> None:
        sql = "SELECT a\nINTO dbo.T\nFROM dbo.S"
        self.assertEqual(_markers(sql), [(2, "select_into")])
        # Elsewhere the same text assigns variables.
        self.assertEqual(_markers(sql, "plsql"), [])

    def test_into_of_other_statements_is_no_select_into(self) -> None:
        self.assertEqual(_markers("INSERT\nINTO dbo.T SELECT 1"), [(1, "insert")])
        self.assertEqual(_markers("FETCH NEXT FROM c\nINTO [v]"), [])

    def test_possible_writes_cover_the_middle_of_a_line(self) -> None:
        sql = "IF @full = 1 DELETE FROM dbo.T -- UPDATE dbo.X\nPRINT 'TRUNCATE TABLE dbo.Y'"
        self.assertEqual(possible_writes(sql), {(1, "delete")})
        self.assertIn((2, "truncate"), possible_writes(sql, strings=True))

    def test_the_default_schema_may_be_left_out_between_two_dots(self) -> None:
        self.assertTrue(reference_present("Sales.dbo.Orders", "FROM Sales..Orders"))
        self.assertTrue(reference_present("Sales.dbo.Orders", "FROM [Sales].[dbo].[Orders]"))
        self.assertFalse(reference_present("Sales.crm.Orders", "FROM Sales..Orders"))


class _Analyzer:
    """Claims `target` for each INSERT; a definition without one is not supported."""

    name = "words"

    def __init__(self, target: str = "mart.T", source: str | None = None) -> None:
        self.target = target
        self.source = source

    def analyze(
        self, definition: SourceDefinition, *, dialect: str | None = None,
    ) -> StaticLineageAnalysisResult:
        if "INSERT" not in definition.content:
            return StaticLineageAnalysisResult(
                "failed", dialect or "tsql", "1", "words.v1", failure_code="words_nothing",
            )
        sources = [] if self.source is None else [{
            "line_end": 1, "line_start": 1, "reason": "Named.", "role": "unknown",
            "target": self.source, "via": [],
        }]
        write = {
            "line_end": 1, "line_start": 1, "operation": "insert", "reason": "Named.",
            "sources": sources, "target": self.target, "warnings": [],
        }
        return StaticLineageAnalysisResult(
            "complete", dialect or "tsql", "1", "words.v1",
            analysis={
                "excluded_writes": [], "observations": [], "summary": "One write.",
                "warnings": [], "writes": [write],
            },
        )


class StaticAnalyzerRunTests(TestCase):
    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.oparel = Oparel(Path(directory.name) / ".oparel")
        self.source = Path(directory.name) / "input.json"

    def _build(self, *contents: str) -> None:
        definitions = [
            {
                "content": content, "external_id": f"p{index}", "kind": "procedure",
                "language": "tsql", "name": f"dbo.p{index}", "qualified_name": f"db.dbo.p{index}",
                "source_reference": f"p{index}.sql",
            }
            for index, content in enumerate(contents)
        ]
        self.source.write_text(
            json.dumps({
                "definitions": definitions,
                "format_version": "oparel.lineage-input.v0.2",
                "materializations": [],
                "observations": [],
                "source": {"kind": "json", "name": "db", "reference": "input.json"},
                "workflow": {
                    "external_id": "db", "name": "db",
                    "steps": [{
                        "definition_id": "p0", "depends_on": [], "external_id": "s", "name": "s",
                    }],
                },
            }),
            encoding="utf-8",
        )
        self.oparel.lineage.build("db", source=self.source)

    def _run(self, analyzer: _Analyzer, *repeat: str):
        return run_static_lineage_use_case(
            "db", source_path=self.source, analyzer=analyzer, repeat=repeat,
            runtime=self.oparel.runtime,
        )

    def test_results_and_failures_are_kept_per_definition(self) -> None:
        self._build("INSERT INTO mart.T VALUES (1)", "SELECT 1", "INSERT INTO mart.Other SELECT 1")
        result = self._run(_Analyzer())
        self.assertEqual((result.planned, result.applied), (3, 1))
        # The third claim names a target its line does not show, so the check rejects it.
        self.assertEqual(set(result.unresolved_definitions), {"db.dbo.p1", "db.dbo.p2"})
        saved = self.oparel.lineage.load("db")
        self.assertEqual(saved, result.document)
        self.assertEqual([item.target for item in saved.write_units], ["mart.T"])
        self.assertEqual(
            {item.code for item in saved.analysis_failures},
            {"words_nothing", "words_validation_invalid_lineage_proposal"},
        )
        self.assertEqual(len(saved.steps), 1)

    def test_a_second_run_only_takes_what_is_open(self) -> None:
        self._build("INSERT INTO mart.T VALUES (1)", "INSERT INTO mart.U SELECT 1")
        self.assertEqual(self._run(_Analyzer()).applied, 1)
        second = self._run(_Analyzer("mart.U"))
        self.assertEqual((second.planned, second.applied), (1, 1))
        self.assertEqual(
            {item.target for item in second.document.write_units}, {"mart.T", "mart.U"},
        )
        self.assertEqual(second.document.analysis_failures, ())

    def test_a_repeated_analysis_keeps_reviews_of_what_it_finds_again(self) -> None:
        self._build("INSERT INTO mart.T SELECT a FROM raw.S", "INSERT INTO mart.T VALUES (1)")
        first = self._run(_Analyzer(source=None)).document
        for unit in first.write_units:
            self.oparel.lineage.decide("db", unit.id, decision="validate", reason="Checked.")

        same = self._run(_Analyzer(), "p0", "p1")
        self.assertEqual((same.planned, same.applied), (2, 2))
        self.assertEqual({item.state for item in same.document.write_units}, {"validated"})

        other = self._run(_Analyzer(source="raw.S"), "p0").document
        self.assertEqual(
            sorted((item.state, len(item.sources)) for item in other.write_units),
            [("review_required", 1), ("validated", 0)],
        )
        self.assertTrue(all(item.reviews for item in other.write_units))
        self.assertEqual(self._run(_Analyzer(), "unknown").planned, 0)

    def test_a_failed_repetition_leaves_the_decision_standing(self) -> None:
        self._build("INSERT INTO mart.T SELECT a FROM raw.S")
        [unit] = self._run(_Analyzer()).document.write_units
        self.oparel.lineage.decide("db", unit.id, decision="reject", reason="Never runs.")

        failed = self._run(_Analyzer("mart.Other"), "p0")
        self.assertEqual((failed.planned, failed.applied), (1, 0))
        self.assertEqual([item.state for item in failed.document.write_units], ["rejected"])

        # The definition is open now, and the decision must not block it for good.
        later = self._run(_Analyzer(source="raw.S"), "p0")
        self.assertEqual(later.applied, 1)
        [unit] = later.document.write_units
        self.assertEqual((unit.state, unit.reviews[0].decision), ("review_required", "reject"))

    def test_an_open_definition_keeps_a_decision_on_the_same_write(self) -> None:
        self._build("INSERT INTO mart.T SELECT a FROM raw.S")
        [unit] = self._run(_Analyzer()).document.write_units
        self.oparel.lineage.decide("db", unit.id, decision="reject", reason="Never runs.")
        self._run(_Analyzer("mart.Other"), "p0")
        later = self._run(_Analyzer())
        self.assertEqual((later.planned, later.applied), (1, 1))
        self.assertEqual([item.state for item in later.document.write_units], ["rejected"])

    def test_split_and_join_change_nothing(self) -> None:
        self._build("INSERT INTO mart.T VALUES (1)", "SELECT 1")
        document = self._run(_Analyzer()).document
        self.assertEqual(join_definitions(document, split_by_definition(document)), document)

    def test_any_installed_analyzer_can_be_named(self) -> None:
        self._build("INSERT INTO mart.T VALUES (1)")
        with patch("oparel.lineage.analyzers.entry_points") as points:
            points.return_value.select.return_value = (
                type("_Point", (), {"name": "words", "load": staticmethod(lambda: _Analyzer)})(),
            )
            result = run_lineage_analysis_use_case(
                "db", source_path=self.source, analyzer="words", runtime=self.oparel.runtime,
            )
        self.assertEqual((result.applied, result.analyzer, result.sqlglot_applied), (1, "words", 0))
