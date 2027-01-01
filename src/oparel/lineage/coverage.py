"""Dependency-free coverage guard for potential SQL and Python/PySpark write statements."""

from __future__ import annotations

import re
from dataclasses import dataclass

_WRITE = re.compile(r"(?im)^[ \t]*(?P<operation>INSERT|UPDATE|DELETE|MERGE|TRUNCATE)\b")
_LOCAL_SELECT_INTO = re.compile(r"(?im)^[ \t]*INTO[ \t]+[#@]")
_SINGLE_LINE_SELECT_INTO = re.compile(r"(?im)^[ \t]*SELECT\b[^\n;]*\bINTO\b")
_TSQL_SELECT_INTO = re.compile(r"(?im)^[ \t]*INTO[ \t]+[\w\[\"]")
_INTO_OWNER = re.compile(r"(?i)\b(SELECT|INSERT|MERGE|FETCH|OUTPUT)\b|;")
# `WHEN MATCHED THEN UPDATE SET` belongs to its MERGE. `IF x THEN INSERT INTO t` does not.
_MERGE_BRANCH = re.compile(
    r"(?i)(?:INSERT\s*(?:\(|VALUES\b|DEFAULT\b)|UPDATE\s+SET\b|DELETE\s*(?:;|\Z|WHEN\b|OUTPUT\b|OPTION\b))"
)
_AFTER_THEN = re.compile(r"(?i)\bTHEN\s*\Z")
_NOT_A_WRITE = re.compile(r"(?i)UPDATE\s+STATISTICS\b")
_ANY_WRITE = re.compile(r"(?i)\b(?P<operation>INSERT|UPDATE|DELETE|MERGE|TRUNCATE|INTO)\b")
_TSQL_LANGUAGES = frozenset({"mssql", "sqlserver", "t-sql", "tsql"})

NON_SQL_LANGUAGES = frozenset({"python", "pyspark", "scala", "r", "javascript", "typescript"})
_PYTHON_LANGUAGES = frozenset({"python", "pyspark"})

_PY_INSERT = re.compile(
    r"(?:\.writeTo\s*\("
    r"|\.write\."
    r"|\.saveAsTable\s*\("
    r"|\.insertInto\s*\("
    r"|\.to_sql\s*\("
    r"|\.to_parquet\s*\("
    r"|\bwrite_deltalake\s*\("
    r"|\btable\.(?:append|overwrite)\s*\("
    r"|\b_?write_(?:iceberg_)?table\s*\()"
)
_PY_MERGE = re.compile(
    r"(?:\bDeltaTable\b[^\n]*\.merge\s*\("
    r"|\.alias\s*\([^)]*\)\s*\.merge\s*\("
    r"|\bdelta_?table\w*\.merge\s*\()"
)
_PY_SQL_CALL = re.compile(
    r"(?:spark\.sql|\.execute)\s*\(\s*(?:[rfbuRFBU]{0,2})(?P<quote>\"\"\"|'''|\"|')"
    r"(?P<body>.*?)(?P=quote)",
    re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class WriteMarker:
    operation: str
    line: int
    text: str

    def to_dict(self) -> dict[str, object]:
        return {"line": self.line, "operation": self.operation, "text": self.text}


def is_non_sql_language(language: str | None) -> bool:
    """Return True when ``language`` is a non-SQL script language (e.g. Python/PySpark)."""
    return bool(language and language.strip().casefold() in NON_SQL_LANGUAGES)


def write_markers(source: str, *, language: str | None = None) -> tuple[WriteMarker, ...]:
    """Locate possible writes without claiming their targets or data dependencies."""
    if language and language.strip().casefold() in _PYTHON_LANGUAGES:
        return _python_write_markers(source)
    if is_non_sql_language(language):
        return ()
    tsql = bool(language and language.strip().casefold() in _TSQL_LANGUAGES)
    return _sql_write_markers(source, tsql=tsql)


def possible_writes(source: str, *, strings: bool = False) -> frozenset[tuple[int, str]]:
    """Every line a write could start on, also in the middle, as in `IF @full = 1 DELETE FROM t`.

    ``write_markers`` lists the lines a proposal must explain. This wider set says where a
    proposal may claim a write at all. ``strings`` also looks into literals, for dynamic SQL.
    """
    text = source if strings else _mask_comments_and_strings(source)
    found: set[tuple[int, str]] = set()
    for match in _ANY_WRITE.finditer(text):
        operation = match.group("operation").casefold()
        line = text.count("\n", 0, match.start()) + 1
        # `SELECT ... INTO t` creates its target, `OUTPUT ... INTO t` inserts into it.
        found.update((line, item) for item in (
            ("select_into", "insert") if operation == "into" else (operation,)
        ))
    return frozenset(found)


def _python_write_markers(source: str) -> tuple[WriteMarker, ...]:
    lines = source.splitlines()
    masked = _mask_python_comments(source)
    masked_lines = masked.splitlines()
    found: dict[tuple[int, str], WriteMarker] = {}
    for match in _PY_SQL_CALL.finditer(masked):
        body = match.group("body")
        body_start_line = masked.count("\n", 0, match.start("body")) + 1
        for sql_marker in _sql_write_markers(body):
            lineno = body_start_line + sql_marker.line - 1
            if 1 <= lineno <= len(lines):
                found[(lineno, sql_marker.operation)] = WriteMarker(
                    sql_marker.operation,
                    lineno,
                    lines[lineno - 1].strip(),
                )
    for lineno, (raw_line, code) in enumerate(zip(lines, masked_lines, strict=False), start=1):
        stripped = code.strip()
        if not stripped or stripped.startswith("def ") or stripped.startswith("class "):
            continue
        if _PY_INSERT.search(code):
            found[(lineno, "insert")] = WriteMarker("insert", lineno, raw_line.strip())
        elif _PY_MERGE.search(code):
            found[(lineno, "merge")] = WriteMarker("merge", lineno, raw_line.strip())
    return tuple(sorted(found.values(), key=lambda item: (item.line, item.operation)))


def _mask_python_comments(source: str) -> str:
    """Replace Python `#` comments with spaces while preserving quotes and line numbers."""
    result: list[str] = []
    index = 0
    length = len(source)
    in_quote: str | None = None
    while index < length:
        ch = source[index]
        if in_quote is not None:
            if ch == "\\" and len(in_quote) == 1 and index + 1 < length:
                result.append(ch)
                result.append(source[index + 1])
                index += 2
                continue
            if source.startswith(in_quote, index):
                result.append(in_quote)
                index += len(in_quote)
                in_quote = None
                continue
            result.append(ch)
            index += 1
            continue
        if ch in {"'", '"'}:
            triple = ch * 3
            if source.startswith(triple, index):
                in_quote = triple
                result.append(triple)
                index += 3
                continue
            in_quote = ch
            result.append(ch)
            index += 1
            continue
        if ch == "#":
            while index < length and source[index] != "\n":
                result.append(" ")
                index += 1
            continue
        result.append(ch)
        index += 1
    return "".join(result)


def _sql_write_markers(source: str, *, tsql: bool = False) -> tuple[WriteMarker, ...]:
    masked = _mask_comments_and_strings(source)
    original_lines = source.splitlines()
    found: dict[tuple[int, str], WriteMarker] = {}
    for match in _WRITE.finditer(masked):
        operation = match.group("operation").casefold()
        verb = match.start("operation")
        if _NOT_A_WRITE.match(masked, verb) or (
            _MERGE_BRANCH.match(masked, verb)
            and _AFTER_THEN.search(masked, max(0, match.start() - 200), match.start())
        ):
            continue
        line = masked.count("\n", 0, match.start()) + 1
        found[(line, operation)] = WriteMarker(operation, line, original_lines[line - 1].strip())
    patterns = (_LOCAL_SELECT_INTO, _SINGLE_LINE_SELECT_INTO)
    for pattern in (*patterns, _TSQL_SELECT_INTO) if tsql else patterns:
        for match in pattern.finditer(masked):
            line = masked.count("\n", 0, match.start()) + 1
            if tsql and pattern is not _SINGLE_LINE_SELECT_INTO:
                # `INSERT`, `FETCH` and `OUTPUT` have an INTO of their own.
                owners = _INTO_OWNER.findall(masked, 0, match.start())
                if not owners or owners[-1].casefold() != "select":
                    continue
            if any(key[0] == line and key[1] == "insert" for key in found):
                continue
            found[(line, "select_into")] = WriteMarker(
                "select_into",
                line,
                original_lines[line - 1].strip(),
            )
    return tuple(sorted(found.values(), key=lambda item: (item.line, item.operation)))


def _mask_comments_and_strings(source: str) -> str:
    result: list[str] = []
    index = 0
    state = "normal"
    while index < len(source):
        character = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if state == "normal":
            if character == "-" and following == "-":
                result.extend((" ", " "))
                index += 2
                state = "line_comment"
                continue
            if character == "/" and following == "*":
                result.extend((" ", " "))
                index += 2
                state = "block_comment"
                continue
            if character == "'":
                result.append(" ")
                index += 1
                state = "string"
                continue
            result.append(character)
            index += 1
            continue
        if state == "line_comment":
            if character == "\n":
                result.append("\n")
                state = "normal"
            else:
                result.append(" ")
            index += 1
            continue
        if state == "block_comment":
            if character == "*" and following == "/":
                result.extend((" ", " "))
                index += 2
                state = "normal"
                continue
            result.append("\n" if character == "\n" else " ")
            index += 1
            continue
        if character == "'" and following == "'":
            result.extend((" ", " "))
            index += 2
            continue
        if character == "'":
            result.append(" ")
            index += 1
            state = "normal"
            continue
        result.append("\n" if character == "\n" else " ")
        index += 1
    return "".join(result)
