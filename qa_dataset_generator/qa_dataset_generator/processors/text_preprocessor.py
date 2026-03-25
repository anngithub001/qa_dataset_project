"""
Text Preprocessor
Cleans, chunks, and processes text into contexts.
"""

import re
import spacy
import tiktoken
import numpy as np
from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


class TextPreprocessor:
    """Preprocess text into contexts for QA generation."""
    
    def __init__(
        self,
        min_tokens: int = 150,
        max_tokens: int = 400,
        max_sentences: int = 10,
        overlap_sentences: int = 1,
        use_semantic_chunking: bool = True,
        semantic_similarity_threshold: float = 0.7
    ):
        """
        Initialize text preprocessor.
        
        Args:
            min_tokens: Minimum chunk size in tokens
            max_tokens: Maximum chunk size in tokens
            max_sentences: Maximum sentences per chunk
            overlap_sentences: Overlap between chunks
            use_semantic_chunking: Enable semantic boundary detection
            semantic_similarity_threshold: Threshold for semantic similarity
        """
        self.min_tokens = min_tokens
        self.max_tokens = max_tokens
        self.max_sentences = max_sentences
        self.overlap_sentences = overlap_sentences
        self.use_semantic_chunking = use_semantic_chunking
        self.semantic_similarity_threshold = semantic_similarity_threshold
        
        # Load NLP tools
        print("[*] Loading NLP tools...")
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("[!] spaCy model 'en_core_web_sm' not found. Please install it:")
            print("    python -m spacy download en_core_web_sm")
            raise
        
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Load semantic model if needed
        self.semantic_model = None
        if self.use_semantic_chunking:
            try:
                print("[*] Loading semantic model...")
                self.semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
                print("[✓] Semantic model loaded")
            except Exception as e:
                print(f"[!] Could not load semantic model: {e}")
                print("[!] Falling back to non-semantic chunking")
                self.use_semantic_chunking = False
    
    def clean_text(self, text: str) -> str:
        """Clean text by removing extra whitespace, citations, etc."""
        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"\[[0-9,\s-]+\]", "", text)  # Remove citations
        text = re.sub(r"References.*", "", text, flags=re.I | re.S)
        return text.strip()
    
    def is_reasonable_paragraph(self, para: str) -> bool:
        """Check if paragraph is reasonable for processing."""
        if len(para) < 30:
            return False
        digit_ratio = sum(c.isdigit() for c in para) / max(len(para), 1)
        if digit_ratio > 0.50:
            return False
        return True
    
    def is_valid_sentence(self, sent: str) -> bool:
        """Check if sentence is valid (has a verb)."""
        doc = self.nlp(sent)
        return any(tok.pos_ == "VERB" for tok in doc)
    
    def is_incomplete_statement(self, para: str) -> bool:
        """
        Detect if a paragraph is an incomplete statement that likely continues in next paragraph.
        
        Args:
            para: Paragraph text to check
            
        Returns:
            True if paragraph appears incomplete (ends with colon, "are:", "include:", etc.)
        """
        para = para.strip()
        if not para:
            return False
        
        # Check if ends with incomplete patterns
        incomplete_patterns = [
            r':\s*$',  # Ends with colon
            r'\bare:\s*$',  # Ends with "are:"
            r'\binclude:\s*$',  # Ends with "include:"
            r'\bconsists?\s+of:\s*$',  # Ends with "consist(s) of:"
            r'\bare\s+as\s+follows:\s*$',  # Ends with "are as follows:"
            r'\bproperties?:\s*$',  # Ends with "property/properties:"
            r'\bcomponents?:\s*$',  # Ends with "component/components:"
            r'\bfeatures?:\s*$',  # Ends with "feature/features:"
        ]
        
        for pattern in incomplete_patterns:
            if re.search(pattern, para, re.IGNORECASE):
                return True
        
        return False
    
    def contains_list_markers(self, para: str) -> bool:
        """
        Check if paragraph contains list markers (numbered, bulleted, etc.).
        
        Args:
            para: Paragraph text to check
            
        Returns:
            True if paragraph appears to be a list
        """
        para = para.strip()
        if not para:
            return False
        
        # List marker patterns
        list_patterns = [
            r'^\d+[\.\)]\s+',  # Numbered list: "1. ", "2) "
            r'^[a-z][\.\)]\s+',  # Lettered list: "a. ", "b) "
            r'^[ivx]+[\.\)]\s+',  # Roman numerals: "i. ", "ii) "
            r'^[-•*]\s+',  # Bullet points: "- ", "• ", "* "
            r'^\*\s+',  # Asterisk bullets
            r'^[○●▪▫]\s+',  # Unicode bullets
        ]
        
        # Check first line for list markers
        first_line = para.split('\n')[0] if '\n' in para else para
        for pattern in list_patterns:
            if re.search(pattern, first_line, re.IGNORECASE):
                return True
        
        # Check if contains multiple numbered items
        numbered_items = re.findall(r'\b\d+[\.\)]\s+', para)
        if len(numbered_items) >= 2:
            return True
        
        return False
    
    def should_merge_paragraphs(self, para1: str, para2: str) -> bool:
        """
        Determine if two paragraphs should be merged.
        
        Args:
            para1: First paragraph
            para2: Second paragraph
            
        Returns:
            True if paragraphs should be merged
        """
        # If first paragraph is incomplete and second contains list markers, merge
        if self.is_incomplete_statement(para1) and self.contains_list_markers(para2):
            return True
        
        # If both are semantically similar and first is incomplete, merge
        if self.is_incomplete_statement(para1) and self.semantic_model:
            try:
                emb1 = self.semantic_model.encode([para1], show_progress_bar=False)
                emb2 = self.semantic_model.encode([para2], show_progress_bar=False)
                similarity = cosine_similarity(emb1, emb2)[0][0]
                if similarity > 0.75:  # High similarity threshold for merging
                    return True
            except Exception:
                pass
        
        return False
    
    def merge_paragraphs(self, paragraphs: List[str]) -> List[str]:
        """
        Merge related paragraphs to ensure completeness.
        
        Args:
            paragraphs: List of paragraph strings
            
        Returns:
            List of merged paragraphs
        """
        if not paragraphs:
            return []
        
        merged = []
        i = 0
        
        while i < len(paragraphs):
            current = paragraphs[i]
            
            # Check if we should merge with next paragraph
            if i + 1 < len(paragraphs):
                next_para = paragraphs[i + 1]
                
                if self.should_merge_paragraphs(current, next_para):
                    # Merge paragraphs
                    merged_text = current + " " + next_para
                    
                    # Check token limit - if too long, keep separate
                    if self.token_len(merged_text) <= self.max_tokens * 1.5:
                        merged.append(merged_text)
                        i += 2  # Skip next paragraph since we merged it
                        continue
            
            # Don't merge, add current paragraph as-is
            merged.append(current)
            i += 1
        
        return merged
    
    def is_chunk_complete(self, chunk: str) -> bool:
        """
        Validate that a chunk is complete and can generate valid QA pairs.
        
        Args:
            chunk: Chunk text to validate
            
        Returns:
            True if chunk appears complete
        """
        chunk = chunk.strip()
        if not chunk:
            return False
        
        # Check for incomplete statements at the end
        if self.is_incomplete_statement(chunk):
            # If it's incomplete but very short, might be okay (could be a title)
            if len(chunk) < 100:
                return True
            # Otherwise, it's likely incomplete
            return False
        
        # Check if chunk ends with proper punctuation
        if not chunk.rstrip().endswith(('.', '!', '?', ':', ';')):
            # Might be okay if it's a list
            if self.contains_list_markers(chunk):
                return True
            return False
        
        return True
    
    def token_len(self, text: str) -> int:
        """Get token length of text."""
        return len(self.tokenizer.encode(text))
    
    def build_chunks(self, sentences: List[str], paragraph_text: str = "") -> List[str]:
        """Build chunks from sentences with semantic awareness."""
        if not sentences:
            return []
        
        chunks = []
        i = 0
        
        while i < len(sentences):
            current = []
            j = i
            
            # Calculate adaptive chunk size
            adaptive_max_tokens = self.max_tokens
            
            # Build chunk
            while j < len(sentences):
                candidate = current + [sentences[j]]
                candidate_text = " ".join(candidate)
                candidate_tokens = self.token_len(candidate_text)
                
                if candidate_tokens <= adaptive_max_tokens and len(current) < self.max_sentences:
                    current.append(sentences[j])
                    j += 1
                else:
                    break
            
            if current:
                chunk_text = " ".join(current)
                
                # Ensure chunk ends with complete sentence
                if not chunk_text.rstrip().endswith(('.', '!', '?', ':', ';')):
                    if j < len(sentences):
                        next_candidate = chunk_text + " " + sentences[j]
                        if self.token_len(next_candidate) <= adaptive_max_tokens * 1.2:
                            chunk_text = next_candidate
                            j += 1
                
                chunks.append(chunk_text)
            
            # Overlap logic
            i += max(1, len(current) - self.overlap_sentences)
        
        return chunks
    
    def process_text(self, text: str, source_pdf: str = "") -> List[Dict]:
        """
        Process text into contexts with smart paragraph merging.
        
        Args:
            text: Raw text to process
            source_pdf: Source PDF filename
        
        Returns:
            List of context dictionaries
        """
        contexts = []
        
        # Clean text
        cleaned = self.clean_text(text)
        paragraphs = [p.strip() for p in cleaned.split("\n") if p.strip()]
        
        # Filter reasonable paragraphs first
        reasonable_paragraphs = [p for p in paragraphs if self.is_reasonable_paragraph(p)]
        
        # Merge related paragraphs to ensure completeness
        merged_paragraphs = self.merge_paragraphs(reasonable_paragraphs)
        
        file_chunks = []
        
        for para in merged_paragraphs:
            doc = self.nlp(para)
            sentences = []
            
            for s in doc.sents:
                s = s.text.strip()
                if len(s) < 15:
                    continue
                if self.is_valid_sentence(s):
                    sentences.append(s)
            
            if not sentences:
                continue
            
            # Build chunks
            chunks = self.build_chunks(sentences, paragraph_text=para)
            file_chunks.extend(chunks)
        
        # Validate chunks for completeness
        validated_chunks = []
        i = 0
        while i < len(file_chunks):
            chunk = file_chunks[i]
            if self.is_chunk_complete(chunk):
                validated_chunks.append(chunk)
                i += 1
            else:
                # Try to merge with next chunk if available
                if i + 1 < len(file_chunks):
                    next_chunk = file_chunks[i + 1]
                    merged_chunk = chunk + " " + next_chunk
                    if self.token_len(merged_chunk) <= self.max_tokens * 1.5 and self.is_chunk_complete(merged_chunk):
                        validated_chunks.append(merged_chunk)
                        i += 2  # Skip both chunks since we merged them
                    else:
                        # Can't merge, skip incomplete chunk
                        i += 1
                else:
                    # No next chunk to merge with, skip incomplete
                    i += 1
        
        # Create contexts
        for idx, chunk in enumerate(validated_chunks):
            contexts.append({
                "context": chunk,
                "source_pdf": source_pdf,
                "related_chunks": []  # Can be enhanced with semantic linking
            })
        
        return contexts
    
    def process_multiple_texts(self, texts: Dict[str, str]) -> List[Dict]:
        """
        Process multiple texts into contexts.
        
        Args:
            texts: Dictionary mapping filename to text
        
        Returns:
            List of context dictionaries with IDs
        """
        all_contexts = []
        ctx_id = 0
        
        for filename, text in texts.items():
            source_pdf = filename.replace(".txt", ".pdf") if filename.endswith(".txt") else filename
            contexts = self.process_text(text, source_pdf=source_pdf)
            
            for ctx in contexts:
                ctx["id"] = ctx_id
                all_contexts.append(ctx)
                ctx_id += 1
        
        return all_contexts
