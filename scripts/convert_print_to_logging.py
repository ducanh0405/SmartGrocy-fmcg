"""
Script to convert print() statements to logging.

This script:
1. Adds proper logging imports
2. Creates logger at module level
3. Replaces print() with appropriate logging calls
"""

import re
import sys
from pathlib import Path


def get_log_level(content: str) -> str:
    """Determine appropriate log level based on print content."""
    content_lower = content.lower()
    
    # Error patterns
    if any(x in content_lower for x in ['❌', 'error', 'failed', 'critical']):
        return 'error'
    
    # Warning patterns
    if any(x in content_lower for x in ['⚠️', 'warning', 'warn', 'skipped', 'not found']):
        return 'warning'
    
    # Debug patterns
    if any(x in content_lower for x in ['debug', 'trace', '   -', '      ']):
        return 'debug'
    
    # Default to info
    return 'info'


def convert_print_to_logging(file_path: Path) -> tuple[int, str]:
    """Convert all print statements in a file to logging.
    
    Returns:
        Tuple of (number of replacements, new content)
    """
    content = file_path.read_text(encoding='utf-8')
    
    # Check if logging is already imported
    has_logging_import = 'import logging' in content
    has_logger = 'logger = logging.getLogger' in content
    
    # Add logging import if needed
    if not has_logging_import:
        # Find the import section
        import_match = re.search(r'^(import\s+\S+|from\s+\S+\s+import)', content, re.MULTILINE)
        if import_match:
            insert_pos = import_match.start()
            content = content[:insert_pos] + 'import logging\n' + content[insert_pos:]
    
    # Add logger creation if needed
    if not has_logger:
        # Find the end of imports (first function or class definition)
        func_match = re.search(r'^(def |class |# Project|# ===)', content, re.MULTILINE)
        if func_match:
            insert_pos = func_match.start()
            content = content[:insert_pos] + '\nlogger = logging.getLogger(__name__)\n\n' + content[insert_pos:]
    
    # Count original prints
    original_prints = len(re.findall(r'\bprint\s*\(', content))
    
    # Replace print statements
    # Pattern matches print(...) with various contents
    def replace_print(match):
        full_match = match.group(0)
        inner = match.group(1)
        
        # Determine log level from content
        log_level = get_log_level(inner)
        
        # Handle f-strings and regular strings
        return f'logger.{log_level}({inner})'
    
    # Simple replacement: print(...) -> logger.info(...)
    # This is a basic approach - handles most common cases
    content = re.sub(
        r'\bprint\s*\(([^)]+)\)',
        replace_print,
        content
    )
    
    # Handle multi-line print statements
    content = re.sub(
        r'\bprint\s*\(\s*\n\s*([^)]+)\)',
        replace_print,
        content
    )
    
    return original_prints, content


def process_file(file_path: Path) -> int:
    """Process a single file and return number of replacements."""
    print(f"Processing: {file_path}")
    
    count, new_content = convert_print_to_logging(file_path)
    
    if count > 0:
        file_path.write_text(new_content, encoding='utf-8')
        print(f"  Replaced {count} print statements")
    else:
        print(f"  No print statements found")
    
    return count


def main():
    """Main function."""
    targets = [
        Path("pipeline.py"),
        *Path("src/pipeline_steps").glob("*.py"),
    ]
    
    total = 0
    for target in targets:
        if target.exists() and target.is_file():
            total += process_file(target)
    
    print(f"\nTotal replacements: {total}")


if __name__ == "__main__":
    main()
