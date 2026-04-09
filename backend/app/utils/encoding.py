"""
Utilities for handling Unicode encoding on Windows.
"""
import sys
import os
import re

def setup_unicode_encoding():
    """
    Configure Python to use UTF-8 encoding on Windows.
    Call this as early as possible in the application startup.
    """
    if sys.platform == 'win32':
        # Set console code page to UTF-8
        os.system('chcp 65001 > nul 2>&1')
        # Set environment variable for Python to use UTF-8
        os.environ['PYTHONIOENCODING'] = 'utf-8'


def sanitize_output(text: str) -> str:
    """
    Sanitize a string for safe output, removing/replacing ALL problematic Unicode characters.
    Replaces problematic Unicode characters with safe ASCII equivalents.
    This function is bulletproof against encoding issues.
    """
    if not isinstance(text, str):
        text = str(text)
    
    # Step 1: Replace common Unicode symbols with ASCII equivalents
    # Using both escape sequences and the actual characters for maximum coverage
    replacements = {
        '\u2713': '[OK]',       # ✓ checkmark
        '✓': '[OK]',            # ✓ checkmark (literal)
        '\u2717': '[FAIL]',     # ✗ cross mark
        '✗': '[FAIL]',          # ✗ cross mark (literal)
        '\u2192': '->',         # → arrow
        '→': '->',              # → arrow (literal)
        '\u2026': '...',        # … ellipsis
        '…': '...',             # … ellipsis (literal)
        '\u25aa': '*',          # ▪ small square
        '▪': '*',               # ▪ small square (literal)
        '\u25ab': '*',          # ▫ white small square
        '▫': '*',               # ▫ white small square (literal)
    }
    
    for unicode_char, ascii_replacement in replacements.items():
        text = text.replace(unicode_char, ascii_replacement)
    
    # Step 2: Convert to ASCII bytes and back to remove ALL non-ASCII characters
    # This is the nuclear option that removes anything that can't be encoded as ASCII
    try:
        # First encode to ASCII, replacing unknown characters with ?
        ascii_bytes = text.encode('ascii', errors='replace')
        # Decode back to string (now guaranteed to be ASCII-safe)
        text = ascii_bytes.decode('ascii')
    except Exception:
        pass
    
    return text


def safe_print(*args, **kwargs):
    """
    Print function that handles Unicode encoding issues on Windows.
    """
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Sanitize all arguments and try again
        sanitized_args = [sanitize_output(str(arg)) for arg in args]
        try:
            print(*sanitized_args, **kwargs)
        except Exception:
            # Last resort: print repr
            print(repr(args), **kwargs)


# Initialize encoding on module import
setup_unicode_encoding()

