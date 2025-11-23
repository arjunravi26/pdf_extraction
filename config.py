"""Configuration management for PDF extraction system."""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal, Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # LLM Configuration
    llm_provider: Literal["ollama", "huggingface", "openai"] = Field(
        default="ollama",
        description="LLM provider to use"
    )
    llm_model: str = Field(
        default="llama3.1:8b",
        description="Model name/identifier"
    )
    llm_api_key: Optional[str] = Field(
        default=None,
        description="API key for LLM provider (if required)"
    )
    llm_base_url: Optional[str] = Field(
        default=None,
        description="Base URL for LLM API (for OpenAI-compatible APIs)"
    )
    
    # Processing Configuration
    max_chunk_size: int = Field(
        default=8000,
        description="Maximum tokens per chunk"
    )
    chunk_overlap: int = Field(
        default=200,
        description="Overlap tokens between chunks"
    )
    temperature: float = Field(
        default=0.1,
        description="LLM temperature (lower for more consistent extraction)"
    )
    max_tokens: int = Field(
        default=4096,
        description="Maximum tokens in LLM response"
    )
    
    # Extraction Configuration
    enable_fuzzy_matching: bool = Field(
        default=True,
        description="Enable fuzzy key matching"
    )
    confidence_threshold: float = Field(
        default=0.7,
        description="Minimum confidence for extracted values"
    )
    
    # PDF Processing
    use_ocr: bool = Field(
        default=False,
        description="Enable OCR for scanned PDFs"
    )
    preserve_layout: bool = Field(
        default=True,
        description="Preserve document layout during extraction"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

