import unittest
import sys
from unittest.mock import MagicMock, patch
import os
import json

# Adjust path to import brain
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock google.generativeai before importing logic that might use it
mock_genai = MagicMock()
sys.modules["google.generativeai"] = mock_genai

from nexus_brain import Brain

class TestClassificationV5(unittest.TestCase):
    def setUp(self):
        self.mock_config = {
            "PRIMARY_WORKSPACE": "c:\\test_work",
            "AI_API_KEY": "fake_key",
            "AI_PROVIDER": "Gemini"
        }
        # Mocking file operations to avoid real IO
        with patch('builtins.open', unittest.mock.mock_open(read_data='{}')), \
             patch('os.makedirs'):
            self.brain = Brain(self.mock_config)
            
    def test_ensure_default_active_projects(self):
        """Verify default active projects are loaded."""
        defaults = [
            "01_京东自动化平台",
            "02_智算项目",
            "03_金融行业分析",
            "04_售前数据平台",
            "05_售前测试评审"
        ]
        active_projects = self.brain.memory.get("active_projects", [])
        for d in defaults:
            self.assertIn(d, active_projects)

    @patch('google.generativeai.GenerativeModel')
    @patch('google.generativeai.configure')
    def test_ai_classification_pillars(self, mock_configure, mock_model_cls):
        """Verify AI response mapping to 3 pillars."""
        
        # Mock AI Response
        mock_response_content = {
            "project_file.docx": {
                "category": "01_进行中项目",
                "project": "01_京东自动化平台",
                "subject": "需求规格",
                "explanation": "Active Project match"
            },
            "manual.pdf": {
                "category": "02_技术知识库",
                "project": None,
                "subject": "01_技术规格书",
                "explanation": "Tech Spec"
            },
            "report.xlsx": {
                "category": "03_行政事务",
                "project": None,
                "subject": "工作汇报",
                "explanation": "Weekly Report"
            }
        }
        
        mock_model_instance = MagicMock()
        mock_model_instance.generate_content.return_value.text = "```json\n" + json.dumps(mock_response_content) + "\n```"
        mock_model_cls.return_value = mock_model_instance
        
        # Call batch analysis
        filenames = ["project_file.docx", "manual.pdf", "report.xlsx"]
        results = self.brain._call_ai_batch(filenames)
        
        # Verify Project Pillar
        res_proj = results.get("project_file.docx")
        self.assertEqual(res_proj['category'], "01_进行中项目")
        self.assertIn("01_进行中项目", res_proj['target_subpath'])
        self.assertIn("京东自动化平台", res_proj['target_subpath'])
        
        # Verify Tech Pillar
        res_tech = results.get("manual.pdf")
        self.assertEqual(res_tech['category'], "02_技术知识库")
        self.assertIn("02_技术知识库", res_tech['target_subpath'])
        
        # Verify Admin Pillar
        res_admin = results.get("report.xlsx")
        self.assertEqual(res_admin['category'], "03_行政事务")
        # Admin usually has year
        import datetime
        current_year = str(datetime.date.today().year)
        self.assertIn(f"{current_year}年", res_admin['target_subpath'])

if __name__ == '__main__':
    unittest.main()
