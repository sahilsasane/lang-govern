"""Guidelines system for behavioral control in agents."""

from .manager import (
    GuidelineManager,
    execute_guideline_tools,
    get_dynamic_prompt_with_guidelines,
)
from .patterns import (
    COMPLEX_QUERY_PATTERNS,
    DATA_QUALITY_PATTERNS,
    DIMENSION_MEASURE_PATTERNS,
    EXPORT_PATTERNS,
    OPTIMIZATION_PATTERNS,
    PATTERN_LIBRARY,
    PERMISSION_PATTERNS,
    SCHEMA_INFO_PATTERNS,
    SQL_SAFETY_PATTERNS,
    URGENT_PATTERNS,
    add_custom_patterns,
    get_patterns,
)
from .semantic import SemanticGuideline, cosine_similarity

__all__ = [
    # Manager
    "GuidelineManager",
    "execute_guideline_tools",
    "get_dynamic_prompt_with_guidelines",
    # Semantic
    "SemanticGuideline",
    "cosine_similarity",
    # Patterns
    "get_patterns",
    "add_custom_patterns",
    "PATTERN_LIBRARY",
    "URGENT_PATTERNS",
    "SQL_SAFETY_PATTERNS",
    "DIMENSION_MEASURE_PATTERNS",
    "OPTIMIZATION_PATTERNS",
    "PERMISSION_PATTERNS",
    "COMPLEX_QUERY_PATTERNS",
    "DATA_QUALITY_PATTERNS",
    "SCHEMA_INFO_PATTERNS",
    "EXPORT_PATTERNS",
]
