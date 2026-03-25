"""
Similarity Search Engine - Finds similar chunks using embeddings.
"""

from typing import List, Dict, Optional
import numpy as np
from .vector_database import VectorDatabase
from .embedding_generator import EmbeddingGenerator


class SimilaritySearchEngine:
    """Engine for finding similar chunks using embeddings."""
    
    def __init__(self, embedding_model: str = 'all-MiniLM-L6-v2'):
        """
        Initialize Similarity Search Engine.
        
        Args:
            embedding_model: Sentence transformer model name
        """
        self.embedding_generator = EmbeddingGenerator(embedding_model)
        self.vector_database = VectorDatabase()
        self.chunk_embeddings = {}  # Store embeddings by chunk_id for fast retrieval
        self.is_indexed = False
    
    def index_chunks(self, chunks: List[Dict]) -> None:
        """
        Index all chunks in the vector database.
        
        Args:
            chunks: List of chunk dictionaries with 'id', 'context', and optional 'metadata'
        """
        print(f"[*] Indexing {len(chunks)} chunks...")
        
        # Extract texts for batch processing
        texts = [chunk.get('context', chunk.get('text', '')) for chunk in chunks]
        
        # Generate embeddings in batch
        embeddings = self.embedding_generator.generate_embeddings_batch(texts)
        
        # Store embeddings with chunks for later retrieval
        self.chunk_embeddings = {}
        
        # Add to vector database
        for i, chunk in enumerate(chunks):
            chunk_id = chunk.get('id', i)
            chunk_text = chunk.get('context', chunk.get('text', ''))
            metadata = chunk.get('metadata', {})
            
            # Add source_pdf if available
            if 'source_pdf' in chunk:
                metadata['source_pdf'] = chunk['source_pdf']
            
            # Store embedding for this chunk
            self.chunk_embeddings[chunk_id] = embeddings[i]
            
            self.vector_database.add(
                chunk_id=chunk_id,
                embedding=embeddings[i],
                chunk_text=chunk_text,
                metadata=metadata
            )
        
        self.is_indexed = True
        print(f"[✓] Indexed {len(chunks)} chunks in vector database")
    
    def find_similar_chunks(
        self,
        chunk_id: int,
        top_k: int = 5,
        similarity_threshold: float = 0.7,
        exclude_self: bool = True
    ) -> List[Dict]:
        """
        Find similar chunks for a given chunk.
        
        Args:
            chunk_id: ID of the chunk to find similar chunks for
            top_k: Number of similar chunks to return
            similarity_threshold: Minimum similarity score
            exclude_self: Whether to exclude the chunk itself from results
        
        Returns:
            List of similar chunks with similarity scores
        """
        if not self.is_indexed:
            raise ValueError("Chunks must be indexed first. Call index_chunks() before searching.")
        
        # Get the chunk's embedding
        chunk_data = self.vector_database.get_chunk(chunk_id)
        if not chunk_data:
            return []
        
        # Get embedding for this chunk (we need to regenerate it or store it)
        # For now, we'll search using the stored embedding
        # In a real implementation, we'd store embeddings with chunks
        
        # Get all chunks and find similar ones
        all_chunks = self.vector_database.get_all_chunks()
        chunk_text = chunk_data['text']
        
        # Generate embedding for query chunk
        query_embedding = self.embedding_generator.generate_embedding(chunk_text)
        
        # Search for similar chunks
        results = self.vector_database.search(
            query_embedding=query_embedding,
            top_k=top_k + 1 if exclude_self else top_k,  # +1 to account for excluding self
            similarity_threshold=similarity_threshold
        )
        
        # Exclude self if requested
        if exclude_self:
            results = [r for r in results if r['chunk_id'] != chunk_id]
            results = results[:top_k]
        
        return results
    
    def find_similar_chunks_by_text(
        self,
        text: str,
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ) -> List[Dict]:
        """
        Find similar chunks for a given text (useful for question-based search).
        
        Args:
            text: Query text
            top_k: Number of similar chunks to return
            similarity_threshold: Minimum similarity score
        
        Returns:
            List of similar chunks with similarity scores
        """
        if not self.is_indexed:
            raise ValueError("Chunks must be indexed first. Call index_chunks() before searching.")
        
        # Generate embedding for query text
        query_embedding = self.embedding_generator.generate_embedding(text)
        
        # Search for similar chunks
        results = self.vector_database.search(
            query_embedding=query_embedding,
            top_k=top_k,
            similarity_threshold=similarity_threshold
        )
        
        return results
    
    def get_database_size(self) -> int:
        """Get number of chunks in database."""
        return self.vector_database.size()
    
    def clear(self):
        """Clear the vector database."""
        self.vector_database.clear()
        self.chunk_embeddings = {}
        self.is_indexed = False
