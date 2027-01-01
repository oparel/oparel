"""Flat glossary rows and exact writable cells in structured corporate documents."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html import escape
from itertools import pairwise
from xml.parsers import expat

from oparel.semantics.errors import SemanticFailure
from oparel.semantics.spans import Span, TextEdit, insertion_point, parse_spans
from oparel.semantics.structured import load_structured_mapping


def invalid(message: str) -> SemanticFailure:
    return SemanticFailure("invalid_semantic_mapping", message)


@dataclass
class Row:
    values: dict[str, str] = field(default_factory=dict)
    cells: dict[str, tuple[int, int]] = field(default_factory=dict)
    mapping: Span | None = None
    empty_xml: dict[str, tuple[int, int]] = field(default_factory=dict)
    front_offset: int = 0

    def edit(self, text: str, column: str, value: str, kind: str) -> TextEdit | None:
        if kind == "xml":
            value = escape(value, quote=True)
            if column in self.empty_xml:
                start, end = self.empty_xml[column]
                return TextEdit(start, end, ">" + value + "</" + column + ">")
        elif self.mapping:
            value = json.dumps(value, ensure_ascii=False)
            if column not in self.values and kind == "markdown" and self.front_offset:
                pos = self.front_offset
                nl = "\r\n" if "\r\n" in text else "\n"
                return TextEdit(pos, pos, json.dumps(column) + ": " + value + nl)
            if column not in self.values and kind == "json":
                point = insertion_point(text, self.mapping, json_style=True)
                if point:
                    pair = json.dumps(column) + ": " + value
                    return TextEdit(point.position, point.position, point.before + pair)
        elif any(c in value for c in "|\r\n"):
            return None
        if column not in self.cells:
            return None
        start, end = self.cells[column]
        if self.front_offset:
            if text.startswith("&", start):
                return None
            if start == end:
                value = " " + value
            while end > start and text[end - 1] in " \t\r\n":
                end -= 1
        return TextEdit(start, end, value)


def _mapping_row(data: object, span: Span, offset: int = 0) -> Row:
    if not isinstance(data, dict) or span.kind != "mapping":
        raise invalid("Expected an object for every glossary row.")
    row = Row(mapping=span, front_offset=offset)
    for name, key, cell in span.entries:
        if name in row.values:
            raise invalid("Duplicate key in glossary row.")
        value = data.get(name)
        row.values[name] = "" if value is None else str(value).strip()
        if cell.kind == "scalar" and cell.start >= key.end and isinstance(value, str | None):
            row.cells[name] = (offset + cell.start, offset + cell.end)
    return row


def json_selector(text: str) -> str:
    try:
        root = json.loads(text)
    except ValueError as exc:
        raise invalid("Invalid glossary JSON.") from exc
    candidates = []

    def visit(node: object, path: str) -> None:
        if isinstance(node, list) and node and all(isinstance(item, dict) for item in node):
            candidates.append(path + "[*]")
        elif isinstance(node, dict):
            for key, child in node.items():
                visit(child, path + "." + key)

    visit(root, "$")
    if len(candidates) != 1:
        raise invalid("Expected a single JSON row array. Specify input.selector in a mapping.")
    return candidates[0]


def _json_rows(text: str, selector: str) -> list[Row]:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise invalid("Invalid glossary JSON.") from exc
    root = parse_spans(text, json_source=True)
    selector = selector or ("$.rows[*]" if isinstance(data, dict) else "$[*]")
    if not re.fullmatch(r"\$(?:\.[\w-]+)*\[\*\]", selector):
        raise invalid("Use a selector like $.catalog.metrics[*].")
    for key in selector[:-3].split(".")[1:]:
        child = root.child(key)
        if (
            child is None
            or not isinstance(data, dict)
            or sum(k == key for k, _, _ in root.entries) != 1
        ):
            raise invalid("Missing or ambiguous JSON selector.")
        data = data[key]
        root = child
    if not isinstance(data, list):
        raise invalid("Glossary selector must address an array.")
    return [_mapping_row(item, span) for item, span in zip(data, root.items, strict=True)]


def _markdown(text: str) -> list[Row]:
    front = re.match(r"\A---\r?\n(.*?)^---[ \t]*\r?$", text, re.M | re.S)
    if front:
        body = front[1]
        data = load_structured_mapping(
            body, error_code="invalid_semantic_mapping", label="Frontmatter"
        )
        return [_mapping_row(data, parse_spans(body, json_source=False), front.start(1))]
    lines = list(re.finditer(r"^[ \t]*\|([^\r\n]*)\|[ \t]*\r?$", text, re.M))
    if len(lines) < 3 or not all(re.fullmatch(r"\s*:?-+:?\s*", v) for v in lines[1][1].split("|")):
        raise invalid("Expected one Markdown pipe table with a header and divider.")
    if any(b.start() != a.end() + 1 for a, b in pairwise(lines)) or any(
        re.fullmatch(r"[ |:\t-]+", line[1]) and "-" in line[1] for line in lines[2:]
    ):
        raise invalid("Expected one contiguous Markdown table.")
    if lines[0][1].count("|") != lines[1][1].count("|"):
        raise invalid("The Markdown divider must match the header.")
    keys = [key.strip() for key in lines[0][1].split("|")]
    if len(set(keys)) != len(keys) or "" in keys:
        raise invalid("Glossary column names must be distinct and nonempty.")
    rows = []
    for line in lines[2:]:
        if line[1].count("|") + 1 != len(keys) or "\\|" in line[1]:
            raise invalid("Unsupported Markdown row width or escaped pipe.")
        row = Row()
        start = line.start(1)
        for key, raw in zip(keys, line[1].split("|"), strict=True):
            value = raw.strip()
            left = start + len(raw) - len(raw.lstrip())
            row.cells[key] = (left, left + len(value))
            row.values[key] = value
            start += len(raw) + 1
        rows.append(row)
    return rows


def _xml_rows(text: str, selector: str) -> list[Row]:
    """Use parser byte offsets for simple attributes and text-only children."""
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise invalid("DTD and entity declarations are unsupported.")
    parser = expat.ParserCreate("UTF-8")
    raw = text.encode()
    path: list[str] = []
    rows: list[Row] = []
    parts = selector.removeprefix("./").split("/") if selector else []
    active = 0
    start = 0
    previous = position = 0
    start_tag = re.compile(r"""<(?:[^>"']|"[^"]*"|'[^']*')*>""")

    def tag_at(pos: int) -> re.Match[str]:
        tag = start_tag.match(text, pos)
        if not tag:
            raise invalid("Unsupported XML start tag.")
        return tag

    def offset() -> int:
        nonlocal previous, position
        end = parser.CurrentByteIndex
        position += len(raw[previous:end].decode())
        previous = end
        return position

    def open_element(name: str, attrs: dict[str, str]) -> None:
        nonlocal active, start
        path.append(name)
        pos = offset()
        if not active and (path[1:] == parts if parts else len(path) == 2):
            active = len(path)
            row = Row()
            rows.append(row)
            tag = tag_at(pos)
            for match in re.finditer(r"""([^\s=]+)\s*=\s*(["'])(.*?)\2""", tag[0], re.S):
                key = "@" + match[1]
                row.values[key] = attrs[match[1]].strip()
                row.cells[key] = (pos + match.start(3), pos + match.end(3))
        elif active and len(path) == active + 1:
            if name in rows[-1].values:
                raise invalid("Duplicate XML child in glossary row.")
            rows[-1].values[name] = ""
            start = tag_at(pos).end()

    def data(value: str) -> None:
        if active and len(path) == active + 1:
            rows[-1].values[path[-1]] += value

    def close(name: str) -> None:
        nonlocal active
        if active and len(path) == active + 1:
            end = offset()
            rows[-1].values[name] = rows[-1].values[name].strip()
            if text[start - 2 : start] == "/>":
                rows[-1].empty_xml[name] = (start - 2, start)
            elif start <= end and "<" not in text[start:end]:
                rows[-1].cells[name] = (start, end)
        if active == len(path):
            active = 0
        path.pop()

    parser.StartElementHandler = open_element
    parser.CharacterDataHandler = data
    parser.EndElementHandler = close
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as exc:
        raise invalid("Invalid XML glossary.") from exc
    if not rows:
        raise invalid("XML selector did not match any rows.")
    return rows


def structured_rows(text: str, kind: str, selector: str = "") -> list[Row]:
    if kind == "json":
        return _json_rows(text, selector)
    if kind == "xml":
        return _xml_rows(text, selector)
    return _markdown(text)
