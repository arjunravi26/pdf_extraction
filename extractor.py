"""Main PDF extraction service."""
from typing import Dict, Any, List, Optional
from pathlib import Path
from loguru import logger

from pdf_processor import PDFProcessor
from chunker import DocumentChunker
from llm_client import LLMClient
from key_matcher import KeyMatcher
from config import settings
from typing import Union


class PDFExtractor:
    """Main service for extracting key-value pairs from PDFs."""
    
    def __init__(
        self,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        enable_fuzzy_matching: Optional[bool] = None
    ):
        """
        Initialize PDF extractor.
        
        Args:
            llm_provider: LLM provider (overrides config)
            llm_model: LLM model (overrides config)
            enable_fuzzy_matching: Enable fuzzy key matching (overrides config)
        """
        self.pdf_processor = PDFProcessor(
            preserve_layout=settings.preserve_layout,
            use_ocr=settings.use_ocr
        )
        self.chunker = DocumentChunker(
            max_chunk_size=settings.max_chunk_size,
            chunk_overlap=settings.chunk_overlap
        )
        self.llm_client = LLMClient(
            provider=llm_provider,
            model=llm_model,
            temperature=settings.temperature
        )
        self.key_matcher = KeyMatcher(
            enable_fuzzy=enable_fuzzy_matching if enable_fuzzy_matching is not None else settings.enable_fuzzy_matching
        )
    
    def extract(
        self,
        pdf_path: Union[str, Path],
        expected_keys: Optional[List[str]] = None,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract key-value pairs from PDF.
        
        Args:
            pdf_path: Path to PDF file
            expected_keys: Optional list of expected keys
            context: Optional context about the document
            
        Returns:
            Dictionary with extracted data:
            {
                'keys': {normalized_key: {key, values, categories, raw_keys}},
                'metadata': {...},
                'statistics': {...}
            }
        """
        logger.info(f"Starting extraction from: {pdf_path}")
        
        try:
            # Step 1: Extract text from PDF
            document = self.pdf_processor.extract_text(pdf_path)
            logger.info(f"Extracted text: {len(document['text'])} characters, {document['metadata']['num_pages']} pages")
            
            # Step 2: Chunk document if needed
            chunks = self.chunker.chunk_document(document)
            logger.info(f"Document split into {len(chunks)} chunks")
            
            # Step 3: Extract from each chunk
            all_extracted_keys = []
            for chunk in chunks:
                logger.info(f"Processing chunk {chunk['chunk_index'] + 1}/{len(chunks)}")
                extracted = self.llm_client.extract_key_values(
                    text=chunk['text'],
                    context=context,
                    expected_keys=expected_keys
                )
                
                keys = extracted.get('keys', [])
                if keys:
                    # Add chunk metadata to each key
                    for key_item in keys:
                        key_item['chunk_index'] = chunk['chunk_index']
                        key_item['pages'] = chunk.get('pages', [])
                    all_extracted_keys.extend(keys)
            
            # Step 4: Match and normalize keys
            matched_keys = self.key_matcher.match_keys(
                all_extracted_keys,
                expected_keys=expected_keys
            )
            
            # Step 5: Format results
            result = self._format_results(
                matched_keys,
                document,
                chunks,
                expected_keys
            )
            
            logger.info(f"Extraction complete: {len(matched_keys)} unique keys found")
            return result
            
        except Exception as e:
            logger.error(f"Extraction failed: {e}", exc_info=True)
            raise
    
    def _format_results(
        self,
        matched_keys: Dict[str, Dict[str, Any]],
        document: Dict[str, Any],
        chunks: List[Dict[str, Any]],
        expected_keys: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Format extraction results."""
        # Convert to list format for easier consumption
        keys_list = []
        for normalized_key, key_data in matched_keys.items():
            keys_list.append({
                'key': normalized_key,
                'values': key_data['values'],
                'categories': key_data['categories'],
                'raw_variations': key_data['raw_keys']
            })
        
        # Calculate statistics
        total_values = sum(len(key_data['values']) for key_data in matched_keys.values())
        missing_keys = []
        if expected_keys:
            found_keys = set(matched_keys.keys())
            for expected in expected_keys:
                normalized = self.key_matcher.normalize_key(expected)
                if normalized not in found_keys:
                    missing_keys.append(expected)
        
        return {
            'keys': matched_keys,
            'keys_list': keys_list,
            'metadata': {
                'source_file': str(document.get('metadata', {}).get('source', '')),
                'num_pages': document['metadata'].get('num_pages', 0),
                'extraction_method': document['metadata'].get('extraction_method', ''),
                'num_chunks': len(chunks),
                'llm_model': self.llm_client.model,
                'llm_provider': self.llm_client.provider
            },
            'statistics': {
                'total_keys': len(matched_keys),
                'total_values': total_values,
                'keys_with_multiple_values': sum(1 for k in matched_keys.values() if len(k['values']) > 1),
                'missing_expected_keys': missing_keys if expected_keys else []
            }
        }
    
    def extract_to_table_format(
        self,
        pdf_path: Union[str, Path],
        expected_keys: Optional[List[str]] = None,
        context: Optional[str] = None
    ) -> str:
        """
        Extract and format as table (matching user's requested format).
        
        Format:
        Key    Category1    Category2    ...
        key1   val1         val2
        ...
        
        Args:
            pdf_path: Path to PDF file
            expected_keys: Optional list of expected keys
            context: Optional context about the document
            
        Returns:
            Formatted table string
        """
        result = self.extract(pdf_path, expected_keys, context)
        
        # Build table
        lines = []
        
        # Get all unique categories
        all_categories = set()
        for key_data in result['keys'].values():
            all_categories.update(key_data.get('categories', []))
        all_categories = sorted(list(all_categories))
        
        # Header
        header = ['Key'] + all_categories
        lines.append('\t'.join(header))
        lines.append('-' * (len('\t'.join(header))))
        
        # Data rows
        for key_data in result['keys_list']:
            key = key_data['key']
            values = key_data['values']
            categories = key_data.get('categories', [])
            
            # Create row: key followed by values in category order
            row = [key]
            for cat in all_categories:
                # Find values for this category
                cat_values = [v for i, v in enumerate(values) if i < len(categories) and categories[i] == cat]
                row.append(', '.join(str(v) for v in cat_values) if cat_values else '')
            
            lines.append('\t'.join(row))
        
        return '\n'.join(lines)

