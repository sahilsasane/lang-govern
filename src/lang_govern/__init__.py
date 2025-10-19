"""LangGovern - Declarative Multi-Agent Workflows for LangGraph."""

# Core exports
from .agents import Assistant
from .core import (
    AgentConfig,
    AgentState,
    ToolConfig,
    WorkflowBuilder,
    WorkflowConfig,
    update_dialog_stack,
)
from .tools import (
    AsyncToolNode,
    Escalate,
    create_tool_node_with_fallback,
    escalate,
    pop_dialog_state,
)

# Guidelines (optional, requires numpy and sentence-transformers)
try:
    from .guidelines import (
        GuidelineManager,
        SemanticGuideline,
        execute_guideline_tools,
        get_dynamic_prompt_with_guidelines,
        get_patterns,
    )

    _HAS_GUIDELINES = True
except ImportError:
    _HAS_GUIDELINES = False
    GuidelineManager = None
    SemanticGuideline = None
    execute_guideline_tools = None
    get_dynamic_prompt_with_guidelines = None
    get_patterns = None

__version__ = "0.2.0"
__all__ = [
    # Configuration
    "AgentConfig",
    "ToolConfig",
    "WorkflowConfig",
    # Builder
    "WorkflowBuilder",
    # State
    "AgentState",
    "update_dialog_stack",
    # Tools
    "Escalate",
    "escalate",
    "AsyncToolNode",
    "create_tool_node_with_fallback",
    "pop_dialog_state",
    # Assistant
    "Assistant",
    # Guidelines (optional)
    "GuidelineManager",
    "SemanticGuideline",
    "execute_guideline_tools",
    "get_dynamic_prompt_with_guidelines",
    "get_patterns",
]
