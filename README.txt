================================================================================
DUPLICATE FILE SCANNER - READY TO USE PACKAGE
================================================================================

This package contains everything needed to run the duplicate file scanner
on any Windows PC with Python installed.

QUICK START:
------------
1. Make sure Python 3.7+ is installed on the PC
   (Check by running: python --version)

2. Open Command Prompt in this folder

3. Install dependencies:
   pip install -r requirements.txt

4. Start the scanner:
   python web_viewer.py
   OR double-click: start_duplicate_scanner.bat

5. Open your browser and go to:
   http://localhost:5000/duplicates

6. Enter a path to scan (e.g., C:\Users) and click "Start Scan"

================================================================================
WHAT'S INCLUDED:
================================================================================
✓ duplicate_scanner.py      - Core scanning engine
✓ web_viewer.py             - Web dashboard server
✓ requirements.txt          - Python dependencies
✓ templates/duplicates.html - Web interface
✓ static/css/style.css      - Styling
✓ start_duplicate_scanner.bat - Easy startup script

================================================================================
FEATURES:
================================================================================
- Scans for duplicate files by name, size, or both
- Handles file name variations (case, whitespace, special chars, copy numbers)
- Shows total space scanned and duplicate percentage
- Displays disk usage statistics
- Clickable file paths that open in Windows Explorer
- READ-ONLY: Never modifies or deletes files

================================================================================
SYSTEM REQUIREMENTS:
================================================================================
- Windows OS
- Python 3.7 or higher
- Internet connection (for installing dependencies)

================================================================================
TROUBLESHOOTING:
================================================================================
If port 5000 is busy:
- Edit web_viewer.py, change port=5000 to port=5001
- Then access via: http://localhost:5001/duplicates

If pip install fails:
- Try: python -m pip install -r requirements.txt
- Make sure Python is added to PATH

================================================================================
For detailed instructions, see SETUP_GUIDE.md
================================================================================
