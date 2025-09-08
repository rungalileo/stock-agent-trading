from __future__ import annotations
import os
import json
import faiss
import pickle
import numpy as np
from typing import List, Dict, Any, Optional
from pathlib import Path
from openai import OpenAI
from dataclasses import dataclass

@dataclass
class RAGDocument:
    doc_id: str
    text: str
    metadata: Dict[str, Any]
    embedding: Optional[np.ndarray] = None

class RAGHandler:
    def __init__(
        self,
        knowledge_path: str = "knowledge/files",
        index_path: str = "knowledge/rag_index",
        embedding_model: str = "text-embedding-3-small",
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        self.knowledge_path = Path(knowledge_path)
        self.index_path = Path(index_path)
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        self.client = OpenAI()
        self.index: Optional[faiss.IndexFlatIP] = None
        self.documents: List[RAGDocument] = []
        
        # Create index directory if it doesn't exist
        self.index_path.mkdir(exist_ok=True)
        
    def load_knowledge_files(self) -> List[RAGDocument]:
        """Load and parse all knowledge files from the knowledge directory."""
        documents = []
        
        if not self.knowledge_path.exists():
            raise ValueError(f"Knowledge path {self.knowledge_path} does not exist")
        
        for file_path in self.knowledge_path.glob("*"):
            if file_path.is_file():
                if file_path.suffix == '.json':
                    docs = self._load_json_file(file_path)
                    documents.extend(docs)
                elif file_path.suffix == '.txt':
                    docs = self._load_text_file(file_path)
                    documents.extend(docs)
                elif file_path.suffix == '.jsonl':
                    docs = self._load_jsonl_file(file_path)
                    documents.extend(docs)
                    
        return documents
    
    def _load_json_file(self, file_path: Path) -> List[RAGDocument]:
        """Load structured JSON files."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        documents = []
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and 'text' in item:
                    doc_id = item.get('doc_id', f"{file_path.stem}_{len(documents)}")
                    metadata = {k: v for k, v in item.items() if k != 'text'}
                    metadata['source_file'] = str(file_path)
                    
                    documents.append(RAGDocument(
                        doc_id=doc_id,
                        text=item['text'],
                        metadata=metadata
                    ))
        
        return documents
    
    def _load_text_file(self, file_path: Path) -> List[RAGDocument]:
        """Load plain text files and chunk them."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        chunks = self._chunk_text(content)
        documents = []
        
        for i, chunk in enumerate(chunks):
            documents.append(RAGDocument(
                doc_id=f"{file_path.stem}_chunk_{i}",
                text=chunk,
                metadata={
                    'source_file': str(file_path),
                    'chunk_index': i,
                    'total_chunks': len(chunks)
                }
            ))
        
        return documents
    
    def _load_jsonl_file(self, file_path: Path) -> List[RAGDocument]:
        """Load JSONL files line by line."""
        documents = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f):
                if line.strip():
                    item = json.loads(line)
                    if 'text' in item or 'content' in item:
                        text_field = 'text' if 'text' in item else 'content'
                        doc_id = item.get('doc_id', f"{file_path.stem}_line_{line_num}")
                        metadata = {k: v for k, v in item.items() if k != text_field}
                        metadata['source_file'] = str(file_path)
                        metadata['line_number'] = line_num
                        
                        documents.append(RAGDocument(
                            doc_id=doc_id,
                            text=item[text_field],
                            metadata=metadata
                        ))
        
        return documents
    
    def _chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunks.append(' '.join(chunk_words))
            
            if i + self.chunk_size >= len(words):
                break
        
        return chunks
    
    def get_embedding(self, text: str) -> np.ndarray:
        """Get embedding for a piece of text using OpenAI API."""
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return np.array(response.data[0].embedding)
    
    def build_index(self, force_rebuild: bool = False) -> None:
        """Build or load the FAISS index."""
        index_file = self.index_path / "faiss.index"
        docs_file = self.index_path / "documents.pkl"
        
        # Check if index exists and force_rebuild is False
        if not force_rebuild and index_file.exists() and docs_file.exists():
            print("Loading existing FAISS index...")
            self.index = faiss.read_index(str(index_file))
            with open(docs_file, 'rb') as f:
                self.documents = pickle.load(f)
            print(f"Loaded index with {len(self.documents)} documents")
            return
        
        print("Building new FAISS index...")
        
        # Load all knowledge files
        self.documents = self.load_knowledge_files()
        
        if not self.documents:
            raise ValueError("No documents found to index")
        
        # Generate embeddings for all documents
        embeddings = []
        for i, doc in enumerate(self.documents):
            print(f"Processing document {i+1}/{len(self.documents)}: {doc.doc_id}")
            embedding = self.get_embedding(doc.text)
            doc.embedding = embedding
            embeddings.append(embedding)
        
        # Create FAISS index
        embedding_dim = len(embeddings[0])
        self.index = faiss.IndexFlatIP(embedding_dim)  # Inner product for cosine similarity
        
        # Normalize embeddings for cosine similarity
        embeddings_matrix = np.vstack(embeddings).astype('float32')
        faiss.normalize_L2(embeddings_matrix)
        
        # Add to index
        self.index.add(embeddings_matrix)
        
        # Save index and documents
        faiss.write_index(self.index, str(index_file))
        with open(docs_file, 'wb') as f:
            pickle.dump(self.documents, f)
        
        print(f"Built and saved FAISS index with {len(self.documents)} documents")
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant documents using the query."""
        if self.index is None:
            raise ValueError("Index not built. Call build_index() first.")
        
        # Get query embedding
        query_embedding = self.get_embedding(query)
        query_vector = np.array([query_embedding]).astype('float32')
        faiss.normalize_L2(query_vector)
        
        # Search
        scores, indices = self.index.search(query_vector, top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                results.append({
                    'doc_id': doc.doc_id,
                    'text': doc.text,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
        
        return results
    
    def get_user_profile_context(self, user_id: str, query: str = None) -> str:
        """Get combined user profile context from RAG search."""
        if query is None:
            query = f"user profile information goals preferences risk tolerance investment strategy for {user_id}"
        
        # Search for relevant documents
        results = self.search(query, top_k=10)
        
        # Combine results into context
        context_parts = []
        context_parts.append(f"# User Profile Context for {user_id}\n")
        
        for result in results:
            metadata = result['metadata']
            source_info = f"Source: {metadata.get('source_file', 'unknown')}"
            
            if 'doc_type' in metadata:
                source_info += f" ({metadata['doc_type']})"
            
            context_parts.append(f"## {result['doc_id']} - Score: {result['score']:.3f}")
            context_parts.append(f"{source_info}")
            context_parts.append(f"{result['text']}\n")
        
        return "\n".join(context_parts)


class UserProfileRAG:
    """Specialized RAG handler for user profiles."""
    
    def __init__(self, knowledge_path: str = "knowledge/files"):
        self.rag_handler = RAGHandler(knowledge_path=knowledge_path)
        
    def initialize(self, force_rebuild: bool = False):
        """Initialize the RAG system."""
        self.rag_handler.build_index(force_rebuild=force_rebuild)
    
    def get_profile_context(self, user_id: str) -> str:
        """Get comprehensive user profile context."""
        # Multiple targeted searches to get comprehensive context
        searches = [
            f"user profile background risk tolerance investment style for {user_id}",
            f"investment goals financial objectives timeline for {user_id}",
            f"sector preferences technology stocks energy financial sectors for {user_id}",
            f"trading history performance lessons learned for {user_id}"
        ]
        
        all_results = []
        seen_doc_ids = set()
        
        for search_query in searches:
            results = self.rag_handler.search(search_query, top_k=3)
            for result in results:
                if result['doc_id'] not in seen_doc_ids:
                    all_results.append(result)
                    seen_doc_ids.add(result['doc_id'])
        
        # Sort by score and take top results
        all_results.sort(key=lambda x: x['score'], reverse=True)
        top_results = all_results[:8]  # Limit to prevent context overflow
        
        # Build comprehensive context
        context_parts = [
            f"# Comprehensive User Profile: {user_id}",
            "This profile is built from retrieved knowledge documents:\n"
        ]
        
        for result in top_results:
            metadata = result['metadata']
            doc_type = metadata.get('doc_type', 'general')
            
            context_parts.append(f"## {doc_type.title()} Information (Score: {result['score']:.3f})")
            context_parts.append(result['text'])
            context_parts.append("")  # Empty line for separation
        
        return "\n".join(context_parts)