import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus_brain import Brain

class TestClassificationLogic(unittest.TestCase):
    def setUp(self):
        self.test_dir = os.path.join(os.path.dirname(__file__), "temp_class_test")
        os.makedirs(self.test_dir, exist_ok=True)
        self.config = {
            "PRIMARY_WORKSPACE": self.test_dir,
            "AI_API_KEY": "dummy_key"
        }
        self.brain = Brain(self.config)
        # Mock memory to have specific active projects
        self.brain.memory["active_projects"] = ["01_京东自动化平台", "02_智算项目"]

        # Mock google.generativeai
        self.mock_genai = MagicMock()
        sys.modules["google.generativeai"] = self.mock_genai
        self.mock_model = MagicMock()
        self.mock_genai.GenerativeModel.return_value = self.mock_model

    def tearDown(self):
        if "google.generativeai" in sys.modules:
            del sys.modules["google.generativeai"]
        if os.path.exists(self.test_dir):
            import shutil
            shutil.rmtree(self.test_dir)

    def test_active_project_classification(self):
        # Case 1: Active Project (AI matches it)
        filename = "Project_Report.docx"
        
        # Mock AI JSON response text
        ai_response_json = {
            filename: {
                "category": "01_进行中项目",
                "project": "01_京东自动化平台",
                "subject": "周报",
                "explanation": "Related to JD automation"
            }
        }
        
        mock_response = MagicMock()
        import json
        mock_response.text = f"```json\n{json.dumps(ai_response_json)}\n```"
        self.mock_model.generate_content.return_value = mock_response
        
        # Run analyze_file
        # This will call _call_ai_for_analysis -> _call_ai_batch -> model.generate_content
        result = self.brain.analyze_file(filename)
        
        self.assertIsNotNone(result, "Result should not be None")
        self.assertEqual(result["category"], "01_进行中项目")
        # Expect flat structure: 01_进行中项目\01_京东自动化平台
        self.assertIn(r"01_进行中项目\01_京东自动化平台", result["target_subpath"])
        self.assertEqual(result["matched_by"], "ai_active_project")

    def test_technical_knowledge_classification(self):
        # Case 2: Technical Knowledge
        filename = "Python_Guide.pdf"
        
        ai_response_json = {
            filename: {
                "category": "02_技术知识库",
                "project": None,
                "subject": "03_学习培训资料",
                "explanation": "A python guide"
            }
        }
        
        mock_response = MagicMock()
        import json
        mock_response.text = json.dumps(ai_response_json)
        self.mock_model.generate_content.return_value = mock_response
        
        result = self.brain.analyze_file(filename)
        
        self.assertEqual(result["category"], "02_技术知识库")
        self.assertIn(r"02_技术知识库\03_学习培训资料", result["target_subpath"])

    def test_admin_classification(self):
        # Case 3: Admin
        filename = "Reimbursement.xlsx"
        year = self.brain._get_start_year()
        
        ai_response_json = {
            filename: {
                "category": "03_行政事务",
                "project": None,
                "subject": "03_财务报销",
                "explanation": "Finance stuff"
            }
        }
        
        mock_response = MagicMock()
        import json
        mock_response.text = json.dumps(ai_response_json)
        self.mock_model.generate_content.return_value = mock_response
        
        result = self.brain.analyze_file(filename)
        
        self.assertEqual(result["category"], "03_行政事务")
        # Admin typically has year in path
        expected_subpath = f"03_行政事务\\03_财务报销\\{year}年"
        self.assertEqual(result["target_subpath"], expected_subpath)

if __name__ == '__main__':
    unittest.main()
