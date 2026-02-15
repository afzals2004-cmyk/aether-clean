#!/usr/bin/env python3
"""
Web Viewer for Server Data Analysis
Provides a web interface to view analysis results and duplicate file scanning
"""

import os
import json
import time
import subprocess
import threading
from pathlib import Path
from flask import Flask, render_template, jsonify, send_from_directory, request
from datetime import datetime
import glob
from collections import defaultdict
from flask_cors import CORS
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='frontend/dist', template_folder='frontend/dist')
CORS(app)  # Enable CORS for all routes
app.config['JSON_SORT_KEYS'] = False

# Default analysis results directory
ANALYSIS_DIR = Path("analysis_results")
DUPLICATES_DIR = Path("duplicate_reports")

# Store scan status
scan_status = {
    'is_scanning': False,
    'progress': 0,
    'total_files': 0,
    'current_file': 0,
    'status_message': 'Ready',
    'error': None
}

# --- Caching System ---
# --- Caching System ---
class ReportCache:
    def __init__(self, cache_file='report_cache.json'):
        self.cache_file = Path(cache_file)
        self._history_cache = {}  # Map: filename -> {mtime, data}
        self._lock = threading.Lock()
        self._load_persistent_cache()
        
        # Start background warmer
        self.warmer_thread = threading.Thread(target=self._background_warmer, daemon=True)
        self.warmer_thread.start()

    def _load_persistent_cache(self):
        """Load cache from disk on startup"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self._history_cache = data
                logger.info(f"Loaded {len(self._history_cache)} entries from persistent cache")
            except Exception as e:
                logger.error(f"Failed to load persistent cache: {e}")

    def _save_persistent_cache(self):
        """Save cache to disk"""
        try:
            with self._lock:
                with open(self.cache_file, 'w', encoding='utf-8') as f:
                    json.dump(self._history_cache, f)
        except Exception as e:
            logger.error(f"Failed to save persistent cache: {e}")

    def _background_warmer(self):
        """Background thread to warm up cache for all files"""
        time.sleep(2) # Wait for server to start
        logger.info("Starting background cache warmer...")
        
        files_to_scan = []
        if DUPLICATES_DIR.exists():
            files_to_scan.extend(list(DUPLICATES_DIR.glob("*.json")))
        if ANALYSIS_DIR.exists():
            files_to_scan.extend(list(ANALYSIS_DIR.glob("*.json")))
            
        count = 0
        for f in files_to_scan:
            # check if needs update without blocking main thread interactions
            # get_history_entry will allow parsing if not cached
            # We just call it to enforce cache population
            self.get_history_entry(f)
            count += 1
            if count % 5 == 0:
                self._save_persistent_cache()
                
        self._save_persistent_cache()
        logger.info("Background cache warmer finished")

    def get_history_entry(self, file_path):
        """Get cached history entry for a file, or parse if changed"""
        try:
            p = Path(file_path)
            if not p.exists():
                return None
            
            mtime = p.stat().st_mtime
            
            # Check memory cache first
            with self._lock:
                cached = self._history_cache.get(p.name)
                # Ensure cached is a dict and has 'mtime' (migration safety)
                if cached and isinstance(cached, dict) and cached.get('mtime') == mtime:
                    return cached.get('data')
            
            # Not cached or modified, parse it (blocking only for this file)
            logger.info(f"Parsing {p.name} (not in cache or modified)...")
            try:
                # OPTIMIZATION: Use streaming read or just read full if inevitable
                # For 100MB files, json.load is 1-2s. We accept this cost once per file change.
                with open(p, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            except Exception as e:
                logger.error(f"Corrupt JSON {p.name}: {e}")
                return None
                
            # Extract summary
            ts_str = data.get('metadata', {}).get('scan_timestamp')
            date_label = None
            if ts_str:
                try:
                    dt = datetime.fromisoformat(ts_str)
                    date_label = dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass
            
            if not date_label:
                # Try analysis timestamp too
                ts_str = data.get('metadata', {}).get('analysis_timestamp')
                if ts_str:
                     date_label = str(ts_str)
                else:
                     date_label = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
                
            summary = data.get('summary', {})
            
            # Handle both analysis and duplicate report formats
            wasted_bytes = summary.get('total_wasted_space', 0)
            if not wasted_bytes:
                 # Try formatted to bytes? No, usually available.
                 # Try basic_analysis
                 wasted_bytes = data.get('basic_analysis', {}).get('summary', {}).get('total_size_gb', 0) * 1024**3
            
            dup_files = summary.get('total_duplicate_files', 0)
            if not dup_files:
                 dup_files = summary.get('total_files', 0) # For analysis reports
            
            dup_groups = summary.get('total_duplicate_groups', 0)

            entry = {
                'date': date_label,
                'wasted_space_bytes': wasted_bytes,
                'duplicate_files': dup_files,
                'duplicate_groups': dup_groups,
                'timestamp': mtime # used for sorting
            }
            
            with self._lock:
                self._history_cache[p.name] = {'mtime': mtime, 'data': entry}
            
            # Auto-save occasionally or relying on warmer to save
            if hasattr(self, 'warmer_thread') and not self.warmer_thread.is_alive():
                 self._save_persistent_cache()
                
            return entry
            
        except Exception as e:
            logger.error(f"Error caching history for {file_path}: {e}")
            return None

cache = ReportCache()

# --- Helper Functions ---

def get_latest_report():
    """Get the most recent analysis report"""
    json_files = list(ANALYSIS_DIR.glob("*.json"))
    if not json_files:
        return None
    
    # Sort by modification time, get latest
    latest = max(json_files, key=lambda p: p.stat().st_mtime)
    return latest


def get_all_reports():
    """Get all available analysis reports (CACHED)"""
    # This targets the ANALYSIS_DIR, not DUPLICATES_DIR, but logic is similar.
    # We can reuse the cache since it keys by filename.
    json_files = list(ANALYSIS_DIR.glob("*.json"))
    reports = []
    
    for json_file in json_files:
        entry = cache.get_history_entry(json_file)
        if entry:
             reports.append({
                'filename': json_file.name,
                'path': str(json_file),
                'timestamp': entry.get('date', 'Unknown'),
                'server_path': 'Unknown', # Cache simplified this, but acceptable for speed
                'total_files': 0, # analysis_results might differ from duplicate_reports structure
                'total_size_gb': 0,
                'raw_timestamp': entry.get('timestamp', 0)
            })
    
    reports.sort(key=lambda x: x['raw_timestamp'], reverse=True)
    return reports


# --- Routes ---

@app.route('/')
def index():
    """Serve React App"""
    # If React build exists, serve it. Otherwise serve template for backward compatibility/dev
    if (Path(app.root_path) / 'frontend/dist/index.html').exists():
        return send_from_directory('frontend/dist', 'index.html')
    return render_template('index.html', reports=get_all_reports())

# Catch-all for React Router
@app.route('/<path:path>')
def serve_static(path):
    if (Path(app.root_path) / 'frontend/dist' / path).exists():
        return send_from_directory('frontend/dist', path)
    
    # If not a file and accept html, serve index.html (client-side routing)
    if not Path(path).suffix and (Path(app.root_path) / 'frontend/dist/index.html').exists():
         return send_from_directory('frontend/dist', 'index.html')
         
    return "Not Found", 404


@app.route('/api/report/<filename>')
def api_report(filename):
    """API endpoint to get report data as JSON"""
    report_path = ANALYSIS_DIR / filename
    if not report_path.exists():
        return jsonify({'error': 'Report not found'}), 404
    
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/latest')
def api_latest():
    """API endpoint to get latest report"""
    latest = get_latest_report()
    if not latest:
        return jsonify({'error': 'No reports found'}), 404
    
    try:
        with open(latest, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/reports')
def api_reports():
    """API endpoint to get list of all reports"""
    reports = get_all_reports()
    return jsonify(reports)


# Duplicate Scanner Routes
@app.route('/api/duplicates/scan', methods=['POST'])
def start_duplicate_scan():
    """Start a duplicate file scan"""
    global scan_status
    
    if scan_status['is_scanning']:
        return jsonify({'error': 'Scan already in progress'}), 400
    
    data = request.get_json() or {}
    scan_path = data.get('path', 'C:\\')
    
    # Get detection options (default: name, size, name_size enabled; hash disabled)
    detection_options = {
        'detect_by_hash': False,  # Hash detection disabled
        'detect_by_name': data.get('detect_by_name', True),
        'detect_by_size': data.get('detect_by_size', True),
        'detect_by_name_size': data.get('detect_by_name_size', True)
    }
    
    if not os.path.exists(scan_path):
        return jsonify({'error': f'Path does not exist: {scan_path}'}), 400
    
    # Reset scan status
    scan_status = {
        'is_scanning': True,
        'progress': 0,
        'total_files': 0,
        'current_file': 0,
        'status_message': 'Starting scan...',
        'error': None
    }
    
    # Start scan in background thread
    thread = threading.Thread(target=run_duplicate_scan, args=(scan_path, detection_options))
    thread.daemon = True
    thread.start()
    
    return jsonify({'status': 'Scan started', 'path': scan_path})


def run_duplicate_scan(scan_path, detection_options=None):
    """Run duplicate scan in background"""
    global scan_status
    
    if detection_options is None:
        detection_options = {
            'detect_by_hash': False,  # Hash detection disabled
            'detect_by_name': True,
            'detect_by_size': True,
            'detect_by_name_size': True
        }
    
    try:
        from duplicate_scanner import scan_directory, generate_report
        
        def progress_callback(current, total, message=""):
            scan_status['current_file'] = current
            scan_status['total_files'] = total
            scan_status['progress'] = (current / total * 100) if total > 0 else 0
            if message:
                scan_status['status_message'] = message
            else:
                scan_status['status_message'] = f'Scanning: {current}/{total} files ({scan_status["progress"]:.1f}%)'
        
        scan_status['status_message'] = 'Starting scan...'
        scan_results = scan_directory(
            scan_path, 
            progress_callback=progress_callback,
            **detection_options
        )
        
        scan_status['status_message'] = 'Generating report...'
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = DUPLICATES_DIR / f'duplicates_{timestamp}.json'
        generate_report(scan_results, str(output_file))
        
        scan_status['is_scanning'] = False
        scan_status['status_message'] = 'Scan complete!'
        scan_status['progress'] = 100
        
    except Exception as e:
        logger.error(f"Scan error: {e}")
        scan_status['is_scanning'] = False
        scan_status['error'] = str(e)
        scan_status['status_message'] = f'Error: {str(e)}'


@app.route('/api/duplicates/status')
def get_scan_status():
    """Get current scan status"""
    return jsonify(scan_status)


@app.route('/api/duplicates/reports')
def get_duplicate_reports():
    """Get list of all duplicate reports (CACHED)"""
    DUPLICATES_DIR.mkdir(exist_ok=True)
    json_files = list(DUPLICATES_DIR.glob("*.json"))
    reports = []
    
    # Use cache for list generation
    for json_file in json_files:
        # get_history_entry returns the summary data needed for the list too
        # We might need to slightly expand get_history_entry if it misses fields,
        # but currently it has wasted_space_bytes, files, groups.
        entry = cache.get_history_entry(json_file)
        if entry:
             # Format size for display since the frontend expects formatted string in one place
             # but we can do it here or just send bytes.
             # existing frontend expects 'wasted_space' string but 'wasted_space_bytes' is int.
             # Let's format it.
             size_bytes = entry.get('wasted_space_bytes', 0)
             for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if size_bytes < 1024.0:
                    formatted_size = f"{size_bytes:.2f} {unit}"
                    break
                size_bytes /= 1024.0
             else:
                formatted_size = f"{size_bytes:.2f} PB"

             reports.append({
                'filename': json_file.name,
                'path': str(json_file),
                'timestamp': entry.get('date', 'Unknown'), # date label from cache
                'total_groups': entry.get('duplicate_groups', 0),
                'total_files': entry.get('duplicate_files', 0),
                'wasted_space': formatted_size,
                'raw_timestamp': entry.get('timestamp', 0)
            })
    
    # Sort in memory
    reports.sort(key=lambda x: x['raw_timestamp'], reverse=True)
    
    return jsonify(reports)


@app.route('/api/duplicates/report/<filename>')
def get_duplicate_report(filename):
    """Get a specific duplicate report"""
    report_path = DUPLICATES_DIR / filename
    if not report_path.exists():
        return jsonify({'error': 'Report not found'}), 404
    
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Caching for detailed report view
current_report_cache = {
    'filename': None,
    'data': None,
    'timestamp': 0
}

def load_report_data(filename):
    """Load report data with simple caching"""
    global current_report_cache
    
    # Check cache
    if current_report_cache['filename'] == filename and current_report_cache['data']:
        return current_report_cache['data']
        
    report_path = ANALYSIS_DIR / filename
    # Also check duplicate reports dir
    if not report_path.exists():
        report_path = DUPLICATES_DIR / filename
        
    if not report_path.exists():
        return None
        
    with open(report_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    # Update cache
    current_report_cache = {
        'filename': filename,
        'data': data,
        'timestamp': time.time()
    }
    return data

@app.route('/api/duplicates/report/<filename>/summary')
def get_report_summary_api(filename):
    """Get report summary and analytics data"""
    data = load_report_data(filename)
    if not data:
        return jsonify({'error': 'Report not found'}), 404
        
    # Extract extension stats for charts
    extension_stats = defaultdict(lambda: {'count': 0, 'size': 0})
    
    # Helper to process groups
    def process_groups(groups):
        for group in groups:
            files = group.get('files', [])
            if not files: continue
            
            # Use size from first file, count from group
            wasted = group.get('wasted_space', 0)
            
            # Get extension from first file
            first_file = files[0].get('path', '')
            ext = os.path.splitext(first_file)[1].lower() or '(no ext)'
            
            extension_stats[ext]['count'] += len(files)
            extension_stats[ext]['size'] += wasted

    # Process all groups
    if 'duplicate_groups' in data:
        process_groups(data['duplicate_groups'])
    elif 'duplicate_groups_by_type' in data:
        for groups in data['duplicate_groups_by_type'].values():
            process_groups(groups)
            
    # Format for charts
    sorted_exts_by_size = sorted(extension_stats.items(), key=lambda x: x[1]['size'], reverse=True)[:10]
    sorted_exts_by_count = sorted(extension_stats.items(), key=lambda x: x[1]['count'], reverse=True)[:10]
    
    charts_data = {
        'extensions_by_size': {
            'labels': [k for k, v in sorted_exts_by_size],
            'data': [v['size'] for k, v in sorted_exts_by_size]
        },
        'extensions_by_count': {
            'labels': [k for k, v in sorted_exts_by_count],
            'data': [v['count'] for k, v in sorted_exts_by_count]
        }
    }
    
    return jsonify({
        'summary': data.get('summary', {}),
        'charts': charts_data
    })

@app.route('/api/duplicates/report/<filename>/groups')
def get_report_groups_api(filename):
    """Get paginated duplicate groups"""
    data = load_report_data(filename)
    if not data:
        return jsonify({'error': 'Report not found'}), 404
        
    type_filter = request.args.get('type', 'name_size')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('limit', 50))
    
    # Get relevant groups
    groups = []
    if 'duplicate_groups_by_type' in data and type_filter in data['duplicate_groups_by_type']:
        groups = data['duplicate_groups_by_type'][type_filter]
    elif 'duplicate_groups' in data:
        groups = [g for g in data['duplicate_groups'] if g.get('detection_type') == type_filter]
        
    # Pagination
    total_items = len(groups)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    paginated_groups = groups[start_idx:end_idx]
    
    return jsonify({
        'groups': paginated_groups,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total_items,
            'total_pages': (total_items + per_page - 1) // per_page
        }
    })

@app.route('/api/open-path', methods=['POST'])
def open_path():
    """Open a file path in Windows Explorer"""
    data = request.get_json()
    file_path = data.get('path')
    
    if not file_path:
        return jsonify({'error': 'No path provided'}), 400
    
    try:
        path_obj = Path(file_path)
        
        # Security check: Ensure we are not executing arbitrary commands
        # Windows explorer is generally safe if path is validated, but let's be careful
        if not path_obj.exists():
             return jsonify({'error': 'Path does not exist'}), 404

        # If it's a file, open the parent directory and select the file
        if path_obj.is_file():
            # Use explorer with /select to highlight the file
            subprocess.Popen(f'explorer /select,"{path_obj.absolute()}"', shell=True)
        elif path_obj.is_dir():
            # Open the directory
            subprocess.Popen(f'explorer "{path_obj.absolute()}"', shell=True)
        else:
             return jsonify({'error': 'Invalid path type'}), 400
        
        return jsonify({'status': 'success', 'path': str(path_obj.absolute())})
    except Exception as e:
        logger.error(f"Error opening path: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/analytics/history')
def get_history_stats():
    """Get scan history statistics for trend chart (CACHED)"""
    DUPLICATES_DIR.mkdir(exist_ok=True)
    json_files = list(DUPLICATES_DIR.glob("*.json"))
    history = []
    
    # Use the cache to get data for each file
    for json_file in json_files:
        entry = cache.get_history_entry(json_file)
        if entry:
            history.append(entry)
            
    # Sort by timestamp
    history.sort(key=lambda x: x['timestamp'])
    
    # Return last 30 scans only to avoid overcrowding
    return jsonify(history[-30:])


@app.route('/api/analytics/directory/<filename>')
def get_directory_stats(filename):
    """Get wasted space stats by top-level directory"""
    data = load_report_data(filename)
    if not data:
        return jsonify({'error': 'Report not found'}), 404
        
    # Aggregate by top-level directory
    dir_stats = defaultdict(lambda: {'wasted': 0, 'files': 0})
    
    # Helper to find root dir from path
    def get_root_dir(path_str):
        try:
            p = Path(path_str)
            # On Windows, drive letter (C:/) isn't enough, we want C:/Users or C:/Program Files
            # If path has parts, take the first 2 parts (Drive + First Folder)
            parts = p.parts
            if len(parts) >= 2:
                # E.g. C:\Users
                return str(Path(parts[0]) / parts[1])
            return str(p.parent)
        except:
            return "Unknown"

    duplicate_groups = []
    if 'duplicate_groups' in data:
        duplicate_groups = data['duplicate_groups']
    elif 'duplicate_groups_by_type' in data:
        for group_list in data['duplicate_groups_by_type'].values():
            duplicate_groups.extend(group_list)
            
    for group in duplicate_groups:
        wasted = group.get('wasted_space', 0)
        files = group.get('files', [])
        
        if files:
            first_path = files[0].get('path')
            if first_path:
                root = get_root_dir(first_path)
                dir_stats[root]['wasted'] += wasted
                dir_stats[root]['files'] += len(files)
                
    # Format for chart
    sorted_dirs = sorted(dir_stats.items(), key=lambda x: x[1]['wasted'], reverse=True)[:15]
    
    return jsonify({
        'labels': [k for k, v in sorted_dirs],
        'datasets': [{
            'label': 'Wasted Space (Bytes)',
            'data': [v['wasted'] for k, v in sorted_dirs],
            'files': [v['files'] for k, v in sorted_dirs]
        }]
    })


if __name__ == '__main__':
    # Ensure directories exist
    ANALYSIS_DIR.mkdir(exist_ok=True)
    DUPLICATES_DIR.mkdir(exist_ok=True)
    
    print("="*60)
    print("Server Data Analysis Web Viewer")
    print("="*60)
    print(f"Analysis directory: {ANALYSIS_DIR.absolute()}")
    print(f"Duplicate reports directory: {DUPLICATES_DIR.absolute()}")
    print("\nStarting production web server...")
    print("Open your browser and go to: http://localhost:5000")
    print("="*60 + "\n")
    
    # In a real production environment, use a WSGI server like waitress or gunicorn
    # For this local tool, standard Flask run with threaded=True is acceptable 
    # but    # Use threaded=True for better response times
    try:
        app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        import traceback
        traceback.print_exc()
