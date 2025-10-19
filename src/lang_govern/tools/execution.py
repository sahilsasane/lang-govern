"""Tool execution with async support."""

import asyncio
from typing import Any, Dict, List

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool


class AsyncToolNode:
    """Custom tool node that properly handles both sync and async tools."""

    def __init__(self, tools: List[BaseTool]):
        self.tools = {tool.name: tool for tool in tools}

    async def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tools asynchronously, handling both sync and async tools."""
        messages = state["messages"]
        last_message = messages[-1]

        if not last_message.tool_calls:
            return {"messages": []}

        tool_messages = []

        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_call_id = tool_call["id"]
            tool_args = tool_call["args"]

            if tool_name not in self.tools:
                tool_messages.append(
                    ToolMessage(
                        content=f"Error: Tool '{tool_name}' not found",
                        tool_call_id=tool_call_id,
                    )
                )
                continue

            tool = self.tools[tool_name]

            try:
                # Check if tool has async method (_arun or ainvoke)
                if hasattr(tool, "_arun"):
                    import inspect

                    sig = inspect.signature(tool._arun)
                    if "config" in sig.parameters:
                        from langchain_core.runnables import RunnableConfig

                        config = RunnableConfig()
                        result = await tool._arun(**tool_args, config=config)
                    else:
                        result = await tool._arun(**tool_args)
                elif hasattr(tool, "ainvoke"):
                    result = await tool.ainvoke(tool_args)
                else:
                    # Sync tool - run in thread pool
                    result = await asyncio.get_event_loop().run_in_executor(
                        None, lambda: tool.invoke(tool_args)
                    )

                tool_messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call_id,
                    )
                )

            except Exception as e:
                tool_messages.append(
                    ToolMessage(
                        content=f"Error: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                )

        return {"messages": tool_messages}


def create_tool_node_with_fallback(tools: List[BaseTool]) -> AsyncToolNode:
    """Create an async tool node with error handling fallback."""
    return AsyncToolNode(tools)

