"""
Duplicate question detection using semantic similarity.
"""

from typing import Set, Optional
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


class DuplicateDetector:
    """Detect duplicate questions using semantic similarity."""
    
    def __init__(
        self,
        enabled: bool = True,
        model=None,
        threshold: float = 0.88
    ):
        """
        Initialize duplicate detector.
        
        Args:
            enabled: Enable semantic deduplication
            model: Embedding model for semantic comparison
            threshold: Similarity threshold for duplicates
        """
        self.enabled = enabled
        self.model = model
        self.threshold = threshold
    
    def is_duplicate(self, new_question: str, previous_questions: Set[str]) -> bool:
        """
        Check if a question is a duplicate.
        
        Args:
            new_question: New question to check
            previous_questions: Set of previous questions
        
        Returns:
            True if duplicate, False otherwise
        """
        if not previous_questions:
            return False
        
        new_question_lower = new_question.lower().strip()
        if new_question_lower in previous_questions:
            return True
        
        if self.enabled and self.model:
            try:
                new_emb = self.model.encode([new_question], show_progress_bar=False)[0]
                prev_questions_list = list(previous_questions)
                prev_embs = self.model.encode(prev_questions_list, show_progress_bar=False)
                similarities = cosine_similarity([new_emb], prev_embs)[0]
                if np.max(similarities) > self.threshold:
                    return True
            except Exception:
                pass
        
        return False
