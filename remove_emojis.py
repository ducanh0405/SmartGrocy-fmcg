#!/usr/bin/env python3
"""
Remove all emojis from Python source files (except README files)
"""

import os
import re
from pathlib import Path

def remove_emojis(text):
    """Remove emoji characters from text"""
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002700-\U000027BF"  # dingbats
        "\U0001f926-\U0001f937"  # gestures
        "\U00010000-\U0010ffff"  # other unicode
        "\u2640-\u2642"  # gender symbols
        "\u2600-\u2B55"  # misc symbols
        "\u200d"  # zero width joiner
        "\u23cf"  # eject symbol
        "\u23e9"  # fast forward
        "\u231a"  # watch
        "\ufe0f"  # variation selector
        "\u3030"  # wavy dash
        "]+",
        flags=re.UNICODE
    )
    return emoji_pattern.sub('', text)

def process_file(filepath):
    """Process a single file to remove emojis"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content
        content = remove_emojis(content)

        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False

    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

def main():
    """Main function to process all Python files"""
    src_dir = Path('src')

    if not src_dir.exists():
        print("src directory not found")
        return

    processed_count = 0
    changed_count = 0

    # Process all Python files in src directory
    for py_file in src_dir.rglob('*.py'):
        # Skip __pycache__ and other generated files
        if '__pycache__' in str(py_file) or py_file.name.startswith('.'):
            continue

        processed_count += 1
        if process_file(py_file):
            changed_count += 1
            print(f"Updated: {py_file}")

    print(f"\nSummary:")
    print(f"Processed {processed_count} Python files")
    print(f"Updated {changed_count} files with emoji removal")

if __name__ == "__main__":
    main()