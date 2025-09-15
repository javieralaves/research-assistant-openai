"""
Embedding and vector storage module for the Personal Research & Synthesis Assistant.
Handles OpenAI embeddings creation and FAISS-based vector storage/retrieval.
"""

import os
import uuid
import pickle
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import faiss
from openai import OpenAI

class EmbeddingStore:
    """
    FAISS-based vector storage for document embeddings with metadata.
    Manages OpenAI embedding creation and similarity search functionality.
    """
    
    def __init__(self, dimension: int = 1536, index_file: str = "faiss_index.pkl"):
        """
        Initialize the embedding store.
        
        Args:
            dimension (int): Dimension of embeddings (OpenAI text-embedding-ada-002 = 1536)
            index_file (str): File path to persist FAISS index and metadata
        """
        self.dimension = dimension
        self.index_file = index_file
        
        # === FAISS INDEX INITIALIZATION ===
        # Create FAISS index for cosine similarity search
        self.index = faiss.IndexFlatIP(dimension)  # Inner product for normalized vectors = cosine similarity
        
        # Store document metadata alongside embeddings
        self.metadata = {}  # Maps document IDs to metadata dictionaries
        self.doc_ids = []   # Ordered list of document IDs corresponding to index positions
        
        # === OPENAI CLIENT SETUP ===
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required for embeddings")
        self.openai_client = OpenAI(api_key=api_key)
        
        # Load existing index if available
        self._load_index()
    
    def create_embedding(self, text: str) -> List[float]:
        """
        Create embedding for text using OpenAI's embedding model.
        
        Args:
            text (str): Text to embed
            
        Returns:
            List[float]: Embedding vector
            
        Raises:
            Exception: If OpenAI API call fails
        """
        try:
            # === OPENAI EMBEDDINGS API CALL ===
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text.strip()
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except Exception as e:
            raise Exception(f"Failed to create embedding: {e}")
    
    def add_document(self, doc_id: str, text: str, metadata: Dict[str, Any]) -> None:
        """
        Add document to the vector store with embeddings and metadata.
        
        Args:
            doc_id (str): Unique identifier for the document
            text (str): Document text to embed
            metadata (Dict[str, Any]): Associated metadata (topic, summary, timestamp, etc.)
        """
        try:
            # === EMBEDDING CREATION ===
            embedding = self.create_embedding(text)
            
            # Normalize for cosine similarity (required for IndexFlatIP)
            embedding_array = np.array([embedding], dtype=np.float32)
            faiss.normalize_L2(embedding_array)
            
            # === FAISS STORAGE ===
            # Add to FAISS index
            self.index.add(embedding_array)
            
            # Store metadata and document ID
            self.metadata[doc_id] = metadata
            self.doc_ids.append(doc_id)
            
            # === PERSISTENCE ===
            # Save index and metadata to disk
            self._save_index()
            
        except Exception as e:
            raise Exception(f"Failed to add document '{doc_id}': {e}")
    
    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar documents using embedding similarity.
        
        Args:
            query (str): Search query text
            k (int): Number of top results to return
            
        Returns:
            List[Dict[str, Any]]: List of search results with metadata and similarity scores
        """
        try:
            # Return empty list if no documents stored
            if self.index.ntotal == 0:
                return []
            
            # === QUERY EMBEDDING ===
            query_embedding = self.create_embedding(query)
            query_array = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query_array)
            
            # === FAISS SIMILARITY SEARCH ===
            # Limit k to available documents
            actual_k = min(k, self.index.ntotal)
            
            # Search for similar vectors
            scores, indices = self.index.search(query_array, actual_k)
            
            # === RESULT FORMATTING ===
            results = []
            for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                if idx < len(self.doc_ids):  # Valid index
                    doc_id = self.doc_ids[idx]
                    metadata = self.metadata.get(doc_id, {}).copy()
                    
                    # Add similarity score to result
                    result = {
                        "doc_id": doc_id,
                        "similarity_score": float(score),
                        "rank": i + 1,
                        **metadata
                    }
                    results.append(result)
            
            return results
            
        except Exception as e:
            # Return empty list on search failure to allow graceful fallback
            print(f"Search failed: {e}")
            return []
    
    def _save_index(self) -> None:
        """Save FAISS index and metadata to disk."""
        try:
            # === FAISS INDEX SERIALIZATION ===
            data = {
                "index_data": faiss.serialize_index(self.index),
                "metadata": self.metadata,
                "doc_ids": self.doc_ids,
                "dimension": self.dimension
            }
            
            with open(self.index_file, 'wb') as f:
                pickle.dump(data, f)
                
        except Exception as e:
            print(f"Failed to save index: {e}")
    
    def _load_index(self) -> None:
        """Load FAISS index and metadata from disk."""
        try:
            if os.path.exists(self.index_file):
                with open(self.index_file, 'rb') as f:
                    data = pickle.load(f)
                
                # === FAISS INDEX DESERIALIZATION ===
                self.index = faiss.deserialize_index(data["index_data"])
                self.metadata = data.get("metadata", {})
                self.doc_ids = data.get("doc_ids", [])
                
                print(f"Loaded FAISS index with {self.index.ntotal} documents")
                
        except Exception as e:
            print(f"Failed to load index (starting fresh): {e}")
            # Continue with empty index on load failure
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store.
        
        Returns:
            Dict[str, Any]: Statistics including document count, dimension, etc.
        """
        return {
            "document_count": self.index.ntotal,
            "dimension": self.dimension,
            "metadata_count": len(self.metadata),
            "index_file": self.index_file
        }

# === UTILITY FUNCTIONS ===

def generate_doc_id(topic: str) -> str:
    """
    Generate a unique document ID for a research topic.
    
    Args:
        topic (str): Research topic
        
    Returns:
        str: Unique document identifier
    """
    # Create deterministic ID based on topic + random component
    topic_clean = "".join(c.lower() for c in topic if c.isalnum())[:20]
    unique_id = str(uuid.uuid4())[:8]
    return f"{topic_clean}_{unique_id}"