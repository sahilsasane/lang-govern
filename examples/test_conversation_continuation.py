"""Test to demonstrate smart conversation continuation with dialog_state routing."""

from langchain_openai import ChatOpenAI

from lang_govern import AgentConfig, ToolConfig, WorkflowBuilder, WorkflowConfig


def test_conversation_continuation():
    """Test that conversations continue with the correct agent."""

    config = WorkflowConfig(
        primary_agent="assistant",
        agents={
            "assistant": AgentConfig(
                name="assistant",
                agent_type="primary",
                prompt_template="""You are a helpful assistant. 
                When users ask about orders, delegate to the order_agent.""",
                can_delegate_to=["order_agent"],
            ),
            "order_agent": AgentConfig(
                name="order_agent",
                agent_type="sub",
                prompt_template="""You are an order specialist. 
                Help with ALL order-related questions.
                Only call escalate when:
                1. User says they're done
                2. User changes topic
                3. Task is completely finished""",
            ),
        },
    )

    llm = ChatOpenAI(model="gpt-4o-mini")
    builder = WorkflowBuilder(config=config, llm=llm)
    workflow = builder.build().compile()

    print("🧪 Testing Smart Conversation Continuation\n")
    print("=" * 60)

    # Scenario: Multi-turn conversation with order agent
    import uuid

    thread_id = str(uuid.uuid4())
    config_dict = {"configurable": {"thread_id": thread_id}}

    print("\n📝 Turn 1: User asks about order")
    result1 = workflow.invoke(
        {"messages": [("user", "What's the status of my order #123?")]}, config_dict
    )
    print(f"Dialog State: {result1.get('dialog_state', [])}")
    print(f"Expected: ['order_agent'] after delegation\n")

    print("📝 Turn 2: User asks follow-up (should go directly to order_agent)")
    result2 = workflow.invoke(
        {"messages": [("user", "When will it arrive?")]}, config_dict
    )
    print(f"Dialog State: {result2.get('dialog_state', [])}")
    print(f"Expected: Still ['order_agent'] (conversation continues)\n")

    print("📝 Turn 3: User says thanks (order_agent should escalate)")
    result3 = workflow.invoke(
        {"messages": [("user", "Thanks, that's all!")]}, config_dict
    )
    print(f"Dialog State: {result3.get('dialog_state', [])}")
    print(f"Expected: [] (escalated back to primary)\n")

    print("📝 Turn 4: User asks something else (should go to primary)")
    result4 = workflow.invoke(
        {"messages": [("user", "What's the weather?")]}, config_dict
    )
    print(f"Dialog State: {result4.get('dialog_state', [])}")
    print(f"Expected: [] (handled by primary)\n")

    print("=" * 60)
    print("\n✅ Test Flow:")
    print("1. Primary → delegates to order_agent → dialog_state=['order_agent']")
    print("2. Next message → routes to order_agent (smart resume)")
    print("3. Order agent → calls escalate → dialog_state=[]")
    print("4. Next message → routes to primary (new conversation)")

    print("\n🎯 Key Feature:")
    print("Once user is with a sub-agent, they stay there until escalation!")
    print("No need to go through primary for every message.")


if __name__ == "__main__":
    try:
        test_conversation_continuation()
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
