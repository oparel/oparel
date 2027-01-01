#!/usr/bin/env python3
"""Example external adapter for a fixed glossary schema. Enable writes separately."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path

PROTOCOL = "oparel.semantic-adapter.v1"


def snapshot(db: sqlite3.Connection) -> str:
    rows = db.execute(
        'SELECT id,name,object_name AS "table",field_name AS "column",description'
        ' FROM glossary ORDER BY id LIMIT 10001'
    ).fetchall()
    if len(rows) > 10000:
        raise ValueError("Glossary exceeds row budget")
    return json.dumps([dict(row) for row in rows], ensure_ascii=False, indent=2) + "\n"


def exchange(method: str, params: dict[str, str]) -> dict[str, object]:
    if params["protocol"] != PROTOCOL:
        raise ValueError("Unsupported protocol")
    enabled = os.environ.get("GLOSSARY_WRITE") == "1"
    if method == "capabilities":
        return {
            "protocol": PROTOCOL,
            "methods": ["read", "verify"] + (["write"] if enabled else []),
        }
    write = method == "write" and enabled
    uri = Path(os.environ["GLOSSARY_DB"]).resolve().as_uri()
    with sqlite3.connect(uri + ("?mode=rw" if write else "?mode=ro"), uri=True) as db:
        db.row_factory = sqlite3.Row
        if write:
            db.execute("BEGIN IMMEDIATE")
        current = snapshot(db)
        if method == "read":
            return {"content": current}
        if hashlib.sha256(current.encode()).hexdigest() != params["expected_sha256"]:
            return {"verified": False}
        old = json.loads(current)
        new = json.loads(params["content"])
        if not isinstance(new, list) or len(old) != len(new):
            return {"verified": False}
        for before, after in zip(old, new, strict=True):
            if not isinstance(after, dict) or before.keys() != after.keys():
                return {"verified": False}
            value = after["description"]
            if value != before["description"]:
                if before["description"] or not isinstance(value, str) or not value.strip():
                    return {"verified": False}
                before["description"] = value
            if before != after:
                return {"verified": False}
        if json.dumps(old, ensure_ascii=False, indent=2) + "\n" != params["content"]:
            return {"verified": False}
        if not write:
            return {"verified": method == "verify"}
        for row in new:
            db.execute(
                "UPDATE glossary SET description=? WHERE id=? AND description IS NOT ?",
                (row["description"], row["id"], row["description"]),
            )
        if snapshot(db) != params["content"]:
            raise ValueError("Read-back failed")
        return {"written": True}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": request["id"],
                "result": exchange(request["method"], request["params"]),
            }
        )
    )
