"""Standardized MCP server adapter over the Oparel SDK (``oparel mcp serve``)."""

from oparel.mcp.contracts import MCP_SERVER_INSTRUCTIONS, McpFailure, McpServerConfig
from oparel.mcp.policy import NoOpPolicyHook, PolicyDecision, PolicyHook, ToolCallContext
from oparel.mcp.server import create_mcp_server, serve_mcp
from oparel.mcp.tools import READ_ONLY_TOOL_NAMES, WRITE_TOOL_NAMES, OparelMcpDispatcher

__all__ = [
    "MCP_SERVER_INSTRUCTIONS",
    "READ_ONLY_TOOL_NAMES",
    "WRITE_TOOL_NAMES",
    "McpFailure",
    "McpServerConfig",
    "NoOpPolicyHook",
    "OparelMcpDispatcher",
    "PolicyDecision",
    "PolicyHook",
    "ToolCallContext",
    "create_mcp_server",
    "serve_mcp",
]
