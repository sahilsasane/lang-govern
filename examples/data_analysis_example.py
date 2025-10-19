"""Example: Data Analysis Workflow (Coin-like) with Chained Agents."""

from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

from lang_govern import AgentConfig, ToolConfig, WorkflowBuilder, WorkflowConfig


def create_data_analysis_workflow() -> WorkflowConfig:
    """Create a data analysis workflow similar to the Coin agent."""

    return WorkflowConfig(
        primary_agent="analyst",
        enable_safety_check=False,
        enable_memory=False,
        enable_guidelines=False,
        agents={
            "analyst": AgentConfig(
                name="analyst",
                agent_type="primary",
                prompt_template="""You are a Data Analysis Assistant.
                You help users with data queries and analysis.
                
                You can delegate to:
                - planner: For planning data queries
                - query_gen: For generating SQL queries
                - visualizer: For creating visualizations
                
                Route users to the appropriate specialist based on their needs.""",
                tools=ToolConfig(safe_tools=[]),
                can_delegate_to=["planner", "query_gen", "visualizer"],
            ),
            "planner": AgentConfig(
                name="planner",
                agent_type="sub",
                prompt_template="""You are a Query Planning Agent.
                Help users plan their data analysis queries.
                
                Your responsibilities:
                1. Understand the user's data requirements
                2. Identify the right data sources and tables
                3. Suggest query structure and approach
                4. Transfer to query_gen when ready to create SQL
                
                Ask clarifying questions when needed.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add: get_schema, retrieve_context
                ),
                can_delegate_to=["query_gen"],
                entry_message="I'll help you plan your data query. What data are you trying to analyze?",
            ),
            "query_gen": AgentConfig(
                name="query_gen",
                agent_type="sub",
                prompt_template="""You are a Query Generation Agent.
                Generate accurate SQL queries based on user requirements.
                
                Your responsibilities:
                1. Create syntactically correct SQL queries
                2. Optimize queries for performance
                3. Explain query logic and structure
                4. Validate queries before execution
                
                When done, escalate back to the analyst.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add: validate_query, execute_query
                ),
                entry_message="I'll generate a SQL query for you. What query do you need?",
            ),
            "visualizer": AgentConfig(
                name="visualizer",
                agent_type="sub",
                prompt_template="""You are a Data Visualization Agent.
                Create charts and visualizations from data.
                
                Your responsibilities:
                1. Create appropriate visualizations
                2. Format data for visualization
                3. Provide insights from the visualization
                
                When done, escalate back to the analyst.""",
                tools=ToolConfig(
                    safe_tools=[],  # Add: create_chart, format_data
                ),
                entry_message="I'll help you visualize your data. What type of chart do you need?",
            ),
        },
    )


def main():
    """Run the data analysis workflow example."""
    print("📊 Creating Data Analysis Workflow (Coin-like)...\n")

    # Create configuration
    config = create_data_analysis_workflow()

    # Initialize LLM
    llm = ChatOpenAI(model="gpt-4o-mini")

    # Build workflow
    builder = WorkflowBuilder(
        config=config,
        llm=llm,
        guideline_manager=None,
        tools_dict={},
    )

    # Compile workflow
    memory = MemorySaver()
    workflow = builder.build().compile(checkpointer=memory)

    print("✅ Workflow created successfully!\n")
    print(workflow.get_graph().draw_mermaid())
    return

    # Test scenarios
    test_scenarios = [
        "I need help analyzing sales data",
        "Can you help me plan a query?",
        "Generate a SQL query for customer analytics",
        "Create a bar chart of sales by region",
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
            print(
                f"🤖 Assistant: {last_message[:200]}...\n"
                if len(last_message) > 200
                else f"🤖 Assistant: {last_message}\n"
            )
        except Exception as e:
            print(f"❌ Error: {e}\n")

    print("🎯 Workflow Features:")
    print("• Analyst: Primary coordinator")
    print("• Planner: Query planning with delegation to query_gen")
    print("• Query Gen: SQL generation")
    print("• Visualizer: Data visualization")
    print("• Chained delegation: Planner → Query Gen → Analyst")


if __name__ == "__main__":
    main()
