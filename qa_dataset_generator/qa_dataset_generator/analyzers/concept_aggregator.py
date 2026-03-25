"""
Concept Aggregator - Groups similar concepts and identifies patterns.
"""

from typing import List, Dict, Set
from collections import defaultdict
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


class ConceptAggregator:
    """Group similar concepts and identify patterns across document."""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize Concept Aggregator.
        
        Args:
            model_name: Sentence transformer model name
        """
        self.model = SentenceTransformer(model_name)
    
    def aggregate_concepts(
        self, 
        entity_tracking: Dict, 
        contexts: List[Dict],
        similarity_threshold: float = 0.75
    ) -> Dict:
        """
        Aggregate similar concepts and identify patterns.
        
        Args:
            entity_tracking: Result from EntityTracker.track_entities_across_contexts
            contexts: List of context dictionaries
            similarity_threshold: Similarity threshold for grouping concepts
            
        Returns:
            Dictionary with concept aggregation:
            {
                "concept_clusters": {
                    "cluster_id": {
                        "concepts": ["concept1", "concept2"],
                        "type": "entity_type",
                        "contexts": [1, 2, 3]
                    }
                },
                "patterns": {
                    "lists": [
                        {"entities": ["Solomon", "Ezekiel", "Daniel"], "type": "PERSON"}
                    ],
                    "sequences": [],
                    "hierarchies": []
                },
                "important_topics": ["topic1", "topic2"]
            }
        """
        concept_clusters = {}
        cluster_id = 0
        
        entity_clusters = entity_tracking.get("entity_clusters", {})
        entity_database = entity_tracking.get("entity_database", {})
        
        # Group entities by type and similarity
        for entity_type, entities in entity_clusters.items():
            if len(entities) < 2:
                continue
            
            # Create embeddings for entities
            entity_embeddings = self.model.encode(entities, show_progress_bar=False)
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(entity_embeddings)
            
            # Group similar entities
            processed = set()
            for i, entity1 in enumerate(entities):
                if entity1 in processed:
                    continue
                
                cluster = {
                    "concepts": [entity1],
                    "type": entity_type,
                    "contexts": []
                }
                
                # Find similar entities
                for j, entity2 in enumerate(entities):
                    if i != j and entity2 not in processed:
                        if similarity_matrix[i][j] >= similarity_threshold:
                            cluster["concepts"].append(entity2)
                            processed.add(entity2)
                
                # Get contexts for entities in cluster
                for concept in cluster["concepts"]:
                    concept_key = concept.lower()
                    if concept_key in entity_database:
                        mentions = entity_database[concept_key].get("mentions", [])
                        context_ids = [m["context_id"] for m in mentions]
                        cluster["contexts"].extend(context_ids)
                
                cluster["contexts"] = list(set(cluster["contexts"]))
                
                if len(cluster["concepts"]) > 1:
                    concept_clusters[cluster_id] = cluster
                    cluster_id += 1
                
                processed.add(entity1)
        
        # Identify patterns
        patterns = self._identify_patterns(entity_clusters, entity_database)
        
        # Identify important topics
        important_topics = self._identify_important_topics(contexts)
        
        return {
            "concept_clusters": concept_clusters,
            "patterns": patterns,
            "important_topics": important_topics
        }
    
    def _identify_patterns(self, entity_clusters: Dict, entity_database: Dict) -> Dict:
        """Identify patterns like lists, sequences, hierarchies."""
        patterns = {
            "lists": [],
            "sequences": [],
            "hierarchies": []
        }
        
        # Identify list patterns (entities of same type mentioned together)
        for entity_type, entities in entity_clusters.items():
            if len(entities) >= 2:
                # Check if entities appear in similar contexts
                entity_contexts = defaultdict(set)
                for entity in entities:
                    entity_key = entity.lower()
                    if entity_key in entity_database:
                        mentions = entity_database[entity_key].get("mentions", [])
                        for mention in mentions:
                            entity_contexts[entity].add(mention["context_id"])
                
                # If entities share contexts, it's a list pattern
                if len(entity_contexts) >= 2:
                    shared_contexts = set.intersection(*entity_contexts.values())
                    if shared_contexts:
                        patterns["lists"].append({
                            "entities": entities,
                            "type": entity_type,
                            "shared_contexts": list(shared_contexts)
                        })
        
        return patterns
    
    def _identify_important_topics(self, contexts: List[Dict]) -> List[str]:
        """Identify important topics based on frequency and context length."""
        # Simple approach: topics mentioned in multiple contexts
        topic_counts = defaultdict(int)
        
        for ctx in contexts:
            text = ctx.get("context", "").lower()
            # Extract potential topics (simplified - can be enhanced)
            words = text.split()
            for word in words:
                if len(word) > 4:  # Filter short words
                    topic_counts[word] += 1
        
        # Get topics mentioned in at least 2 contexts
        important_topics = [
            topic for topic, count in topic_counts.items() 
            if count >= 2
        ]
        
        return sorted(important_topics, key=lambda x: topic_counts[x], reverse=True)[:10]
