"""
Fix Unicode symbols in logging messages for Windows compatibility.

Replaces: ✓ → [OK]
"""
import os
import re
from pathlib import Path

def fix_unicode_in_file(filepath):
    """Replace Unicode checkmarks with ASCII [OK]."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace ✓ with [OK]
    original = content
    content = content.replace('✓', '[OK]')
    content = content.replace('❌', '[ERROR]')
    content = content.replace('⚠️', '[WARNING]')
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return True
    return False

def main():
    """Fix all Python files in src/modules/."""
    base_dir = Path('src/modules')
    fixed_files = []
    
    for py_file in base_dir.rglob('*.py'):
        if fix_unicode_in_file(py_file):
            fixed_files.append(py_file)
            print(f"Fixed: {py_file}")
    
    print(f"\nTotal files fixed: {len(fixed_files)}")

if __name__ == "__main__":
    main()
