"""
Single source of truth for the FastMCP instance.
Both mcp_server.py and ticket_store.py import from here,
which breaks the circular import:
  mcp_server -> ticket_store -> mcp_server  (was circular)
  mcp_server -> mcp_instance <- ticket_store (now clean)
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ticket-system")