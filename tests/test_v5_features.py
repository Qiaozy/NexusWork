import sys
import os
import json

# Setup path
sys.path.append(os.getcwd())

import nexus_core
from nexus_brain import Brain

def test_markdown_rules():
    print("\n--- Testing Markdown Rules Logic ---")
    
    # Mock config
    config = {
        "PRIMARY_WORKSPACE": os.path.abspath("./test_workspace"),
        "AI_PROVIDER": "Gemini",
        "AI_API_KEY": "dummy"
    }
    
    # 1. Init Brain
    brain = Brain(config)
    
    # 2. Check default rules creation
    if not os.path.exists(brain.rules_path):
        print("Creating default rules...")
        brain.save_rules(brain._create_default_rules())
    
    # 3. Load Rules
    rules = brain.load_rules()
    print(f"Loaded {len(rules)} rules from {brain.rules_path}")
    
    # 4. Verify content
    found_proj = False
    for r in rules:
        if r['category'] == "PROJ":
            found_proj = True
            print(f"Found PROJ rule: {r['keywords']}")
            break
            
    if found_proj:
        print("[PASS] Markdown rules loaded correctly.")
    else:
        print("[FAIL] PROJ rule not found.")

def test_analyze_logic():
    print("\n--- Testing Analyze File Logic ---")
    
    config = {
        "PRIMARY_WORKSPACE": os.path.abspath("./test_workspace"),
    }
    brain = Brain(config)
    
    # Mock file that should match a default rule
    filename = "AXA_Bank_验收报告_2023.docx"
    match = brain.analyze_file(filename)
    
    if match and match['category'] == "PROJ":
        print(f"[PASS] File '{filename}' matched to {match['category']} via {match['matched_by']}")
        print(f"      Target: {match['target_subpath']}")
    else:
        print(f"[FAIL] File '{filename}' failed to match. Result: {match}")

def test_archive_analyzer():
    print("\n--- Testing Archive Analyzer ---")
    try:
        from nexus_files import ArchiveAnalyzer
    except ImportError:
        print("[FAIL] Could not import ArchiveAnalyzer")
        return
        
    analyzer = ArchiveAnalyzer()
    
    # Needs valid workspace in config, but we can't easily mock nexus_core.CONFIG here without patching.
    # We will rely on default or existing config content.
    # However, let's just check if it runs without error and returns correct structure keys.
    
    try:
        res = analyzer.analyze()
        if 'counts' in res and 'total_files' in res and 'total_size_mb' in res:
            print(f"[PASS] ArchiveAnalyzer returned valid structure: {res.keys()}")
            print(f"      Counts: {res['counts']}")
        else:
            print(f"[FAIL] ArchiveAnalyzer returned missing keys: {res.keys()}")
    except Exception as e:
        print(f"[FAIL] ArchiveAnalyzer threw exception: {e}")

def test_path_normalization():
    print("\n--- Testing Path Normalization ---")
    
    # Mock some raw paths
    raw_paths = ["~/Downloads", r"C:\Windows/System32", r"%USERPROFILE%\Documents"]
    
    normalized = []
    for p in raw_paths:
        p = os.path.expanduser(p)
        p = os.path.expandvars(p)
        p = os.path.normpath(p)
        if os.path.exists(p):
            normalized.append(p)
            print(f"Path '{p}' exists.")
        else:
            print(f"Path '{p}' does not exist (expected for dummy paths if not real).")
            
    print(f"Tested {len(raw_paths)} paths, found {len(normalized)} valid on this system.")

def test_scan_exclusions():
    print("\n--- Testing Scan Exclusions ---")
    excludes = ["Cache", "WXWork"]
    dirs = ["MyProject", "WXWork_Data", "Code_Cache_v1", "ValidFolder"]
    
    print(f"Original Dirs: {dirs}")
    print(f"Excludes: {excludes}")
    
    # Simulate logic in FileScannerWorker
    for i in range(len(dirs) - 1, -1, -1):
        d_name = dirs[i]
        for ex in excludes:
            if ex.lower() in d_name.lower():
                print(f"  [Exclude] Removing '{d_name}' because matched '{ex}'")
                del dirs[i]
                break
                
    expected = ["MyProject", "ValidFolder"]
    if dirs == expected:
        print(f"[PASS] Filtered Dirs: {dirs}")
    else:
        print(f"[FAIL] Expected {expected}, got {dirs}")

def test_batch_ai():
    print("\n--- Testing Batch AI (Mock) ---")
    try:
        from nexus_core import brain
    except ImportError:
        print("Brain not available")
        return
        
    filenames = ["Meeting_Notes_2024.docx", "Project_X_Spec.docx", "Unrelated.txt"]
    
    # We can't easily mock the cloud call without patching, but we can test the structure works 
    # and local rules part returns immediately.
    
    # Inject a fake rule temporarily
    brain.memory["user_rules"].append({
        "keyword": "Project_X",
        "category": "PROJ",
        "target_subpath": "Mock/Project_X",
        "naming_template": "Mock_{date}_",
        "type": "learned"
    })
    
    # Analyze Batch
    results = brain.analyze_batch(filenames)
    
    # Check if Project X matched local
    if "Project_X_Spec.docx" in results:
        res = results["Project_X_Spec.docx"]
        if res["matched_by"] == "memory":
             print(f"[PASS] Local file matched correctly in batch: {res['category']}")
        else:
             print(f"[FAIL] Local file matched by {res['matched_by']}")
    else:
        print("[FAIL] Local file not in results")

    # Unrelated might not be in results if no API key, or empty result
    # This just ensures no crash.
    print(f"Batch analysis returned {len(results)} items.")

def test_imports():
    print("\n--- Testing UI Imports ---")
    try:
        import ui_components
        import ui_main
        print("[PASS] UI modules imported successfully.")
    except ImportError as e:
        print(f"[FAIL] Import Error: {e}")
    except Exception as e:
        print(f"[FAIL] Error importing UI: {e}")

if __name__ == "__main__":
    if not os.path.exists("./test_workspace"):
        os.makedirs("./test_workspace/.nexus_config", exist_ok=True)
        
    test_markdown_rules()
    test_analyze_logic()
    test_archive_analyzer()
    test_path_normalization()
    test_scan_exclusions()
    test_batch_ai()
    test_imports()
