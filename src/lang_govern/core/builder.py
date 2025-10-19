from typing import Any, Callable

from langchain_core.messages import ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import BaseTool
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import tools_condition
from pydantic import BaseModel, Field

from ..agents.assistant import Assistant
from ..tools.base import escalate, pop_dialog_state
from ..tools.execution import create_tool_node_with_fallback
from .config import AgentConfig, ToolConfig, WorkflowConfig
from .state import AgentState


class WorkflowBuilder:
    """Builds a LangGraph workflow from configuration."""

    def __init__(
        self,
        config: WorkflowConfig,
        llm: Any,
        guideline_manager: Any = None,
        tools_dict: dict[str, BaseTool] = None,
        prompt_guard: Any = None,
    ):
        self.config = config
        self.llm = llm
        self.guideline_manager = guideline_manager
        self.tools_dict = tools_dict or {}
        self.prompt_guard = prompt_guard
        self.builder = StateGraph(AgentState)
        self.transfer_tools = {}

    def _create_transfer_tool(self, agent_name: str):
        """Dynamically create a transfer tool for an agent."""
        class_name = f"To{agent_name.title().replace('_', '')}Agent"

        transfer_class = type(
            class_name,
            (BaseModel,),
            {
                "__annotations__": {"request": str},
                "request": Field(
                    description=f"Transfer work to the {agent_name} agent"
                ),
            },
        )

        self.transfer_tools[agent_name] = transfer_class
        return transfer_class

    def _load_tools(self, tool_config: ToolConfig) -> list[BaseTool]:
        """Load tools from configuration."""
        tools = []

        # Load safe tools
        for tool in tool_config.safe_tools:
            if isinstance(tool, str):
                if tool in self.tools_dict:
                    tools.append(self.tools_dict[tool])
            else:
                tools.append(tool)

        # Load sensitive tools
        for tool in tool_config.sensitive_tools:
            if isinstance(tool, str):
                if tool in self.tools_dict:
                    tools.append(self.tools_dict[tool])
            else:
                tools.append(tool)

        tools.extend(tool_config.custom_tools)

        return tools

    def _create_assistant(self, agent_config: AgentConfig) -> Callable:
        """Create an assistant node for an agent."""
        if callable(agent_config.prompt_template):
            prompt = agent_config.prompt_template()
        else:
            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", agent_config.prompt_template),
                    ("placeholder", "{messages}"),
                ]
            )

        tools = self._load_tools(agent_config.tools)

        control_tools = []
        if agent_config.can_escalate:
            control_tools.append(escalate)

        # Add delegation tools
        for target in agent_config.can_delegate_to:
            transfer_tool = self._create_transfer_tool(target)
            control_tools.append(transfer_tool)

        runnable = prompt | self.llm.bind_tools(tools + control_tools)

        return Assistant(
            runnable=runnable,
            agent_name=agent_config.name,
            guideline_manager=self.guideline_manager
            if self.config.enable_guidelines
            else None,
            tools=tools,
        )

    def _create_entry_node(self, agent_config: AgentConfig) -> Callable:
        """Create an entry node for delegating to an agent."""

        def entry_node(state: AgentState) -> dict:
            tool_call_id = state["messages"][-1].tool_calls[0]["id"]

            entry_message = agent_config.entry_message or (
                f"The assistant is now the {agent_config.name}. "
                f"Use the provided tools to assist the user. "
                f"If you need help or the user changes their mind, escalate back."
            )

            return {
                "messages": [
                    ToolMessage(content=entry_message, tool_call_id=tool_call_id)
                ],
                "dialog_state": agent_config.name,
            }

        return entry_node

    def _create_routing_function(self, agent_config: AgentConfig) -> Callable:
        """Create routing logic for an agent."""

        def route_agent(state: AgentState) -> str:
            route = tools_condition(state)
            if route == END:
                return END

            tool_calls = state["messages"][-1].tool_calls
            if not tool_calls:
                return END

            did_cancel = any(tc["name"] == "escalate" for tc in tool_calls)
            if did_cancel:
                return "leave_skill"

            for target in agent_config.can_delegate_to:
                transfer_tool = self.transfer_tools[target]
                if any(tc["name"] == transfer_tool.__name__ for tc in tool_calls):
                    return f"enter_{target}"

            return f"{agent_config.name}_tools"

        return route_agent

    def _add_agent_nodes(self, agent_name: str, agent_config: AgentConfig):
        """Add all nodes for an agent to the graph."""
        assistant = self._create_assistant(agent_config)
        self.builder.add_node(agent_name, assistant)

        if agent_config.agent_type == "sub":
            entry_node = self._create_entry_node(agent_config)
            self.builder.add_node(f"enter_{agent_name}", entry_node)
            self.builder.add_edge(f"enter_{agent_name}", agent_name)

        tools = self._load_tools(agent_config.tools)
        if tools:
            tool_node = create_tool_node_with_fallback(tools)
            self.builder.add_node(f"{agent_name}_tools", tool_node)
            self.builder.add_edge(f"{agent_name}_tools", agent_name)

        # Routing
        route_fn = self._create_routing_function(agent_config)

        # Build edge list
        edges = [END]
        if agent_config.can_escalate:
            edges.append("leave_skill")
        if tools:
            edges.append(f"{agent_name}_tools")
        for target in agent_config.can_delegate_to:
            edges.append(f"enter_{target}")

        self.builder.add_conditional_edges(agent_name, route_fn, edges)

    def _add_common_nodes(self):
        """Add common utility nodes."""
        self.builder.add_node("leave_skill", pop_dialog_state)
        self.builder.add_edge("leave_skill", self.config.primary_agent)

    def _create_workflow_router(self) -> Callable:
        """Create router for workflow entry based on dialog state.

        This enables conversation continuation - if a user is currently
        interacting with a sub-agent, new messages route directly to that
        agent instead of always going to primary.
        """

        def route_to_workflow(state: AgentState) -> str:
            """Route to appropriate agent based on dialog state and escalation.

            Logic:
            1. If escalate was just called → go to primary
            2. If dialog_state has an agent → go to that agent (resume conversation)
            3. Otherwise → go to primary (new conversation)
            """
            # Check if the last message contains an escalate tool call
            if state["messages"] and hasattr(state["messages"][-1], "tool_calls"):
                tool_calls = state["messages"][-1].tool_calls
                if tool_calls and any(
                    tc.get("name") == "escalate" for tc in tool_calls
                ):
                    return self.config.primary_agent

            # Check if we just completed a tool execution that was an escalate
            if (
                state["messages"]
                and len(state["messages"]) >= 2
                and hasattr(state["messages"][-2], "tool_calls")
            ):
                prev_tool_calls = state["messages"][-2].tool_calls
                if prev_tool_calls and any(
                    tc.get("name") == "escalate" for tc in prev_tool_calls
                ):
                    return self.config.primary_agent

            # Route based on current dialog state (conversation continuation)
            dialog_state = state.get("dialog_state")
            if not dialog_state:
                return self.config.primary_agent

            return dialog_state[-1]

        return route_to_workflow

    def build(self) -> StateGraph:
        """Build the complete workflow."""
        workflow_router = self._create_workflow_router()

        # Create a routing entry node
        def entry_router(state: AgentState) -> dict:
            """Entry point that routes based on dialog state."""
            return {}

        self.builder.add_node("workflow_entry", entry_router)

        self.builder.set_entry_point("workflow_entry")

        # Add conditional routing from entry to appropriate agent
        # Collect all possible routes (all agent names)
        possible_routes = list(self.config.agents.keys())
        self.builder.add_conditional_edges(
            "workflow_entry", workflow_router, possible_routes
        )

        # Add common nodes
        self._add_common_nodes()

        # Add all agent nodes
        for agent_name, agent_config in self.config.agents.items():
            self._add_agent_nodes(agent_name, agent_config)

        return self.builder
