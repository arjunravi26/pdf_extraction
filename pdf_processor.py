"""PDF text extraction with layout preservation."""
import io
from typing import Optional, Dict, Any, Union
from pathlib import Path
from loguru import logger

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber not available, falling back to pypdf")

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False
    logger.error("Neither pdfplumber nor pypdf available")

try:
    from unstructured.partition.pdf import partition_pdf
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False
    logger.warning("unstructured library not available")


class PDFProcessor:
    """Extract text from PDF documents with layout preservation."""
    
    def __init__(self, preserve_layout: bool = True, use_ocr: bool = False):
        """
        Initialize PDF processor.
        
        Args:
            preserve_layout: Whether to preserve document layout
            use_ocr: Whether to use OCR for scanned PDFs
        """
        self.preserve_layout = preserve_layout
        self.use_ocr = use_ocr
    
    def extract_text(self, pdf_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Extract text from PDF with metadata.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with 'text', 'pages', 'metadata', and 'layout_info'
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        logger.info(f"Extracting text from PDF: {pdf_path}")
        
        # Try unstructured first for better layout preservation
        if UNSTRUCTURED_AVAILABLE and self.preserve_layout:
            try:
                return self._extract_with_unstructured(pdf_path)
            except Exception as e:
                logger.warning(f"Unstructured extraction failed: {e}, falling back")
        
        # Fallback to pdfplumber
        if PDFPLUMBER_AVAILABLE:
            try:
                return self._extract_with_pdfplumber(pdf_path)
            except Exception as e:
                logger.warning(f"PDFPlumber extraction failed: {e}, falling back")
        
        # Final fallback to pypdf
        if PYPDF_AVAILABLE:
            return self._extract_with_pypdf(pdf_path)
        
        raise RuntimeError("No PDF extraction library available")
    
    def _extract_with_unstructured(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract using unstructured library."""
        elements = partition_pdf(
            filename=str(pdf_path),
            strategy="hi_res" if self.use_ocr else "fast",
            infer_table_structure=True,
            include_page_breaks=True
        )
        
        pages = {}
        full_text = []
        current_page = 1
        
        for element in elements:
            if hasattr(element, 'metadata') and element.metadata.page_number:
                current_page = element.metadata.page_number
            
            if current_page not in pages:
                pages[current_page] = []
            
            text = str(element)
            if text.strip():
                pages[current_page].append({
                    'text': text,
                    'type': element.category if hasattr(element, 'category') else 'text',
                    'metadata': element.metadata.to_dict() if hasattr(element, 'metadata') else {}
                })
                full_text.append(text)
        
        return {
            'text': '\n\n'.join(full_text),
            'pages': pages,
            'metadata': {
                'num_pages': max(pages.keys()) if pages else 0,
                'extraction_method': 'unstructured'
            },
            'layout_info': {
                'elements': len(elements),
                'preserved_layout': True
            }
        }
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract using pdfplumber library."""
        pages = {}
        full_text = []
        metadata = {}
        
        with pdfplumber.open(pdf_path) as pdf:
            metadata = {
                'num_pages': len(pdf.pages),
                'extraction_method': 'pdfplumber',
                'title': pdf.metadata.get('Title', ''),
                'author': pdf.metadata.get('Author', ''),
            }
            
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    pages[page_num] = [{
                        'text': page_text,
                        'type': 'text',
                        'metadata': {}
                    }]
                    full_text.append(f"--- Page {page_num} ---\n{page_text}")
                
                # Extract tables if any
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        table_text = self._table_to_text(table)
                        if table_text:
                            pages[page_num].append({
                                'text': table_text,
                                'type': 'table',
                                'metadata': {}
                            })
                            full_text.append(table_text)
        
        return {
            'text': '\n\n'.join(full_text),
            'pages': pages,
            'metadata': metadata,
            'layout_info': {
                'preserved_layout': self.preserve_layout
            }
        }
    
    def _extract_with_pypdf(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract using pypdf library (basic fallback)."""
        pages = {}
        full_text = []
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = pypdf.PdfReader(file)
            metadata = {
                'num_pages': len(pdf_reader.pages),
                'extraction_method': 'pypdf',
                'title': pdf_reader.metadata.get('/Title', '') if pdf_reader.metadata else '',
            }
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    pages[page_num] = [{
                        'text': page_text,
                        'type': 'text',
                        'metadata': {}
                    }]
                    full_text.append(f"--- Page {page_num} ---\n{page_text}")
        
        return {
            'text': '\n\n'.join(full_text),
            'pages': pages,
            'metadata': metadata,
            'layout_info': {
                'preserved_layout': False
            }
        }
    
    def _table_to_text(self, table: list) -> str:
        """Convert table to formatted text."""
        if not table:
            return ""
        
        lines = []
        for row in table:
            if row:
                # Filter out None values and join with tabs
                row_text = '\t'.join(str(cell) if cell else '' for cell in row)
                lines.append(row_text)
        
        return '\n'.join(lines)

