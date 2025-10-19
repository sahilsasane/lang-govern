"""Core tools for multi-agent workflows."""

from typing import Any, Dict

from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class EscalateInput(BaseModel):
    """Input for the escalate tool."""

    reason: str = Field(
        description="Why you're escalating (e.g., 'user changed topic', 'task completed')"
    )


@tool("escalate", args_schema=EscalateInput)
def escalate(reason: str) -> str:
    """Escalate back to primary assistant.

    Args:
        reason: Why you're escalating

    Returns:
        Confirmation message
    """
    return f"Escalating to primary assistant: {reason}"


# Legacy Escalate class for backward compatibility
class Escalate(BaseModel):
    """Mark the dialog as complete or escalate it to the primary assistant."""

    cancel: bool = True
    reason: str


def pop_dialog_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """Clear the dialog stack and return to the main assistant."""
    messages = []
    if state["messages"][-1].tool_calls:
        messages.append(
            ToolMessage(
                content="Resuming dialog with the primary assistant.",
                tool_call_id=state["messages"][-1].tool_calls[0]["id"],
            )
        )
    return {
        "dialog_state": "clear",
        "messages": messages,
    }

