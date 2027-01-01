"""MCP server entrypoint (`oparel.source-mcp.v1`) for the built-in SQLite connector."""

from __future__ import annotations

from collections.abc import Sequence

from oparel.connectors.host import load_manifest
from oparel.connectors.mcp_runtime import serve_connector_cli
from oparel.connectors.sqlite.connector import create_connector


def main(argv: Sequence[str] | None = None) -> None:
    connector = create_connector(load_manifest("sqlite"))
    serve_connector_cli(connector, argv)


if __name__ == "__main__":
    main()
