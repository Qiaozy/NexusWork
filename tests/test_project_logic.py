import sys
import os
import unittest
import json
import shutil
import datetime

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus_brain import Brain

class TestProjectLogic(unittest.TestCase):
    def setUp(self):
        # Setup temporary config
        self.test_dir = os.path.join(os.path.dirname(__file__), "temp_test_config")
        os.makedirs(self.test_dir, exist_ok=True)
        
        self.config = {
            "PRIMARY_WORKSPACE": self.test_dir,
            "AI_API_KEY": None # Disable AI for logic test
        }
        
        self.brain = Brain(self.config)
        
        # Inject Memory with Active Projects directly for testing
        self.brain.memory = {
            "user_rules": [],
            "active_projects": ["LinSeerCube", "DeepSeek_Adapt", "GHGY"]
        }

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_active_project_match_linseer(self):
        # Test LinSeerCube match
        filename = "20231001_LinSeerCube_TestPlan.docx"
        result = self.brain.analyze_file(filename)
        
        self.assertIsNotNone(result, "Should match active project")
        self.assertEqual(result["category"], "PROJ")
        self.assertEqual(result["matched_by"], "active_project")
        self.assertEqual(result["keyword"], "LinSeerCube")
        
        current_year = str(datetime.date.today().year)
        expected_subpath = f"02_Projects\\LinSeerCube_{current_year}"
        self.assertEqual(result["target_subpath"], expected_subpath)

    def test_active_project_match_ghgy(self):
        # Test GHGY match
        filename = "GHGY_Performance_Report.xlsx"
        result = self.brain.analyze_file(filename)
        
        self.assertIsNotNone(result)
        self.assertEqual(result["keyword"], "GHGY")
        self.assertEqual(result["category"], "PROJ")

    def test_match_priority(self):
        # Active Project should match even if keyword exists in rules
        # Assuming "Report" is in default rules (it usually is or similar keywords)
        # But "LinSeerCube" is active project.
        
        # Let's try a filename that has both project and a rule keyword
        # "LinSeerCube_MeetingMinutes.docx" -> "Meeting" might be in rules for MGT.
        # But Active Project (Priority 2) should beat Configurable Rules (Priority 3).
        
        filename = "LinSeerCube_Meeting_Minutes.docx"
        result = self.brain.analyze_file(filename)
        
        self.assertEqual(result["matched_by"], "active_project") 
        # If it matched rule, it would be 'rule' and likely MGT category.

    def test_no_match(self):
        # Use a random name that shouldn't match anything
        filename = "Random_Unrelated_File_v99.xyz"
        result = self.brain.analyze_file(filename)
        # It might be None if no rules match
        # Warning: Default rules are loaded in Brain init if rules.md missing.
        # But we pointed config to empty dir, so rules.md is missing -> creates default rules.
        # Default rules match "Report", "Meeting", etc.
        # "Random_Unrelated_File_v99" shouldn't match default rules.
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
