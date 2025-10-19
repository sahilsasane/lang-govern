"""Simple Example: Getting Started with LangGovern."""

from langchain_openai import ChatOpenAI

from lang_govern import AgentConfig, ToolConfig, WorkflowBuilder, WorkflowConfig


def create_simple_workflow():
    """Create a minimal two-agent workflow."""

    config = WorkflowConfig(
        primary_agent="assistant",
        agents={
            "assistant": AgentConfig(
                name="assistant",
                agent_type="primary",
                prompt_template="""You are a helpful assistant. 
                When users ask about math, delegate to the math_expert.""",
                can_delegate_to=["math_expert"],
            ),
            "math_expert": AgentConfig(
                name="math_expert",
                agent_type="sub",
                prompt_template="""You are a math expert. 
                Help users with mathematical problems.
                When done, escalate back to the main assistant.""",
                entry_message="I'm the math expert! What calculation do you need?",
            ),
        },
    )

    return config


def main():
    """Run the simple workflow example."""
    print("🚀 LangGovern - Simple Example\n")
    print("=" * 50)

    # Step 1: Create configuration
    print("\n📝 Step 1: Creating workflow configuration...")
    config = create_simple_workflow()
    print("✅ Configuration created!")
    print(f"   - Primary agent: {config.primary_agent}")
    print(f"   - Total agents: {len(config.agents)}")

    # Step 2: Initialize LLM
    print("\n🤖 Step 2: Initializing LLM...")
    llm = ChatOpenAI(model="gpt-4o-mini")
    print("✅ LLM initialized!")

    # Step 3: Build workflow
    print("\n🏗️  Step 3: Building workflow...")
    builder = WorkflowBuilder(
        config=config,
        llm=llm,
    )
    workflow = builder.build().compile()
    print("✅ Workflow built and compiled!")

    # Step 4: Test the workflow
    print("\n🧪 Step 4: Testing workflow...")
    print("\n" + "=" * 50)

    test_cases = [
        ("Hi there!", "General greeting"),
        ("What's 25 + 37?", "Math question - should delegate"),
        ("Thanks for your help", "After math - should be back at primary"),
    ]

    import uuid

    thread_id = str(uuid.uuid4())

    for i, (message, description) in enumerate(test_cases, 1):
        print(f"\n💬 Test {i}: {description}")
        print(f"   User: {message}")

        config_dict = {"configurable": {"thread_id": thread_id}}

        try:
            result = workflow.invoke({"messages": [("user", message)]}, config_dict)

            # Get last message
            if result["messages"]:
                last_message = result["messages"][-1].content
                print(f"   🤖 Assistant: {last_message[:150]}...")
            else:
                print("   ⚠️  No response")

        except Exception as e:
            print(f"   ❌ Error: {e}")

    print("\n" + "=" * 50)
    print("\n🎉 Example completed!")
    print("\n📚 Key Takeaways:")
    print("   1. Define agents with AgentConfig")
    print("   2. Specify delegation with can_delegate_to")
    print("   3. Build workflow with WorkflowBuilder")
    print("   4. Framework handles routing automatically!")

    print("\n💡 Next Steps:")
    print("   - Add tools to agents with ToolConfig")
    print("   - Enable guidelines for behavioral control")
    print("   - Create chained delegations (agent → agent → agent)")
    print("   - See examples/ for more complex workflows")


if __name__ == "__main__":
    main()
