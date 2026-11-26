"""DERIVED/TARGET FR-020/021. PDF tool arguments unchanged; local output schema."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


EquipmentId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")]
Text = Annotated[str, Field(min_length=1, max_length=4000)]


class ReadArguments(StrictModel):
    equipment_id: EquipmentId


class HistoryResult(StrictModel):
    equipment_id: EquipmentId
    demo_fictional: Literal[True] = True
    records: Annotated[list[Text], Field(max_length=100)]


class Ticket(StrictModel):
    ticket_id: Annotated[str, Field(min_length=1, max_length=100)]
    title: Annotated[str, Field(min_length=1, max_length=250)]
    description: Text
    status: Literal["open", "in_progress"]


class TicketsResult(StrictModel):
    equipment_id: EquipmentId
    demo_fictional: Literal[True] = True
    tickets: Annotated[list[Ticket], Field(max_length=100)]


class MaintenanceError(Exception):
    """Only this fixed code crosses the MCP boundary, never exception details."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code
