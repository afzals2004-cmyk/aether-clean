# Duplicate Scanner - Setup Guide for Other PCs

## Quick Setup Instructions

### Step 1: Share These Files

Share the following files/folders with the other person:

```
📁 Required Files:
├── duplicate_scanner.py
├── web_viewer.py
├── requirements.txt
├── templates/
│   └── duplicates.html
└── static/
    └── css/
        └── style.css (if exists)

📁 Optional (for convenience):
└── start_duplicate_scanner.bat
```

### Step 2: On the Other PC

1. **Create a folder** (e.g., `C:\DuplicateScanner\`)
2. **Copy all files** into that folder
3. **Open Command Prompt** in that folder
4. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
5. **Start the server**:
   ```bash
   python web_viewer.py
   ```
   OR double-click `start_duplicate_scanner.bat`

6. **Open browser** and go to: `http://localhost:5000/duplicates`

### Step 3: Run a Scan

1. Enter the path you want to scan (e.g., `C:\Users\`)
2. Select detection methods (all checked by default)
3. Click "Start Scan"
4. Wait for scan to complete
5. View results in the dashboard

## What Gets Created Automatically

The scanner will automatically create:
- `duplicate_reports/` folder - Stores scan results as JSON files

## System Requirements

- **Python 3.7 or higher**
- **Windows OS** (for file path opening functionality)
- **Internet connection** (only for installing dependencies via pip)

## Troubleshooting

### If pip install fails:
- Make sure Python is installed: `python --version`
- Try: `python -m pip install -r requirements.txt`

### If port 5000 is already in use:
- Edit `web_viewer.py` and change `port=5000` to another port (e.g., `port=5001`)
- Then access via: `http://localhost:5001/duplicates`

### If files can't be opened:
- Make sure the web server is running
- Check that the path exists and you have read permissions

## Files Explanation

- **duplicate_scanner.py**: Core scanning logic - finds duplicates
- **web_viewer.py**: Web server that provides the dashboard interface
- **templates/duplicates.html**: The web dashboard UI
- **requirements.txt**: Lists Python packages needed (Flask)

## Security Note

This is a **READ-ONLY** tool. It only scans and analyzes files - it never modifies or deletes anything.
