"""
Coverage Analyzer - Analyzes question coverage of document topics.
Maps questions to topics and calculates coverage statistics.
"""

from typing import List, Dict, Optional
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from .embedding_generator import EmbeddingGenerator


class CoverageAnalyzer:
    """Analyze coverage of topics by questions."""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize Coverage Analyzer.
        
        Args:
            model_name: Sentence transformer model name for embeddings
        """
        self.embedding_generator = EmbeddingGenerator(model_name)
    
    def analyze_coverage(
        self,
        topics: List[str],
        qa_pairs: List[Dict],
        similarity_threshold: float = 0.5,
        maximize_coverage: bool = True
    ) -> Dict:
        """
        Analyze coverage of topics by questions.
        
        Args:
            topics: List of topic strings
            qa_pairs: List of QA pair dictionaries
            similarity_threshold: Minimum similarity to map question to topic
            
        Returns:
            Dictionary with coverage analysis:
            {
                "topics_identified": 5,
                "topics_covered": 4,
                "coverage_percentage": 80.0,
                "topic_distribution": {
                    "Topic 1": 5,
                    "Topic 2": 3
                },
                "missing_topics": ["Topic 5"],
                "question_topic_mapping": {
                    "question_id": "Topic 1"
                }
            }
        """
        if not topics:
            return {
                "topics_identified": 0,
                "topics_covered": 0,
                "coverage_percentage": 0.0,
                "topic_distribution": {},
                "missing_topics": [],
                "question_topic_mapping": {}
            }
        
        if not qa_pairs:
            return {
                "topics_identified": len(topics),
                "topics_covered": 0,
                "coverage_percentage": 0.0,
                "topic_distribution": {topic: 0 for topic in topics},
                "missing_topics": topics,
                "question_topic_mapping": {}
            }
        
        # Generate embeddings for topics
        print("  [*] Generating embeddings for topics...")
        topic_embeddings = self.embedding_generator.generate_embeddings_batch(topics)
        
        # Generate embeddings for questions
        print("  [*] Generating embeddings for questions...")
        questions = [
            qa.get("question", qa.get("instruction", ""))
            for qa in qa_pairs
        ]
        question_embeddings = self.embedding_generator.generate_embeddings_batch(questions)
        
        # Map questions to topics using similarity with smart distribution
        print("  [*] Mapping questions to topics (maximizing coverage)...")
        question_topic_mapping = {}
        topic_distribution = {topic: 0 for topic in topics}
        unmapped_questions = 0
        
        # Calculate all similarities upfront
        all_similarities = cosine_similarity(question_embeddings, topic_embeddings)
        
        # Smart mapping: Try to distribute questions across different topics
        # Strategy: For each question, prefer topics that haven't been used yet
        # or have fewer questions, while still maintaining good similarity
        
        for i, qa in enumerate(qa_pairs):
            question_emb = question_embeddings[i]
            similarities = all_similarities[i]
            
            # Get similarity scores for all topics
            topic_scores = list(enumerate(similarities))
            
            # Sort by similarity (descending)
            topic_scores.sort(key=lambda x: x[1], reverse=True)
            
            # Find best topic that maximizes coverage
            best_idx = None
            best_score = -1
            
            if maximize_coverage:
                # Aggressive distribution: Prefer topics with fewer questions
                for topic_idx, similarity in topic_scores:
                    topic = topics[topic_idx]
                    current_count = topic_distribution[topic]
                    
                    # Strong bonus for unused topics (0 questions)
                    if current_count == 0:
                        # Give unused topics a big boost if similarity is reasonable
                        if similarity >= 0.25:  # Lower threshold for unused topics
                            bonus = 0.3  # Strong bonus for unused topics
                            score = similarity + bonus
                            if score > best_score:
                                best_score = score
                                best_idx = topic_idx
                    else:
                        # For used topics, use similarity with small penalty
                        penalty = 0.1 * current_count  # Penalty increases with usage
                        score = similarity - penalty
                        # Only consider if similarity is good and score is better
                        if similarity >= 0.3 and (best_idx is None or score > best_score):
                            best_score = score
                            best_idx = topic_idx
                
                # If no unused topic found with reasonable similarity, use best available
                if best_idx is None:
                    # Try to find any topic with similarity >= 0.25
                    for topic_idx, similarity in topic_scores:
                        if similarity >= 0.25:
                            best_idx = topic_idx
                            break
                    
                    # Last resort: use best similarity topic
                    if best_idx is None:
                        best_idx = topic_scores[0][0]
            else:
                # Original strategy: Just use best similarity
                best_idx = topic_scores[0][0]
            
            best_similarity = similarities[best_idx]
            matched_topic = topics[best_idx]
            question_topic_mapping[qa.get("id", i + 1)] = matched_topic
            topic_distribution[matched_topic] += 1
            
            # Track if similarity was below threshold (for reporting)
            if best_similarity < similarity_threshold:
                unmapped_questions += 1
        
        # Calculate coverage statistics
        topics_covered = sum(1 for count in topic_distribution.values() if count > 0)
        topics_identified = len(topics)
        coverage_percentage = (topics_covered / topics_identified * 100) if topics_identified > 0 else 0.0
        
        # Identify missing topics (topics with 0 questions)
        missing_topics = [
            topic for topic, count in topic_distribution.items()
            if count == 0
        ]
        
        # Calculate average questions per topic
        total_questions = len(qa_pairs)
        avg_questions_per_topic = total_questions / topics_identified if topics_identified > 0 else 0
        
        return {
            "topics_identified": topics_identified,
            "topics_covered": topics_covered,
            "coverage_percentage": round(coverage_percentage, 2),
            "topic_distribution": topic_distribution,
            "missing_topics": missing_topics,
            "question_topic_mapping": question_topic_mapping,
            "total_questions": total_questions,
            "avg_questions_per_topic": round(avg_questions_per_topic, 2),
            "unmapped_questions": unmapped_questions
        }
    
    def get_questions_for_topic(
        self,
        topic: str,
        qa_pairs: List[Dict],
        coverage_result: Dict
    ) -> List[Dict]:
        """
        Get all questions that map to a specific topic.
        
        Args:
            topic: Topic string
            qa_pairs: List of QA pair dictionaries
            coverage_result: Result from analyze_coverage
            
        Returns:
            List of QA pairs for the topic
        """
        question_topic_mapping = coverage_result.get("question_topic_mapping", {})
        
        question_ids = [
            qid for qid, mapped_topic in question_topic_mapping.items()
            if mapped_topic == topic
        ]
        
        # Get QA pairs for these IDs
        questions = [
            qa for qa in qa_pairs
            if qa.get("id") in question_ids
        ]
        
        return questions
