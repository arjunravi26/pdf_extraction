"""Utility functions for PDF extraction."""
from typing import Dict, Any, List
import json
from loguru import logger


def validate_extraction_result(result: Dict[str, Any]) -> bool:
    """
    Validate extraction result structure.
    
    Args:
        result: Extraction result dictionary
        
    Returns:
        True if valid, False otherwise
    """
    required_keys = ['keys', 'metadata', 'statistics']
    for key in required_keys:
        if key not in result:
            logger.error(f"Missing required key in result: {key}")
            return False
    
    return True


def merge_extraction_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Merge multiple extraction results.
    
    Args:
        results: List of extraction results
        
    Returns:
        Merged result
    """
    if not results:
        return {
            'keys': {},
            'keys_list': [],
            'metadata': {},
            'statistics': {}
        }
    
    merged_keys = {}
    all_metadata = []
    total_stats = {
        'total_keys': 0,
        'total_values': 0,
        'keys_with_multiple_values': 0
    }
    
    for result in results:
        # Merge keys
        for key, key_data in result.get('keys', {}).items():
            if key not in merged_keys:
                merged_keys[key] = {
                    'key': key,
                    'values': [],
                    'categories': set(),
                    'raw_keys': []
                }
            
            merged_keys[key]['values'].extend(key_data.get('values', []))
            merged_keys[key]['categories'].update(key_data.get('categories', []))
            merged_keys[key]['raw_keys'].extend(key_data.get('raw_keys', []))
        
        # Collect metadata
        all_metadata.append(result.get('metadata', {}))
        
        # Aggregate statistics
        stats = result.get('statistics', {})
        total_stats['total_values'] += stats.get('total_values', 0)
    
    # Convert sets to lists
    for key_data in merged_keys.values():
        key_data['categories'] = list(key_data['categories'])
    
    # Create keys list
    keys_list = [
        {
            'key': key_data['key'],
            'values': key_data['values'],
            'categories': key_data['categories'],
            'raw_variations': key_data['raw_keys']
        }
        for key_data in merged_keys.values()
    ]
    
    total_stats['total_keys'] = len(merged_keys)
    total_stats['keys_with_multiple_values'] = sum(
        1 for k in merged_keys.values() if len(k['values']) > 1
    )
    
    return {
        'keys': merged_keys,
        'keys_list': keys_list,
        'metadata': {
            'sources': all_metadata,
            'num_sources': len(results)
        },
        'statistics': total_stats
    }


def export_to_json(result: Dict[str, Any], output_path: str) -> None:
    """
    Export extraction result to JSON file.
    
    Args:
        result: Extraction result
        output_path: Output file path
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        logger.info(f"Results exported to: {output_path}")
    except Exception as e:
        logger.error(f"Failed to export results: {e}")
        raise


def export_to_csv(result: Dict[str, Any], output_path: str) -> None:
    """
    Export extraction result to CSV file.
    
    Args:
        result: Extraction result
        output_path: Output file path
    """
    import csv
    
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow(['Key', 'Value', 'Category', 'Raw Variations'])
            
            # Data rows
            for key_data in result.get('keys_list', []):
                key = key_data['key']
                values = key_data.get('values', [])
                categories = key_data.get('categories', [])
                raw_variations = ', '.join(key_data.get('raw_variations', []))
                
                if values:
                    for i, value in enumerate(values):
                        category = categories[i] if i < len(categories) else ''
                        writer.writerow([key, value, category, raw_variations])
                else:
                    writer.writerow([key, '', '', raw_variations])
        
        logger.info(f"Results exported to CSV: {output_path}")
    except Exception as e:
        logger.error(f"Failed to export to CSV: {e}")
        raise

