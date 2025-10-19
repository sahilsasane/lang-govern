# LangGovern Architecture

## 🏗️ **How It Works**

```
┌─────────────────────────────────────────────────────────────┐
│                     USER CONFIGURATION                      │
│                                                             │
│  config = WorkflowConfig(                                   │
│      primary_agent="assistant",                            │
│      agents={                                              │
│          "assistant": AgentConfig(...),                    │
│          "specialist": AgentConfig(...),                   │
│      }                                                      │
│  )                                                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ Input: Simple Config
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    WORKFLOW BUILDER                         │
│                                                             │
│  • Validates configuration                                  │
│  • Creates delegation tools (ToXAgent)                     │
│  • Creates assistant nodes                                  │
│  • Creates entry nodes                                      │
│  • Creates tool nodes                                       │
│  • Creates routing functions                                │
│  • Wires all nodes and edges                               │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ Output: Complete LangGraph
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                     LANGGRAPH WORKFLOW                      │
│                                                             │
│  ┌─────────────┐                                           │
│  │  Primary    │──────ToSpecialist───►┌──────────────┐     │
│  │  Assistant  │                      │ enter_       │     │
│  └──────┬──────┘                      │ specialist   │     │
│         │                             └──────┬───────┘     │
│         │                                    │             │
│    ┌────▼────┐                        ┌─────▼──────┐      │
│    │ Primary │                        │ Specialist │      │
│    │ Tools   │                        │ Agent      │      │
│    └─────────┘                        └─────┬──────┘      │
│                                             │             │
│                                        ┌────▼─────┐       │
│                         Escalate◄──────│ Spec     │       │
│                                        │ Tools    │       │
│                                        └──────────┘       │
│  ┌─────────────┐                                          │
│  │ Leave       │                                          │
│  │ Skill       │                                          │
│  └──────┬──────┘                                          │
│         │                                                 │
│         └─────────────►Primary Assistant                  │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

## 🔄 **Execution Flow**

```
1. User sends message
        │
        ▼
2. Primary Assistant receives
        │
        ├──► Can handle? → Respond
        │
        └──► Need specialist? → Call ToSpecialistAgent
                    │
                    ▼
3. Enter Specialist (entry node)
        │
        ▼
4. Specialist Agent processes
        │
        ├──► Need tools? → Execute tools → Back to specialist
        │
        ├──► Task complete? → Call Escalate
        │                           │
        │                           ▼
        └──────────────────► Leave Skill → Back to Primary
```

## 🎯 **Component Hierarchy**

```
WorkflowConfig
    ├── primary_agent: str
    ├── enable_guidelines: bool
    ├── enable_memory: bool
    └── agents: dict[str, AgentConfig]
            ├── AgentConfig
            │   ├── name: str
            │   ├── agent_type: "primary" | "sub"
            │   ├── prompt_template: str | Callable
            │   ├── tools: ToolConfig
            │   │   ├── safe_tools: list
            │   │   ├── sensitive_tools: list
            │   │   └── custom_tools: list
            │   ├── can_delegate_to: list[str]
            │   ├── can_escalate: bool
            │   └── entry_message: str
            └── ...
```

## 🔧 **Builder Process**

```
1. VALIDATE CONFIG
   ├── Check primary_agent exists
   ├── Check delegation targets exist
   └── Check agent_types are valid

2. CREATE DELEGATION TOOLS
   ├── For each agent in can_delegate_to:
   │   └── Create ToXAgent BaseModel class
   
3. CREATE ASSISTANTS
   ├── Get prompt (callable or string)
   ├── Load tools from ToolConfig
   ├── Add delegation tools
   ├── Add escalate tool
   ├── Bind tools to LLM
   └── Create Assistant instance

4. CREATE ENTRY NODES
   └── For each sub-agent:
       └── Create entry node with custom message

5. CREATE TOOL NODES
   └── For each agent with tools:
       └── Create AsyncToolNode

6. CREATE ROUTING
   ├── For each agent:
   │   ├── Check for escalate → leave_skill
   │   ├── Check for delegation → enter_X
   │   └── Default → X_tools
   
7. WIRE GRAPH
   ├── Add all nodes
   ├── Add all edges
   └── Add conditional edges

8. RETURN
   └── StateGraph ready to compile()
```

## 💾 **State Management**

```
AgentState (TypedDict)
    ├── messages: list[AnyMessage]         # Conversation history
    ├── dialog_state: list[str]            # Agent stack
    │   Example: ["primary", "specialist"]
    │   Operations:
    │       - Push: Add agent to stack
    │       - Pop: Remove last agent
    │       - Clear: Empty stack (escalate)
    │
    ├── active_guidelines: list[str]       # Active guideline IDs
    ├── guideline_context: dict            # Guideline evaluation context
    ├── guideline_tool_results: dict       # Results from guideline tools
    ├── user_info: str                     # User metadata
    ├── safety: Any                        # Safety check results
    └── custom_data: dict                  # User extensions
```

## 🛠️ **Tool Execution**

```
AsyncToolNode
    ├── Receives: state with tool_calls
    │
    ├── For each tool_call:
    │   ├── Check if tool exists
    │   ├── Detect if async or sync
    │   │   ├── Async with config? → await tool._arun(..., config=config)
    │   │   ├── Async without? → await tool._arun(...)
    │   │   ├── Has ainvoke? → await tool.ainvoke(...)
    │   │   └── Sync? → run in thread pool
    │   │
    │   ├── On success: Create ToolMessage with result
    │   └── On error: Create ToolMessage with error
    │
    └── Returns: {"messages": [ToolMessage, ...]}
```

## 🎭 **Delegation Flow**

```
Primary Assistant
    │ "Help me with order"
    │
    ├─► Decides to delegate
    │
    ├─► Calls ToOrderAgent tool
    │
    └─► LangGraph routes to: enter_order_agent
            │
            ├─► Creates ToolMessage with entry message
            │
            ├─► Pushes "order_agent" to dialog_state
            │
            └─► Routes to: order_agent
                    │ "Your order is #12345"
                    │
                    ├─► Decides task complete
                    │
                    ├─► Calls Escalate tool
                    │
                    └─► LangGraph routes to: leave_skill
                            │
                            ├─► Creates ToolMessage
                            │
                            ├─► Clears dialog_state
                            │
                            └─► Routes to: primary_assistant
                                    │
                                    └─► Back to main conversation
```

## 🔀 **Chained Delegation**

```
Primary → Planner → Query Gen → Primary

User: "I need a complex query"
    │
    ▼
Primary: ToPlanner
    │
    ▼
Planner: "Let me plan... Ready for SQL"
    │ ToQueryGen (Planner can delegate!)
    ▼
Query Gen: "Here's your SQL"
    │ Escalate (goes back to PRIMARY, not Planner)
    ▼
Primary: "Query generated! Need anything else?"
```

## 🧩 **Extension Points**

```
1. Custom Tools
   └── Add to ToolConfig.custom_tools

2. Custom Prompt
   └── Use Callable for dynamic prompts

3. Custom State Fields
   └── Add to AgentState.custom_data

4. Guidelines
   └── Provide guideline_manager to WorkflowBuilder

5. Memory
   └── Set enable_memory=True and provide memory client

6. Safety
   └── Set enable_safety_check=True and provide prompt_guard
```

---

**The beauty of this architecture: Users see the simple config, framework handles the complex graph.**
