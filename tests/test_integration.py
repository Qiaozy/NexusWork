import sys
import os
import unittest
import shutil
import datetime
from unittest.mock import MagicMock, patch

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import core modules
import nexus_core
from nexus_brain import Brain
from nexus_siyuan import SiYuanClient

class TestIntegration(unittest.TestCase):
    def setUp(self):
        # Setup temporary workspace
        self.test_dir = os.path.join(os.path.dirname(__file__), "temp_integration_test")
        self.source_dir = os.path.join(self.test_dir, "Downloads")
        self.archive_dir = os.path.join(self.test_dir, "Archive")
        
        os.makedirs(self.source_dir, exist_ok=True)
        os.makedirs(self.archive_dir, exist_ok=True)
        
        # Mock Config in nexus_core
        self.original_config = nexus_core.CONFIG.copy()
        nexus_core.CONFIG.update({
            "PRIMARY_WORKSPACE": self.archive_dir,
            "SOURCE_PATHS": [self.source_dir],
            "AI_API_KEY": "dummy_key",
            "SIYUAN_API_URL": "http://mock-siyuan",
            "SIYUAN_API_TOKEN": "mock_token"
        })
        
        # Re-init brain and siyuan in nexus_core with new config
        nexus_core.brain = Brain(nexus_core.CONFIG)
        nexus_core.siyuan = SiYuanClient(nexus_core.CONFIG)
        
        # Mock Active Projects
        nexus_core.brain.memory["active_projects"] = ["PROJ_A", "PROJ_B"]
        
        # Create dummy file
        self.test_file = os.path.join(self.source_dir, "PROJ_A_Report_20240101.docx")
        with open(self.test_file, "w") as f:
            f.write("dummy content")

    def tearDown(self):
        # Restore config
        nexus_core.CONFIG = self.original_config
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    @patch("nexus_siyuan.SiYuanClient.append_file_link")
    @patch("nexus_brain.Brain.analyze_file")
    def test_full_flow(self, mock_analyze, mock_siyuan_link):
        """
        Verify: Scan -> Analyze -> Archive -> Link
        """
        # 1. Setup Mock Analysis Result
        mock_analyze.return_value = {
            "category": "01_进行中项目",
            "target_subpath": r"01_进行中项目\PROJ_A",
            "naming_template": "{date}_PROJ_PROJ_A_",
            "matched_by": "memory", # or AI, doesn't matter for core flow
            "original_filename": "PROJ_A_Report_20240101.docx"
        }
        
        # 2. Execute Archive directly (simulating what UI or batch process would do)
        # We start with the file path
        
        # Test match_keyword wrapper
        match = nexus_core.match_keyword(self.test_file)
        self.IsNotNone(match)
        self.assertEqual(match["category"], "01_进行中项目")
        
        # Generate Target Path
        target_dir_full = os.path.join(nexus_core.CONFIG["PRIMARY_WORKSPACE"], match["target_subpath"])
        new_name, final_path = nexus_core.generate_new_name(
            self.test_file, 
            match["category"], 
            match["naming_template"], 
            target_dir_full
        )
        
        # Expected Name: 20240101_PROJ_PROJ_A_Report.docx (approximately)
        # Our template: {date}_PROJ_PROJ_A_
        # Original stem: PROJ_A_Report_20240101 -> clean -> Report
        # So: 20240101_PROJ_PROJ_A_Report.docx
        print(f"Generated Name: {new_name}")
        self.assertTrue(new_name.startswith("20240101_PROJ_PROJ_A_"))
        
        # 3. Execute Archive
        project_name = "PROJ_A" # Derived from logic or UI selection
        # Logic in UI usually picks project_name from subpath or specific field if available.
        # In this test, we pass it explicitly as if the user confirmed it.
        
        success, msg = nexus_core.execute_archive(
            self.test_file, 
            final_path, 
            project_name=project_name, 
            category=match["category"]
        )
        
        # 4. Assertions
        self.assertTrue(success, f"Archive failed: {msg}")
        self.assertTrue(os.path.exists(final_path), "File should be moved to target")
        self.assertFalse(os.path.exists(self.test_file), "Source file should be gone")
        
        # Verify SiYuan Link was called
        mock_siyuan_link.assert_called_once()
        args, _ = mock_siyuan_link.call_args
        self.assertEqual(args[0], "PROJ_A") # Project Name
        self.assertEqual(args[1], final_path) # Path
        self.assertEqual(args[2], "01_进行中项目") # Category

    def IsNotNone(self, val):
        self.assertIsNotNone(val)

if __name__ == '__main__':
    unittest.main()
