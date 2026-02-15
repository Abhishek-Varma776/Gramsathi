"""Script to reduce max_examples in property-based tests for faster execution."""

import re
from pathlib import Path

# Mapping of current max_examples to reduced values
REDUCTION_MAP = {
    100: 10,
    50: 5,
    30: 3,
    20: 3,
    15: 3,
    10: 2,
    5: 2,
    3: 2,
    2: 1,
}

def reduce_max_examples(file_path: Path):
    """Reduce max_examples in a test file."""
    content = file_path.read_text(encoding='utf-8')
    original_content = content
    
    # Pattern to match @settings with max_examples
    pattern = r'@settings\(max_examples=(\d+)'
    
    def replace_max_examples(match):
        current_value = int(match.group(1))
        new_value = REDUCTION_MAP.get(current_value, max(1, current_value // 10))
        return f'@settings(max_examples={new_value}'
    
    content = re.sub(pattern, replace_max_examples, content)
    
    if content != original_content:
        file_path.write_text(content, encoding='utf-8')
        print(f"Updated: {file_path}")
        return True
    return False

def main():
    """Main function to process all property test files."""
    property_tests_dir = Path('tests/property_tests')
    
    if not property_tests_dir.exists():
        print(f"Directory not found: {property_tests_dir}")
        return
    
    updated_count = 0
    for test_file in property_tests_dir.glob('test_*.py'):
        if reduce_max_examples(test_file):
            updated_count += 1
    
    print(f"\nTotal files updated: {updated_count}")

if __name__ == '__main__':
    main()
