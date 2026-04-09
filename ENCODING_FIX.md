# Unicode Encoding Error Fix

## Problem
The training process was failing with the error:
```
'charmap' codec can't encode character '\u2713' in position 39: character maps to <undefined>
```

This occurs when Python tries to output or serialize Unicode characters (like ellipsis `…`, checkmarks `✓`, or other special characters) on Windows systems that default to 'charmap' or 'cp1252' encoding instead of UTF-8. The error particularly occurs when exception messages or library outputs contain Unicode characters.

## Solution
Implemented a comprehensive encoding fix with multiple layers:

### 1. **Early Encoding Setup** (Most Important)
   - Added UTF-8 encoding configuration at the **very top** of all startup files:
     - `run.py` - Main entry point
     - `run_no_reload.py` - Development entry point without reload
     - `app/__init__.py` - Module initialization

   This ensures encoding is configured **before any imports** that might produce output.

### 2. **Console Code Page Configuration**
   - Execute `chcp 65001` to set Windows console to UTF-8 mode
   - Set `PYTHONIOENCODING=utf-8` environment variable
   - **Note**: Do NOT manually wrap stdout/stderr as this breaks uvicorn's logging

### 3. **All-Logs Sanitization** (Critical Fix)
   - Created `add_training_log()` helper function that sanitizes all log messages before adding them
   - All `training_jobs[job_id].logs.append()` calls replaced with `add_training_log(job_id, message)`
   - Exception messages are also sanitized with `sanitize_output()`
   - Sanitization replaces Unicode characters with ASCII equivalents:
     - `✓` (U+2713) → `[OK]`
     - `✗` (U+2717) → `[FAIL]`
     - `→` (U+2192) → `->`
     - `…` (U+2026) → `...`

### 4. **Error Handling Improvements**
   - Exceptions are caught and sanitized before being added to logs
   - Created `app/utils/encoding.py` with encoding utilities:
     - `setup_unicode_encoding()` - Main setup function
     - `sanitize_output()` - Clean Unicode characters  
     - `safe_print()` - Safe printing function (with fallback)

### 5. **Files Modified**
   - `run.py` - Updated with encoding setup
   - `run_no_reload.py` - Updated with encoding setup
   - `app/__init__.py` - Added encoding initialization
   - `app/routes/train.py` - Added all-logs sanitization and improved error handling
   - `app/utils/encoding.py` - Created new encoding utilities module

## How to Use

### Recommended: Use the bat file on Windows
```bash
run_utf8.bat  # Sets UTF-8 encoding before running the app
```

### Or use Python directly
```bash
# Linux/Mac
python run.py

# Windows
python run_no_reload.py  # Better reliability
# or
python run.py
```

Both Python startup files now include UTF-8 encoding setup automatically.

## Why It Works

1. **Early Initialization**: By setting UTF-8 encoding before ANY other imports, we ensure all output streams are properly configured from the start.

2. **Error Replacement**: Using `errors='replace'` means any character that can't be encoded is replaced with a replacement character, preventing crashes.

3. **Console Code Page**: Setting Windows console to UTF-8 allows it to display a much wider range of characters.

4. **Fallback Handling**: If the encoding setup fails for any reason, the application continues running without crashing.

## Testing
To verify the fix works:
1. Run the app using `run_utf8.bat` or one of the Python startup files
2. Upload a CSV file and start training
3. The training should complete successfully without encoding errors
4. Check the logs for any characters that were replaced (shown as `?` or similar)

## Additional Notes
- The fix is platform-aware and only applies on Windows (`sys.platform == 'win32'`)
- On Linux/macOS, no changes are needed as UTF-8 is the default
- The `errors='replace'` parameter ensures the app keeps running even with problematic characters
- All print statements in the application will now use safe encoding

## If Issues Persist
If encoding errors still occur:
1. Ensure you're using Python 3.7 or later
2. Try running with the batch file: `run_utf8.bat`
3. Check that `PYTHONIOENCODING=utf-8` is set in your environment
4. Check Windows console settings (Settings > Time & Language > Language > Administrative language settings)
