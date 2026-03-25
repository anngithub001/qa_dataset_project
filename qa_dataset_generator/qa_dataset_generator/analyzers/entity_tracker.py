"""
Entity Tracker - Tracks entities across entire document.
"""

import spacy
from typing import List, Dict, Set, Optional
from collections import defaultdict
import re


class EntityTracker:
    """Track entities (people, places, concepts) across entire document."""
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """
        Initialize Entity Tracker.
        
        Args:
            model_name: spaCy model name for NER
        """
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            print(f"[!] spaCy model '{model_name}' not found. Installing...")
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)
    
    def extract_entities(self, text: str) -> List[Dict]:
        """
        Extract named entities from text.
        
        Args:
            text: Input text
            
        Returns:
            List of entities with their labels and text
        """
        doc = self.nlp(text)
        entities = []
        
        for ent in doc.ents:
            entities.append({
                "text": ent.text,
                "label": ent.label_,
                "start": ent.start_char,
                "end": ent.end_char
            })
        
        return entities
    
    def track_entities_across_contexts(self, contexts: List[Dict]) -> Dict:
        """
        Track entities across all contexts in the document.
        
        Args:
            contexts: List of context dictionaries with 'context' and 'id' keys
            
        Returns:
            Dictionary with entity tracking information:
            {
                "entity_database": {
                    "entity_text": {
                        "type": "PERSON",
                        "mentions": [
                            {"context_id": 1, "context": "...", "position": 0}
                        ],
                        "count": 3
                    }
                },
                "entity_clusters": {
                    "PERSON": ["Solomon", "Ezekiel", "Daniel"],
                    "ORG": ["Company A", "Company B"]
                },
                "context_entities": {
                    "context_id": ["entity1", "entity2"]
                }
            }
        """
        entity_database = defaultdict(lambda: {
            "type": None,
            "mentions": [],
            "count": 0
        })
        
        context_entities = defaultdict(list)
        
        # Extract entities from each context
        for ctx in contexts:
            context_id = ctx.get("id", len(context_entities))
            context_text = ctx.get("context", "")
            
            entities = self.extract_entities(context_text)
            
            for entity in entities:
                entity_text = entity["text"]
                entity_type = entity["label"]
                
                # Normalize entity text (case-insensitive)
                entity_key = entity_text.lower()
                
                # Update entity database
                if entity_database[entity_key]["type"] is None:
                    entity_database[entity_key]["type"] = entity_type
                
                entity_database[entity_key]["mentions"].append({
                    "context_id": context_id,
                    "context": context_text,
                    "position": entity["start"]
                })
                entity_database[entity_key]["count"] += 1
                
                # Track entities per context
                if entity_text not in context_entities[context_id]:
                    context_entities[context_id].append(entity_text)
        
        # Build entity clusters (group by type)
        entity_clusters = defaultdict(list)
        for entity_key, entity_data in entity_database.items():
            entity_type = entity_data["type"]
            # Use original case from first mention
            original_text = entity_data["mentions"][0]["context"][
                entity_data["mentions"][0]["position"]:
                entity_data["mentions"][0]["position"] + len(entity_key)
            ]
            entity_clusters[entity_type].append(original_text)
        
        # Remove duplicates from clusters
        for entity_type in entity_clusters:
            entity_clusters[entity_type] = list(set(entity_clusters[entity_type]))
        
        return {
            "entity_database": dict(entity_database),
            "entity_clusters": dict(entity_clusters),
            "context_entities": dict(context_entities)
        }
    
    def get_entity_cluster(self, entity_type: str, entity_tracking: Dict) -> List[str]:
        """
        Get all entities of a specific type.
        
        Args:
            entity_type: Entity type (PERSON, ORG, GPE, etc.)
            entity_tracking: Result from track_entities_across_contexts
            
        Returns:
            List of entity texts
        """
        return entity_tracking.get("entity_clusters", {}).get(entity_type, [])
    
    def get_entities_for_context(self, context_id: int, entity_tracking: Dict) -> List[str]:
        """
        Get all entities mentioned in a specific context.
        
        Args:
            context_id: Context ID
            entity_tracking: Result from track_entities_across_contexts
            
        Returns:
            List of entity texts
        """
        return entity_tracking.get("context_entities", {}).get(context_id, [])
