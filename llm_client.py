"""LLM client for multiple providers (Ollama, HuggingFace, OpenAI)."""
from typing import Dict, Any, Optional, List
from loguru import logger
from config import settings


class LLMClient:
    """Unified LLM client supporting multiple providers."""
    
    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None
    ):
        """
        Initialize LLM client.
        
        Args:
            provider: LLM provider (ollama, huggingface, openai)
            model: Model name/identifier
            temperature: Sampling temperature
        """
        self.provider = provider or settings.llm_provider
        self.model = model or settings.llm_model
        self.temperature = temperature or settings.temperature
        self.max_tokens = settings.max_tokens
        
        self._client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "ollama":
            self._init_ollama()
        elif self.provider == "huggingface":
            self._init_huggingface()
        elif self.provider == "openai":
            self._init_openai()
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _init_ollama(self):
        """Initialize Ollama client."""
        try:
            import ollama
            self._client = ollama
            logger.info(f"Initialized Ollama client with model: {self.model}")
        except ImportError:
            raise ImportError("ollama package not installed. Install with: pip install ollama")
    
    def _init_huggingface(self):
        """Initialize HuggingFace transformers."""
        try:
            from transformers import AutoTokenizer, AutoModelForCausalLM
            import torch
            
            logger.info(f"Loading HuggingFace model: {self.model}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model)
            self.model_obj = AutoModelForCausalLM.from_pretrained(
                self.model,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto",
                low_cpu_mem_usage=True
            )
            logger.info("HuggingFace model loaded successfully")
        except ImportError:
            raise ImportError("transformers package not installed. Install with: pip install transformers torch")
    
    def _init_openai(self):
        """Initialize OpenAI-compatible client."""
        try:
            from openai import OpenAI
            
            self._client = OpenAI(
                api_key=settings.llm_api_key,
                base_url=settings.llm_base_url or "https://api.openai.com/v1"
            )
            logger.info(f"Initialized OpenAI client with model: {self.model}")
        except ImportError:
            raise ImportError("openai package not installed. Install with: pip install openai")
    
    def extract_key_values(
        self,
        text: str,
        context: Optional[str] = None,
        expected_keys: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract key-value pairs from text using LLM.
        
        Args:
            text: Text to extract from
            context: Additional context about the document
            expected_keys: List of expected keys (for guidance)
            
        Returns:
            Dictionary with extracted key-value pairs
        """
        prompt = self._build_extraction_prompt(text, context, expected_keys)
        
        if self.provider == "ollama":
            return self._extract_ollama(prompt)
        elif self.provider == "huggingface":
            return self._extract_huggingface(prompt)
        elif self.provider == "openai":
            return self._extract_openai(prompt)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _build_extraction_prompt(
        self,
        text: str,
        context: Optional[str],
        expected_keys: Optional[List[str]]
    ) -> str:
        """Build extraction prompt for LLM."""
        prompt_parts = [
            "You are an expert at extracting structured information from documents.",
            "Extract all key-value pairs from the following text.",
            "",
            "Instructions:",
            "1. Identify all keys and their corresponding values",
            "2. Keys may have variations (e.g., 'geo area' might be called 'location', 'geographic area', etc.)",
            "3. Some keys may have multiple values (list them all)",
            "4. Return the result in JSON format with this structure:",
            '   {"keys": [{"key": "key_name", "values": ["value1", "value2"], "categories": ["cat1", "cat2"]}]}',
            "",
        ]
        
        if expected_keys:
            prompt_parts.append(f"Expected keys (may have variations): {', '.join(expected_keys)}")
            prompt_parts.append("")
        
        if context:
            prompt_parts.append(f"Context: {context}")
            prompt_parts.append("")
        
        prompt_parts.extend([
            "Text to extract from:",
            "---",
            text,
            "---",
            "",
            "Extract all key-value pairs and return ONLY valid JSON, no additional text:"
        ])
        
        return "\n".join(prompt_parts)
    
    def _extract_ollama(self, prompt: str) -> Dict[str, Any]:
        """Extract using Ollama."""
        try:
            # Use chat completion for better structured output
            response = self._client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured data from documents. Always return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                options={
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens
                }
            )
            
            # Extract response text
            if isinstance(response, dict):
                message = response.get('message', {})
                response_text = message.get('content', '') if isinstance(message, dict) else str(message)
            else:
                response_text = str(response)
            
            return self._parse_response(response_text)
        except Exception as e:
            logger.error(f"Ollama extraction failed: {e}")
            # Try fallback to generate method
            try:
                response = self._client.generate(
                    model=self.model,
                    prompt=prompt,
                    options={
                        "temperature": self.temperature,
                        "num_predict": self.max_tokens
                    }
                )
                
                if isinstance(response, dict):
                    response_text = response.get('response', '')
                else:
                    response_text = str(response)
                
                return self._parse_response(response_text)
            except Exception as e2:
                logger.error(f"Ollama fallback also failed: {e2}")
                raise
    
    def _extract_huggingface(self, prompt: str) -> Dict[str, Any]:
        """Extract using HuggingFace transformers."""
        try:
            inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=4096)
            
            with torch.no_grad():
                outputs = self.model_obj.generate(
                    **inputs,
                    max_new_tokens=self.max_tokens,
                    temperature=self.temperature,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            response_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            # Remove the prompt from response
            response_text = response_text[len(prompt):].strip()
            
            return self._parse_response(response_text)
        except Exception as e:
            logger.error(f"HuggingFace extraction failed: {e}")
            raise
    
    def _extract_openai(self, prompt: str) -> Dict[str, Any]:
        """Extract using OpenAI-compatible API."""
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured data from documents. Always return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"} if "gpt" in self.model.lower() else None
            )
            
            response_text = response.choices[0].message.content
            return self._parse_response(response_text)
        except Exception as e:
            logger.error(f"OpenAI extraction failed: {e}")
            raise
    
    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response into structured format."""
        import json
        import re
        
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                logger.warning("Failed to parse JSON from response, attempting cleanup")
        
        # Try to parse entire response as JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse response as JSON: {response_text[:200]}")
            # Return empty structure
            return {"keys": []}

