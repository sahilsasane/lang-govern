"""State management for multi-agent workflows."""

from typing import Annotated, Any

from langgraph.graph.message import AnyMessage, add_messages
from typing_extensions import TypedDict


def update_dialog_stack(left: list[str], right: str | None) -> list[str]:
    """Push or pop the state."""
    if right is None:
        return left
    if right == "pop":
        return left[:-1]
    if right == "clear":
        return []
    return left + [right]


class AgentState(TypedDict):
    """Universal state for any agent workflow."""

    messages: Annotated[list[AnyMessage], add_messages]
    user_info: str
    safety: Any  # PromptGuardOutput
    dialog_state: Annotated[list[str], update_dialog_stack]
    active_guidelines: list[str]
    guideline_context: dict
    guideline_tool_results: dict
    # Custom fields can be added by users
    custom_data: dict[str, Any]
