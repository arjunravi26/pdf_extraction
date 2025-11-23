# PDF Key-Value Extraction System

A production-ready system for extracting key-value pairs from PDF documents using LLMs (8B or smaller models). Handles variations in key terminology, large documents, and provides structured output.

## Features

- **Intelligent PDF Extraction**: Preserves document structure and layout using multiple extraction backends
- **Fuzzy Key Matching**: Handles variations in key terminology (e.g., "geo area" vs "location", "geographic area")
- **Large Document Support**: Efficiently processes PDFs up to 21 pages (15-50k tokens) with intelligent chunking
- **Small Model Support**: Optimized for 8B or smaller LLMs (Llama 3.1 8B, Mistral 7B, Qwen 2.5 7B, Phi-3)
- **Multiple LLM Providers**: Supports Ollama (local), HuggingFace (transformers), and OpenAI-compatible APIs
- **Structured Output**: Extracts data in consistent JSON format with metadata and statistics
- **Production Ready**: Comprehensive error handling, logging, and configuration management

## Quick Start

### Installation

```bash
# Clone or navigate to project
cd "PDF Extractor"

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Setup LLM Provider

**Option 1: Ollama (Recommended for Local Models)**
```bash
# Install Ollama from https://ollama.ai
# Pull a model
ollama pull llama3.1:8b
```

**Option 2: HuggingFace**
```bash
# Models will be downloaded automatically on first use
# Recommended: mistralai/Mistral-7B-Instruct-v0.2
```

**Option 3: OpenAI-Compatible API**
```bash
# Set API key in .env file
```

### Configuration

1. Copy `.env.example` to `.env`
2. Configure your LLM provider:
```env
LLM_PROVIDER=ollama
LLM_MODEL=llama3.1:8b
```

### Basic Usage

```python
from extractor import PDFExtractor

# Initialize extractor
extractor = PDFExtractor()

# Extract with expected keys (optional)
result = extractor.extract(
    pdf_path="document.pdf",
    expected_keys=["geo area", "date", "name", "value"],
    context="This is a financial document"
)

# Access results
print(f"Found {result['statistics']['total_keys']} keys")
for key_data in result['keys_list']:
    print(f"{key_data['key']}: {key_data['values']}")

# Or get table format
table = extractor.extract_to_table_format("document.pdf")
print(table)
```

### Run Example

```bash
python example_usage.py
```

## Architecture

The system consists of modular components:

- **`pdf_processor.py`**: PDF text extraction with layout preservation (unstructured/pdfplumber/pypdf)
- **`chunker.py`**: Intelligent chunking for large documents (page-aware, token-based)
- **`llm_client.py`**: LLM integration (Ollama/HuggingFace/OpenAI) with unified interface
- **`key_matcher.py`**: Fuzzy key matching and synonym handling
- **`extractor.py`**: Main extraction service orchestrating the pipeline
- **`config.py`**: Configuration management with environment variables
- **`utils.py`**: Utility functions for result validation and export

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed design documentation.

## Output Format

The system extracts data in this format:

```
Key    Category1    Category2    ...
key1   val1         val2
key2   val3         val4
...
```

JSON output structure:
```json
{
  "keys": {
    "normalized_key": {
      "key": "normalized_key",
      "values": ["val1", "val2"],
      "categories": ["cat1"],
      "raw_keys": ["raw_key1", "raw_key2"]
    }
  },
  "keys_list": [...],
  "metadata": {
    "num_pages": 21,
    "extraction_method": "unstructured",
    "llm_model": "llama3.1:8b"
  },
  "statistics": {
    "total_keys": 10,
    "total_values": 25,
    "keys_with_multiple_values": 3
  }
}
```

## Advanced Usage

### Custom Key Synonyms

Edit `key_matcher.py` to add domain-specific synonyms:
```python
self.synonym_map = {
    "your_key": {"variation1", "variation2", "synonym"},
    ...
}
```

### Export Results

```python
from utils import export_to_json, export_to_csv

export_to_json(result, "output.json")
export_to_csv(result, "output.csv")
```

### Processing Multiple PDFs

```python
from utils import merge_extraction_results

results = []
for pdf_path in pdf_files:
    result = extractor.extract(pdf_path)
    results.append(result)

merged = merge_extraction_results(results)
```

## Configuration Options

See `.env.example` for all available options:

- **LLM Settings**: Provider, model, API keys, temperature
- **Processing**: Chunk size, overlap, token limits
- **Extraction**: Fuzzy matching, confidence threshold
- **PDF**: OCR, layout preservation

## Documentation

- [SETUP.md](SETUP.md): Detailed setup instructions
- [ARCHITECTURE.md](ARCHITECTURE.md): System architecture and design decisions
- [example_usage.py](example_usage.py): Complete usage examples

## Requirements

- Python 3.8+
- See `requirements.txt` for dependencies
- LLM provider setup (Ollama/HuggingFace/OpenAI)

## Model Recommendations

### Best Accuracy (8B range)
- Llama 3.1 8B
- Mistral 7B
- Qwen 2.5 7B

### Best Speed
- Phi-3 Mini (3.8B)
- Qwen 2.5 1.5B

### Best for API
- GPT-4o-mini
- Claude Haiku

## Troubleshooting

See [SETUP.md](SETUP.md) for troubleshooting guide.

## License

This project is provided as-is for PDF extraction use cases.

