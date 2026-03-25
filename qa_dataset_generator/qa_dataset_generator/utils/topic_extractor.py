"""
Topic Extractor - Extracts major topics from documents.
Uses multiple methods: headings, TF-IDF, entity clusters, concept clusters.
"""

import os
import re
from typing import List, Dict, Set, Optional
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from unstructured.partition.auto import partition


class TopicExtractor:
    """Extract major topics from documents using multiple methods."""
    
    def __init__(self, max_topics: int = 15, min_topic_length: int = 3):
        """
        Initialize Topic Extractor.
        
        Args:
            max_topics: Maximum number of topics to extract (reduced for quality)
            min_topic_length: Minimum length of topic phrase (in words)
        """
        self.max_topics = max_topics
        self.min_topic_length = min_topic_length
    
    def extract_from_documents(
        self,
        pdf_paths: List[str],
        contexts: List[Dict],
        entity_tracking: Optional[Dict] = None,
        concept_aggregation: Optional[Dict] = None
    ) -> List[str]:
        """
        Extract topics from documents using multiple methods.
        
        Args:
            pdf_paths: List of PDF file paths
            contexts: List of context dictionaries
            entity_tracking: Optional entity tracking result
            concept_aggregation: Optional concept aggregation result
            
        Returns:
            List of topic strings
        """
        all_topics = set()
        
        # Method 1: Extract headings from documents
        print("  [*] Extracting topics from document headings...")
        headings_from_pdf = self._extract_headings(pdf_paths)
        all_topics.update(headings_from_pdf)
        print(f"  [✓] Found {len(headings_from_pdf)} topics from PDF structure")
        if headings_from_pdf:
            print(f"      Sample PDF headings: {headings_from_pdf[:3]}")
        
        # Method 1B: Extract headings from contexts (some contexts ARE headings)
        print("  [*] Extracting headings from document contexts...")
        headings_from_contexts = self._extract_headings_from_contexts(contexts)
        all_topics.update(headings_from_contexts)
        print(f"  [✓] Found {len(headings_from_contexts)} topics from contexts")
        if headings_from_contexts:
            print(f"      Sample context headings: {headings_from_contexts[:3]}")
        
        # Method 2: Extract key phrases using TF-IDF
        print("  [*] Extracting topics using TF-IDF key phrases...")
        key_phrases = self._extract_key_phrases(contexts)
        all_topics.update(key_phrases)
        print(f"  [✓] Found {len(key_phrases)} topics from key phrases")
        if key_phrases:
            print(f"      Sample key phrases: {key_phrases[:3]}")
        
        # Method 3: Use entity clusters (if available)
        if entity_tracking:
            print("  [*] Extracting topics from entity clusters...")
            entity_topics = self._extract_from_entities(entity_tracking)
            all_topics.update(entity_topics)
            print(f"  [✓] Found {len(entity_topics)} topics from entities")
            if entity_topics:
                print(f"      Sample entities: {entity_topics[:3]}")
        
        # Method 4: Use concept clusters (if available)
        if concept_aggregation:
            print("  [*] Extracting topics from concept clusters...")
            concept_topics = self._extract_from_concepts(concept_aggregation)
            all_topics.update(concept_topics)
            print(f"  [✓] Found {len(concept_topics)} topics from concepts")
            if concept_topics:
                print(f"      Sample concepts: {concept_topics[:3]}")
        
        # Clean and filter topics
        print(f"\n  [*] Cleaning and filtering {len(all_topics)} raw topics...")
        cleaned_topics = self._clean_topics(list(all_topics))
        print(f"  [✓] After cleaning: {len(cleaned_topics)} topics remain")
        
        # Combine all headings for prioritization
        all_headings = list(set(headings_from_pdf + headings_from_contexts))
        
        # Limit to max_topics (prioritize headings, then key phrases)
        print(f"  [*] Prioritizing topics (max: {self.max_topics})...")
        print(f"      Priority order: 1) Headings (PDF + Contexts), 2) TF-IDF key phrases, 3) Entities, 4) Concepts")
        final_topics = self._prioritize_topics(cleaned_topics, all_headings, key_phrases)
        print(f"  [✓] Selected {len(final_topics)} prioritized topics")
        
        # Verify topics exist in document content (to avoid false positives)
        document_text = " ".join([ctx.get("context", "") for ctx in contexts]).lower()
        
        # Final validation: remove topics that are clearly not meaningful
        print(f"  [*] Validating topics against document content...")
        validated_topics = []
        rejected_count = 0
        for topic in final_topics:
            # Skip if it's a fragment pattern
            topic_lower = topic.lower()
            
            # Skip incomplete phrases
            if any(pattern in topic_lower for pattern in [
                'input bits', 'lock up', 'introduces for', 'distribution (',
                'puzzle (', 'design goals', 'o blake', 'common types',
                'key features', 'use cases', 'algorithm design', 'thoroughly',
                'specific)', 'attacks.', 'collision rate'
            ]):
                continue
            
            # Skip if it's just a number or label without content
            if re.match(r'^\d+\.?\s*$', topic.strip()):
                continue
            
            # Skip incomplete numbered headings (e.g., "1. High Performance:", "1. High Speed and Efficiency:")
            # These are section labels, not actual topics
            if re.match(r'^\d+\.?\s*[A-Z]', topic):
                # If it ends with colon, it's likely a section label, not a topic
                if topic.endswith(':'):
                    continue
                # If it has <= 3 words total, it's too short to be meaningful
                words = topic.split()
                if len(words) <= 3:
                    continue
            
            # Must have at least 2 meaningful words
            words = [w for w in topic.split() if len(w) > 2]
            if len(words) < 2:
                continue
            
            # Verify topic exists in document content (to avoid false positives from extraction errors)
            # Check if at least 2 key words from the topic appear in the document
            topic_words_lower = [w.lower().strip('.,:;!?') for w in topic.split() if len(w) > 3]
            if len(topic_words_lower) >= 2:
                # Check if at least 2 words from topic appear in document
                words_found = sum(1 for word in topic_words_lower if word in document_text)
                if words_found < 2:
                    # Topic doesn't appear in document, skip it
                    rejected_count += 1
                    continue
            
            validated_topics.append(topic)
        
        if rejected_count > 0:
            print(f"  [ℹ] Rejected {rejected_count} topics (not found in document content)")
        
        final_list = validated_topics[:self.max_topics]
        print(f"\n  [✓] Final topic list ({len(final_list)} topics):")
        for i, topic in enumerate(final_list, 1):
            print(f"      {i}. {topic}")
        
        return final_list
    
    def _extract_headings(self, pdf_paths: List[str]) -> List[str]:
        """
        Extract headings/titles from documents using unstructured library.
        
        Args:
            pdf_paths: List of PDF file paths
            
        Returns:
            List of heading strings
        """
        headings = []
        
        for pdf_path in pdf_paths:
            if not os.path.exists(pdf_path):
                continue
            
            try:
                # Use unstructured to get elements with types
                elements = partition(filename=pdf_path)
                
                for el in elements:
                    # Check if element is a title or heading
                    element_type = str(type(el).__name__).lower()
                    if 'title' in element_type or 'heading' in element_type:
                        text = el.text.strip() if hasattr(el, 'text') else str(el).strip()
                        # Stricter validation: must be meaningful heading
                        if text and 10 <= len(text) <= 150:  # Reasonable length
                            words = text.split()
                            # Must have at least 3 words and be a complete phrase
                            if 3 <= len(words) <= 12:
                                # Filter out numbered section labels (e.g., "1. High Performance:", "1. High Speed and Efficiency:")
                                # These are document structure markers, not actual topics
                                if re.match(r'^\d+\.?\s*[A-Z]', text):
                                    # If it ends with colon, it's a section label, not a topic
                                    if text.endswith(':'):
                                        continue
                                # Remove if it's clearly a fragment (but allow colons for complete headings)
                                if text.endswith(('.', ';', ',')) and len(words) < 4:
                                    continue
                                headings.append(text)
                    
                    # Also check for text that looks like headings (short, capitalized)
                    if hasattr(el, 'text'):
                        text = el.text.strip()
                        # Heuristic: short lines that are mostly capitalized or start with numbers
                        if text and 10 < len(text) < 100:  # Increased min length
                            # Check if it looks like a heading
                            words = text.split()
                            if 3 <= len(words) <= 10:  # Must have 3-10 words
                                # Filter out numbered section labels (e.g., "1. High Speed and Efficiency:")
                                if re.match(r'^\d+\.?\s*[A-Z]', text):
                                    # If it ends with colon, it's a section label, not a topic
                                    if text.endswith(':'):
                                        continue
                                # Check capitalization pattern
                                if text[0].isupper() or text[0].isdigit():
                                    # Filter out fragments (ending with incomplete punctuation)
                                    if not text.endswith(('.', ':', ';', ',')) or text.endswith(':'):
                                        # Must be a complete phrase (not a sentence fragment)
                                        if not text.endswith('.'):
                                            headings.append(text)
            
            except Exception as e:
                # If unstructured fails, try simple text extraction
                print(f"  [!] Could not extract headings from {os.path.basename(pdf_path)}: {e}")
                continue
        
        # Remove duplicates and clean
        unique_headings = []
        seen = set()
        for heading in headings:
            heading_lower = heading.lower().strip()
            if heading_lower not in seen and len(heading_lower) > 3:
                unique_headings.append(heading)
                seen.add(heading_lower)
        
        return unique_headings
    
    def _extract_headings_from_contexts(self, contexts: List[Dict]) -> List[str]:
        """
        Extract headings from contexts - some contexts are actually headings.
        Uses pattern matching to identify heading-like text.
        
        Args:
            contexts: List of context dictionaries
            
        Returns:
            List of heading strings found in contexts
        """
        headings = []
        
        for ctx in contexts:
            text = ctx.get("context", "").strip()
            if not text:
                continue
            
            # Check if context looks like a heading
            # Headings are typically:
            # - Short (10-150 chars)
            # - 2-12 words
            # - Start with capital letter
            # - Don't end with period (usually)
            # - Often Title Case or ALL CAPS
            
            words = text.split()
            word_count = len(words)
            char_count = len(text)
            
            # Basic length checks
            if char_count < 10 or char_count > 150:
                continue
            
            if word_count < 2 or word_count > 12:
                continue
            
            # Must start with capital letter
            if not text[0].isupper():
                continue
            
            # Check for heading patterns
            is_heading = False
            
            # Pattern 1: Title Case (most words capitalized) - common for headings
            title_case_words = sum(1 for w in words if w and w[0].isupper())
            if title_case_words >= word_count * 0.6:  # At least 60% of words capitalized
                is_heading = True
            
            # Pattern 2: Question format (e.g., "What Is Blockchain Anonymity?")
            if text.endswith('?') and word_count >= 3:
                is_heading = True
            
            # Pattern 3: Short phrase without period (not a sentence)
            if not text.endswith('.') and word_count <= 8:
                # Check if it's not a complete sentence (no lowercase words in middle)
                has_lowercase_middle = any(i > 0 and w and w[0].islower() for i, w in enumerate(words))
                if not has_lowercase_middle:
                    is_heading = True
            
            # Pattern 4: Ends with colon (section heading)
            if text.endswith(':') and word_count >= 2:
                # But reject numbered labels like "1. High Speed:"
                if not re.match(r'^\d+\.?\s*[A-Z]', text):
                    is_heading = True
            
            # Pattern 5: All caps (common for section headings)
            if text.isupper() and word_count >= 2 and char_count <= 100:
                is_heading = True
            
            # Reject if it's clearly a sentence
            if is_heading:
                # Reject if it contains common sentence patterns
                sentence_indicators = [
                    ' is ', ' are ', ' was ', ' were ', ' has ', ' have ', ' had ',
                    ' can ', ' could ', ' will ', ' would ', ' should ', ' must ',
                    ' the ', ' a ', ' an ', ' this ', ' that ', ' these ', ' those '
                ]
                text_lower = text.lower()
                if any(indicator in text_lower for indicator in sentence_indicators):
                    # Might still be a heading if it's very short
                    if word_count > 6:
                        is_heading = False
                
                # Reject if it's a numbered list item (but keep if it's a main heading)
                if re.match(r'^\d+\.?\s+[A-Z]', text) and text.endswith(':'):
                    # Only reject if it's clearly a sub-item (short, numbered)
                    if word_count <= 4:
                        is_heading = False
            
            if is_heading:
                headings.append(text)
        
        # Remove duplicates
        unique_headings = []
        seen = set()
        for heading in headings:
            heading_lower = heading.lower().strip()
            if heading_lower not in seen and len(heading_lower) > 3:
                unique_headings.append(heading)
                seen.add(heading_lower)
        
        return unique_headings
    
    def _extract_key_phrases(self, contexts: List[Dict], top_k: int = 15) -> List[str]:
        """
        Extract key phrases using TF-IDF.
        
        Args:
            contexts: List of context dictionaries
            top_k: Number of top key phrases to extract
            
        Returns:
            List of key phrase strings
        """
        if not contexts:
            return []
        
        # Combine all context texts
        texts = [ctx.get("context", "") for ctx in contexts if ctx.get("context")]
        
        if not texts:
            return []
        
        try:
            # Use TF-IDF to find important phrases
            # Extract n-grams (1-3 words) for better topic extraction
            vectorizer = TfidfVectorizer(
                ngram_range=(1, 3),
                max_features=100,
                stop_words='english',
                min_df=2,  # Must appear in at least 2 contexts
                max_df=0.8  # Must not appear in more than 80% of contexts
            )
            
            # Fit and transform
            tfidf_matrix = vectorizer.fit_transform(texts)
            
            # Get feature names (phrases)
            feature_names = vectorizer.get_feature_names_out()
            
            # Calculate average TF-IDF scores across all documents
            scores = tfidf_matrix.mean(axis=0).A1
            
            # Get top phrases
            top_indices = scores.argsort()[-top_k:][::-1]
            key_phrases = [feature_names[i] for i in top_indices]
            
            # Filter by length (remove very short or very long phrases)
            filtered_phrases = [
                phrase for phrase in key_phrases
                if self.min_topic_length <= len(phrase.split()) <= 8
                and len(phrase) > 5
            ]
            
            return filtered_phrases[:top_k]
        
        except Exception as e:
            print(f"  [!] Error in TF-IDF extraction: {e}")
            # Fallback: simple word frequency
            return self._extract_simple_keywords(texts, top_k)
    
    def _extract_simple_keywords(self, texts: List[str], top_k: int) -> List[str]:
        """Fallback: Extract keywords using simple frequency."""
        # Combine all text
        all_text = " ".join(texts)
        
        # Extract words (3+ characters, alphabetic)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', all_text.lower())
        
        # Count frequency
        word_freq = Counter(words)
        
        # Get top words (excluding common stop words)
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'boy', 'did', 'its', 'let', 'put', 'say', 'she', 'too', 'use'}
        
        top_words = [
            word for word, count in word_freq.most_common(top_k * 2)
            if word not in stop_words
        ][:top_k]
        
        return top_words
    
    def _extract_from_entities(self, entity_tracking: Dict) -> List[str]:
        """
        Extract topics from entity clusters.
        
        Args:
            entity_tracking: Entity tracking result
            
        Returns:
            List of topic strings from entities
        """
        topics = []
        
        entity_clusters = entity_tracking.get("entity_clusters", {})
        
        # Use important entity types as topics
        important_types = ["ORG", "PERSON", "GPE", "PRODUCT", "EVENT", "WORK_OF_ART"]
        
        for entity_type in important_types:
            entities = entity_clusters.get(entity_type, [])
            # Take top entities (most mentioned)
            if entities:
                # Get entity counts from database
                entity_database = entity_tracking.get("entity_database", {})
                entity_counts = [
                    (entity, entity_database.get(entity.lower(), {}).get("count", 0))
                    for entity in entities
                ]
                # Sort by count and take top 3 per type
                entity_counts.sort(key=lambda x: x[1], reverse=True)
                top_entities = [entity for entity, count in entity_counts[:3]]
                topics.extend(top_entities)
        
        return topics
    
    def _extract_from_concepts(self, concept_aggregation: Dict) -> List[str]:
        """
        Extract topics from concept clusters.
        
        Args:
            concept_aggregation: Concept aggregation result
            
        Returns:
            List of topic strings from concepts
        """
        topics = []
        
        concept_clusters = concept_aggregation.get("concept_clusters", {})
        
        # Handle both dict and list formats
        if isinstance(concept_clusters, dict):
            # concept_clusters is a dict: {cluster_id: {concepts: [...], type: ...}}
            clusters_list = list(concept_clusters.values())[:10]  # Top 10 clusters
            for cluster in clusters_list:
                if isinstance(cluster, dict):
                    # Extract concepts from cluster
                    concepts = cluster.get("concepts", [])
                    if concepts:
                        # Use first concept as topic, or join multiple concepts
                        if len(concepts) == 1:
                            topics.append(concepts[0])
                        else:
                            # Use the entity type as topic if multiple concepts
                            entity_type = cluster.get("type", "")
                            if entity_type:
                                topics.append(f"{entity_type} Entities")
                            # Also add individual concepts
                            topics.extend(concepts[:3])  # Max 3 concepts per cluster
        elif isinstance(concept_clusters, list):
            # concept_clusters is a list
            for cluster in concept_clusters[:10]:  # Top 10 clusters
                if isinstance(cluster, dict):
                    concept_name = cluster.get("concept", cluster.get("name", ""))
                    if concept_name:
                        topics.append(concept_name)
                elif isinstance(cluster, str):
                    topics.append(cluster)
        
        # Also check for important_topics
        important_topics = concept_aggregation.get("important_topics", [])
        if important_topics:
            topics.extend(important_topics[:5])  # Top 5 important topics
        
        return topics
    
    def _clean_topics(self, topics: List[str]) -> List[str]:
        """
        Clean and normalize topics.
        
        Args:
            topics: List of raw topic strings
            
        Returns:
            List of cleaned topic strings
        """
        cleaned = []
        seen = set()
        
        # Common stop phrases that indicate fragments
        fragment_indicators = [
            'input bits', 'lock up', 'introduces for', 'distribution (',
            'puzzle (', 'design goals', 'o blake', 'common types',
            'key features', 'use cases', 'algorithm design'
        ]
        
        for topic in topics:
            if not topic:
                continue
            
            # Strip whitespace
            topic = topic.strip()
            
            # Remove very short or very long topics
            if len(topic) < 5 or len(topic) > 150:  # Stricter length
                continue
            
            # Remove topics that are sentence fragments
            # (ending with incomplete punctuation or are incomplete sentences)
            if topic.endswith(('.', ';', ',')) and not topic.endswith(':'):
                # If it ends with period/semicolon/comma, it's likely a fragment
                # Unless it's a complete sentence (has proper structure)
                words = topic.split()
                if len(words) < 4:  # Too short to be a complete sentence
                    continue
            
            # Remove topics that look like fragments (incomplete phrases)
            topic_lower = topic.lower()
            if any(indicator in topic_lower for indicator in fragment_indicators):
                continue
            
            # Remove topics that are just numbers, special chars, or single words
            if re.match(r'^[\d\s\W]+$', topic) or len(topic.split()) < 2:
                continue
            
            # Remove topics that are too generic or common
            generic_words = ['applications', 'features', 'types', 'design', 'use', 'key']
            if topic_lower in generic_words or (len(topic.split()) == 1 and topic_lower in generic_words):
                continue
            
            # Remove topics that start with numbers - these are section labels, not actual topics
            # Examples: "1. High Performance:", "1. High Speed and Efficiency:", "4. Algorithm Design:"
            if re.match(r'^\d+\.?\s*[A-Z]', topic):
                # If it ends with colon, it's definitely a section label, not a topic
                if topic.endswith(':'):
                    continue
                # If it's a numbered heading with <= 3 words total, it's too short
                words = topic.split()
                if len(words) <= 3:
                    continue
            
            # Normalize (lowercase for comparison)
            topic_lower = topic.lower()
            
            # Skip if already seen
            if topic_lower in seen:
                continue
            
            # Additional validation: topic should have meaningful content
            # Remove if it's just punctuation or very short
            meaningful_chars = sum(1 for c in topic if c.isalnum())
            if meaningful_chars < 5:  # Must have at least 5 alphanumeric characters
                continue
            
            cleaned.append(topic)
            seen.add(topic_lower)
        
        return cleaned
    
    def _prioritize_topics(
        self,
        all_topics: List[str],
        headings: List[str],
        key_phrases: List[str]
    ) -> List[str]:
        """
        Prioritize topics: headings first, then key phrases, then others.
        Also filters out low-quality topics.
        
        Args:
            all_topics: All extracted topics
            headings: Topics from headings
            key_phrases: Topics from key phrases
            
        Returns:
            Prioritized list of topics
        """
        # Create sets for fast lookup
        headings_set = {h.lower() for h in headings}
        key_phrases_set = {kp.lower() for kp in key_phrases}
        
        prioritized = []
        others = []
        
        for topic in all_topics:
            topic_lower = topic.lower()
            
            # Additional quality check: skip topics that are clearly fragments
            # Check for incomplete phrases (ending with certain patterns)
            if topic.endswith((' thoroughly.', ' introduces for', ' specific).', ' goals.')):
                continue
            
            # Skip single-word topics unless they're important entities
            if len(topic.split()) == 1 and topic_lower not in headings_set:
                continue
            
            if topic_lower in headings_set:
                prioritized.append(topic)
            elif topic_lower in key_phrases_set:
                prioritized.append(topic)
            else:
                others.append(topic)
        
        # Combine: headings/key_phrases first, then others
        # Limit to max_topics to avoid too many low-quality topics
        combined = prioritized + others
        return combined[:self.max_topics]
