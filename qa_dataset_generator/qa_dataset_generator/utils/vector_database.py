"""
Vector Database - Stores and searches embeddings for fast similarity search.
"""

from typing import List, Dict, Optional, Tuple
import numpy as np
from collections import defaultdict


class VectorDatabase:
    """In-memory vector database for storing and searching embeddings."""
    
    def __init__(self):
        """Initialize empty vector database."""
        self.embeddings = []  # List of embedding vectors
        self.chunk_data = []  # List of chunk metadata
        self.index = {}  # Index mapping chunk_id to position
    
    def add(self, chunk_id: int, embedding: np.ndarray, chunk_text: str, metadata: Optional[Dict] = None):
        """
        Add a chunk embedding to the database.
        
        Args:
            chunk_id: Unique identifier for the chunk
            embedding: Embedding vector (numpy array)
            chunk_text: Original chunk text
            metadata: Optional metadata (source_pdf, etc.)
        """
        # Convert to numpy array if needed
        if not isinstance(embedding, np.ndarray):
            embedding = np.array(embedding)
        
        # Normalize embedding for cosine similarity
        embedding = embedding / (np.linalg.norm(embedding) + 1e-10)
        
        position = len(self.embeddings)
        self.embeddings.append(embedding)
        self.chunk_data.append({
            'chunk_id': chunk_id,
            'text': chunk_text,
            'metadata': metadata or {}
        })
        self.index[chunk_id] = position
    
    def search(self, query_embedding: np.ndarray, top_k: int = 5, similarity_threshold: float = 0.7) -> List[Dict]:
        """
        Search for similar chunks using cosine similarity.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of top results to return
            similarity_threshold: Minimum similarity score
        
        Returns:
            List of similar chunks with similarity scores
        """
        if len(self.embeddings) == 0:
            return []
        
        # Convert to numpy array if needed
        if not isinstance(query_embedding, np.ndarray):
            query_embedding = np.array(query_embedding)
        
        # Normalize query embedding
        query_embedding = query_embedding / (np.linalg.norm(query_embedding) + 1e-10)
        
        # Calculate cosine similarity with all embeddings
        embeddings_matrix = np.array(self.embeddings)
        similarities = np.dot(embeddings_matrix, query_embedding)
        
        # Get top-K most similar
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            similarity = float(similarities[idx])
            if similarity >= similarity_threshold:
                chunk_info = self.chunk_data[idx].copy()
                chunk_info['similarity'] = similarity
                results.append(chunk_info)
        
        return results
    
    def get_chunk(self, chunk_id: int) -> Optional[Dict]:
        """Get chunk data by ID."""
        if chunk_id in self.index:
            position = self.index[chunk_id]
            return self.chunk_data[position].copy()
        return None
    
    def get_all_chunks(self) -> List[Dict]:
        """Get all chunks in the database."""
        return [chunk.copy() for chunk in self.chunk_data]
    
    def size(self) -> int:
        """Get number of chunks in database."""
        return len(self.embeddings)
    
    def clear(self):
        """Clear all data from database."""
        self.embeddings = []
        self.chunk_data = []
        self.index = {}
