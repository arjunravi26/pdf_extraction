"""Intelligent chunking for large PDF documents."""
from typing import List, Dict, Any
import tiktoken
from loguru import logger


class DocumentChunker:
    """Chunk large documents for LLM processing."""
    
    def __init__(
        self,
        max_chunk_size: int = 8000,
        chunk_overlap: int = 200,
        encoding_name: str = "cl100k_base"  # Used by GPT-4, good for most models
    ):
        """
        Initialize document chunker.
        
        Args:
            max_chunk_size: Maximum tokens per chunk
            chunk_overlap: Overlap tokens between chunks
            encoding_name: Tokenizer encoding name
        """
        self.max_chunk_size = max_chunk_size
        self.chunk_overlap = chunk_overlap
        
        try:
            self.encoding = tiktoken.get_encoding(encoding_name)
        except Exception as e:
            logger.warning(f"Failed to load encoding {encoding_name}: {e}, using approximate")
            self.encoding = None
    
    def chunk_document(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunk document into smaller pieces.
        
        Args:
            document: Document dict with 'text', 'pages', 'metadata'
            
        Returns:
            List of chunk dictionaries
        """
        text = document.get('text', '')
        pages = document.get('pages', {})
        
        if not text:
            logger.warning("Empty document, returning empty chunks")
            return []
        
        # If document is small enough, return as single chunk
        num_tokens = self._count_tokens(text)
        if num_tokens <= self.max_chunk_size:
            logger.info(f"Document fits in single chunk ({num_tokens} tokens)")
            return [{
                'text': text,
                'chunk_index': 0,
                'start_token': 0,
                'end_token': num_tokens,
                'pages': list(pages.keys()) if pages else [],
                'metadata': document.get('metadata', {})
            }]
        
        # Chunk by pages first (preserves structure)
        if pages:
            chunks = self._chunk_by_pages(pages, document.get('metadata', {}))
        else:
            # Fallback to text-based chunking
            chunks = self._chunk_by_text(text, document.get('metadata', {}))
        
        logger.info(f"Document chunked into {len(chunks)} chunks")
        return chunks
    
    def _chunk_by_pages(self, pages: Dict[int, List[Dict]], metadata: Dict) -> List[Dict[str, Any]]:
        """Chunk document by pages, preserving page boundaries."""
        chunks = []
        current_chunk_text = []
        current_chunk_pages = []
        current_tokens = 0
        chunk_index = 0
        
        for page_num in sorted(pages.keys()):
            page_elements = pages[page_num]
            page_text = '\n\n'.join(elem['text'] for elem in page_elements)
            page_tokens = self._count_tokens(page_text)
            
            # If single page exceeds chunk size, split it
            if page_tokens > self.max_chunk_size:
                # Save current chunk if any
                if current_chunk_text:
                    chunks.append(self._create_chunk(
                        current_chunk_text,
                        current_chunk_pages,
                        chunk_index,
                        metadata
                    ))
                    chunk_index += 1
                    current_chunk_text = []
                    current_chunk_pages = []
                    current_tokens = 0
                
                # Split large page
                page_chunks = self._chunk_by_text(page_text, metadata, page_num)
                chunks.extend(page_chunks)
                continue
            
            # Check if adding this page would exceed chunk size
            if current_tokens + page_tokens > self.max_chunk_size and current_chunk_text:
                # Save current chunk
                chunks.append(self._create_chunk(
                    current_chunk_text,
                    current_chunk_pages,
                    chunk_index,
                    metadata
                ))
                chunk_index += 1
                
                # Start new chunk with overlap
                if chunks and self.chunk_overlap > 0:
                    overlap_text = self._get_overlap_text(chunks[-1]['text'])
                    current_chunk_text = [overlap_text]
                    current_tokens = self._count_tokens(overlap_text)
                else:
                    current_chunk_text = []
                    current_tokens = 0
                current_chunk_pages = []
            
            # Add page to current chunk
            current_chunk_text.append(page_text)
            current_chunk_pages.append(page_num)
            current_tokens += page_tokens
        
        # Add final chunk
        if current_chunk_text:
            chunks.append(self._create_chunk(
                current_chunk_text,
                current_chunk_pages,
                chunk_index,
                metadata
            ))
        
        return chunks
    
    def _chunk_by_text(self, text: str, metadata: Dict, page_num: int = None) -> List[Dict[str, Any]]:
        """Chunk text by tokens when page-based chunking isn't suitable."""
        chunks = []
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        current_chunk = []
        current_tokens = 0
        chunk_index = 0
        
        for para in paragraphs:
            para_tokens = self._count_tokens(para)
            
            # If paragraph is too large, split by sentences
            if para_tokens > self.max_chunk_size:
                # Save current chunk
                if current_chunk:
                    chunks.append({
                        'text': '\n\n'.join(current_chunk),
                        'chunk_index': chunk_index,
                        'pages': [page_num] if page_num else [],
                        'metadata': metadata
                    })
                    chunk_index += 1
                    current_chunk = []
                    current_tokens = 0
                
                # Split paragraph
                sentences = para.split('. ')
                for sentence in sentences:
                    sent_tokens = self._count_tokens(sentence)
                    if current_tokens + sent_tokens > self.max_chunk_size and current_chunk:
                        chunks.append({
                            'text': '\n\n'.join(current_chunk),
                            'chunk_index': chunk_index,
                            'pages': [page_num] if page_num else [],
                            'metadata': metadata
                        })
                        chunk_index += 1
                        current_chunk = []
                        current_tokens = 0
                    current_chunk.append(sentence)
                    current_tokens += sent_tokens
                continue
            
            # Check if adding paragraph exceeds chunk size
            if current_tokens + para_tokens > self.max_chunk_size and current_chunk:
                chunks.append({
                    'text': '\n\n'.join(current_chunk),
                    'chunk_index': chunk_index,
                    'pages': [page_num] if page_num else [],
                    'metadata': metadata
                })
                chunk_index += 1
                
                # Start new chunk with overlap
                if chunks and self.chunk_overlap > 0:
                    overlap_text = self._get_overlap_text(chunks[-1]['text'])
                    current_chunk = [overlap_text]
                    current_tokens = self._count_tokens(overlap_text)
                else:
                    current_chunk = []
                    current_tokens = 0
            
            current_chunk.append(para)
            current_tokens += para_tokens
        
        # Add final chunk
        if current_chunk:
            chunks.append({
                'text': '\n\n'.join(current_chunk),
                'chunk_index': chunk_index,
                'pages': [page_num] if page_num else [],
                'metadata': metadata
            })
        
        return chunks
    
    def _create_chunk(
        self,
        text_parts: List[str],
        pages: List[int],
        chunk_index: int,
        metadata: Dict
    ) -> Dict[str, Any]:
        """Create a chunk dictionary."""
        chunk_text = '\n\n'.join(text_parts)
        return {
            'text': chunk_text,
            'chunk_index': chunk_index,
            'start_token': 0,  # Could be calculated if needed
            'end_token': self._count_tokens(chunk_text),
            'pages': pages,
            'metadata': metadata
        }
    
    def _get_overlap_text(self, text: str, max_overlap_tokens: int = None) -> str:
        """Get overlap text from end of previous chunk."""
        if max_overlap_tokens is None:
            max_overlap_tokens = self.chunk_overlap
        
        # Split into sentences and take last N tokens
        sentences = text.split('. ')
        overlap_sentences = []
        overlap_tokens = 0
        
        for sentence in reversed(sentences):
            sent_tokens = self._count_tokens(sentence)
            if overlap_tokens + sent_tokens > max_overlap_tokens:
                break
            overlap_sentences.insert(0, sentence)
            overlap_tokens += sent_tokens
        
        return '. '.join(overlap_sentences)
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.encoding:
            return len(self.encoding.encode(text))
        else:
            # Approximate: 1 token ≈ 4 characters
            return len(text) // 4

