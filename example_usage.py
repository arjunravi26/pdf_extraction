"""Example usage of PDF extraction system."""
import sys
from pathlib import Path
import json

# Import from local modules
from extractor import PDFExtractor


def main():
    """Example usage."""
    # Initialize extractor
    extractor = PDFExtractor()
    
    # Example 1: Basic extraction
    pdf_path = "sample.pdf"  # Replace with your PDF path
    
    if not Path(pdf_path).exists():
        print(f"PDF file not found: {pdf_path}")
        print("Please provide a PDF file to extract from.")
        return
    
    print(f"Extracting from: {pdf_path}")
    
    # Extract with expected keys (optional)
    expected_keys = [
        "geo area",  # Will match "location", "geographic area", etc.
        "date",
        "name",
        "value"
    ]
    
    result = extractor.extract(
        pdf_path=pdf_path,
        expected_keys=expected_keys,
        context="This is a financial document with geographic and temporal data."
    )
    
    # Print results
    print("\n" + "="*80)
    print("EXTRACTION RESULTS")
    print("="*80)
    
    print(f"\nTotal keys found: {result['statistics']['total_keys']}")
    print(f"Total values: {result['statistics']['total_values']}")
    
    if result['statistics']['missing_expected_keys']:
        print(f"\nMissing expected keys: {result['statistics']['missing_expected_keys']}")
    
    print("\nExtracted Keys:")
    print("-" * 80)
    for key_data in result['keys_list']:
        print(f"\nKey: {key_data['key']}")
        print(f"  Values: {key_data['values']}")
        if key_data['categories']:
            print(f"  Categories: {key_data['categories']}")
        if key_data['raw_variations']:
            print(f"  Raw variations: {key_data['raw_variations']}")
    
    # Example 2: Table format
    print("\n" + "="*80)
    print("TABLE FORMAT")
    print("="*80)
    table = extractor.extract_to_table_format(
        pdf_path=pdf_path,
        expected_keys=expected_keys
    )
    print(table)
    
    # Example 3: Save to JSON
    output_file = "extraction_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\nResults saved to: {output_file}")


if __name__ == "__main__":
    main()

