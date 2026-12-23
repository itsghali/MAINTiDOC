"""Local MCP client boundary; graph/UI integration deliberately belongs to S3."""
import sys
import json
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from pydantic import ValidationError

from .contracts import HistoryResult, MaintenanceError, ReadArguments, TicketsResult
from .creation import CreateArguments, CreationResult


def result_data(result):
    if result.is_error:
        try:
            code = json.loads(result.content[0].text)["error"]["code"]
        except (IndexError, AttributeError, KeyError, TypeError, ValueError):
            code = "MCP_TOOL_ERROR"
        allowed = {"ACCESS_DENIED", "EQUIPMENT_NOT_FOUND", "STORAGE_INVALID", "STORAGE_UNAVAILABLE",
                   "INVALID_ARGUMENTS", "DATA_LIMIT_EXCEEDED", "TOOL_NOT_AVAILABLE", "APPROVAL_INVALID",
                   "APPROVAL_EXPIRED", "APPROVAL_REQUIRED", "DRAFT_CONFLICT", "DRAFT_NOT_FOUND"}
        raise MaintenanceError(code if isinstance(code, str) and code in allowed else "MCP_TOOL_ERROR")
    return result.structured_content


def connect(database: Path, user_id: str = "demo-tech", *, timeout: float = 10, enable_creation: bool = False) -> Client:
    """Launch configuration must come from trusted host code, never model content."""
    return Client(StdioServerParameters(command=sys.executable, args=[
        "-m", "maintidoc.maintenance.server", "--database", str(Path(database).resolve()), "--user", user_id,
    ] + (['--enable-creation'] if enable_creation else []),
        env={"PYTHONPATH": str(Path(__file__).resolve().parents[2]), "PYTHONIOENCODING": "utf-8",
             'MAINTIDOC_NETWORK_PROFILE':'offline-v1'}),
                  read_timeout_seconds=timeout)


async def read(client: Client, tool: str, equipment_id: str) -> dict:
    model = {"get_equipment_history": HistoryResult, "get_open_tickets": TicketsResult}.get(tool)
    if model is None:
        raise MaintenanceError("TOOL_NOT_AVAILABLE")
    try:
        args = ReadArguments(equipment_id=equipment_id)
        result = await client.call_tool(tool, args.model_dump())
        data = model.model_validate(result_data(result))
        if data.equipment_id != equipment_id:
            raise MaintenanceError("MCP_RESPONSE_MISMATCH")
        return data.model_dump()
    except ValidationError:
        raise MaintenanceError("MCP_INVALID_RESPONSE") from None


async def create_ticket(client: Client, equipment_id: str, title: str, description: str, approval_token: str) -> dict:
    try:
        args = CreateArguments(equipment_id=equipment_id, title=title, description=description, approval_token=approval_token)
    except ValidationError:
        raise MaintenanceError('INVALID_ARGUMENTS') from None
    result = await client.call_tool('create_ticket', args.model_dump())
    try:
        raw = result_data(result)
    except MaintenanceError as exc:
        if exc.code in {'APPROVAL_REQUIRED', 'APPROVAL_INVALID', 'APPROVAL_EXPIRED', 'DRAFT_CONFLICT', 'ACCESS_DENIED'}:
            try:
                from maintidoc.metrics import record_ticket_approval_refusal
                record_ticket_approval_refusal(exc.code)
            except Exception:
                pass
        raise
    try:
        data = CreationResult.model_validate(raw)
    except ValidationError:
        raise MaintenanceError('MCP_INVALID_RESPONSE') from None
    if data.equipment_id != equipment_id or data.ticket.title != title or data.ticket.description != description:
        raise MaintenanceError('MCP_RESPONSE_MISMATCH')
    try:
        from maintidoc.metrics import record_ticket_created
        record_ticket_created(replayed=bool(data.replayed))
    except Exception:
        pass
    return data.model_dump()
