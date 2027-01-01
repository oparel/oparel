"""Explicit one-shot exchange of a UTF-8 staging file with a trusted executable."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from oparel.atomic import write_atomic
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.bridge_application import _bridge_lock
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.fingerprints import canonical_sha256
from oparel.semantics.source import MAX_SEMANTIC_SOURCE_BYTES, read_semantic_source

PROTOCOL = "oparel.semantic-adapter.v1"


def _call(program: Path, method: str, **params: str) -> dict[str, Any]:
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": {"protocol": PROTOCOL, **params},
    }
    try:
        with tempfile.TemporaryFile() as output:
            subprocess.run(
                [str(program)],
                input=json.dumps(request).encode(),
                stdout=output,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=True,
            )
            if output.tell() > MAX_SEMANTIC_SOURCE_BYTES * 6 + 4096:
                raise ValueError
            output.seek(0)
            response = json.load(output)
        if (
            not isinstance(response, dict)
            or type(response.get("id")) is not int
            or response["id"] != 1
            or response.get("jsonrpc") != "2.0"
            or "error" in response
            or not isinstance(response.get("result"), dict)
        ):
            raise ValueError
        return response["result"]
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SemanticFailure(
            "semantic_adapter_failed", f"Adapter {method} failed or returned an invalid response."
        ) from exc


def _read(program: Path) -> str:
    content = _call(program, "read").get("content")
    if not isinstance(content, str) or len(content.encode()) > MAX_SEMANTIC_SOURCE_BYTES:
        raise SemanticFailure("semantic_adapter_failed", "Expected bounded UTF-8 adapter content.")
    return content


def _digest(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


def adapter_use_case(
    action: str,
    program: Path,
    path: Path,
    *,
    approval: str | None = None,
    runtime: OparelRuntime | None = None,
) -> dict[str, object]:
    """Only an explicitly supplied executable runs. No commands come from imported sources."""
    rt = resolve_runtime(runtime)
    if (
        action not in ("pull", "push")
        or not program.is_file()
        or path.resolve() == program.resolve()
        or path.is_symlink()
        or path.is_dir()
    ):
        raise SemanticFailure(
            "invalid_semantic_adapter", "Specify a trusted executable and staging file."
        )
    if action == "push" and not (approval and approval.strip()):
        raise SemanticFailure("semantic_approval_required", "An external push requires --approval.")
    program = program.resolve()
    key = canonical_sha256([str(program), str(path.resolve())])
    record = rt.root / "semantic-adapters" / (key + ".json")
    with _bridge_lock(rt):
        capabilities = _call(program, "capabilities")
        methods = capabilities.get("methods")
        required = {"read"} if action == "pull" else {"read", "verify", "write"}
        if (
            capabilities.get("protocol") != PROTOCOL
            or not isinstance(methods, list)
            or not all(m in methods for m in required)
        ):
            raise SemanticFailure(
                "semantic_adapter_unsupported", "Adapter lacks the requested capability."
            )
        try:
            base = json.loads(record.read_text()) if record.exists() else {}
            if not isinstance(base, dict):
                raise ValueError
            local = (
                read_semantic_source(path, suffixes=frozenset()).files[0].content
                if path.exists()
                else None
            )
            remote = _read(program)
            if action == "pull":
                if local is not None and local != remote and _digest(local) != base.get("sha256"):
                    raise SemanticFailure("semantic_adapter_conflict", "Local edits would be lost.")
                if local != remote:
                    if path.is_symlink() or (path.read_bytes() if path.exists() else None) != (
                        local.encode() if local is not None else None
                    ):
                        raise SemanticFailure(
                            "semantic_adapter_conflict", "Staging file changed during pull."
                        )
                    if local is not None and not path.stat().st_mode & 0o222:
                        raise SemanticFailure(
                            "semantic_source_read_only", "Staging file is read-only."
                        )
                    write_atomic(path, remote, prefix=".semantic-pull-")
            else:
                if local is None or base.get("sha256") != _digest(remote):
                    raise SemanticFailure(
                        "semantic_adapter_conflict",
                        "Pull first. The remote version must match the last exchange.",
                    )
                if local != remote:
                    params = {"content": local, "expected_sha256": _digest(remote)}
                    if _call(program, "verify", **params).get("verified") is not True:
                        raise SemanticFailure(
                            "semantic_adapter_rejected", "Verification refused. No write requested."
                        )
                    if path.is_symlink() or path.read_bytes() != local.encode():
                        raise SemanticFailure(
                            "semantic_adapter_conflict", "Staging file changed during verification."
                        )
                    if (
                        _call(program, "write", **params).get("written") is not True
                        or _read(program) != local
                    ):
                        raise SemanticFailure(
                            "semantic_adapter_unverified",
                            "Remote write could not be confirmed. Inspect the destination.",
                        )
                    remote = local
            result: dict[str, object] = {
                "action": action,
                "sha256": _digest(remote),
                "path": str(path),
                "approval": approval,
            }
            write_atomic(record, json.dumps(result), prefix=".semantic-adapter-")
            return result
        except (OSError, ValueError) as exc:
            raise SemanticFailure(
                "semantic_adapter_failed", "Cannot exchange the staging file or receipt."
            ) from exc
