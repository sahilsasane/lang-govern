"""Example: Customer Support Workflow with Multi-Agent Delegation."""

from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

from lang_govern import AgentConfig, ToolConfig, WorkflowBuilder, WorkflowConfig


def create_customer_support_workflow() -> WorkflowConfig:
    """Create a customer support workflow with specialized agents."""

    return WorkflowConfig(
        primary_agent="assistant",
        enable_safety_check=False,
        enable_memory=False,
        enable_guidelines=False,
        agents={
            "assistant": AgentConfig(
                name="assistant",
                agent_type="primary",
                prompt_template="""You are a helpful customer support assistant. 
                You can help with:
                - Order inquiries (delegate to order_agent)
                - Refund requests (delegate to refund_agent)
                - General questions
                
                When a user asks about orders or refunds, delegate to the appropriate specialist.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add your knowledge base search tools here
                ),
                can_delegate_to=["order_agent", "refund_agent"],
            ),
            "order_agent": AgentConfig(
                name="order_agent",
                agent_type="sub",
                prompt_template="""You are an Order Management Specialist.
                Help users with:
                - Checking order status
                - Tracking shipments
                - Order modifications
                
                When done or if the user changes topic, escalate back to the main assistant.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add: check_order_status, get_tracking_info
                ),
                entry_message="I'll help you with your order inquiry. What's your order number?",
            ),
            "refund_agent": AgentConfig(
                name="refund_agent",
                agent_type="sub",
                prompt_template="""You are a Refund Processing Specialist.
                Help users with:
                - Checking refund eligibility
                - Processing refund requests
                - Refund status updates
                
                Always be empathetic and clear about refund policies.
                When done or if the user changes topic, escalate back.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add: check_refund_eligibility
                    sensitive_tools=[],  # Add: process_refund (requires approval)
                ),
                entry_message="I'll assist you with your refund request. Can you provide your order details?",
            ),
        },
    )


def main():
    """Run the customer support workflow example."""
    print("🤖 Creating Customer Support Workflow...\n")

    # Create configuration
    config = create_customer_support_workflow()

    # Initialize LLM
    llm = ChatOpenAI(model="gpt-4o-mini")

    # Build workflow
    builder = WorkflowBuilder(
        config=config,
        llm=llm,
        guideline_manager=None,  # Add your guideline manager if needed
        tools_dict={},  # Add your tools dictionary
    )

    # Compile workflow
    memory = MemorySaver()
    workflow = builder.build().compile(checkpointer=memory)

    print("✅ Workflow created successfully!\n")

    # Test scenarios
    test_scenarios = [
        "Hi, I need help",
        "I want to check my order status",
        "I need to process a refund",
        "What's your return policy?",
    ]

    import uuid

    for i, message in enumerate(test_scenarios, 1):
        print(f"📝 Test {i}: User: {message}")
        config = {"configurable": {"thread_id": str(uuid.uuid4())}}

        try:
            result = workflow.invoke({"messages": [("user", message)]}, config)
            last_message = (
                result["messages"][-1].content if result["messages"] else "No response"
            )
            print(f"🤖 Assistant: {last_message}\n")
        except Exception as e:
            print(f"❌ Error: {e}\n")

    print("🎯 Workflow Features:")
    print("• Primary Assistant: Routes to specialists")
    print("• Order Agent: Handles order inquiries")
    print("• Refund Agent: Processes refunds")
    print("• Escalation: Returns to primary when done")


if __name__ == "__main__":
    main()
