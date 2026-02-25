from PySide6.QtCore import QThread, Signal, QObject, QMutex
import os
import datetime
import nexus_core

class FileScannerWorker(QThread):
    """
    Worker thread to scan files in background.
    Emits `finished` with list of files.
    Emits `error` with message string.
    """
    finished = Signal(list)
    error = Signal(str)
    
    def __init__(self, days=7):
        super().__init__()
        self.days = days
        
    def run(self):
        try:
            results = []
            cutoff_time = datetime.datetime.now() - datetime.timedelta(days=self.days)
            
            # Get allowed extensions from config
            allowed_exts = nexus_core.CONFIG.get("SCAN_EXTENSIONS", [])
            allowed_exts = [ext.lower().strip() for ext in allowed_exts]
            
            # Get excludes (defaults if missing)
            excludes = nexus_core.CONFIG.get("SCAN_EXCLUDES", ["Cache", "FileStorage", "WXWork", "WeChat"])
            
            # Robust Path Handling
            raw_paths = nexus_core.CONFIG.get("SOURCE_PATHS", [])
            valid_paths = []
            for p in raw_paths:
                p = os.path.expanduser(p)
                p = os.path.expandvars(p)
                p = os.path.normpath(p) 
                if os.path.exists(p):
                    valid_paths.append(p)
            
            for src in valid_paths:
                for root, dirs, files in os.walk(src):
                    # Smart Exclude: Modify dirs in-place to skip recursion
                    # If any part of the path contains exclude keyword? 
                    # Usually skipping the folder name is enough.
                    
                    # 1. Filter out excluded directories from traversal
                    # Use backward iteration to safely remove items
                    for i in range(len(dirs) - 1, -1, -1):
                        d_name = dirs[i]
                        for ex in excludes:
                            if ex.lower() in d_name.lower():
                                del dirs[i]
                                break
                    
                    # 2. Also check if current root itself is somehow bad (unlikely if filtered above, but for safety)
                    
                    for file in files:
                        _, ext = os.path.splitext(file)
                        if ext.lower() not in allowed_exts:
                            continue
                        
                        full_path = os.path.join(root, file)
                        try:
                            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(full_path))
                            if mtime >= cutoff_time:
                                if file.startswith("~$") or file.startswith("."):
                                    continue
                                    
                                results.append({
                                    "path": full_path,
                                    "filename": file,
                                    "mtime": mtime,
                                    "ext": ext.lower()
                                })
                        except OSError:
                            continue 
            
            self.finished.emit(results)
            
        except Exception as e:
            self.error.emit(str(e))

class ArchiveAnalyzer(QObject):
    """
    Helper to analyze archive stats (non-blocking if needed, but simple scan for now).
    """
    def analyze(self):
        workspace = nexus_core.CONFIG["PRIMARY_WORKSPACE"]
        # Expected structure by UI: {'counts': {...}, 'total_files': int, 'total_size_mb': float}
        stats = {
            "counts": {"PROJ": 0, "TECH": 0, "MGT": 0}, 
            "total_files": 0,
            "total_size_mb": 0.0
        }
        
        total_bytes = 0
        
        # Mapping from Category code to folder prefix
        # This should ideally come from rules or config, but hardcoded matching strict workspace structure for dashboard stats is acceptable for now.
        cat_map = {
            "PROJ": "02_Projects",
            "TECH": "03_Tech",
            "MGT": "01_Management"
        }
        
        for category, subfolder in cat_map.items():
            scan_dir = os.path.join(workspace, subfolder)
            
            count = 0
            if os.path.exists(scan_dir):
                for root, _, files in os.walk(scan_dir):
                    count += len(files)
                    for f in files:
                        try:
                            total_bytes += os.path.getsize(os.path.join(root, f))
                        except:
                            pass
            
            stats["counts"][category] = count
            stats["total_files"] += count
            
        stats["total_size_mb"] = total_bytes / (1024 * 1024)
            
        return stats
