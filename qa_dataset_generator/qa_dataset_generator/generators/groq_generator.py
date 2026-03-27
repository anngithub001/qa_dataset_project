"""
Groq API-based QA Generator
Generates high-quality Question-Answer pairs from contexts using Groq API.
"""

import json
import os
import time
import random
import re
import sys
import spacy
from typing import List, Dict, Optional, Tuple
from groq import Groq
from sklearn.metrics.pairwise import cosine_similarity

from ..sql_generator.llm_client import complete_user_message
from ..utils.rate_limiter import RateLimiter
from ..utils.answer_verifier import AnswerVerifier
from ..utils.quality_scorer import QualityScorer
from ..utils.duplicate_detector import DuplicateDetector
from ..utils.similarity_search import SimilaritySearchEngine


class GroqGenerator:
    """Generate QA pairs using Groq API."""
    
    # Default configuration
    DEFAULT_MODEL = "llama-3.1-8b-instant"
    DEFAULT_FALLBACK_MODELS = [
        "llama-3.1-8b-instant",
        "llama-3.3-70b-versatile",
        "mixtral-8x7b-32768",
        "llama-3.2-90b-text-preview"
    ]
    DEFAULT_RATE_LIMIT_REQUESTS = 30  # Reduced from 50 to 30 for more conservative rate limiting
    DEFAULT_RATE_LIMIT_WINDOW = 60
    DEFAULT_RATE_LIMIT_DAILY = 14400
    DEFAULT_TEMPERATURE = 0.9
    DEFAULT_MAX_OUTPUT_TOKENS = 400
    DEFAULT_QA_PAIRS_PER_CONTEXT = 2
    DEFAULT_MIN_QUALITY_SCORE = 0.6
    
    QUESTION_ASPECTS = [
        "focus on a specific fact or detail",
        "ask about a process or mechanism",
        "inquire about a comparison or relationship",
        "request an example or case study",
        "ask about a cause or reason",
        "inquire about a definition or explanation"
    ]
    
    def __init__(
        self,
        api_key: str,
        model: Optional[str] = None,
        fallback_models: Optional[List[str]] = None,
        rate_limit_requests: int = DEFAULT_RATE_LIMIT_REQUESTS,
        rate_limit_window: int = DEFAULT_RATE_LIMIT_WINDOW,
        rate_limit_daily: int = DEFAULT_RATE_LIMIT_DAILY,
        temperature: float = DEFAULT_TEMPERATURE,
        max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
        use_answer_verification: bool = True,
        use_semantic_deduplication: bool = True,
        verification_model_name: str = 'all-MiniLM-L6-v2',
        min_answer_similarity: float = 0.35,
        duplicate_similarity_threshold: float = 0.88,
        min_quality_score: float = DEFAULT_MIN_QUALITY_SCORE,
        answer_style: str = "short",
        persona: str = "default",
        genre: str = "general",
        audience: str = "intermediate",
        use_embedding_retrieval: bool = False,
        embedding_top_k: int = 3,
        embedding_similarity_threshold: float = 0.7,
        llm_provider: str = "groq",
    ):
        """
        Initialize Groq Generator.
        
        Args:
            api_key: Groq API key
            model: Primary model to use (default: llama-3.1-8b-instant)
            fallback_models: List of fallback models if primary fails
            rate_limit_requests: Max requests per window
            rate_limit_window: Time window in seconds
            rate_limit_daily: Daily request limit
            temperature: Model temperature for generation
            max_output_tokens: Maximum tokens in response
            use_answer_verification: Enable answer verification
            use_semantic_deduplication: Enable semantic duplicate detection
            verification_model_name: Embedding model for verification
            min_answer_similarity: Minimum similarity for answer verification
            duplicate_similarity_threshold: Similarity threshold for duplicates
            min_quality_score: Minimum quality score to accept QA pair
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            persona: Persona for question/answer style - "default", "teacher", "student", "examiner", "researcher"
            genre: Genre for content domain - "academic", "technical", "general"
            audience: Audience level - "beginner", "intermediate", "advanced", "expert"
            use_embedding_retrieval: If True, use embedding-based similarity search for context retrieval
            embedding_top_k: Number of similar chunks to retrieve when using embeddings
            embedding_similarity_threshold: Minimum similarity for embedding-based retrieval
            llm_provider: groq | openai | gemini
        """
        self.api_key = api_key
        self.llm_provider = (llm_provider or "groq").lower()
        self.model = model or self.DEFAULT_MODEL
        self.fallback_models = fallback_models or self.DEFAULT_FALLBACK_MODELS
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.min_quality_score = min_quality_score
        self.answer_style = answer_style
        self.persona = persona
        self.genre = genre
        self.audience = audience
        self.use_embedding_retrieval = use_embedding_retrieval
        self.embedding_top_k = embedding_top_k
        self.embedding_similarity_threshold = embedding_similarity_threshold
        
        # Initialize similarity search engine if embedding retrieval is enabled
        self.similarity_engine = None
        if use_embedding_retrieval:
            self.similarity_engine = SimilaritySearchEngine()
        
        self.client = None
        if self.llm_provider == "groq":
            try:
                self.client = Groq(api_key=api_key)
                print(f"[✓] Groq API configured: {self.model}")
            except Exception as e:
                print(f"[✗] Failed to setup Groq API: {e}")
                raise
        else:
            print(f"[✓] LLM provider: {self.llm_provider}, model: {self.model}")
        
        # Initialize rate limiter
        self.rate_limiter = RateLimiter(
            max_requests=rate_limit_requests,
            window_seconds=rate_limit_window,
            daily_limit=rate_limit_daily
        )
        
        # Initialize utilities
        self.answer_verifier = AnswerVerifier(
            enabled=use_answer_verification,
            model_name=verification_model_name,
            min_similarity=min_answer_similarity
        )
        
        self.quality_scorer = QualityScorer(
            verification_model=self.answer_verifier.model
        )
        
        self.duplicate_detector = DuplicateDetector(
            enabled=use_semantic_deduplication,
            model=self.answer_verifier.model,
            threshold=duplicate_similarity_threshold
        )
        
        # Load spaCy for NLP analysis (for dynamic QA pair calculation)
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("[!] spaCy model 'en_core_web_sm' not found. Please install it:")
            print("    python -m spacy download en_core_web_sm")
            self.nlp = None
        
        # Track current working model
        self.current_model = None
        
    def _call_api(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """Call LLM with retry logic; Groq uses fallback models, others use a single model."""
        if self.rate_limiter.check_daily_limit():
            return None

        self.rate_limiter.wait_if_needed()

        if self.llm_provider != "groq":
            for attempt in range(max_retries):
                try:
                    out = complete_user_message(
                        provider=self.llm_provider,
                        api_key=self.api_key,
                        model=self.model,
                        user_content=prompt,
                        temperature=self.temperature,
                        max_tokens=self.max_output_tokens,
                    )
                    if out:
                        self.rate_limiter.record_request()
                        return out
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"[!] API error (attempt {attempt + 1}/{max_retries}): {e}")
                        time.sleep(2 ** attempt)
                        continue
                    print(f"[✗] LLM call failed: {e}")
            return None

        if self.current_model is None:
            models_to_try = [self.model] + [m for m in self.fallback_models if m != self.model]
        else:
            models_to_try = [self.current_model]

        for model_name in models_to_try:
            for attempt in range(max_retries):
                try:
                    response = self.client.chat.completions.create(
                        model=model_name,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=self.temperature,
                        max_tokens=self.max_output_tokens,
                    )
                    self.rate_limiter.record_request()

                    if self.current_model != model_name:
                        self.current_model = model_name
                        if model_name != self.model:
                            print(f"[*] Using fallback model: {model_name}")

                    return response.choices[0].message.content.strip()

                except Exception as e:
                    error_str = str(e)
                    if "decommissioned" in error_str.lower() or "not found" in error_str.lower():
                        print(f"[!] Model {model_name} not available, trying next...")
                        break
                    elif "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
                        wait_time = 60 + (attempt * 30)
                        print(f"[!] Rate limit error (attempt {attempt + 1}/{max_retries}). Waiting {wait_time} seconds...")
                        self.rate_limiter.clear_tracking()
                        time.sleep(wait_time)
                        continue
                    elif attempt < max_retries - 1:
                        print(f"[!] API error (attempt {attempt + 1}/{max_retries}): {e}")
                        time.sleep(2)
                        continue
                    else:
                        break

        print(f"[✗] Failed with all models")
        return None
    
    def _find_related_chunks(self, current_context: str, all_contexts: List[Dict], current_index: int, max_chunks: int = 2) -> List[str]:
        """
        Find related chunks that might contain missing information.
        
        Args:
            current_context: Current context text
            all_contexts: List of all context dictionaries
            current_index: Index of current context in the list
            max_chunks: Maximum number of related chunks to return
            
        Returns:
            List of related chunk texts
        """
        related_chunks = []
        
        if not self.answer_verifier.model:
            return related_chunks
        
        try:
            # Get embedding for current context
            current_emb = self.answer_verifier.model.encode([current_context], show_progress_bar=False)[0]
            
            # Check adjacent chunks first (next 2-3 chunks)
            adjacent_indices = [current_index + 1, current_index + 2, current_index + 3]
            for idx in adjacent_indices:
                if 0 <= idx < len(all_contexts):
                    chunk_text = all_contexts[idx].get("context", "")
                    if chunk_text:
                        # Check if it's from same source
                        if all_contexts[idx].get("source_pdf") == all_contexts[current_index].get("source_pdf"):
                            related_chunks.append(chunk_text)
                            if len(related_chunks) >= max_chunks:
                                break
            
            # If not enough adjacent chunks, use semantic similarity
            if len(related_chunks) < max_chunks:
                similarities = []
                for idx, ctx in enumerate(all_contexts):
                    if idx == current_index:
                        continue
                    chunk_text = ctx.get("context", "")
                    if not chunk_text:
                        continue
                    # Prefer chunks from same source
                    if ctx.get("source_pdf") == all_contexts[current_index].get("source_pdf"):
                        try:
                            chunk_emb = self.answer_verifier.model.encode([chunk_text], show_progress_bar=False)[0]
                            similarity = cosine_similarity([current_emb], [chunk_emb])[0][0]
                            similarities.append((similarity, chunk_text))
                        except Exception:
                            continue
                
                # Sort by similarity and add top matches
                similarities.sort(reverse=True, key=lambda x: x[0])
                for similarity, chunk_text in similarities[:max_chunks - len(related_chunks)]:
                    if similarity > 0.7:  # High similarity threshold
                        related_chunks.append(chunk_text)
        
        except Exception as e:
            print(f"[!] Error finding related chunks: {e}")
        
        return related_chunks
    
    def _clean_answer(self, answer: str) -> str:
        """
        Clean answer by removing parsing artifacts and formatting issues.
        
        Args:
            answer: Raw answer text
            
        Returns:
            Cleaned answer text
        """
        if not answer:
            return answer
        
        # Remove "Answer:" prefix (case insensitive)
        answer = re.sub(r'^answer:\s*', '', answer, flags=re.IGNORECASE)
        
        # Remove "Question:" if accidentally included
        answer = re.sub(r'^question:\s*', '', answer, flags=re.IGNORECASE)
        
        # Remove leading/trailing whitespace
        answer = answer.strip()
        
        return answer
    
    def _is_circular_answer(self, answer: str, question: str) -> bool:
        """
        Detect if answer is circular (just restates the question without providing new information).
        
        Args:
            answer: Generated answer
            question: Generated question
            
        Returns:
            True if answer appears circular
        """
        if not answer or not question:
            return False
        
        answer_lower = answer.lower().strip()
        question_lower = question.lower().strip()
        
        # Extract key question words (remove question words)
        question_words_to_remove = ['what', 'who', 'when', 'where', 'why', 'how', 'which', 'is', 'are', 'does', 'do', 'can', 'will', 'the', 'a', 'an']
        question_keywords = [w for w in question_lower.split() if w not in question_words_to_remove and len(w) > 3]
        answer_keywords = [w for w in answer_lower.split() if len(w) > 3]
        
        # Check if answer is mostly repeating question keywords
        if question_keywords:
            overlap_ratio = len(set(question_keywords) & set(answer_keywords)) / len(question_keywords)
            if overlap_ratio > 0.7 and len(answer.split()) < 15:
                # High overlap with question + short answer = likely circular
                return True
        
        # Check for circular patterns
        circular_patterns = [
            r'\b\w+\'?s\s+\w+\s+are\s+making\s+it',  # "X's advantages are making it"
            r'\b\w+\s+is\s+making\s+it',  # "X is making it"
            r'\bthe\s+\w+\s+of\s+\w+\s+is\s+that\s+it\s+is',  # "The advantage of X is that it is"
            r'\b\w+\s+are\s+the\s+reason\s+why',  # "X are the reason why"
        ]
        
        for pattern in circular_patterns:
            if re.search(pattern, answer_lower):
                # Check if it doesn't actually list what those things are
                if not re.search(r'\b(?:smaller|faster|better|stronger|more|less|improved|enhanced)', answer_lower):
                    return True
        
        # Check if answer is just restating the question structure
        # Example: Q: "What makes X popular?" A: "X's advantages make it popular"
        question_structure = re.sub(r'\b(what|who|when|where|why|how|which)\b', '', question_lower)
        if question_structure in answer_lower and len(answer.split()) < 12:
            return True
        
        return False
    
    def _is_incomplete_answer(self, answer: str, question: str, context: str) -> bool:
        """
        Detect if an answer is incomplete or poor quality.
        
        Args:
            answer: Generated answer
            question: Generated question
            context: Source context
            
        Returns:
            True if answer appears incomplete
        """
        if not answer or len(answer) < 5:
            return True
        
        answer_lower = answer.lower().strip()
        question_lower = question.lower().strip()
        
        # Check for incomplete patterns
        incomplete_patterns = [
            r':\s*$',  # Ends with colon
            r'\bconsists?\s+of\s+the\s+following:\s*$',  # "consists of the following:"
            r'\bare\s+as\s+follows:\s*$',  # "are as follows:"
            r'\binclude:\s*$',  # "include:"
            r'\bthis\s+characteristic\b',  # Vague reference "this characteristic"
            r'\bthis\s+process\b',  # Vague reference "this process"
            r'\bthis\s+mechanism\b',  # Vague reference "this mechanism"
            r'\bthat\s+characteristic\b',  # Vague reference
        ]
        
        for pattern in incomplete_patterns:
            if re.search(pattern, answer_lower):
                return True
        
        # Check if answer is just repeating the question
        if answer_lower in question_lower or question_lower in answer_lower:
            if len(answer.split()) < 10:  # Short answers that repeat question
                return True
        
        # Check if answer is too short and vague
        if len(answer.split()) < 5:
            vague_words = ["this", "that", "these", "those", "it", "they"]
            if any(word in answer_lower for word in vague_words):
                return True
        
        # Check if answer doesn't actually answer the question
        # (answer is just a restatement of the question)
        if len(set(answer_lower.split()) & set(question_lower.split())) / max(len(question_lower.split()), 1) > 0.6:
            if len(answer.split()) < 8:
                return True
        
        return False
    
    def _enhance_context_with_related_chunks(self, context: str, related_chunks: List[str], max_tokens: int = 600) -> str:
        """
        Enhance context by merging with related chunks.
        
        Args:
            context: Original context
            related_chunks: List of related chunk texts
            max_tokens: Maximum tokens for enhanced context
            
        Returns:
            Enhanced context string
        """
        if not related_chunks:
            return context
        
        enhanced = context
        current_tokens = self._token_len(context)
        
        for chunk in related_chunks:
            chunk_tokens = self._token_len(chunk)
            if current_tokens + chunk_tokens <= max_tokens:
                enhanced += " " + chunk
                current_tokens += chunk_tokens
            else:
                # Add partial chunk if it fits
                remaining_tokens = max_tokens - current_tokens
                if remaining_tokens > 50:  # Only if meaningful space left
                    # Truncate chunk to fit
                    words = chunk.split()
                    partial_chunk = " ".join(words[:remaining_tokens // 4])  # Rough estimate
                    enhanced += " " + partial_chunk
                break
        
        return enhanced
    
    def _token_len(self, text: str) -> int:
        """Get approximate token length."""
        # Use tiktoken if available, otherwise rough estimate
        try:
            import tiktoken
            tokenizer = tiktoken.get_encoding("cl100k_base")
            return len(tokenizer.encode(text))
        except Exception:
            # Rough estimate: 1 token ≈ 4 characters
            return len(text) // 4
    
    def _enhance_incomplete_answer(self, question: str, answer: str, context: str, all_contexts: List[Dict], current_index: int) -> Optional[str]:
        """
        Enhance an incomplete answer by finding related chunks and re-generating.
        
        Args:
            question: Original question
            answer: Incomplete answer
            context: Original context
            all_contexts: List of all contexts
            current_index: Index of current context
            
        Returns:
            Enhanced answer or None if enhancement fails
        """
        # Find related chunks
        related_chunks = self._find_related_chunks(context, all_contexts, current_index, max_chunks=2)
        
        if not related_chunks:
            return None
        
        # Enhance context
        enhanced_context = self._enhance_context_with_related_chunks(context, related_chunks)
        
        # Re-generate answer with enhanced context
        prompt = f"""Text: {enhanced_context}

The following question was asked: {question}

The original answer was incomplete or circular: {answer}

Generate a complete, detailed answer to the question using the full context above. The answer must:
1. Be complete and specific (not vague or incomplete)
2. Directly answer the question with actual facts from the text
3. Extract actual information from the text (list specific items, not just say "advantages" or "features")
4. Not use vague references like "this characteristic", "that process", or "its advantages"
5. Not just repeat or restate the question
6. If the question asks "what makes X popular?", list the specific reasons (e.g., "smaller key sizes, faster computation")
7. If the question asks "what are the components?", list them (e.g., "private key and public key")
8. Provide concrete, specific information, not abstract statements

Answer (do not include "Answer:" prefix):"""
        
        enhanced_answer = self._call_api(prompt)
        
        # Clean enhanced answer
        if enhanced_answer:
            enhanced_answer = self._clean_answer(enhanced_answer.strip())
            if len(enhanced_answer) > len(answer) and not self._is_incomplete_answer(enhanced_answer, question, enhanced_context) and not self._is_circular_answer(enhanced_answer, question):
                return enhanced_answer
        
        return None
    
    def _calculate_qa_pairs_per_context(self, context: str) -> int:
        """
        Dynamically calculate how many QA pairs a context can support
        based on topic diversity, entity count, and sentence count.
        
        Args:
            context: Text context to analyze
            
        Returns:
            Number of QA pairs (1-5) the context can support
        """
        if not self.nlp or not self.answer_verifier.model:
            # Fallback to default if NLP tools not available
            return 2
        
        try:
            # Split into sentences using spaCy
            doc = self.nlp(context)
            sentences = [sent.text.strip() for sent in doc.sents if len(sent.text.strip()) > 15]
            
            # If no sentences found or only 1 sentence, try alternative splitting
            if len(sentences) <= 1:
                # Try splitting by capitalization after punctuation (handles merged sentences)
                # Pattern: ". " or ". [A-Z]" or "? " or "! "
                import re
                alt_sentences = re.split(r'[.!?]\s+(?=[A-Z])', context)
                alt_sentences = [s.strip() for s in alt_sentences if len(s.strip()) > 15]
                if len(alt_sentences) > len(sentences):
                    sentences = alt_sentences
            
            if len(sentences) < 1:
                return 1
            
            # 1. Calculate topic diversity score (semantic similarity between sentences)
            diversity_score = 0.0
            if len(sentences) > 1 and self.answer_verifier.model:
                try:
                    # Get embeddings for all sentences
                    embeddings = self.answer_verifier.model.encode(sentences)
                    
                    # Calculate similarity between consecutive sentences
                    topic_shifts = 0
                    for i in range(len(embeddings) - 1):
                        try:
                            similarity = cosine_similarity(
                                embeddings[i].reshape(1, -1),
                                embeddings[i + 1].reshape(1, -1)
                            )[0][0]
                            # Ensure similarity is a float, not None
                            if similarity is not None and isinstance(similarity, (int, float)):
                                # Topic shift if similarity < 0.60
                                if float(similarity) < 0.60:
                                    topic_shifts += 1
                        except Exception:
                            # Skip this pair if similarity calculation fails
                            continue
                    
                    # Normalize diversity score (0-1)
                    total_pairs = len(sentences) - 1
                    if total_pairs > 0:
                        diversity_score = min(1.0, float(topic_shifts) / float(total_pairs))
                    else:
                        diversity_score = 0.0
                except Exception as e:
                    # If semantic analysis fails, use sentence count as proxy
                    diversity_score = min(0.5, float(len(sentences)) / 10.0)
            elif len(sentences) == 1:
                # Fallback for single sentence: use context length and entity count
                # Long single sentences often contain multiple topics
                context_length = len(context)
                if context_length > 200:  # Long context
                    # Estimate diversity based on length and entities
                    diversity_score = min(0.4, context_length / 1000.0)
                else:
                    diversity_score = 0.0
            
            # Ensure diversity_score is a float
            diversity_score = float(diversity_score) if diversity_score is not None else 0.0
            
            # 2. Calculate entity count score
            entity_score = 0.0
            if self.nlp:
                try:
                    doc = self.nlp(context)
                    # Count unique entities (PERSON, ORG, GPE, PRODUCT, EVENT, etc.)
                    entities = set()
                    for ent in doc.ents:
                        if ent.label_ in ['PERSON', 'ORG', 'GPE', 'PRODUCT', 'EVENT', 'MONEY', 'DATE', 'PERCENT']:
                            entities.add(ent.text.lower())
                    
                    # Normalize entity score (0-1), assuming max 10 unique entities
                    entity_score = min(1.0, float(len(entities)) / 10.0)
                except Exception:
                    entity_score = 0.0
            
            # Ensure entity_score is a float
            entity_score = float(entity_score) if entity_score is not None else 0.0
            
            # 3. Calculate sentence count score
            sentence_count = len(sentences)
            sentence_score = min(1.0, float(sentence_count) / 10.0)  # Normalize to 0-1
            
            # Ensure sentence_score is a float
            sentence_score = float(sentence_score) if sentence_score is not None else 0.0
            
            # 4. Calculate concept/keyword density (for merged sentences)
            concept_score = 0.0
            if len(sentences) == 1 and len(context) > 150:
                # Count important keywords/concepts in single long sentence
                important_keywords = [
                    'and', 'with', 'through', 'focus', 'partner', 'transform', 
                    'solution', 'service', 'consulting', 'technology', 'digital',
                    'enterprise', 'business', 'result', 'people', 'measure'
                ]
                keyword_count = sum(1 for word in important_keywords if word in context.lower())
                concept_score = min(0.3, float(keyword_count) / 10.0)
            
            # 5. Weighted combination
            # If single sentence but long, give more weight to entities and concepts
            if len(sentences) == 1 and len(context) > 200:
                # Adjusted weights for merged sentences: 30% diversity, 35% entities, 20% sentences, 15% concepts
                final_score = (0.3 * float(diversity_score)) + (0.35 * float(entity_score)) + (0.2 * float(sentence_score)) + (0.15 * float(concept_score))
            else:
                # Normal weights: 40% diversity, 30% entities, 30% sentences
                final_score = (0.4 * float(diversity_score)) + (0.3 * float(entity_score)) + (0.3 * float(sentence_score))
            
            # 6. Map to QA pair count (1-5)
            # Ensure we always return at least 1
            if final_score < 0.3:
                qa_count = 1
            elif final_score < 0.5:
                qa_count = 2
            elif final_score < 0.7:
                qa_count = 3
            elif final_score < 0.9:
                qa_count = 4
            else:
                qa_count = 5
            
            # Special case: Long contexts (>200 tokens) should generate at least 2 pairs
            # even if score is low (handles merged sentences with multiple topics)
            context_tokens = self._token_len(context)
            if context_tokens > 200 and qa_count == 1:
                # Check if context has multiple concepts/entities
                if entity_score > 0.1 or len(sentences) > 1 or concept_score > 0.1:
                    qa_count = 2
            
            # Ensure minimum of 1
            return max(1, qa_count)
                
        except Exception as e:
            # Fallback to default if analysis fails
            print(f"[!] Error calculating dynamic QA pairs: {e}")
            return 2
    
    def _generate_qa_pair(self, context: str, aspect_index: int, pair_num: int, previous_questions: List[str] = None) -> Tuple[Optional[str], Optional[str]]:
        """Generate both question and answer in a single API call."""
        aspect = self.QUESTION_ASPECTS[aspect_index % len(self.QUESTION_ASPECTS)]
        
        if pair_num == 0:
            variation_prompt = f"Generate a specific question that {aspect}. "
        else:
            question_words = ["What", "How", "Why", "When", "Where", "Which"]
            suggested_word = question_words[pair_num % len(question_words)]
            variation_prompt = f"Generate a DIFFERENT question using '{suggested_word}' that {aspect}. Focus on different details. "
        
        # Answer style instructions
        style_instructions = {
            "short": "Provide a brief, concise answer (just the key information).",
            "long": "Provide a detailed answer with explanations and context.",
            "list": "Provide the answer as a list format if applicable.",
            "paragraph": "Provide a full paragraph explanation."
        }
        style_instruction = style_instructions.get(self.answer_style, style_instructions["short"])
        
        # Persona instructions
        persona_instructions = {
            "default": "",
            "teacher": "Write as a TEACHER: Use clear, explanatory language. Make questions educational and answers informative with context. Help the reader understand concepts thoroughly.",
            "student": "Write as a STUDENT: Use simpler, learning-focused language. Ask questions that show you're trying to understand. Answers should be clear and easy to grasp.",
            "examiner": "Write as an EXAMINER: Create challenging, assessment-style questions that test understanding. Answers should be precise and demonstrate knowledge.",
            "researcher": "Write as a RESEARCHER: Use analytical, detailed language. Ask in-depth questions that explore nuances. Answers should be comprehensive and well-reasoned."
        }
        persona_instruction = persona_instructions.get(self.persona, "")
        
        # Genre instructions
        genre_instructions = {
            "academic": "Write in ACADEMIC style: Use formal, scholarly language. Include theoretical foundations, research-oriented terminology, and formal structure. Suitable for research papers and academic publications.",
            "technical": "Write in TECHNICAL style: Use industry-specific terminology and professional language. Focus on practical applications, implementation details, and technical accuracy. Suitable for technical documentation and professional contexts.",
            "general": "Write in GENERAL style: Use accessible, everyday language that is clear to a broad audience. Avoid excessive jargon and explain technical terms when necessary. Suitable for general readers and educational materials."
        }
        genre_instruction = genre_instructions.get(self.genre, genre_instructions["general"])
        
        # Audience instructions
        audience_instructions = {
            "beginner": "Target BEGINNER audience: Use simple, basic language. Explain fundamental concepts clearly. Avoid advanced terminology or assume prior knowledge. Questions should test basic understanding.",
            "intermediate": "Target INTERMEDIATE audience: Use moderate complexity language. Include some technical terms with context. Questions should test understanding of concepts and their applications.",
            "advanced": "Target ADVANCED audience: Use complex language and technical terminology. Assume familiarity with domain concepts. Questions should test deep understanding and analytical thinking.",
            "expert": "Target EXPERT audience: Use advanced terminology and assume extensive domain knowledge. Questions should test expert-level understanding, critical analysis, and synthesis of complex ideas."
        }
        audience_instruction = audience_instructions.get(self.audience, audience_instructions["intermediate"])
        
        prompt = f"""Text: {context}

{variation_prompt}Generate a question-answer pair from the text above.

{persona_instruction}

{genre_instruction}

{audience_instruction}

Requirements:
1. Generate a question that is answerable from the text. The answer must be a specific fact from the text.
2. Generate an answer that directly extracts information from the text. {style_instruction}
3. Format your response EXACTLY as follows:
Question: [your question here]
Answer: [your answer here]

Question:"""
        
        response = self._call_api(prompt)
        
        if not response:
            return None, None
        
        # Parse the response to extract question and answer
        question = None
        answer = None
        
        if "Question:" in response and "Answer:" in response:
            parts = response.split("Answer:")
            if len(parts) >= 2:
                question_part = parts[0].replace("Question:", "").strip()
                answer = parts[1].strip()
                question = question_part.split("\n")[0].strip()
        elif "Question:" in response:
            question_part = response.split("Question:")[-1]
            question = question_part.split("\n")[0].strip()
            if "\n" in question_part:
                answer_part = "\n".join(question_part.split("\n")[1:])
                if "Answer:" in answer_part:
                    answer = answer_part.split("Answer:")[-1].strip()
        else:
            lines = [l.strip() for l in response.split("\n") if l.strip()]
            if len(lines) >= 2:
                question = lines[0]
                answer = " ".join(lines[1:])
            elif len(lines) == 1:
                question = lines[0]
        
        # Clean answer to remove parsing artifacts
        if answer:
            answer = self._clean_answer(answer)
        
        # Validate question
        if question and len(question) >= 10 and "?" in question:
            if answer and len(answer) >= 3:
                return question, answer
            return question, None
        
        return None, None
    
    def generate(
        self,
        contexts: List[Dict],
        qa_pairs_per_context: Optional[int] = None,
        target_total: Optional[int] = None,
        output_file: Optional[str] = None,
        use_dynamic_qa_count: bool = True,
        use_embedding_retrieval: Optional[bool] = None
    ) -> Dict:
        """
        Generate QA pairs from contexts.
        
        Args:
            contexts: List of context dictionaries with 'context', 'id', and optionally 'source_pdf'
            qa_pairs_per_context: Number of QA pairs to generate per context (ignored if use_dynamic_qa_count=True)
            target_total: Target total number of QA pairs (stops when reached)
            output_file: Optional file path to save results (JSON format)
            use_dynamic_qa_count: If True, dynamically calculate QA pairs per context based on content
            use_embedding_retrieval: Override instance setting for embedding retrieval (None = use instance setting)
        
        Returns:
            Dictionary with 'metadata' and 'data' keys
        """
        # Determine if embedding retrieval should be used
        use_embeddings = use_embedding_retrieval if use_embedding_retrieval is not None else self.use_embedding_retrieval
        
        print(f"\n[ℹ] Using Groq API: {self.model}")
        print(f"[ℹ] API call mode: SINGLE CALL (question + answer in one call)")
        print(f"[ℹ] Answer verification: {'Enabled' if self.answer_verifier.enabled else 'Disabled'}")
        print(f"[ℹ] Semantic deduplication: {'Enabled' if self.duplicate_detector.enabled else 'Disabled'}")
        print(f"[ℹ] Embedding-based retrieval: {'Enabled' if use_embeddings else 'Disabled'}")
        
        # Index chunks in similarity engine if embedding retrieval is enabled
        if use_embeddings:
            if self.similarity_engine is None:
                self.similarity_engine = SimilaritySearchEngine()
            print(f"[*] Indexing {len(contexts)} chunks in vector database...")
            self.similarity_engine.index_chunks(contexts)
            print(f"[✓] Indexed chunks. Using embedding-based context retrieval.")
        
        if use_dynamic_qa_count:
            print(f"[ℹ] QA pairs per context: DYNAMIC (calculated based on content complexity)")
        else:
            qa_pairs_per_context = qa_pairs_per_context or self.DEFAULT_QA_PAIRS_PER_CONTEXT
            print(f"[ℹ] QA pairs per context: {qa_pairs_per_context}")
        
        if target_total:
            print(f"[ℹ] Target total QA pairs: {target_total}")
        else:
            print(f"[ℹ] Generating QA pairs from all contexts")
        
        print(f"[ℹ] Rate limit: {self.rate_limiter.max_requests} requests/minute, {self.rate_limiter.daily_limit} requests/day")
        
        # Shuffle contexts for random selection (ensures all PDFs are used when target is set)
        contexts_copy = contexts.copy()
        random.shuffle(contexts_copy)
        if target_total:
            print(f"[ℹ] Contexts shuffled for random selection from all PDFs")
        
        print("\n[*] Generating QA instruction-response pairs...")
        print("="*60)
        
        qa_pairs = []
        stats = {
            "total_attempted": 0,
            "verified": 0,
            "rejected": 0,
            "duplicates": 0,
            "api_errors": 0
        }
        
        all_previous_questions = set()
        
        # Create a mapping of context text to index for finding related chunks
        context_to_index = {item.get("context", ""): idx for idx, item in enumerate(contexts_copy)}
        total_contexts = len(contexts_copy)
        
        print(f"[*] Processing {total_contexts} contexts to generate QA pairs...")
        sys.stdout.flush()
        
        for i, item in enumerate(contexts_copy, 1):
            # Check target before processing context (smart stopping)
            if target_total and len(qa_pairs) >= target_total:
                print(f"\n[✓] Reached target of {target_total} QA pairs. Stopping.")
                sys.stdout.flush()
                break
            
            # Show progress every 50 contexts or at milestones
            if i % 50 == 0 or i == 1 or i == total_contexts:
                print(f"[*] Processing context {i}/{total_contexts}... Generated {len(qa_pairs)} QA pairs so far", end='\r')
                sys.stdout.flush()
            
            try:
                context = item.get("context", item.get("text", ""))
                if not context:
                    continue
                
                chunk_id = item.get("id", i - 1)
                
                # Embedding-based context enhancement
                if use_embeddings and self.similarity_engine:
                    # Find similar chunks using embeddings
                    similar_chunks = self.similarity_engine.find_similar_chunks(
                        chunk_id=chunk_id,
                        top_k=self.embedding_top_k,
                        similarity_threshold=self.embedding_similarity_threshold,
                        exclude_self=True
                    )
                    
                    if similar_chunks:
                        # Combine current context with similar chunks
                        similar_texts = [chunk['text'] for chunk in similar_chunks]
                        enhanced_context = self._enhance_context_with_related_chunks(
                            context, 
                            similar_texts, 
                            max_tokens=800  # More tokens for combined context
                        )
                        if enhanced_context != context:
                            context = enhanced_context
                            print(f"[*] Enhanced context {i} with {len(similar_chunks)} similar chunks (embedding-based)")
                else:
                    # Fallback to old method: Proactive enhancement for incomplete contexts
                    incomplete_patterns = [
                        r':\s*$',  # Ends with colon
                        r'\bconsists?\s+of\s+the\s+following:\s*$',
                        r'\bare\s+as\s+follows:\s*$',
                    ]
                    
                    is_incomplete_context = any(re.search(pattern, context.strip(), re.IGNORECASE) for pattern in incomplete_patterns)
                    
                    if is_incomplete_context:
                        # Find related chunks to enhance context
                        related_chunks = self._find_related_chunks(context, contexts_copy, i - 1, max_chunks=2)
                        if related_chunks:
                            enhanced_context = self._enhance_context_with_related_chunks(context, related_chunks, max_tokens=600)
                            if enhanced_context != context:
                                context = enhanced_context
                                print(f"[*] Enhanced incomplete context {i} with related chunks")
                
                # Calculate dynamic QA pairs per context if enabled
                if use_dynamic_qa_count:
                    calculated_pairs = self._calculate_qa_pairs_per_context(context)
                    # Ensure calculated_pairs is at least 1
                    if calculated_pairs < 1:
                        calculated_pairs = 1
                    # Smart stopping: if we're close to target, generate only what's needed
                    if target_total:
                        remaining = target_total - len(qa_pairs)
                        if remaining <= 0:
                            break
                        # Generate minimum of calculated pairs or remaining needed
                        qa_pairs_for_this_context = min(calculated_pairs, remaining)
                    else:
                        qa_pairs_for_this_context = calculated_pairs
                else:
                    qa_pairs_for_this_context = qa_pairs_per_context or self.DEFAULT_QA_PAIRS_PER_CONTEXT
                
                # Skip if no pairs to generate
                if qa_pairs_for_this_context < 1:
                    continue
                
                context_pairs = []
                generated_questions = set()
                
                for pair_num in range(qa_pairs_for_this_context):
                    # Check target again before each generation (smart stopping)
                    if target_total and len(qa_pairs) >= target_total:
                        break
                    
                    # Generate question and answer
                    # Use qa_pairs_for_this_context instead of qa_pairs_per_context (which may be None)
                    aspect_index = (i * qa_pairs_for_this_context + pair_num) % len(self.QUESTION_ASPECTS)
                    
                    # Only increment total_attempted after we know we're actually going to make an API call
                    stats["total_attempted"] += 1
                    
                    question, answer = self._generate_qa_pair(
                        context,
                        aspect_index,
                        pair_num,
                        previous_questions=list(generated_questions)
                    )
                    
                    # Check if API call failed (returned None)
                    if question is None and answer is None:
                        stats["api_errors"] += 1
                        continue
                    
                    if not question or len(question) < 10 or "?" not in question:
                        stats["api_errors"] += 1
                        continue
                    
                    if not answer or len(answer) < 3:
                        stats["api_errors"] += 1
                        continue
                    
                    question_lower = question.lower().strip()
                    
                    # Check duplicates
                    if self.duplicate_detector.is_duplicate(question, generated_questions):
                        stats["duplicates"] += 1
                        continue
                    
                    if self.duplicate_detector.is_duplicate(question, all_previous_questions):
                        stats["duplicates"] += 1
                        continue
                    
                    generated_questions.add(question_lower)
                    all_previous_questions.add(question_lower)
                    
                    # Detect list question
                    list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components"]
                    is_list_question = any(ind in question.lower() for ind in list_indicators)
                    
                    # Clean answer (remove parsing artifacts like "Answer:" prefix)
                    answer = self._clean_answer(answer)
                    
                    # Verify answer
                    is_valid, similarity = self.answer_verifier.verify(question, answer, context)
                    
                    if not is_valid:
                        stats["rejected"] += 1
                        continue
                    
                    # Check if answer is incomplete or circular and try to enhance it
                    if self._is_incomplete_answer(answer, question, context) or self._is_circular_answer(answer, question):
                        enhanced_answer = self._enhance_incomplete_answer(
                            question, answer, context, contexts_copy, i - 1
                        )
                        if enhanced_answer:
                            answer = enhanced_answer
                            # Clean enhanced answer too
                            answer = self._clean_answer(answer)
                            # Re-verify enhanced answer
                            is_valid, similarity = self.answer_verifier.verify(question, answer, context)
                            if not is_valid:
                                stats["rejected"] += 1
                                continue
                    
                    stats["verified"] += 1
                    
                    # Score quality
                    quality_score = self.quality_scorer.score(question, answer, context, similarity)
                    
                    if quality_score < self.min_quality_score:
                        stats["rejected"] += 1
                        continue
                    
                    # Reject answers that are mostly numbers/titles
                    answer_words = answer.split()
                    if len(answer_words) > 0:
                        number_ratio = sum(1 for w in answer_words if w.replace('.', '').replace('-', '').isdigit()) / len(answer_words)
                        if number_ratio > 0.5:
                            stats["rejected"] += 1
                            continue
                    
                    # Create pair
                    pair = {
                        "id": f"{item.get('id', i)}_{pair_num}" if qa_pairs_for_this_context > 1 else item.get("id", i),
                        "source_pdf": item.get("source_pdf"),
                        "input": context,
                        "instruction": question,
                        "response": answer,
                        "task_type": "extractive_qa",
                        "type": "factual",  # Single-context questions are factual
                        "quality_score": round(quality_score, 3),
                        "verification_similarity": round(similarity, 3),
                        "is_list_question": is_list_question
                    }
                    
                    context_pairs.append(pair)
                    qa_pairs.append(pair)  # Add immediately to track count for smart stopping
                
                if i % 10 == 0:
                    print(f"[✓] Generated {len(qa_pairs)} pairs from {i}/{len(contexts)} contexts (API calls: {self.rate_limiter.request_count})")
            
            except Exception as e:
                print(f"[!] Skipped context {i}: {e}")
                continue
        
        # Prepare output
        output_data = {
            "metadata": {
                "model_used": f"Groq API ({self.model})",
                "qa_pairs_per_context": "dynamic" if use_dynamic_qa_count else (qa_pairs_per_context or self.DEFAULT_QA_PAIRS_PER_CONTEXT),
                "use_dynamic_qa_count": use_dynamic_qa_count,
                "answer_verification": self.answer_verifier.enabled,
                "total_pairs": len(qa_pairs),
                "total_api_calls": self.rate_limiter.request_count,
                "stats": stats
            },
            "data": qa_pairs
        }
        
        # Save to file if specified
        if output_file:
            os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else ".", exist_ok=True)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            print(f"[✓] Saved to: {output_file}")
        
        # Print summary
        print("\n" + "="*60)
        print("GROQ API QA GENERATION COMPLETE")
        print("="*60)
        print(f"[✓] Model used: Groq API ({self.model})")
        print(f"[✓] Generated {len(qa_pairs)} instruction-response pairs")
        print(f"[✓] Total API calls: {self.rate_limiter.request_count}")
        print(f"[✓] Stats: {stats['verified']} verified, {stats['rejected']} rejected, {stats['duplicates']} duplicates, {stats['api_errors']} API errors")
        if stats['total_attempted'] > 0:
            print(f"[✓] Success rate: {(stats['verified']/stats['total_attempted']*100):.1f}%")
        print("="*60)
        
        return output_data
