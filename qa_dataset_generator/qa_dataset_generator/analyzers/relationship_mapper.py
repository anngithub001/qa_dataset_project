"""
Relationship Mapper - Maps relationships between contexts.
"""

from typing import List, Dict, Set, Tuple
from collections import defaultdict
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re


class RelationshipMapper:
    """Map semantic relationships between contexts."""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize Relationship Mapper.
        
        Args:
            model_name: Sentence transformer model name
        """
        self.model = SentenceTransformer(model_name)
    
    def map_relationships(self, contexts: List[Dict], similarity_threshold: float = 0.7) -> Dict:
        """
        Map relationships between contexts.
        
        Args:
            contexts: List of context dictionaries
            similarity_threshold: Minimum similarity to consider contexts related
            
        Returns:
            Dictionary with relationship information:
            {
                "context_relationships": {
                    "context_id": [
                        {"related_context_id": 2, "similarity": 0.85, "type": "semantic"}
                    ]
                },
                "transitive_chains": [
                    {"chain": [1, 2, 3], "type": "inferential"}
                ],
                "related_groups": [
                    [1, 2, 3]  # Group of related contexts
                ]
            }
        """
        if not contexts:
            return {
                "context_relationships": {},
                "transitive_chains": [],
                "related_groups": []
            }
        
        # Generate embeddings for all contexts
        context_texts = [ctx.get("context", "") for ctx in contexts]
        context_embeddings = self.model.encode(context_texts, show_progress_bar=False)
        
        # Calculate similarity matrix
        similarity_matrix = cosine_similarity(context_embeddings)
        
        context_relationships = defaultdict(list)
        related_groups = []
        processed_contexts = set()
        
        # Find related contexts
        for i, ctx1 in enumerate(contexts):
            context_id_1 = ctx1.get("id", i)
            relationships = []
            
            for j, ctx2 in enumerate(contexts):
                if i == j:
                    continue
                
                context_id_2 = ctx2.get("id", j)
                similarity = similarity_matrix[i][j]
                
                if similarity >= similarity_threshold:
                    relationships.append({
                        "related_context_id": context_id_2,
                        "similarity": float(similarity),
                        "type": "semantic"
                    })
            
            if relationships:
                context_relationships[context_id_1] = relationships
                
                # Build related groups
                related_ids = [context_id_1] + [r["related_context_id"] for r in relationships]
                group_key = tuple(sorted(related_ids))
                
                if group_key not in processed_contexts:
                    related_groups.append(list(group_key))
                    processed_contexts.add(group_key)
        
        # Find transitive chains (contexts that form a logical sequence)
        transitive_chains = self._find_transitive_chains(
            contexts, 
            context_relationships, 
            similarity_matrix
        )
        
        return {
            "context_relationships": dict(context_relationships),
            "transitive_chains": transitive_chains,
            "related_groups": related_groups
        }
    
    def _find_transitive_chains(
        self, 
        contexts: List[Dict], 
        relationships: Dict, 
        similarity_matrix: np.ndarray
    ) -> List[Dict]:
        """
        Find transitive relationship chains.
        
        Example: Context 1: "x is y", Context 2: "y is z" → Chain: [1, 2]
        """
        chains = []
        
        # Look for patterns like "x is y" and "y is z"
        for i, ctx1 in enumerate(contexts):
            text1 = ctx1.get("context", "").lower()
            
            # Check for "x is y" pattern
            is_pattern = re.search(r'(\w+)\s+is\s+(\w+)', text1)
            if is_pattern:
                x, y = is_pattern.groups()
                
                # Look for contexts with "y is z" pattern
                for j, ctx2 in enumerate(contexts):
                    if i == j:
                        continue
                    
                    text2 = ctx2.get("context", "").lower()
                    is_pattern2 = re.search(r'(\w+)\s+is\s+(\w+)', text2)
                    
                    if is_pattern2:
                        y2, z = is_pattern2.groups()
                        
                        # Check if y from first context matches y from second
                        if y == y2 or similarity_matrix[i][j] > 0.7:
                            chains.append({
                                "chain": [ctx1.get("id", i), ctx2.get("id", j)],
                                "type": "inferential",
                                "relationship": f"{x} → {y} → {z}"
                            })
        
        return chains
    
    def get_related_contexts(self, context_id: int, relationship_map: Dict) -> List[int]:
        """
        Get all contexts related to a given context.
        
        Args:
            context_id: Context ID
            relationship_map: Result from map_relationships
            
        Returns:
            List of related context IDs
        """
        relationships = relationship_map.get("context_relationships", {}).get(context_id, [])
        return [r["related_context_id"] for r in relationships]
