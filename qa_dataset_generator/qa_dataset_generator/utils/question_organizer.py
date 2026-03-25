"""
Question Organizer - Categorizes, sorts, and filters questions.
"""

from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from collections import defaultdict


class QuestionOrganizer:
    """Organize questions by type, complexity, and similarity."""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize Question Organizer.
        
        Args:
            model_name: Sentence transformer model name
        """
        self.model = SentenceTransformer(model_name)
    
    def organize_questions(
        self,
        qa_pairs: List[Dict],
        sort_by_similarity: bool = True,
        group_similar: bool = True
    ) -> Dict:
        """
        Organize questions by type, complexity, and similarity.
        
        Args:
            qa_pairs: List of QA pair dictionaries
            sort_by_similarity: Whether to sort questions by similarity
            group_similar: Whether to group similar questions together
            
        Returns:
            Dictionary with organized questions:
            {
                "by_type": {
                    "factual": [...],
                    "inferential": [...],
                    "aggregative": [...],
                    "comparative": [...],
                    "visual": [...]
                },
                "by_complexity": {
                    "low": [...],
                    "medium": [...],
                    "high": [...]
                },
                "by_similarity": [
                    [similar_questions_group_1],
                    [similar_questions_group_2]
                ],
                "organized": [...]  # Final organized list
            }
        """
        # Categorize by type
        by_type = self._categorize_by_type(qa_pairs)
        
        # Categorize by complexity
        by_complexity = self._categorize_by_complexity(qa_pairs)
        
        # Group by similarity
        by_similarity = []
        if group_similar:
            by_similarity = self._group_by_similarity(qa_pairs)
        
        # Create final organized list
        organized = self._create_organized_list(
            qa_pairs, 
            by_type, 
            by_complexity, 
            by_similarity,
            sort_by_similarity
        )
        
        return {
            "by_type": by_type,
            "by_complexity": by_complexity,
            "by_similarity": by_similarity,
            "organized": organized
        }
    
    def _categorize_by_type(self, qa_pairs: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize questions by type."""
        categories = defaultdict(list)
        
        for qa in qa_pairs:
            qa_type = qa.get("type", "factual")
            categories[qa_type].append(qa)
        
        return dict(categories)
    
    def _categorize_by_complexity(self, qa_pairs: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize questions by complexity level."""
        complexity_levels = {
            "low": [],
            "medium": [],
            "high": []
        }
        
        for qa in qa_pairs:
            qa_type = qa.get("type", "factual")
            question = qa.get("question", qa.get("instruction", ""))
            answer = qa.get("answer", qa.get("response", ""))
            
            # Determine complexity based on type, question characteristics, and answer length
            if qa_type in ["inferential", "aggregative", "comparative"]:
                complexity = "high"
            elif qa_type == "factual":
                # More sophisticated complexity detection for factual questions
                question_words = len(question.split())
                answer_words = len(answer.split()) if answer else 0
                
                # High complexity indicators
                high_complexity_keywords = ["why", "how", "explain", "analyze", "compare", "contrast", "evaluate", "describe", "discuss"]
                has_high_keyword = any(keyword in question.lower() for keyword in high_complexity_keywords)
                
                # Medium complexity indicators
                medium_complexity_keywords = ["what are", "what is", "what does", "what do", "which", "when", "where"]
                has_medium_keyword = any(keyword in question.lower() for keyword in medium_complexity_keywords)
                
                if has_high_keyword or (question_words > 12 and answer_words > 20):
                    complexity = "high"
                elif has_medium_keyword or (question_words >= 8 or answer_words >= 10):
                    complexity = "medium"
                else:
                    complexity = "low"
            else:
                # Default to medium for unknown types
                complexity = "medium"
            
            complexity_levels[complexity].append(qa)
        
        return complexity_levels
    
    def _group_by_similarity(
        self, 
        qa_pairs: List[Dict], 
        similarity_threshold: float = 0.75
    ) -> List[List[Dict]]:
        """Group similar questions together."""
        if not qa_pairs:
            return []
        
        questions = [qa.get("question", "") for qa in qa_pairs]
        question_embeddings = self.model.encode(questions, show_progress_bar=False)
        
        similarity_matrix = cosine_similarity(question_embeddings)
        
        groups = []
        processed = set()
        
        for i, qa in enumerate(qa_pairs):
            if i in processed:
                continue
            
            group = [qa]
            processed.add(i)
            
            # Find similar questions
            for j, qa2 in enumerate(qa_pairs):
                if i != j and j not in processed:
                    if similarity_matrix[i][j] >= similarity_threshold:
                        group.append(qa2)
                        processed.add(j)
            
            groups.append(group)
        
        return groups
    
    def _create_organized_list(
        self,
        qa_pairs: List[Dict],
        by_type: Dict,
        by_complexity: Dict,
        by_similarity: List[List[Dict]],
        sort_by_similarity: bool
    ) -> List[Dict]:
        """Create final organized list of questions with type, complexity, and similarity_group fields."""
        # Create mappings for complexity and similarity groups
        # Use a tuple of (question, id) as key for reliable matching
        qa_to_complexity = {}
        for complexity, qa_list in by_complexity.items():
            for qa in qa_list:
                qa_key = (qa.get("question", ""), qa.get("id", ""))
                qa_to_complexity[qa_key] = complexity
        
        qa_to_similarity_group = {}
        if by_similarity:
            for group_idx, group in enumerate(by_similarity):
                for qa in group:
                    qa_key = (qa.get("question", ""), qa.get("id", ""))
                    qa_to_similarity_group[qa_key] = group_idx + 1  # Start from 1
        
        # Add type, complexity, and similarity_group to each QA pair
        for qa in qa_pairs:
            # Ensure type field exists
            if "type" not in qa:
                qa["type"] = "factual"
            
            # Add complexity field
            qa_key = (qa.get("question", ""), qa.get("id", ""))
            if qa_key in qa_to_complexity:
                qa["complexity"] = qa_to_complexity[qa_key]
            else:
                # Calculate complexity if not found
                qa["complexity"] = self._get_complexity(qa)
            
            # Add similarity_group field
            if qa_key in qa_to_similarity_group:
                qa["similarity_group"] = qa_to_similarity_group[qa_key]
            else:
                qa["similarity_group"] = None
        
        if sort_by_similarity and by_similarity:
            # Flatten similarity groups, maintaining group order
            organized = []
            for group in by_similarity:
                organized.extend(group)
            return organized
        else:
            # Sort by type, then complexity
            organized = []
            
            # Add high complexity first, then medium, then low
            for complexity in ["high", "medium", "low"]:
                for qa in by_complexity.get(complexity, []):
                    if qa not in organized:
                        organized.append(qa)
            
            # Add any remaining
            for qa in qa_pairs:
                if qa not in organized:
                    organized.append(qa)
            
            return organized
    
    def filter_questions(
        self,
        qa_pairs: List[Dict],
        question_type: Optional[str] = None,
        complexity: Optional[str] = None,
        answer_style: Optional[str] = None
    ) -> List[Dict]:
        """
        Filter questions by type, complexity, or answer style.
        
        Args:
            qa_pairs: List of QA pairs
            question_type: Filter by type (factual, inferential, aggregative, etc.)
            complexity: Filter by complexity (low, medium, high)
            answer_style: Filter by answer style (short, long, list, paragraph)
            
        Returns:
            Filtered list of QA pairs
        """
        filtered = qa_pairs
        
        if question_type:
            filtered = [qa for qa in filtered if qa.get("type") == question_type]
        
        if complexity:
            # Determine complexity for each QA
            filtered = [
                qa for qa in filtered
                if self._get_complexity(qa) == complexity
            ]
        
        if answer_style:
            filtered = [qa for qa in filtered if qa.get("answer_style") == answer_style]
        
        return filtered
    
    def _get_complexity(self, qa: Dict) -> str:
        """Get complexity level for a QA pair."""
        qa_type = qa.get("type", "factual")
        question = qa.get("question", "")
        
        if qa_type in ["inferential", "aggregative", "comparative"]:
            return "high"
        elif qa_type == "factual" and len(question.split()) < 8:
            return "low"
        else:
            return "medium"

