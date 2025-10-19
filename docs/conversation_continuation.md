# Smart Conversation Continuation

## 🎯 **How Dialog State Routing Works**

### **The Flow:**

```
┌─────────────────────────────────────────────────────────────┐
│                    NEW MESSAGE ARRIVES                       │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │   __start__     │ (Entry Router Node)
              │                 │
              │  Checks:        │
              │  1. Escalate?   │
              │  2. dialog_state│
              └────────┬────────┘
                       │
          ┌────────────┴─────────────┐
          │                          │
     dialog_state = []          dialog_state = ["order_agent"]
          │                          │
          ▼                          ▼
   ┌──────────────┐          ┌──────────────┐
   │   Primary    │          │ Order Agent  │
   │  Assistant   │          │              │
   └──────────────┘          └──────────────┘
```

## 📊 **Example Conversation:**

### **Turn 1: Initial Request**
```
User: "What's my order status?"

Flow:
  __start__ (dialog_state=[])
     ↓
  Routes to: primary_assistant
     ↓
  Primary decides: "This is about orders, delegate!"
     ↓
  Calls: ToOrderAgentAgent
     ↓
  Routes to: enter_order_agent
     ↓
  Sets: dialog_state = ["order_agent"]
     ↓
  Order Agent: "Your order #123 is shipped!"
  
State After Turn 1:
  dialog_state = ["order_agent"]  ✅
```

### **Turn 2: Follow-up Question (SMART RESUME)**
```
User: "When will it arrive?"

Flow:
  __start__ (dialog_state=["order_agent"])  ← State persisted!
     ↓
  Checks: dialog_state[-1] = "order_agent"
     ↓
  Routes DIRECTLY to: order_agent  ✅ (No primary!)
     ↓
  Order Agent: "It arrives Tuesday!"
  
State After Turn 2:
  dialog_state = ["order_agent"]  ✅ (Still with order agent)
```

### **Turn 3: User Finished (ESCALATION)**
```
User: "Thanks, that's all!"

Flow:
  __start__ (dialog_state=["order_agent"])
     ↓
  Routes to: order_agent
     ↓
  Order Agent decides: "User is done, escalate!"
     ↓
  Calls: escalate("user satisfied")
     ↓
  Routes to: leave_skill
     ↓
  Sets: dialog_state = "clear" → []
     ↓
  Routes to: primary_assistant
  
State After Turn 3:
  dialog_state = []  ✅ (Back to primary)
```

### **Turn 4: New Topic**
```
User: "What's the weather?"

Flow:
  __start__ (dialog_state=[])
     ↓
  Routes to: primary_assistant
     ↓
  Primary: "It's sunny today!"
  
State After Turn 4:
  dialog_state = []  ✅
```

## 🔄 **Chained Delegation Example:**

```
User: "I need a complex SQL query"

Turn 1:
  primary → delegates to planner_agent
  dialog_state = ["planner_agent"]

Turn 2:
  User: "I need customer data"
  __start__ → routes to planner_agent (smart resume)
  Planner: "Let me plan... Ready for SQL generation"
  Planner → delegates to query_gen_agent
  dialog_state = ["planner_agent", "query_gen_agent"]

Turn 3:
  User: "Use the customers table"
  __start__ → routes to query_gen_agent (top of stack)
  Query Gen: "Here's your SQL: SELECT * FROM customers"
  Query Gen → escalates
  dialog_state = [] (cleared, back to primary)
```

## 🎯 **Key Benefits:**

1. **Faster Response:**
   - No need to go through primary for every message
   - Direct routing to active agent

2. **Better Context:**
   - Sub-agent maintains conversation context
   - No re-explaining needed

3. **Natural Flow:**
   - Feels like talking to the same specialist
   - Until they explicitly hand you back

4. **LLM Controlled:**
   - Sub-agent decides when to escalate
   - Based on prompt instructions
   - Not hardcoded logic

## ⚙️ **Technical Details:**

### **Route Logic:**
```python
def route_to_workflow(state):
    # 1. Check if escalate was just called
    if last_message_is_escalate(state):
        return "primary_assistant"
    
    # 2. Check dialog_state stack
    dialog_state = state.get("dialog_state", [])
    if not dialog_state:
        return "primary_assistant"  # New conversation
    
    # 3. Resume with active agent
    return dialog_state[-1]  # Top of stack
```

### **Dialog State Management:**
```python
dialog_state: Annotated[list[str], update_dialog_stack]

update_dialog_stack(left, right):
    if right is None: return left
    if right == "pop": return left[:-1]
    if right == "clear": return []
    return left + [right]  # Push
```

### **State Transitions:**
```
[]                           # No active agent (with primary)
["order_agent"]             # User with order agent
["planner", "query_gen"]    # Chained delegation
[]                          # After escalate (back to primary)
```

---

**This matches your coin.py pattern exactly - smart conversation continuation with dialog state tracking!** ✅
