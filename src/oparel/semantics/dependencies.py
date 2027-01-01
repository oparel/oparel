"""Read references out of declared expressions without evaluating them.

The scanners recognise identifiers, member templates (``${CUBE}.col``, ``${view.field}``),
DAX and MDX member references and MetricFlow filter calls. Function names, keywords, literals and
comments are skipped. Nothing is executed: Jinja, JavaScript, Python and SQL stay text.

A dependency reference is Oparel's normalized name of the input: ``dataset.name`` when the dataset
is known, otherwise the bare name. The expression itself stays verbatim on its owner.
"""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import replace

from oparel.semantics.model import SemanticDependency, SemanticField, SemanticMetric, SemanticModel

DAX = "dax"

_IDENTIFIER = r'(?:[A-Za-z_][A-Za-z0-9_$]*|"[^"]+"|`[^`]+`|\[[^\]]+\])'
_QUALIFIED = re.compile(rf"{_IDENTIFIER}(?:\s*\.\s*{_IDENTIFIER})*")
_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_TEMPLATE = re.compile(rf"\$?\{{\s*({_NAME})(?:\s*\.\s*({_NAME}))?\s*\}}")
_TEMPLATE_COLUMN = re.compile(
    r"\$?\{\s*(CUBE|TABLE)\s*\}\s*\.\s*(" + _IDENTIFIER + r")",
)
# ``RETURN [Total]`` and ``NOT [Flag]`` read a measure; a table of that name has to be quoted.
_DAX_COLUMN = re.compile(
    r"(?:'((?:[^']|'')+)'|\b(?!(?:RETURN|NOT|IN)\b)([A-Za-z_][A-Za-z0-9_]*))\s*\[([^\]]+)\]",
    re.IGNORECASE,
)
_DAX_MEASURE = re.compile(r"(?:(?<![\w'\]])|(?<=\bRETURN)|(?<=\bNOT))\[([^\]]+)\]", re.IGNORECASE)
_DAX_VARIABLE = re.compile(r"\bVAR\s+(\w+)", re.IGNORECASE)
# What is left once columns, measures and literals are gone: calls, other brackets and names.
_DAX_TOKEN = re.compile(
    r"(?<!\w)(?P<call>[^\W\d][\w.]*)\s*\(|(?P<open>[({])|(?P<close>[)}])|(?P<comma>,)"
    r"|'(?P<quoted>(?:[^']|'')+)'|(?<!\w)(?P<word>[^\W\d]\w*)",
)
# As a filter of CALCULATE these take a filter away. The table itself adds nothing then. The first
# argument is no filter: ``CALCULATETABLE(ALL(Sales))`` returns the rows of the table.
_DAX_UNFILTER = frozenset({"all", "allexcept", "allnoblankrow", "allselected", "removefilters"})
_DAX_CALCULATE = frozenset({"calculate", "calculatetable"})
# Their first argument is a table, also when the model does not have it.
_DAX_OVER_TABLE = frozenset({
    "addcolumns", "averagex", "calculatetable", "concatenatex", "countax", "countrows", "countx",
    "distinct", "filter", "maxx", "minx", "productx", "rankx", "relatedtable", "selectcolumns",
    "summarize", "sumx", "values",
})
# These ask how the report is filtered, not what the table holds.
_DAX_FILTER_STATE = frozenset({"isfiltered", "iscrossfiltered"})
_MDX_MEASURE = re.compile(r"\[Measures\]\s*\.\s*\[([^\]]+)\]", re.IGNORECASE)
_METRICFLOW_CALL = re.compile(
    r"\b(Dimension|TimeDimension|Entity|Metric)\s*\(\s*['\"]([^'\"]+)['\"]",
)
# Literals and comments in one left-to-right scan, so ``'a--b'`` or a URL with ``//`` inside a
# literal never starts a comment that swallows the rest of the line.
_COMMENTS = r"/\*.*?\*/|--[^\n]*|//[^\n]*"
_SQL_NOISE = re.compile(r"'(?:[^']|'')*'|" + _COMMENTS, re.DOTALL)
_DAX_NOISE = re.compile(r'"(?:[^"]|"")*"|' + _COMMENTS, re.DOTALL)
_KEYWORDS = frozenset(
    {
        "all",
        "and",
        "any",
        "as",
        "asc",
        "between",
        "bigint",
        "bool",
        "boolean",
        "both",
        "by",
        "case",
        "cast",
        "char",
        "current",
        "date",
        "day",
        "decimal",
        "desc",
        "distinct",
        "double",
        "else",
        "end",
        "escape",
        "exists",
        "extract",
        "false",
        "filter",
        "first",
        "float",
        "following",
        "from",
        "full",
        "hour",
        "if",
        "ilike",
        "in",
        "int",
        "integer",
        "interval",
        "is",
        "join",
        "last",
        "leading",
        "left",
        "like",
        "limit",
        "minute",
        "month",
        "not",
        "null",
        "nulls",
        "numeric",
        "of",
        "on",
        "or",
        "order",
        "outer",
        "over",
        "partition",
        "preceding",
        "precision",
        "quarter",
        "range",
        "real",
        "right",
        "row",
        "rows",
        "second",
        "select",
        "smallint",
        "some",
        "string",
        "text",
        "then",
        "time",
        "timestamp",
        "to",
        "trailing",
        "true",
        "unbounded",
        "union",
        "unknown",
        "using",
        "varchar",
        "week",
        "when",
        "where",
        "with",
        "within",
        "year",
    }
)
_SELF_TEMPLATES = frozenset({"CUBE", "TABLE"})


def identifier_parts(value: str) -> tuple[str, ...]:
    """Split a (possibly quoted) qualified identifier; ``()`` when the value is not one."""
    candidate = value.strip()
    if not candidate or any(character in candidate for character in "();\n\r"):
        return ()
    parts: list[str] = []
    for raw in _split_dots(candidate):
        part = raw.strip()
        if len(part) >= 2 and (
            (part[0] == part[-1] and part[0] in {'"', "`"}) or (part[0] == "[" and part[-1] == "]")
        ):
            part = part[1:-1]
        if not part:
            return ()
        parts.append(part)
    return tuple(parts)


def sole_column(expression: str) -> str | None:
    """The column name when an expression is nothing but one column reference."""
    candidate = expression.strip()
    template = _TEMPLATE_COLUMN.fullmatch(candidate)
    if template is not None:
        parts = identifier_parts(template.group(2))
        return parts[-1] if parts else None
    if not _QUALIFIED.fullmatch(candidate):
        return None
    parts = identifier_parts(candidate)
    if not parts or parts[-1].casefold() in _KEYWORDS:
        return None
    return parts[-1]


def sql_references(expression: str) -> tuple[tuple[str, str], ...]:
    """``(hint, reference)`` pairs for identifiers and member templates in SQL-like text.

    ``${CUBE}.col``/``${TABLE}.col`` are physical columns of the owner; ``${member}`` and
    ``${dataset.member}`` are members; other identifiers stay ``unknown`` until resolution."""
    found: list[tuple[str, str]] = []
    text = _strip_noise(expression)

    def template(match: re.Match[str]) -> str:
        head, tail = match.group(1), match.group(2)
        if head in _SELF_TEMPLATES and tail is None:
            return " " + head + " "
        if head in _SELF_TEMPLATES:
            found.append(("unknown", tail))
        else:
            found.append(("unknown", f"{head}.{tail}" if tail else head))
        return " "

    def column(match: re.Match[str]) -> str:
        parts = identifier_parts(match.group(2))
        if parts:
            found.append(("column", parts[-1]))
        return " "

    text = _TEMPLATE_COLUMN.sub(column, text)
    text = _TEMPLATE.sub(template, text)
    for match in _QUALIFIED.finditer(text):
        tail = text[match.end() :].lstrip()
        head = text[: match.start()]
        if tail.startswith("(") or head.endswith("::") or head[-1:].isalnum():
            continue
        parts = identifier_parts(match.group(0))
        if not parts or (len(parts) == 1 and parts[0].casefold() in _KEYWORDS):
            continue
        if len(parts) == 1 and parts[0] in _SELF_TEMPLATES:
            continue
        found.append(("unknown", ".".join(parts[-2:])))
    return _unique(found)


def dax_references(expression: str) -> tuple[tuple[str, str], ...]:
    """``'Table'[Column]`` and ``Table[Column]`` as columns, bare ``[Name]`` as measure refs."""
    text = _DAX_NOISE.sub(" ", expression)
    found: list[tuple[str, str]] = []

    def column(match: re.Match[str]) -> str:
        table = (match.group(1) or match.group(2) or "").replace("''", "'")
        found.append(("unknown", f"{table}.{match.group(3).strip()}"))
        return " "

    text = _DAX_COLUMN.sub(column, text)
    found.extend(("unknown", item.strip()) for item in _DAX_MEASURE.findall(text))
    return _unique(found)


def dax_tables(expression: str, known: Collection[str], home: str | None) -> tuple[str, ...]:
    """Tables whose rows DAX uses without naming a column, as in ``COUNTROWS(FILTER(Orders, …))``.

    A bare word is a table when it is one of ``known`` (casefolded) or stands where a function
    takes its table. ``COUNTROWS()`` counts ``home``, the table of the measure."""
    text = _DAX_COLUMN.sub(" 0 ", _DAX_NOISE.sub(" ", expression))
    text = _DAX_MEASURE.sub(" 0 ", text)
    variables = {item.casefold() for item in _DAX_VARIABLE.findall(text)}
    found: dict[str, str] = {}
    calls: list[tuple[str, int]] = []  # the functions around a name, each with where it opens
    commas: list[int] = []  # and how many arguments of it are complete
    for token in _DAX_TOKEN.finditer(text):
        following = text[token.end():].lstrip()[:1]
        if token["call"] or token["open"]:
            calls.append(((token["call"] or "").casefold(), token.end()))
            commas.append(0)
            if calls[-1][0] == "countrows" and following == ")" and home:
                found.setdefault(home.casefold(), home)
            continue
        if token["close"]:
            del calls[-1:], commas[-1:]
            continue
        if token["comma"]:
            commas[-1:] = [item + 1 for item in commas[-1:]]
            continue
        name = (token["quoted"] or "").replace("''", "'") or token["word"]
        if token["word"] and name.casefold() in variables:
            continue
        inner, opened = calls[-1] if calls else ("", 0)
        as_filter = len(calls) > 1 and calls[-2][0] in _DAX_CALCULATE and commas[-2] > 0
        if inner in _DAX_FILTER_STATE or (inner in _DAX_UNFILTER and as_filter):
            continue
        placed = inner in _DAX_OVER_TABLE and following in {")", ","} and (
            not text[opened:token.start()].strip()
        )
        if token["quoted"] or placed or name.casefold() in known:
            found.setdefault(name.casefold(), name)
    return tuple(found.values())


def mdx_references(expression: str) -> tuple[tuple[str, str], ...]:
    return _unique([("metric", item.strip()) for item in _MDX_MEASURE.findall(expression)])


def metricflow_filter_references(text: str) -> tuple[tuple[str, str], ...]:
    """``Dimension('entity__name')`` → field ``name``; ``Metric('m')`` → metric ``m``."""
    found: list[tuple[str, str]] = []
    for call, argument in _METRICFLOW_CALL.findall(text):
        name = argument.split("__")[-1]
        if call == "Metric":
            found.append(("metric", argument))
        elif name != "metric_time":
            found.append(("field", name))
    return _unique(found)


def dependencies(
    pairs: tuple[tuple[str, str], ...],
    *,
    evidence: str,
) -> tuple[SemanticDependency, ...]:
    return tuple(
        SemanticDependency(kind=kind, reference=reference, evidence=evidence)
        for kind, reference in pairs
    )


def resolve_model_dependencies(model: SemanticModel) -> SemanticModel:
    """Qualify and resolve every dependency inside its model; unknown names stay visible."""
    resolver = _Resolver(model)
    datasets = tuple(
        replace(
            dataset,
            fields=tuple(
                replace(field, dependencies=resolver.resolve(field, dataset.name))
                for field in dataset.fields
            ),
        )
        for dataset in model.datasets
    )
    metrics = tuple(
        replace(metric, dependencies=resolver.resolve(metric, metric.dataset))
        for metric in model.metrics
    )
    return replace(model, datasets=datasets, metrics=metrics)


def metric_local_name(metric: SemanticMetric) -> str:
    prefix = f"{metric.dataset}."
    if metric.dataset and metric.name.startswith(prefix):
        return metric.name[len(prefix) :]
    return metric.name


class _Resolver:
    def __init__(self, model: SemanticModel) -> None:
        self.datasets = {item.name.casefold(): item.name for item in model.datasets}
        self.fields: dict[tuple[str, str], SemanticField] = {
            (dataset.name.casefold(), field.name.casefold()): field
            for dataset in model.datasets
            for field in dataset.fields
        }
        self.metrics = {item.name.casefold(): item for item in model.metrics}
        self.local_metrics: dict[str, list[SemanticMetric]] = {}
        self.scoped_metrics: dict[tuple[str, str], SemanticMetric] = {}
        for metric in model.metrics:
            local = metric_local_name(metric).casefold()
            self.local_metrics.setdefault(local, []).append(metric)
            if metric.dataset:
                self.scoped_metrics[(metric.dataset.casefold(), local)] = metric

    def resolve(
        self,
        owner: SemanticField | SemanticMetric,
        owner_dataset: str | None,
    ) -> tuple[SemanticDependency, ...]:
        resolved: list[SemanticDependency] = []
        seen: set[tuple[str, str]] = set()
        for item in owner.dependencies:
            result = self._one(item, owner_dataset, owner.id)
            if result.target_id == owner.id:
                continue
            key = (result.kind, result.reference)
            if key not in seen:
                seen.add(key)
                resolved.append(result)
        return tuple(resolved)

    def _one(
        self,
        item: SemanticDependency,
        owner_dataset: str | None,
        owner_id: str,
    ) -> SemanticDependency:
        """An expression cannot use its own owner: ``revenue: SUM(revenue)`` reads the column
        ``revenue``, so the owner is never a resolution candidate."""
        parts = identifier_parts(item.reference) or (item.reference,)
        name = parts[-1]
        qualified = len(parts) >= 2
        qualifier = self.datasets.get(parts[-2].casefold()) if qualified else None
        # A qualifier naming no dataset of this model points outside it; never fall back to
        # the owner's dataset or to a same-named local member then.
        external = qualified and qualifier is None
        dataset = None if external else qualifier or owner_dataset
        if item.kind in {"field", "unknown"}:
            field = (
                None
                if external
                else self._field(
                    dataset,
                    name,
                    allow_global=item.kind == "field",
                )
            )
            if field is not None and field.id == owner_id and dataset is not None:
                # ``order_total: COALESCE(order_total, 0)`` reads the physical column.
                return replace(item, kind="column", reference=f"{dataset}.{name}")
            if field is not None:
                field_dataset = dataset or self._dataset_of(field)
                return replace(
                    item,
                    kind="field",
                    reference=f"{field_dataset}.{field.name}" if field_dataset else field.name,
                    target_id=field.id,
                )
        if item.kind in {"metric", "unknown"}:
            scope = qualifier or owner_dataset
            explicit = qualifier is not None
            metric = self._metric(item.reference, scope, name, external=external, explicit=explicit)
            if metric is not None and metric.id == owner_id:
                metric = self._metric(
                    item.reference,
                    scope,
                    name,
                    external=external,
                    explicit=explicit,
                    excluded=owner_id,
                )
            if metric is not None:
                return replace(item, kind="metric", reference=metric.name, target_id=metric.id)
        if external:
            return item
        if item.kind == "column" or (item.kind == "unknown" and dataset is not None):
            if dataset is None:
                return replace(item, kind="unknown", reference=name)
            return replace(item, kind="column", reference=f"{dataset}.{name}")
        return item

    def _field(
        self,
        dataset: str | None,
        name: str,
        *,
        allow_global: bool,
    ) -> SemanticField | None:
        if dataset is not None:
            return self.fields.get((dataset.casefold(), name.casefold()))
        if not allow_global:
            return None
        matches = [
            field
            for (_dataset, field_name), field in self.fields.items()
            if field_name == name.casefold()
        ]
        return matches[0] if len(matches) == 1 else None

    def _dataset_of(self, field: SemanticField) -> str | None:
        for (dataset, _name), candidate in self.fields.items():
            if candidate is field:
                return self.datasets[dataset]
        return None

    def _metric(
        self,
        reference: str,
        scope: str | None,
        name: str,
        *,
        external: bool,
        explicit: bool,
        excluded: str | None = None,
    ) -> SemanticMetric | None:
        exact = self.metrics.get(reference.casefold())
        if exact is not None and exact.id == excluded:
            exact = None
        if exact is not None or external:
            return exact
        if scope is not None:
            # The owner's own dataset first: ``${revenue}`` in cube A means A's revenue.
            scoped = self.scoped_metrics.get((scope.casefold(), name.casefold()))
            if scoped is not None and scoped.id != excluded:
                return scoped
            if explicit:
                return None
        candidates = [
            item for item in self.local_metrics.get(name.casefold(), []) if item.id != excluded
        ]
        return candidates[0] if len(candidates) == 1 else None


def _strip_noise(expression: str) -> str:
    return _SQL_NOISE.sub(" ", expression)


def _split_dots(value: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    closing: str | None = None
    for character in value:
        if closing is not None:
            current.append(character)
            if character == closing:
                closing = None
            continue
        if character in {'"', "`"}:
            closing = character
        elif character == "[":
            closing = "]"
        if character == ".":
            parts.append("".join(current))
            current = []
            continue
        current.append(character)
    parts.append("".join(current))
    return parts


def _unique(pairs: list[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    seen: set[tuple[str, str]] = set()
    result: list[tuple[str, str]] = []
    for pair in pairs:
        if pair not in seen and pair[1]:
            seen.add(pair)
            result.append(pair)
    return tuple(result)
