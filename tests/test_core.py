import unittest
import sys
import os
import datetime

# Add parent directory to path so we can import nexus_core
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import nexus_core

class TestNexusCore(unittest.TestCase):
    
    def setUp(self):
        # Override config for testing if needed
        pass

    def test_match_proj(self):
        filename = "20231001_某某银行项目验收报告.docx"
        match = nexus_core.match_keyword(filename)
        self.assertIsNotNone(match)
        self.assertEqual(match['category'], "PROJ")
        self.assertIn("02_Projects", match['target_subpath'])
        
    def test_match_tech(self):
        filename = "Linux服务器性能调优指南.pdf"
        match = nexus_core.match_keyword(filename)
        self.assertIsNotNone(match)
        self.assertEqual(match['category'], "TECH")
        self.assertIn("03_Tech", match['target_subpath'])
        
    def test_match_mgt(self):
        filename = "Q3季度汇报.pptx"
        match = nexus_core.match_keyword(filename)
        self.assertIsNotNone(match)
        self.assertEqual(match['category'], "MGT")
        
    def test_no_match(self):
        filename = "Unknown_File.txt"
        match = nexus_core.match_keyword(filename)
        self.assertIsNone(match)

    def test_generate_new_name_with_date(self):
        filename = "20231001_TestDoc.docx"
        category = "PROJ"
        template = "{date}_PROJ_验收_"
        target_dir = "C:\\Tmp" # Dummy
        
        # Mock os.path.exists to avoid checking real FS
        original_exists = os.path.exists
        os.path.exists = lambda x: False
        
        name, path = nexus_core.generate_new_name(filename, category, template, target_dir)
        
        os.path.exists = original_exists # Restore
        
        self.assertTrue(name.startswith("20231001_PROJ_验收_"))
        self.assertTrue(name.endswith("TestDoc.docx"))

    def test_generate_new_name_no_date_in_filename(self):
        filename = "MyReport.docx"
        category = "MGT"
        template = "{date}_MGT_"
        target_dir = "C:\\Tmp"
        
        original_exists = os.path.exists
        os.path.exists = lambda x: False
        
        name, path = nexus_core.generate_new_name(filename, category, template, target_dir)
        
        os.path.exists = original_exists
        
        today = datetime.date.today().strftime("%Y%m%d")
        self.assertTrue(name.startswith(f"{today}_MGT_"))

if __name__ == '__main__':
    unittest.main()
