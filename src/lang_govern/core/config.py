"""Configuration classes for multi-agent workflows."""

from dataclasses import dataclass, field
from typing import Callable, Optional

from langchain_core.tools import BaseTool


@dataclass
class ToolConfig:
    """Configuration for agent tools."""

    safe_tools: list[str | BaseTool] = field(default_factory=list)
    sensitive_tools: list[str | BaseTool] = field(default_factory=list)
    custom_tools: list[BaseTool] = field(default_factory=list)


@dataclass
class AgentConfig:
    """Configuration for a single agent in the workflow."""

    name: str
    agent_type: str  # 'primary' or 'sub'
    prompt_template: str | Callable
    tools: ToolConfig = field(default_factory=ToolConfig)
    can_escalate: bool = True
    can_delegate_to: list[str] = field(default_factory=list)
    entry_message: Optional[str] = None
    guideline_scope: str = "all"

    def __post_init__(self):
        if self.agent_type not in ["primary", "sub"]:
            raise ValueError(
                f"agent_type must be 'primary' or 'sub', got {self.agent_type}"
            )

        if self.agent_type == "primary" and not self.can_delegate_to:
            raise ValueError(
                "Primary agent must have at least one agent to delegate to"
            )


@dataclass
class WorkflowConfig:
    """Complete workflow configuration."""

    agents: dict[str, AgentConfig]
    primary_agent: str
    enable_safety_check: bool = False
    enable_memory: bool = False
    enable_guidelines: bool = False

    def __post_init__(self):
        if self.primary_agent not in self.agents:
            raise ValueError(
                f"Primary agent '{self.primary_agent}' not found in agents"
            )

        if self.agents[self.primary_agent].agent_type != "primary":
            raise ValueError(
                f"Agent '{self.primary_agent}' must have agent_type='primary'"
            )

        # Validate delegation targets exist
        for agent_name, config in self.agents.items():
            for target in config.can_delegate_to:
                if target not in self.agents:
                    raise ValueError(
                        f"Agent '{agent_name}' delegates to unknown agent '{target}'"
                    )
