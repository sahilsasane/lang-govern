from typing import Any, Dict, List, Optional

from langchain_core.messages import SystemMessage
from langchain_core.runnables import Runnable, RunnableConfig

from ..guidelines import execute_guideline_tools, get_dynamic_prompt_with_guidelines


class Assistant:
    """Enhanced assistant class with guidelines support."""

    def __init__(
        self,
        runnable: Runnable,
        agent_name: str,
        guideline_manager: Optional[Any] = None,
        tools: List = None,
    ):
        self.runnable = runnable
        self.agent_name = agent_name
        self.guideline_manager = guideline_manager
        self.tools = tools or []

    def __call__(self, state: Dict[str, Any], config: RunnableConfig):
        """Execute the assistant with guidelines support."""
        updated_state = state.copy()

        if self.guideline_manager:
            updated_state = self._apply_guidelines(updated_state)

        while True:
            result = self.runnable.invoke(updated_state)

            if not result.tool_calls and (
                not result.content
                or isinstance(result.content, list)
                and not result.content[0].get("text")
            ):
                messages = updated_state["messages"] + [
                    ("user", "Respond with a real output.")
                ]
                updated_state = {**updated_state, "messages": messages}
            else:
                break

        return {
            "messages": result,
            "active_guidelines": updated_state.get("active_guidelines", []),
            "guideline_context": updated_state.get("guideline_context", {}),
            "guideline_tool_results": updated_state.get("guideline_tool_results", {}),
        }

    def _apply_guidelines(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Apply guidelines to the state if guideline manager is available."""
        if not self.guideline_manager:
            return state

        context = self._create_guideline_context(state)

        active_guidelines = self.guideline_manager.evaluate(context, self.agent_name)

        tool_results = self._execute_guideline_tools(active_guidelines, context)

        system_message = self._get_dynamic_prompt_with_guidelines(
            "", active_guidelines, self.agent_name
        )

        if tool_results:
            tool_info = " Tool results available: " + ", ".join(
                [f"{k}: {v}" for k, v in tool_results.items()]
            )
            system_message += tool_info

        updated_state = {
            **state,
            "active_guidelines": [g.id for g in active_guidelines],
            "guideline_context": context,
            "guideline_tool_results": tool_results,
        }

        if system_message.strip():
            guideline_system_msg = SystemMessage(content=system_message)
            updated_state["messages"] = [guideline_system_msg] + list(state["messages"])

        return updated_state

    def _create_guideline_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create context for guideline evaluation."""
        last_message = state["messages"][-1].content if state["messages"] else ""

        current_agent = self.agent_name
        if state.get("dialog_state"):
            current_agent = state["dialog_state"][-1]

        return {
            "last_message": last_message,
            "conversation_length": len(state["messages"]),
            "message_history": [msg.content for msg in state["messages"][-3:]],
            "current_agent": current_agent,
            "user_info": state.get("user_info", ""),
            "safety_status": getattr(
                state.get("safety"), "safety_assessment", "unknown"
            )
            if state.get("safety")
            else "unknown",
        }

    def _execute_guideline_tools(
        self, active_guidelines: List, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute tools from active guidelines."""
        try:
            return execute_guideline_tools(active_guidelines, context, self.tools)
        except ImportError:
            return {}

    def _get_dynamic_prompt_with_guidelines(
        self, base_msg: str, guidelines: List, agent_name: str
    ) -> str:
        """Get dynamic prompt with guidelines applied."""
        try:
            return get_dynamic_prompt_with_guidelines(base_msg, guidelines, agent_name)
        except ImportError:
            # Guidelines not available
            return base_msg
