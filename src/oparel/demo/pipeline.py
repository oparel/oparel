"""The nightly load of the demo estate: its SQL scripts, run for real, and their lineage.

Reading SQL needs an analyzer from the Hub. The demo has to work without one, so the result of
that analyzer ships next to the scripts (see ``tools/demo_lineage.py``). It passes the same checks
as any other analysis, and it is refused if a script was changed since.
"""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from oparel.lineage.analyzers import StaticLineageAnalysisResult
from oparel.lineage.source import SourceDefinition

ANALYSES = "lineage.json"
WORKFLOW = "nightly_load"


def resource(name: str) -> str:
    """One file of the packaged estate, by its path below ``retail/``."""
    return files("oparel.demo").joinpath("retail", *name.split("/")).read_text(encoding="utf-8")


def scripts() -> dict[str, str]:
    """The load scripts by file name, in the order in which they run."""
    folder = files("oparel.demo").joinpath("retail", "etl")
    names = sorted(item.name for item in folder.iterdir() if item.name.endswith(".sql"))
    return {name: resource(f"etl/{name}") for name in names}


def definition(name: str, content: str) -> SourceDefinition:
    return SourceDefinition(
        external_id=name, kind="script", name=name, qualified_name=f"etl/{name}",
        language="sqlite", content=content, source_reference=f"etl/{name}",
    )


def lineage_input() -> dict[str, Any]:
    """The scripts and their order as the input that ``oparel lineage build`` reads."""
    names = list(scripts())
    return {
        "format_version": "oparel.lineage-input.v0.2",
        "source": {"kind": "sql", "name": WORKFLOW, "reference": "etl"},
        "workflow": {
            "external_id": WORKFLOW,
            "name": WORKFLOW,
            "steps": [
                {
                    "external_id": name, "name": name, "definition_id": name,
                    "depends_on": names[number - 1:number] if number else [],
                }
                for number, name in enumerate(names)
            ],
        },
        "definitions": [
            {
                "external_id": item.external_id, "kind": item.kind, "name": item.name,
                "qualified_name": item.qualified_name, "language": item.language,
                "content": item.content, "source_reference": item.source_reference,
            }
            for item in (definition(name, content) for name, content in scripts().items())
        ],
        "materializations": [],
        "observations": [],
    }


class PackagedAnalyzer:
    """Returns the analysis that ships with the demo, as long as it fits the script."""

    name = "demo"

    def __init__(self) -> None:
        self._analyses: dict[str, dict[str, Any]] = json.loads(resource(ANALYSES))

    def analyze(
        self, definition: SourceDefinition, *, dialect: str | None = None,
    ) -> StaticLineageAnalysisResult:
        found = self._analyses.get(definition.external_id)
        fits = found is not None and found["content_hash"] == definition.content_hash
        return StaticLineageAnalysisResult(
            status="complete" if fits else "unsupported",
            dialect=definition.language,
            engine_version="1",
            adapter_version="oparel.demo-lineage.v1",
            analysis=found["analysis"] if found is not None and fits else None,
            failure_code=None if fits else "demo_script_changed",
        )
