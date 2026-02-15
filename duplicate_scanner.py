#!/usr/bin/env python3
"""
Advanced Duplicate File Scanner
Scans PC storage for duplicate files using advanced normalization
Detects duplicates based on:
1. Files with same name (with variations)
2. Files with same size
3. Files with same name AND size

Handles variations: whitespace, case, special characters, copy numbers
READ-ONLY: Only analyzes, never modifies or deletes files
"""

import os
import json
import re
import time
import shutil
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import argparse


def normalize_filename(filename, remove_copy_numbers=False):
    """
    Normalize filename for comparison:
    - Convert to lowercase
    - Remove/replace special characters
    - Normalize whitespace
    - Optionally remove copy numbers for base name matching
    """
    # Get base name and extension
    name, ext = os.path.splitext(filename)
    
    # Remove copy numbers FIRST (before normalization)
    if remove_copy_numbers:
        name = re.sub(r'\s*\(\d+\)\s*$', '', name)  # Remove trailing (1), (2), etc.
        name = re.sub(r'\s*-\s*[Cc]opy(\s*\(\d+\))?\s*$', '', name)  # Remove " - Copy" or " - Copy (1)"
        name = re.sub(r'\s*_copy(\d*)\s*$', '', name, flags=re.IGNORECASE)  # Remove trailing _copy, _copy1
    
    # Normalize name (lowercase)
    normalized = name.lower()
    
    # Replace common special characters with spaces
    normalized = re.sub(r'[_\-\.,;:!@#$%^&*()+=\[\]{}|\\/"\'`~]', ' ', normalized)
    
    # Normalize whitespace (multiple spaces to single space)
    normalized = re.sub(r'\s+', ' ', normalized)
    
    # Strip leading/trailing spaces
    normalized = normalized.strip()
    
    # Normalize extension (lowercase, remove dots)
    ext_normalized = ext.lower().lstrip('.')
    
    # Combine
    if ext_normalized:
        return f"{normalized}.{ext_normalized}"
    return normalized


def get_base_name(filename):
    """Get base name without copy numbers for comparison"""
    return normalize_filename(filename, remove_copy_numbers=True)


def format_size(size_bytes):
    """Format bytes to human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def get_disk_space_info(path):
    """Get disk space information for the drive containing the path"""
    try:
        # Get the drive letter (Windows) or mount point (Linux/Mac)
        path_obj = Path(path).resolve()
        
        # For Windows, get the drive root
        if os.name == 'nt':  # Windows
            drive = path_obj.drive
            if drive:
                drive_path = drive + '\\'
            else:
                drive_path = str(path_obj)
        else:
            # For Unix-like systems, find mount point
            drive_path = str(path_obj)
            while drive_path != '/' and not os.path.ismount(drive_path):
                drive_path = os.path.dirname(drive_path)
        
        # Get disk usage
        total, used, free = shutil.disk_usage(drive_path)
        
        return {
            'drive': drive_path,
            'total': total,
            'used': used,
            'free': free,
            'total_formatted': format_size(total),
            'used_formatted': format_size(used),
            'free_formatted': format_size(free),
            'used_percentage': round((used / total * 100), 2) if total > 0 else 0,
            'free_percentage': round((free / total * 100), 2) if total > 0 else 0
        }
    except Exception as e:
        # Return None if we can't get disk info
        return None


def scan_directory(root_path, exclude_dirs=None, exclude_extensions=None, progress_callback=None,
                  detect_by_hash=False, detect_by_name=True, detect_by_size=True, detect_by_name_size=True):
    """
    Scan directory for duplicate files using advanced normalization
    
    Args:
        root_path: Root directory to scan
        exclude_dirs: Set of directory names to exclude
        exclude_extensions: Set of file extensions to exclude
        progress_callback: Callback function(current_file, total_files) for progress updates
        detect_by_hash: Detect duplicates by file content hash (MD5) - disabled by default
        detect_by_name: Detect duplicates by normalized filename
        detect_by_size: Detect duplicates by file size
        detect_by_name_size: Detect duplicates by normalized filename + size
    
    Returns:
        Dictionary with duplicate groups organized by detection method
    """
    if exclude_dirs is None:
        exclude_dirs = {'.git', 'node_modules', '__pycache__', '.cache', '.vscode', 
                       '.idea', 'venv', 'env', '.venv', 'AppData', 'Program Files',
                       'Program Files (x86)', 'Windows', 'System32', '$Recycle.Bin',
                       'System Volume Information', '$RECYCLE.BIN'}
    
    if exclude_extensions is None:
        exclude_extensions = {'.tmp', '.log', '.cache', '.swp', '.lock'}
    
    # Storage for different duplicate detection methods
    file_names = defaultdict(list)    # Name-based duplicates
    file_sizes = defaultdict(list)    # Size-based duplicates
    file_name_sizes = defaultdict(list)  # Name+Size-based duplicates
    
    total_files = 0
    scanned_files = 0
    total_space_scanned = 0  # Total size of all scanned files
    errors = []
    start_time = time.time()
    
    # First pass: count files
    if progress_callback:
        progress_callback(0, 0, "Counting files...")
    
    for root, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        total_files += len(files)
    
    if progress_callback:
        progress_callback(0, total_files, f"Found {total_files} files to scan")
    
    # Second pass: scan files
    for root, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        for file in files:
            file_path = Path(root) / file
            
            # Skip excluded extensions
            if file_path.suffix.lower() in exclude_extensions:
                scanned_files += 1
                if progress_callback:
                    progress_callback(scanned_files, total_files, f"Scanning: {scanned_files}/{total_files}")
                continue
            
            try:
                file_size = file_path.stat().st_size
                file_name = file_path.name
                skip_hash_calc = (file_size == 0)
                
                # Track total space scanned
                total_space_scanned += file_size
                
                # Normalize filename
                normalized_name = normalize_filename(file_name)
                
                file_info = {
                    'path': str(file_path.absolute()),
                    'size': file_size,
                    'name': file_name,
                    'normalized_name': normalized_name
                }
                
                # Name-based detection (normalized filename)
                if detect_by_name:
                    if normalized_name:  # Skip empty normalized names
                        file_names[normalized_name].append(file_info)
                
                # Size-based detection
                if detect_by_size and not skip_hash_calc:
                    file_sizes[file_size].append(file_info)
                
                # Name+Size-based detection
                if detect_by_name_size and not skip_hash_calc:
                    name_size_key = (normalized_name, file_size)
                    file_name_sizes[name_size_key].append(file_info)
                
                scanned_files += 1
                if progress_callback:
                    progress_callback(scanned_files, total_files, f"Scanning: {scanned_files}/{total_files}")
                    
            except (IOError, OSError, PermissionError) as e:
                errors.append({
                    'path': str(file_path),
                    'error': str(e)
                })
                scanned_files += 1
                if progress_callback:
                    progress_callback(scanned_files, total_files, f"Scanning: {scanned_files}/{total_files}")
    
    # Also check for base name matches (files with same base name but different copy numbers)
    base_name_files = defaultdict(list)
    base_name_size_files = defaultdict(list)
    
    # Process base name matches for "same name"
    if detect_by_name:
        for normalized_name, files in file_names.items():
            for file_info in files:
                base_name = get_base_name(file_info['name'])
                base_name_files[base_name].append(file_info)
    
    # Process base name + size matches
    if detect_by_name_size:
        for (normalized_name, size), files in file_name_sizes.items():
            for file_info in files:
                base_name = get_base_name(file_info['name'])
                base_name_size_files[(base_name, size)].append(file_info)
    
    # Filter to only duplicates (files that appear more than once)
    name_duplicates = {name: files for name, files in file_names.items() if len(files) > 1}
    size_duplicates = {size: files for size, files in file_sizes.items() if len(files) > 1}
    name_size_duplicates = {key: files for key, files in file_name_sizes.items() if len(files) > 1}
    
    # Add base name duplicates (if they have different normalized names = copy numbers)
    processed_groups = set()
    
    for base_name, files in base_name_files.items():
        if len(files) > 1:
            normalized_names = set(f['normalized_name'] for f in files)
            if len(normalized_names) > 1:  # Different normalized names = copy numbers
                group_key = tuple(sorted(f['path'] for f in files))
                if group_key not in processed_groups:
                    name_duplicates[f"{base_name} (base)"] = files
                    processed_groups.add(group_key)
    
    for (base_name, size), files in base_name_size_files.items():
        if len(files) > 1:
            normalized_names = set(f['normalized_name'] for f in files)
            if len(normalized_names) > 1:  # Different normalized names = copy numbers
                group_key = tuple(sorted(f['path'] for f in files))
                if group_key not in processed_groups:
                    name_size_duplicates[(f"{base_name} (base)", size)] = files
                    processed_groups.add(group_key)
    
    # Calculate totals
    total_duplicate_groups = len(name_duplicates) + len(size_duplicates) + len(name_size_duplicates)
    total_duplicate_files = (sum(len(files) for files in name_duplicates.values()) +
                             sum(len(files) for files in size_duplicates.values()) +
                             sum(len(files) for files in name_size_duplicates.values()))
    
    # Get disk space information for the scanned drive
    disk_info = get_disk_space_info(root_path)
    
    return {
        'duplicates_by_name': name_duplicates,
        'duplicates_by_size': size_duplicates,
        'duplicates_by_name_size': name_size_duplicates,
        'errors': errors,
        'total_files_scanned': scanned_files,
        'total_space_scanned': total_space_scanned,
        'total_duplicate_groups': total_duplicate_groups,
        'total_duplicate_files': total_duplicate_files,
        'scan_duration': time.time() - start_time,
        'disk_info': disk_info
    }


def generate_report(scan_results, output_path=None):
    """Generate a JSON report from scan results with all duplicate types"""
    
    def process_duplicates(duplicates_dict, detection_type, key_name='key'):
        """Process duplicates into report format"""
        groups = []
        wasted_space = 0
        
        for key, files in duplicates_dict.items():
            # Calculate wasted space (all but one copy)
            file_size = files[0]['size']
            wasted = file_size * (len(files) - 1)
            wasted_space += wasted
            
            group_data = {
                'detection_type': detection_type,
                key_name: str(key),
                'file_count': len(files),
                'file_size': file_size,
                'file_size_formatted': format_size(file_size),
                'wasted_space': wasted,
                'wasted_space_formatted': format_size(wasted),
                'files': files
            }
            
            # For name_size detection, extract normalized_name from tuple key
            if detection_type == 'name_size':
                if isinstance(key, tuple):
                    group_data['normalized_name'] = key[0]
                    group_data['name_size_key'] = list(key)
                elif isinstance(key, str) and key.endswith(' (base)'):
                    # Handle base name matches
                    group_data['normalized_name'] = key.replace(' (base)', '')
                else:
                    group_data['normalized_name'] = str(key)
            
            # For name detection, store normalized_name
            if detection_type == 'name':
                if isinstance(key, str) and key.endswith(' (base)'):
                    group_data['normalized_name'] = key.replace(' (base)', '')
                else:
                    group_data['normalized_name'] = str(key)
            
            groups.append(group_data)
        
        # Sort by wasted space (descending)
        groups.sort(key=lambda x: x['wasted_space'], reverse=True)
        return groups, wasted_space
    
    # Process each detection type
    name_groups, name_wasted = process_duplicates(
        scan_results.get('duplicates_by_name', {}), 
        'name', 
        'normalized_name'
    )
    
    size_groups, size_wasted = process_duplicates(
        scan_results.get('duplicates_by_size', {}), 
        'size', 
        'size'
    )
    
    name_size_groups, name_size_wasted = process_duplicates(
        scan_results.get('duplicates_by_name_size', {}), 
        'name_size', 
        'name_size_key'
    )
    
    # Combine all groups
    all_groups = name_groups + size_groups + name_size_groups
    total_wasted_space = name_wasted + size_wasted + name_size_wasted
    
    # Calculate statistics
    total_space_scanned = scan_results.get('total_space_scanned', 0)
    duplicate_percentage = (total_wasted_space / total_space_scanned * 100) if total_space_scanned > 0 else 0
    
    # Summary by detection type
    summary_by_type = {
        'name': {
            'groups': len(name_groups),
            'files': sum(len(g['files']) for g in name_groups),
            'wasted_space': name_wasted,
            'wasted_space_formatted': format_size(name_wasted)
        },
        'size': {
            'groups': len(size_groups),
            'files': sum(len(g['files']) for g in size_groups),
            'wasted_space': size_wasted,
            'wasted_space_formatted': format_size(size_wasted)
        },
        'name_size': {
            'groups': len(name_size_groups),
            'files': sum(len(g['files']) for g in name_size_groups),
            'wasted_space': name_size_wasted,
            'wasted_space_formatted': format_size(name_size_wasted)
        }
    }
    
    report = {
        'metadata': {
            'scan_timestamp': datetime.now().isoformat(),
            'scanner_version': '2.0.0'
        },
        'summary': {
            'total_files_scanned': scan_results['total_files_scanned'],
            'total_space_scanned': total_space_scanned,
            'total_space_scanned_formatted': format_size(total_space_scanned),
            'total_duplicate_groups': scan_results['total_duplicate_groups'],
            'total_duplicate_files': scan_results['total_duplicate_files'],
            'total_wasted_space': total_wasted_space,
            'total_wasted_space_formatted': format_size(total_wasted_space),
            'duplicate_percentage': round(duplicate_percentage, 2),
            'total_errors': len(scan_results.get('errors', [])),
            'scan_duration_seconds': round(scan_results.get('scan_duration', 0), 2),
            'by_detection_type': summary_by_type,
            'disk_info': scan_results.get('disk_info')
        },
        'duplicate_groups': all_groups,
        'duplicate_groups_by_type': {
            'name': name_groups,
            'size': size_groups,
            'name_size': name_size_groups
        },
        'errors': scan_results.get('errors', [])
    }
    
    if output_path:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"\nReport saved to: {output_file}")
    
    return report


def main():
    parser = argparse.ArgumentParser(description='Scan for duplicate files')
    parser.add_argument('--path', type=str, required=True, help='Root directory to scan')
    parser.add_argument('--output', type=str, default='duplicate_report.json', 
                       help='Output JSON file path')
    parser.add_argument('--exclude-dirs', nargs='+', help='Directories to exclude')
    parser.add_argument('--exclude-extensions', nargs='+', help='File extensions to exclude')
    
    args = parser.parse_args()
    
    root_path = Path(args.path)
    if not root_path.exists():
        print(f"Error: Path does not exist: {root_path}")
        return
    
    if not root_path.is_dir():
        print(f"Error: Path is not a directory: {root_path}")
        return
    
    print("="*60)
    print("Advanced Duplicate File Scanner")
    print("="*60)
    print(f"Scanning: {root_path.absolute()}")
    print("="*60)
    
    def progress_callback(current, total, message=""):
        if current % 100 == 0 or current == total or current == 0:
            if total > 0:
                percentage = (current / total * 100)
                print(f"{message} {current}/{total} files ({percentage:.1f}%)", end='\r')
            else:
                print(message, end='\r')
    
    scan_results = scan_directory(
        root_path,
        exclude_dirs=set(args.exclude_dirs) if args.exclude_dirs else None,
        exclude_extensions=set(args.exclude_extensions) if args.exclude_extensions else None,
        progress_callback=progress_callback
    )
    
    print("\n" + "="*60)
    print("Scan Complete!")
    print("="*60)
    print(f"Files scanned: {scan_results['total_files_scanned']:,}")
    print(f"Duplicate groups found: {scan_results['total_duplicate_groups']:,}")
    print(f"Total duplicate files: {scan_results['total_duplicate_files']:,}")
    
    report = generate_report(scan_results, args.output)
    
    wasted_space = report['summary']['total_wasted_space_formatted']
    print(f"Total wasted space: {wasted_space}")
    
    # Show breakdown by detection type
    by_type = report['summary'].get('by_detection_type', {})
    if by_type:
        print("\nBreakdown by Detection Type:")
        print("-" * 60)
        type_names = {
            'name': 'Filename (Normalized)',
            'size': 'File Size',
            'name_size': 'Filename + Size'
        }
        for det_type, stats in by_type.items():
            type_name = type_names.get(det_type, det_type)
            print(f"{type_name:25} | Groups: {stats['groups']:6} | Files: {stats['files']:6} | Wasted: {stats['wasted_space_formatted']}")
    
    print("="*60)


if __name__ == '__main__':
    main()
