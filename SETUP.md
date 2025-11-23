# Setup Guide

## Prerequisites

- Python 3.8 or higher
- pip package manager

## Installation

1. **Clone or navigate to the project directory**

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install spaCy language model (optional, for better NLP)**
   ```bash
   python -m spacy download en_core_web_sm
   ```

## LLM Provider Setup

### Option 1: Ollama (Recommended for Local 8B Models)

1. **Install Ollama**
   - Download from: https://ollama.ai
   - Follow installation instructions for your OS

2. **Pull a model (8B or smaller)**
   ```bash
   ollama pull llama3.1:8b
   # or
   ollama pull mistral:7b
   # or
   ollama pull qwen2.5:7b
   ```

3. **Configure `.env` file**
   ```env
   LLM_PROVIDER=ollama
   LLM_MODEL=llama3.1:8b
   ```

### Option 2: HuggingFace

1. **Install transformers and torch**
   ```bash
   pip install transformers torch accelerate
   ```

2. **Configure `.env` file**
   ```env
   LLM_PROVIDER=huggingface
   LLM_MODEL=mistralai/Mistral-7B-Instruct-v0.2
   # or
   LLM_MODEL=microsoft/Phi-3-mini-4k-instruct
   ```

   Note: First run will download the model (several GB).

### Option 3: OpenAI-Compatible API

1. **Get API key from your provider**

2. **Configure `.env` file**
   ```env
   LLM_PROVIDER=openai
   LLM_MODEL=gpt-4o-mini
   LLM_API_KEY=your_api_key_here
   LLM_BASE_URL=https://api.openai.com/v1
   ```

## Configuration

1. **Copy example environment file**
   ```bash
   cp .env.example .env
   ```

2. **Edit `.env` with your settings**
   - Set `LLM_PROVIDER` and `LLM_MODEL`
   - Adjust chunk sizes if needed
   - Configure other options

## Usage

### Basic Usage

```python
from pdf_extractor import PDFExtractor

extractor = PDFExtractor()
result = extractor.extract("path/to/document.pdf")
print(result)
```

### With Expected Keys

```python
extractor = PDFExtractor()
result = extractor.extract(
    pdf_path="document.pdf",
    expected_keys=["geo area", "date", "name", "value"],
    context="This is a financial document"
)
```

### Table Format Output

```python
table = extractor.extract_to_table_format("document.pdf")
print(table)
```

### Run Example

```bash
python example_usage.py
```

## Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Check model is available: `ollama list`
- Verify model name matches `.env` configuration

### Memory Issues with HuggingFace
- Use smaller models (Phi-3-mini, Qwen2.5-1.5B)
- Enable quantization: Add to code:
  ```python
  from transformers import BitsAndBytesConfig
  quantization_config = BitsAndBytesConfig(load_in_8bit=True)
  ```

### PDF Extraction Issues
- For scanned PDFs, set `USE_OCR=true` in `.env`
- Ensure PDF is not password-protected
- Try different PDF libraries if extraction fails

### Large Document Processing
- Reduce `MAX_CHUNK_SIZE` in `.env` if hitting token limits
- Increase `CHUNK_OVERLAP` for better context preservation

## Performance Tips

1. **For faster processing**: Use smaller models or API-based solutions
2. **For better accuracy**: Use larger models or fine-tune on your domain
3. **For large batches**: Process multiple PDFs in parallel
4. **For memory efficiency**: Use quantization with HuggingFace models

## Model Recommendations

### Best for Accuracy (8B range)
- Llama 3.1 8B
- Mistral 7B
- Qwen 2.5 7B

### Best for Speed
- Phi-3 Mini (3.8B)
- Qwen 2.5 1.5B

### Best for API
- GPT-4o-mini
- Claude Haiku
- Any OpenAI-compatible API

