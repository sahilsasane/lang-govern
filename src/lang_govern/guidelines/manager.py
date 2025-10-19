"""Guideline manager for behavioral control in multi-agent workflows."""

from typing import Any, Dict, List

from .semantic import SemanticGuideline


class GuidelineManager:
    """Manages semantic guidelines with embedding-based matching."""

    def __init__(self, embedding_model=None):
        """Initialize the GuidelineManager with semantic matching support.

        Args:
            embedding_model: Optional embedding model (e.g., SentenceTransformer).
                           If None, guidelines cannot be evaluated semantically.
        """
        self.guidelines = {}
        self.priority_map = {}
        self.embedding_model = embedding_model
        self._query_embedding_cache = {}
        self._cache_max_size = 100

    def add_guideline(self, guideline: SemanticGuideline) -> str:
        """Add a semantic guideline to the manager.

        Args:
            guideline: SemanticGuideline instance to add

        Returns:
            The guideline ID

        Raises:
            TypeError: If guideline is not a SemanticGuideline
            ValueError: If embedding_model is not set
        """
        if not hasattr(guideline, "semantic_patterns") or not hasattr(
            guideline, "compute_embeddings"
        ):
            raise TypeError(
                f"Only SemanticGuideline instances are supported. "
                f"Guideline '{guideline.id}' does not have semantic_patterns."
            )

        if self.embedding_model is None:
            raise ValueError(
                "GuidelineManager requires an embedding_model to add guidelines. "
                "Pass an embedding model (e.g., SentenceTransformer) to __init__."
            )

        guideline.compute_embeddings(self.embedding_model)
        self.guidelines[guideline.id] = guideline
        return guideline.id

    def add_priority(self, high_priority_id: str, low_priority_id: str):
        """Define priority between guidelines.

        Args:
            high_priority_id: ID of guideline that wins
            low_priority_id: ID of guideline that loses
        """
        self.priority_map[low_priority_id] = high_priority_id

    def _get_query_embedding(self, query_text: str):
        """Get embedding for a query, using cache if available."""
        if query_text in self._query_embedding_cache:
            return self._query_embedding_cache[query_text]

        if self.embedding_model is None:
            raise ValueError("Cannot get embeddings: embedding_model is None")

        embedding = self.embedding_model.encode([query_text], convert_to_numpy=True)

        # Manage cache size
        if len(self._query_embedding_cache) >= self._cache_max_size:
            first_key = next(iter(self._query_embedding_cache))
            del self._query_embedding_cache[first_key]

        self._query_embedding_cache[query_text] = embedding
        return embedding

    def evaluate(
        self, context: Dict[str, Any], agent_name: str = "all"
    ) -> List[SemanticGuideline]:
        """Evaluate semantic guidelines for the given context and agent.

        Args:
            context: Context dictionary with at least "last_message" key
            agent_name: Name of the agent to evaluate guidelines for

        Returns:
            List of matching guidelines, sorted by priority (highest first)
        """
        matching = []

        query_text = context.get("last_message", "")
        if not query_text:
            return []

        if self.embedding_model is None:
            return []

        try:
            query_embedding = self._get_query_embedding(query_text)
        except Exception as e:
            print(f"Error getting query embedding: {e}")
            return []

        for g in self.guidelines.values():
            if g.agent_scope != "all" and g.agent_scope != agent_name:
                continue

            try:
                if g.matches(query_embedding):
                    matching.append(g)
            except Exception as e:
                print(f"Error evaluating guideline '{g.id}': {e}")
                continue

        if not matching:
            return []

        # Apply priority rules
        result = []
        matching_ids = {g.id for g in matching}
        for g in matching:
            if g.id in self.priority_map:
                if self.priority_map[g.id] in matching_ids:
                    continue
            result.append(g)

        # Sort by priority (highest first)
        result.sort(key=lambda x: x.priority, reverse=True)
        return result


def execute_guideline_tools(
    guidelines: List[SemanticGuideline], context: Dict[str, Any], available_tools: List
) -> Dict[str, Any]:
    """Execute any tool actions specified by guidelines.

    Args:
        guidelines: List of active guidelines
        context: Current context
        available_tools: List of available tools

    Returns:
        Dictionary of tool results
    """
    tool_results = {}

    if not guidelines:
        return tool_results

    for guideline in guidelines:
        if guideline.response.startswith("call_tool:"):
            tool_name = guideline.response.split(":")[1]

            tool_func = None
            for tool in available_tools:
                if hasattr(tool, "name") and tool.name == tool_name:
                    tool_func = tool
                    break

            if tool_func:
                try:
                    # Try different tool invocation patterns
                    if tool_name == "retrieve_context":
                        query = context.get("last_message", "")
                        result = tool_func.invoke({"question": query})
                        tool_results["context"] = result
                    else:
                        # Generic tool invocation
                        if hasattr(tool_func, "_run"):
                            result = tool_func.invoke(context.get("last_message", ""))
                        else:
                            result = tool_func.invoke(
                                {"input": context.get("last_message", "")}
                            )
                        tool_results[tool_name] = result
                except Exception as e:
                    print(
                        f"Error executing tool '{tool_name}' for guideline '{guideline.id}': {e}"
                    )
                    tool_results[tool_name] = f"Error: {str(e)}"

    return tool_results


def get_dynamic_prompt_with_guidelines(
    base_prompt: str, guidelines: List[SemanticGuideline], agent_name: str
) -> str:
    """Modify the system prompt based on active guidelines.

    Args:
        base_prompt: Original system prompt
        guidelines: List of active guidelines
        agent_name: Name of current agent

    Returns:
        Enhanced prompt with guideline instructions
    """
    if not guidelines:
        return base_prompt

    modifications = []
    tool_instructions = []

    # Define response templates
    RESPONSE_TEMPLATES = {
        "escalate_to_human": "CRITICAL: This query requires human intervention. Use the Escalate tool immediately.",
        "be_very_careful_with_sql": "SQL SAFETY: Be extremely careful with SQL operations. Double-check for destructive operations (DROP, DELETE, TRUNCATE, ALTER).",
        "focus_on_query_optimization": "PERFORMANCE: Focus on query performance and optimization. Use appropriate indexes, avoid SELECT *, limit result sets.",
        "careful_with_dimensions_measures": "DATA MODEL: Don't confuse measures with dimensions. Verify the semantic model carefully.",
        "require_data_validation": "VALIDATION: Validate all data before processing. Check for null values, data types, ranges, and format correctness.",
        "check_data_privacy": "PRIVACY: Ensure compliance with data privacy regulations (GDPR, CCPA). Do not expose PII or sensitive information.",
        "verify_user_permissions": "AUTHORIZATION: Verify user has proper permissions before proceeding. Check role-based access control (RBAC).",
        "use_read_only_mode": "READ-ONLY: Operate in read-only mode. Do NOT execute INSERT, UPDATE, DELETE, DROP, or ALTER statements.",
        "require_confirmation": "CONFIRMATION: This operation requires explicit user confirmation. Explain what will happen and ask to confirm.",
        "sanitize_user_input": "SANITIZATION: Clean and validate all user input to prevent injection attacks. Use parameterized queries.",
    }

    for guideline in guidelines:
        if guideline.response.startswith("call_tool:"):
            tool_name = guideline.response.split(":")[1]
            tool_instructions.append(
                f"TOOL REQUIRED: You MUST use the '{tool_name}' tool for this request. "
                f"Do not proceed without calling this tool first."
            )
        elif guideline.response in RESPONSE_TEMPLATES:
            modifications.append(RESPONSE_TEMPLATES[guideline.response])
        else:
            # Custom response
            modifications.append(guideline.response)

    # Tool instructions go first
    if tool_instructions:
        modifications = tool_instructions + modifications

    if modifications:
        enhanced_prompt = (
            base_prompt
            + "\n\n**ACTIVE GUIDELINES**:\n"
            + "\n".join([f"{i + 1}. {mod}" for i, mod in enumerate(modifications)])
        )
    else:
        enhanced_prompt = base_prompt

    return enhanced_prompt
