"""
Ticket tool implementations registered on the shared MCP instance.
No class wrapper needed — @mcp.tool decorators register functions globally
at import time. mcp_server.py imports this module to trigger registration.
"""
import json
import logging
import os

from mcp_instance import mcp

log = logging.getLogger(__name__)

TICKET_FILE = "ticket.json"


def _load_tickets() -> list:
    if not os.path.exists(TICKET_FILE):
        return []
    with open(TICKET_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_tickets(tickets: list) -> None:
    with open(TICKET_FILE, "w", encoding="utf-8") as f:
        json.dump(tickets, f, indent=2)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool(name="create_ticket")
def create_ticket(title: str) -> str:
    """Create a new open ticket with the given title."""
    tickets = _load_tickets()
    new_ticket = {"id": len(tickets) + 1, "title": title, "status": "open"}
    tickets.append(new_ticket)
    _save_tickets(tickets)
    log.info("Created ticket id=%d title=%r", new_ticket["id"], title)
    return f"Ticket created: id={new_ticket['id']}, title='{title}'"


@mcp.tool(name="list_tickets")
def list_tickets() -> str:
    """Return all tickets as a JSON string."""
    tickets = _load_tickets()
    if not tickets:
        return "No tickets found."
    log.info("Listed %d tickets", len(tickets))
    return json.dumps(tickets, indent=2)


@mcp.tool(name="close_ticket")
def close_ticket(ticket_id: int) -> str:
    """Close the ticket with the given id."""
    tickets = _load_tickets()
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            ticket["status"] = "closed"
            _save_tickets(tickets)
            log.info("Closed ticket id=%d", ticket_id)
            return f"Ticket {ticket_id} closed."
    log.warning("close_ticket: id=%d not found", ticket_id)
    return f"No ticket found with id {ticket_id}."


@mcp.tool(name="get_ticket")
def get_ticket(ticket_id: int) -> str:
    """Return a single ticket by id."""
    tickets = _load_tickets()
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            log.info("Fetched ticket id=%d", ticket_id)
            return json.dumps(ticket, indent=2)
    log.warning("get_ticket: id=%d not found", ticket_id)
    return f"No ticket found with id {ticket_id}."


@mcp.tool(name="find_ticket_by_title")
def find_ticket_by_title(title: str) -> str:
    """Find a ticket by exact title match."""
    tickets = _load_tickets()
    for ticket in tickets:
        if ticket["title"].lower() == title.lower():  # case-insensitive
            log.info("Found ticket by title=%r", title)
            return json.dumps(ticket, indent=2)
    log.warning("find_ticket_by_title: title=%r not found", title)
    return f"No ticket found with title '{title}'."