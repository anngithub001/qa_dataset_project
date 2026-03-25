"""
Answer verification using semantic similarity.
"""

from typing import Optional, Tuple
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


class AnswerVerifier:
    """Verify that answers are semantically related to context."""
    
    def __init__(
        self,
        enabled: bool = True,
        model_name: str = 'all-MiniLM-L6-v2',
        min_similarity: float = 0.35
    ):
        """
        Initialize answer verifier.
        
        Args:
            enabled: Enable answer verification
            model_name: Embedding model name
            min_similarity: Minimum similarity threshold
        """
        self.enabled = enabled
        self.min_similarity = min_similarity
        self.model = None
        
        if enabled:
            try:
                print(f"[*] Loading embedding model: {model_name}")
                self.model = SentenceTransformer(model_name)
                print(f"[✓] Embedding model loaded")
            except Exception as e:
                print(f"[!] Could not load embedding model: {e}")
                self.model = None
                self.enabled = False
    
    def verify(self, question: str, answer: str, context: str) -> Tuple[bool, float]:
        """
        Verify that answer is semantically related to context.
        
        Args:
            question: Generated question
            answer: Generated answer
            context: Source context
        
        Returns:
            Tuple of (is_valid, similarity_score)
        """
        if not self.enabled or not self.model:
            return True, 1.0
        
        try:
            context_emb = self.model.encode([context], show_progress_bar=False)[0]
            answer_emb = self.model.encode([answer], show_progress_bar=False)[0]
            similarity = cosine_similarity([context_emb], [answer_emb])[0][0]
            is_valid = similarity >= self.min_similarity
            return is_valid, float(similarity)
        except Exception as e:
            print(f"[!] Verification error: {e}")
            return True, 0.5
