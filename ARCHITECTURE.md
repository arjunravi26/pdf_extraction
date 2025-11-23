# System Architecture

## Overview

This PDF extraction system is designed to extract key-value pairs from PDF documents using LLMs (8B or smaller models). It handles variations in key terminology, large documents (15-50k tokens), and provides structured output.

## Architecture Components

### 1. PDF Processor (`pdf_processor.py`)

**Responsibility**: Extract text from PDFs while preserving layout and structure.

**Features**:
- Multiple extraction backends (unstructured, pdfplumber, pypdf)
- Layout preservation for better context
- Table extraction
- Page-level metadata

**Strategy**:
- Tries `unstructured` library first (best layout preservation)
- Falls back to `pdfplumber` (good balance)
- Final fallback to `pypdf` (basic extraction)

### 2. Document Chunker (`chunker.py`)

**Responsibility**: Split large documents into manageable chunks for LLM processing.

**Features**:
- Page-aware chunking (preserves page boundaries)
- Token-based size limits
- Overlap between chunks for context preservation
- Smart paragraph/sentence splitting

**Strategy**:
- Prefers page-based chunking (maintains document structure)
- Falls back to text-based chunking for oversized pages
- Uses tiktoken for accurate token counting

### 3. LLM Client (`llm_client.py`)

**Responsibility**: Interface with various LLM providers.

**Supported Providers**:
- **Ollama**: Local models (Llama 3.1 8B, Mistral 7B, etc.)
- **HuggingFace**: Transformers library (any compatible model)
- **OpenAI**: OpenAI-compatible APIs

**Features**:
- Unified interface across providers
- Structured JSON extraction prompts
- Error handling with fallbacks
- Configurable temperature and token limits

### 4. Key Matcher (`key_matcher.py`)

**Responsibility**: Normalize and match keys with fuzzy matching.

**Features**:
- Synonym mapping for common variations
- Fuzzy string matching (SequenceMatcher)
- Key normalization
- Variation tracking

**Strategy**:
- Direct synonym lookup first
- Fuzzy matching with threshold (default 0.7)
- Preserves original key variations for transparency

### 5. Main Extractor (`extractor.py`)

**Responsibility**: Orchestrate the entire extraction pipeline.

**Pipeline**:
1. Extract text from PDF
2. Chunk document if needed
3. Extract key-values from each chunk using LLM
4. Match and normalize keys
5. Format and return results

**Output Format**:
```python
{
    'keys': {
        'normalized_key': {
            'key': 'normalized_key',
            'values': ['val1', 'val2'],
            'categories': ['cat1'],
            'raw_keys': ['raw_key1', 'raw_key2']
        }
    },
    'keys_list': [...],
    'metadata': {...},
    'statistics': {...}
}
```

## Data Flow

```
PDF File
    ↓
PDF Processor → Extracted Text + Metadata
    ↓
Document Chunker → Chunks (if needed)
    ↓
LLM Client → Raw Key-Value Pairs (per chunk)
    ↓
Key Matcher → Normalized Keys
    ↓
Extractor → Formatted Results
```

## Design Decisions

### Why Multiple PDF Libraries?

- **Unstructured**: Best for complex layouts, tables, structured documents
- **PDFPlumber**: Good balance of features and speed
- **Pypdf**: Reliable fallback, always available

### Why Page-Aware Chunking?

- Preserves document structure
- Easier to trace extracted values back to source
- Better context for LLM (page boundaries are meaningful)

### Why Fuzzy Key Matching?

- Documents use varying terminology
- "Geo area" vs "Location" vs "Geographic Area"
- Synonym mapping + fuzzy matching handles variations

### Why Support Multiple LLM Providers?

- **Ollama**: Best for local, privacy-focused deployments
- **HuggingFace**: Flexible, supports any model
- **OpenAI**: Fast, reliable, good for production

## Performance Considerations

### Token Limits
- Default chunk size: 8000 tokens
- Overlap: 200 tokens
- Handles documents up to 50k tokens efficiently

### Memory Usage
- PDF processing: Minimal (streaming where possible)
- LLM inference: Depends on model size
  - 8B models: ~16GB RAM (FP16) or ~8GB (8-bit quantized)
  - 7B models: ~14GB RAM (FP16) or ~7GB (8-bit quantized)

### Processing Speed
- PDF extraction: ~1-5 seconds per page
- LLM extraction: Depends on model and chunk size
  - Local 8B model: ~10-30 seconds per chunk
  - API-based: ~2-5 seconds per chunk

## Extensibility

### Adding New PDF Extractors
1. Add extraction method to `PDFProcessor`
2. Follow existing pattern (try/except with fallbacks)

### Adding New LLM Providers
1. Add provider check in `LLMClient.__init__`
2. Implement `_init_<provider>` method
3. Implement `_extract_<provider>` method

### Adding New Key Synonyms
1. Update `KeyMatcher._build_synonym_map()`
2. Add entries: `"canonical_key": {"synonym1", "synonym2"}`

### Custom Extraction Prompts
1. Modify `LLMClient._build_extraction_prompt()`
2. Adjust JSON schema in prompt
3. Update `_parse_response()` if schema changes

## Error Handling

- **PDF Extraction**: Multiple fallback libraries
- **LLM Extraction**: Try-catch with logging, returns empty structure on failure
- **Key Matching**: Graceful degradation (returns cleaned original if no match)
- **Chunking**: Handles edge cases (empty docs, oversized pages)

## Logging

Uses `loguru` for structured logging:
- Info: Normal operations
- Warning: Fallbacks, missing keys
- Error: Failures with stack traces

## Configuration

All settings in `config.py` using Pydantic Settings:
- Environment variable support (`.env` file)
- Type validation
- Default values
- Documentation

