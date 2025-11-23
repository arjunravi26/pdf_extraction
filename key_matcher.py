"""Fuzzy key matching and synonym handling."""
from typing import List, Dict, Any, Optional, Set
from difflib import SequenceMatcher
from loguru import logger
import re


class KeyMatcher:
    """Match and normalize keys with fuzzy matching and synonyms."""
    
    def __init__(self, enable_fuzzy: bool = True):
        """
        Initialize key matcher.
        
        Args:
            enable_fuzzy: Enable fuzzy matching
        """
        self.enable_fuzzy = enable_fuzzy
        self.synonym_map = self._build_synonym_map()
    
    def _build_synonym_map(self) -> Dict[str, Set[str]]:
        """Build synonym mapping for common key variations."""
        return {
            "geo area": {"location", "geographic area", "geography", "region", "area", "geo"},
            "location": {"geo area", "geographic area", "geography", "region", "area", "geo"},
            "geographic area": {"location", "geo area", "geography", "region", "area"},
            "date": {"time", "timestamp", "when", "date time"},
            "name": {"title", "identifier", "id", "label"},
            "value": {"amount", "quantity", "number", "count"},
            "description": {"details", "info", "information", "notes", "remarks"},
            "status": {"state", "condition", "stage"},
            "type": {"category", "class", "kind", "classification"},
        }
    
    def normalize_key(self, key: str) -> str:
        """
        Normalize a key using synonym mapping.
        
        Args:
            key: Raw key from extraction
            
        Returns:
            Normalized key
        """
        key_lower = key.lower().strip()
        
        # Check direct match
        for normalized, synonyms in self.synonym_map.items():
            if key_lower == normalized or key_lower in synonyms:
                return normalized
        
        # Check fuzzy match if enabled
        if self.enable_fuzzy:
            best_match = self._fuzzy_match(key_lower)
            if best_match:
                return best_match
        
        # Return cleaned original
        return self._clean_key(key)
    
    def _fuzzy_match(self, key: str, threshold: float = 0.7) -> Optional[str]:
        """
        Find best fuzzy match for a key.
        
        Args:
            key: Key to match
            threshold: Similarity threshold
            
        Returns:
            Best matching normalized key or None
        """
        best_match = None
        best_score = 0.0
        
        for normalized, synonyms in self.synonym_map.items():
            # Check against normalized key
            score = SequenceMatcher(None, key, normalized).ratio()
            if score > best_score and score >= threshold:
                best_score = score
                best_match = normalized
            
            # Check against synonyms
            for synonym in synonyms:
                score = SequenceMatcher(None, key, synonym).ratio()
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = normalized
        
        return best_match
    
    def _clean_key(self, key: str) -> str:
        """Clean and normalize key format."""
        # Remove extra whitespace
        key = re.sub(r'\s+', ' ', key.strip())
        # Convert to title case for consistency
        return key.title()
    
    def match_keys(
        self,
        extracted_keys: List[Dict[str, Any]],
        expected_keys: Optional[List[str]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Match and group extracted keys.
        
        Args:
            extracted_keys: List of extracted key-value pairs
            expected_keys: Optional list of expected keys
            
        Returns:
            Dictionary mapping normalized keys to their values
        """
        matched = {}
        
        for item in extracted_keys:
            raw_key = item.get('key', '')
            if not raw_key:
                continue
            
            normalized_key = self.normalize_key(raw_key)
            
            if normalized_key not in matched:
                matched[normalized_key] = {
                    'key': normalized_key,
                    'values': [],
                    'categories': set(),
                    'raw_keys': []
                }
            
            # Add values
            values = item.get('values', [])
            if isinstance(values, list):
                matched[normalized_key]['values'].extend(values)
            else:
                matched[normalized_key]['values'].append(values)
            
            # Add categories
            categories = item.get('categories', [])
            if isinstance(categories, list):
                matched[normalized_key]['categories'].update(categories)
            
            # Track raw key variations
            matched[normalized_key]['raw_keys'].append(raw_key)
        
        # Convert sets to lists for JSON serialization
        for key in matched:
            matched[key]['categories'] = list(matched[key]['categories'])
        
        # If expected keys provided, check for missing ones
        if expected_keys:
            for expected_key in expected_keys:
                normalized_expected = self.normalize_key(expected_key)
                if normalized_expected not in matched:
                    logger.warning(f"Expected key '{expected_key}' not found in extraction")
        
        return matched
    
    def find_similar_keys(self, key: str, candidates: List[str], threshold: float = 0.6) -> List[str]:
        """
        Find similar keys from a list of candidates.
        
        Args:
            key: Key to match
            candidates: List of candidate keys
            threshold: Similarity threshold
            
        Returns:
            List of similar keys
        """
        similar = []
        key_lower = key.lower()
        
        for candidate in candidates:
            candidate_lower = candidate.lower()
            score = SequenceMatcher(None, key_lower, candidate_lower).ratio()
            if score >= threshold:
                similar.append(candidate)
        
        return similar

