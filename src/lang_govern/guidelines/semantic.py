"""Semantic guideline system for behavioral control."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass
class SemanticGuideline:
    """
    A guideline that uses semantic similarity matching instead of keyword matching.

    Attributes:
        id: Unique identifier for the guideline
        semantic_patterns: List of example phrases that represent the intent/condition
        response: The response or action to take when this guideline matches
        priority: Higher priority guidelines override lower ones (default: 0)
        threshold: Minimum cosine similarity score to activate (default: 0.75)
        tool_action: Optional callable to execute when guideline is triggered
        agent_scope: Which agent(s) this applies to ("all", "planner_agent", etc.)
        _embeddings: Cached embeddings for the semantic patterns (computed on init)
    """

    id: str
    semantic_patterns: list[str]
    response: str
    priority: int = 0
    threshold: float = 0.75
    tool_action: Optional[Callable] = None
    agent_scope: str = "all"
    _embeddings: Optional[np.ndarray] = field(default=None, init=False, repr=False)

    def __post_init__(self):
        """Validate guideline configuration."""
        if not self.semantic_patterns:
            raise ValueError(
                f"Guideline '{self.id}' must have at least one semantic pattern"
            )

        if not 0.0 <= self.threshold <= 1.0:
            raise ValueError(f"Guideline '{self.id}' threshold must be between 0 and 1")

    def compute_embeddings(self, model):
        """Compute and cache embeddings for all semantic patterns."""
        if self._embeddings is not None:
            return

        self._embeddings = model.encode(self.semantic_patterns, convert_to_numpy=True)

    def compute_similarity(self, query_embedding: np.ndarray) -> float:
        """Compute the maximum cosine similarity between query and all patterns."""
        if self._embeddings is None:
            raise RuntimeError(
                f"Guideline '{self.id}' embeddings not computed. Call compute_embeddings() first."
            )

        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)

        pattern_norms = np.linalg.norm(self._embeddings, axis=1, keepdims=True)
        query_norm = np.linalg.norm(query_embedding, axis=1, keepdims=True)

        normalized_patterns = self._embeddings / (pattern_norms + 1e-8)
        normalized_query = query_embedding / (query_norm + 1e-8)

        similarities = np.dot(normalized_patterns, normalized_query.T).flatten()

        max_similarity = float(np.max(similarities))
        return max_similarity

    def matches(self, query_embedding: np.ndarray) -> bool:
        """Check if the query matches this guideline based on semantic similarity."""
        similarity = self.compute_similarity(query_embedding)
        matches = similarity >= self.threshold

        return matches

    def execute_tool_if_needed(self, context):
        """Execute tool action if defined."""
        if self.tool_action:
            return self.tool_action(context)
        return None


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute cosine similarity between two sets of vectors."""
    if a.ndim == 1:
        a = a.reshape(1, -1)
    if b.ndim == 1:
        b = b.reshape(1, -1)

    a_norm = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-8)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)

    return np.dot(a_norm, b_norm.T)
