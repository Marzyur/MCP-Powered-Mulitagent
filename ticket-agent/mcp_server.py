"""
MCP server entry point.
Imports mcp from mcp_instance (not from ticket_store) to avoid circular imports.
Importing ticket_store registers all @mcp.tool decorators as a side effect.
"""
import logging
from mcp_instance import mcp
import tools.ticket_store  # noqa: F401 — registers tools via @mcp.tool decorators

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [MCP] %(levelname)s %(message)s"
)
log = logging.getLogger(__name__)

if __name__ == "__main__":
    log.info("Starting MCP ticket server (stdio transport)")
    mcp.run(transport="stdio")