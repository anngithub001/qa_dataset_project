"""
Quality scoring for QA pairs.
"""

from typing import Optional
from sklearn.metrics.pairwise import cosine_similarity


class QualityScorer:
    """Score QA pair quality (0-1)."""
    
    def __init__(self, verification_model=None):
        """
        Initialize quality scorer.
        
        Args:
            verification_model: Optional embedding model for semantic quality check
        """
        self.verification_model = verification_model
    
    def score(
        self,
        question: str,
        answer: str,
        context: str,
        verification_score: float
    ) -> float:
        """
        Score QA pair quality.
        
        Args:
            question: Generated question
            answer: Generated answer
            context: Source context
            verification_score: Similarity score from answer verification
        
        Returns:
            Quality score (0-1)
        """
        score = 0.0
        
        # Question quality (30%)
        if len(question) >= 15 and "?" in question:
            score += 0.15
        if len(question.split()) >= 5:
            score += 0.15
        
        # Answer quality (30%)
        if len(answer) >= 10:
            score += 0.15
        if len(answer.split()) >= 3:
            score += 0.15
        
        # Verification score (30%)
        score += verification_score * 0.3
        
        # Semantic quality check (10%)
        if self.verification_model:
            try:
                question_emb = self.verification_model.encode([question], show_progress_bar=False)[0]
                answer_emb = self.verification_model.encode([answer], show_progress_bar=False)[0]
                qa_similarity = cosine_similarity([question_emb], [answer_emb])[0][0]
                if 0.3 <= qa_similarity <= 0.9:
                    score += 0.1
            except Exception:
                pass
        
        return min(1.0, score)
