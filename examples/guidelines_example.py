"""Example: Using Guidelines for Behavioral Control."""

from langchain_openai import ChatOpenAI
from sentence_transformers import SentenceTransformer

from lang_govern import (
    AgentConfig,
    GuidelineManager,
    SemanticGuideline,
    WorkflowBuilder,
    WorkflowConfig,
    get_patterns,
)


def create_workflow_with_guidelines():
    """Create a data analysis workflow with behavioral guidelines."""

    # Initialize embedding model for semantic matching
    print("📊 Loading embedding model...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    # Create guideline manager
    guideline_manager = GuidelineManager(embedding_model=embedding_model)

    # Add guidelines using pre-defined patterns
    print("\n🎯 Adding guidelines...")

    # 1. SQL Safety Guideline
    sql_safety = SemanticGuideline(
        id="sql_safety",
        semantic_patterns=get_patterns("sql_safety"),
        response="be_very_careful_with_sql",
        priority=15,
        threshold=0.75,
        agent_scope="query_agent",
    )
    guideline_manager.add_guideline(sql_safety)
    print("✅ Added: SQL Safety guideline")

    # 2. Urgent Query Guideline
    urgent = SemanticGuideline(
        id="urgent_query",
        semantic_patterns=get_patterns("urgent"),
        response="escalate_to_human",
        priority=20,
        threshold=0.70,
        agent_scope="all",
    )
    guideline_manager.add_guideline(urgent)
    print("✅ Added: Urgent Query guideline")

    # 3. Dimension/Measure Confusion
    dimension_guideline = SemanticGuideline(
        id="dimension_focus",
        semantic_patterns=get_patterns("dimension_measure"),
        response="careful_with_dimensions_measures",
        priority=10,
        threshold=0.72,
        agent_scope="planner_agent",
    )
    guideline_manager.add_guideline(dimension_guideline)
    print("✅ Added: Dimension/Measure guideline")

    # Set priorities (urgent wins over sql_safety)
    guideline_manager.add_priority(urgent.id, sql_safety.id)

    # Create workflow config
    config = WorkflowConfig(
        primary_agent="analyst",
        enable_guidelines=True,
        agents={
            "analyst": AgentConfig(
                name="analyst",
                agent_type="primary",
                prompt_template="You are a data analysis assistant.",
                can_delegate_to=["planner_agent", "query_agent"],
            ),
            "planner_agent": AgentConfig(
                name="planner_agent",
                agent_type="sub",
                prompt_template="You plan data queries carefully.",
            ),
            "query_agent": AgentConfig(
                name="query_agent",
                agent_type="sub",
                prompt_template="You generate SQL queries.",
            ),
        },
    )

    # Build workflow with guidelines
    llm = ChatOpenAI(model="gpt-4o-mini")
    builder = WorkflowBuilder(
        config=config,
        llm=llm,
        guideline_manager=guideline_manager,
    )

    workflow = builder.build().compile()

    return workflow, guideline_manager


def test_guideline_matching():
    """Test guideline semantic matching directly."""

    print("\n🧪 Testing Guideline Matching\n")
    print("=" * 60)

    # Initialize
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    manager = GuidelineManager(embedding_model=embedding_model)

    # Add SQL safety guideline
    sql_guideline = SemanticGuideline(
        id="sql_safety",
        semantic_patterns=get_patterns("sql_safety"),
        response="be_very_careful_with_sql",
        threshold=0.75,
    )
    manager.add_guideline(sql_guideline)

    # Test queries
    test_queries = [
        ("Drop all tables", True, "Should match - destructive"),
        ("Select all customers", False, "Should NOT match - safe query"),
        ("Delete everything from database", True, "Should match - destructive"),
        ("Show me the schema", False, "Should NOT match - informational"),
    ]

    for query, should_match, description in test_queries:
        context = {"last_message": query}
        guidelines = manager.evaluate(context, "all")
        matched = len(guidelines) > 0

        status = "✅" if matched == should_match else "❌"
        print(f'\n{status} Query: "{query}"')
        print(f"   Expected: {'Match' if should_match else 'No match'}")
        print(f"   Got: {'Match' if matched else 'No match'}")
        print(f"   Note: {description}")

        if matched:
            print(f"   Active Guidelines: {[g.id for g in guidelines]}")


def main():
    """Run the guidelines example."""
    print("🎯 LangGovern - Guidelines Integration Example\n")
    print("=" * 60)

    try:
        # Test 1: Direct guideline matching
        test_guideline_matching()

        # Test 2: Workflow with guidelines
        print("\n\n🏗️  Building Workflow with Guidelines...\n")
        workflow, manager = create_workflow_with_guidelines()

        print("\n✅ Workflow created successfully!")
        print(f"\n📋 Active Guidelines: {list(manager.guidelines.keys())}")
        print(f"🔧 Priority Rules: {manager.priority_map}")

        print("\n💡 How it works:")
        print("1. User sends a message")
        print("2. GuidelineManager evaluates it semantically")
        print("3. Matching guidelines modify agent behavior")
        print("4. Agent responds with guideline-aware behavior")

        print("\n🎯 Example behaviors:")
        print("• If user says 'Drop all tables' → SQL Safety guideline activates")
        print("• If user says 'Emergency!' → Urgent guideline activates")
        print("• If user confuses dimensions/measures → Dimension guideline activates")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
