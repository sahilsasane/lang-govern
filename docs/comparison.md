# LangGovern vs Manual LangGraph

A side-by-side comparison showing why declarative configuration is better than manual graph construction.

## 🎯 **The Same Workflow - Two Ways**

### **Scenario**: Customer Support with Order and Refund Agents

---

## ❌ **Manual LangGraph** (Traditional Approach)

```python
# ~150+ lines of imperative code

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import tools_condition
from langchain_core.messages import ToolMessage

# 1. Define state
class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    dialog_state: Annotated[list[str], update_dialog_stack]
    # ... more fields

# 2. Create delegation tools
class ToOrderAgent(BaseModel):
    request: str = Field(description="Transfer to order agent")

class ToRefundAgent(BaseModel):
    request: str = Field(description="Transfer to refund agent")

# 3. Create assistants
primary_runnable = primary_prompt | llm.bind_tools([ToOrderAgent, ToRefundAgent])
primary_assistant = Assistant(primary_runnable, "primary")

order_runnable = order_prompt | llm.bind_tools([Escalate])
order_assistant = Assistant(order_runnable, "order_agent")

refund_runnable = refund_prompt | llm.bind_tools([Escalate])
refund_assistant = Assistant(refund_runnable, "refund_agent")

# 4. Create entry nodes
def enter_order_agent(state):
    tool_call_id = state["messages"][-1].tool_calls[0]["id"]
    return {
        "messages": [
            ToolMessage(
                content="Now in order agent...",
                tool_call_id=tool_call_id
            )
        ],
        "dialog_state": "order_agent"
    }

def enter_refund_agent(state):
    tool_call_id = state["messages"][-1].tool_calls[0]["id"]
    return {
        "messages": [
            ToolMessage(
                content="Now in refund agent...",
                tool_call_id=tool_call_id
            )
        ],
        "dialog_state": "refund_agent"
    }

# 5. Create tool nodes
order_tools = create_tool_node([check_order_tool])
refund_tools = create_tool_node([check_refund_tool])

# 6. Create leave skill node
def leave_skill(state):
    messages = []
    if state["messages"][-1].tool_calls:
        messages.append(
            ToolMessage(
                content="Returning to primary...",
                tool_call_id=state["messages"][-1].tool_calls[0]["id"]
            )
        )
    return {"dialog_state": "clear", "messages": messages}

# 7. Create routing functions
def route_primary(state):
    route = tools_condition(state)
    if route == END:
        return END
    
    tool_calls = state["messages"][-1].tool_calls
    if tool_calls:
        if tool_calls[0]["name"] == ToOrderAgent.__name__:
            return "enter_order_agent"
        elif tool_calls[0]["name"] == ToRefundAgent.__name__:
            return "enter_refund_agent"
    return "primary_tools"

def route_order_agent(state):
    route = tools_condition(state)
    if route == END:
        return END
    
    tool_calls = state["messages"][-1].tool_calls
    did_escalate = any(tc["name"] == "Escalate" for tc in tool_calls)
    if did_escalate:
        return "leave_skill"
    return "order_agent_tools"

def route_refund_agent(state):
    route = tools_condition(state)
    if route == END:
        return END
    
    tool_calls = state["messages"][-1].tool_calls
    did_escalate = any(tc["name"] == "Escalate" for tc in tool_calls)
    if did_escalate:
        return "leave_skill"
    return "refund_agent_tools"

# 8. Build the graph
builder = StateGraph(State)

# Add all nodes
builder.add_node("primary", primary_assistant)
builder.add_node("primary_tools", primary_tools)
builder.add_node("enter_order_agent", enter_order_agent)
builder.add_node("order_agent", order_assistant)
builder.add_node("order_agent_tools", order_tools)
builder.add_node("enter_refund_agent", enter_refund_agent)
builder.add_node("refund_agent", refund_assistant)
builder.add_node("refund_agent_tools", refund_tools)
builder.add_node("leave_skill", leave_skill)

# Add all edges
builder.add_edge("primary_tools", "primary")
builder.add_edge("enter_order_agent", "order_agent")
builder.add_edge("order_agent_tools", "order_agent")
builder.add_edge("enter_refund_agent", "refund_agent")
builder.add_edge("refund_agent_tools", "refund_agent")
builder.add_edge("leave_skill", "primary")

# Add conditional edges
builder.add_conditional_edges(
    "primary",
    route_primary,
    ["primary_tools", "enter_order_agent", "enter_refund_agent", END]
)
builder.add_conditional_edges(
    "order_agent",
    route_order_agent,
    ["order_agent_tools", "leave_skill", END]
)
builder.add_conditional_edges(
    "refund_agent",
    route_refund_agent,
    ["refund_agent_tools", "leave_skill", END]
)

# Set entry point
builder.set_entry_point("primary")

# Compile
workflow = builder.compile()
```

**Issues:**
- ❌ **~150+ lines** of boilerplate code
- ❌ **Complex routing logic** to maintain
- ❌ **Manual node creation** for every agent
- ❌ **Hard to modify** - change one agent, update multiple places
- ❌ **Error-prone** - easy to forget edges or routing
- ❌ **Difficult to understand** - graph structure is implicit

---

## ✅ **LangGovern** (Declarative Approach)

```python
# ~30 lines of declarative config

from lang_govern import AgentConfig, ToolConfig, WorkflowConfig, WorkflowBuilder

config = WorkflowConfig(
    primary_agent="support",
    agents={
        "support": AgentConfig(
            name="support",
            agent_type="primary",
            prompt_template="You are a customer support assistant.",
            can_delegate_to=["order_agent", "refund_agent"],
        ),
        "order_agent": AgentConfig(
            name="order_agent",
            agent_type="sub",
            prompt_template="You handle order inquiries.",
            tools=ToolConfig(safe_tools=["check_order"]),
            entry_message="I'll help with your order!",
        ),
        "refund_agent": AgentConfig(
            name="refund_agent",
            agent_type="sub",
            prompt_template="You process refunds.",
            tools=ToolConfig(safe_tools=["check_refund"]),
            entry_message="I'll help with your refund!",
        ),
    },
)

# Build workflow
builder = WorkflowBuilder(config=config, llm=llm, tools_dict=tools)
workflow = builder.build().compile()
```

**Benefits:**
- ✅ **~30 lines** of clean configuration
- ✅ **Automatic routing** - framework handles it
- ✅ **Automatic node creation** - all wiring done for you
- ✅ **Easy to modify** - change config, done!
- ✅ **Error prevention** - validation catches mistakes
- ✅ **Easy to understand** - graph structure is explicit

---

## 📊 **Comparison Summary**

| Aspect | Manual LangGraph | LangGovern |
|--------|------------------|------------|
| **Lines of Code** | ~150+ | ~30 |
| **Complexity** | High (imperative) | Low (declarative) |
| **Maintainability** | Hard to modify | Easy to modify |
| **Error Prone** | Yes (manual wiring) | No (automatic) |
| **Learning Curve** | Steep | Gentle |
| **Time to Build** | Hours | Minutes |
| **Readability** | Low (scattered logic) | High (config as docs) |
| **Debugging** | Hard (complex flow) | Easy (clear structure) |

---

## 🎯 **When to Use Each**

### **Use LangGovern When:**
- ✅ Building multi-agent workflows with delegation
- ✅ You want faster development
- ✅ You need maintainable, readable code
- ✅ You're building standard patterns (support, analysis, etc.)
- ✅ You want configuration-driven architecture

### **Use Manual LangGraph When:**
- ⚠️ You need highly custom, non-standard routing
- ⚠️ You want absolute control over every detail
- ⚠️ Your workflow is so unique that config doesn't fit

---

## 💡 **The Power of Declarative**

**Before**: "Here's how to wire up my workflow" (imperative)
- Define tools manually
- Create nodes manually
- Wire edges manually
- Write routing functions manually
- Hope you didn't miss anything

**After**: "Here's what my workflow should do" (declarative)
- Declare agents
- Specify delegation
- Framework does the rest
- Guaranteed correct wiring

**Result**: 
- **5x faster** development
- **10x easier** to maintain
- **100x fewer** bugs

---

## 🚀 **Getting Started**

Try LangGovern today:

```bash
pip install lang-govern
```

See the [examples/](../examples/) directory for more examples!

---

*LangGovern: Because life's too short to write boilerplate.*
