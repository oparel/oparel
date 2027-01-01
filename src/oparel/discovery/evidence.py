"""How much of a column finds its partner over one join, as earlier discovery runs measured it."""

from __future__ import annotations

from collections.abc import Iterator

from oparel.discovery.contracts import DiscoveryFailure
from oparel.discovery.programs import DiscoveryProgram, DiscoveryTransform
from oparel.discovery.runs import DiscoveryCandidate, DiscoveryObservation, DiscoveryRun
from oparel.runtime import OparelRuntime, resolve_runtime

JOIN_EVIDENCE_RUN_LIMIT = 60


def join_evidence_use_case(
    graph_name: str,
    *,
    source_fields: tuple[str, ...],
    target_fields: tuple[str, ...],
    runtime: OparelRuntime | None = None,
) -> tuple[dict[str, object], ...]:
    """The newest measurement for each recipe the columns were compared with, plain equality first.

    Only the newest runs are read. A run that this version cannot read is skipped, because old
    evidence must never stop a person from looking at a table. Columns are the same whatever their
    case, as when a program is submitted, and in whatever order the pairs of a join are listed.
    """
    if len(source_fields) != len(target_fields):
        return ()  # A declared key whose target columns the database did not name.
    wanted = sorted(zip(map(_name, source_fields), map(_name, target_fields), strict=True))
    found: dict[object, tuple[tuple[str, ...], dict[str, object]]] = {}
    for run in _newest_runs(graph_name, runtime):
        for candidate in reversed(run.candidates):
            program = candidate.program
            if (
                not isinstance(program, DiscoveryProgram)
                or program.comparison not in {"exact", "normalized_exact"}
            ):
                continue
            pairs = _pairs(program)
            if [pair for pair, _transforms in pairs] != wanted:
                continue
            # Two parts of the same column are two recipes, although both are a `fixed_segment`.
            recipe = tuple(transforms for _pair, transforms in pairs)
            kinds = tuple(sorted({
                item.kind for sides in recipe for side in sides for item in side
            }))
            observation = _latest(candidate)
            if (
                recipe in found
                or observation is None
                or observation.metrics is None
                or observation.metrics.basis not in {"population", "source_distinct"}
            ):
                continue
            found[recipe] = kinds, {
                "basis": observation.metrics.basis,
                "complete": observation.evidence_level == "population_tested"
                and not observation.truncated,
                "evaluated": observation.metrics.evaluated_count,
                "matched": observation.metrics.matched_count,
                "run_id": run.id,
                "transforms": list(kinds),
            }
    ordered = sorted(found.values(), key=lambda item: (len(item[0]), item[0]))
    return tuple(evidence for _kinds, evidence in ordered)


def _name(reference: str) -> str:
    return reference.strip().lower()


def _pairs(
    program: DiscoveryProgram,
) -> list[tuple[tuple[str, str], tuple[tuple[DiscoveryTransform, ...], ...]]]:
    """Each pair of columns with what was done to either side."""
    pairs = zip(map(_name, program.source_fields), map(_name, program.target_fields), strict=True)
    transforms = zip(program.source_transforms, program.target_transforms, strict=True)
    return sorted(zip(pairs, transforms, strict=True), key=lambda item: item[0])


def _newest_runs(graph_name: str, runtime: OparelRuntime | None) -> Iterator[DiscoveryRun]:
    store = resolve_runtime(runtime).discovery_store()
    for run_id in store.newest(JOIN_EVIDENCE_RUN_LIMIT):
        try:
            run = store.load(run_id)
        except DiscoveryFailure:
            continue
        if run.kind == "join_discovery" and run.graph_name == graph_name:
            yield run


def _latest(candidate: DiscoveryCandidate) -> DiscoveryObservation | None:
    return next(
        (item for item in reversed(candidate.observations) if item.status == "succeeded"), None
    )
