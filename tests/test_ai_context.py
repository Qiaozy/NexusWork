import sys
import os
import unittest
from unittest.mock import MagicMock, patch
import json
import shutil

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus_brain import Brain

class TestAIContext(unittest.TestCase):
    def setUp(self):
        # Setup temporary config
        self.test_dir = os.path.join(os.path.dirname(__file__), "temp_ai_test")
        os.makedirs(self.test_dir, exist_ok=True)
        
        self.config = {
            "PRIMARY_WORKSPACE": self.test_dir,
            "AI_API_KEY": "dummy_key" 
        }
        
        self.brain = Brain(self.config)
        # Inject Active Projects
        self.brain.memory["active_projects"] = ["DeepSeek_Adapt", "LinSeerCube"]

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    @patch("google.generativeai.GenerativeModel")
    def test_ai_active_project_mapping(self, mock_model_cls):
        # Mock AI Response
        mock_model = MagicMock()
        mock_model_cls.return_value = mock_model
        
        # Simulate AI returning a JSON where it identified a project relation
        # File: "LLM_Config.json" -> AI thinks it belongs to "DeepSeek_Adapt"
        ai_response_text = """
        {
            "LLM_Config.json": {
                "category": "PROJ", 
                "project": "DeepSeek_Adapt", 
                "subject": "Config", 
                "explanation": "Related to DeepSeek LLM"
            }
        }
        """
        mock_response = MagicMock()
        mock_response.text = ai_response_text
        mock_model.generate_content.return_value = mock_response
        
        # Execute
        results = self.brain.analyze_batch(["LLM_Config.json"])
        
        # Verify
        self.assertIn("LLM_Config.json", results)
        res = results["LLM_Config.json"]
        
        self.assertEqual(res["matched_by"], "ai_active_project")
        self.assertEqual(res["category"], "PROJ")
        self.assertEqual(res["keyword"], "DeepSeek_Adapt") # Should start with project name
        self.assertTrue("DeepSeek_Adapt" in res["target_subpath"])

    @patch("google.generativeai.GenerativeModel")
    def test_ai_prompt_injection(self, mock_model_cls):
        # Verify that active projects are actually sent in the prompt
        mock_model = MagicMock()
        mock_model_cls.return_value = mock_model
        mock_response = MagicMock()
        mock_response.text = "{}"
        mock_model.generate_content.return_value = mock_response
        
        self.brain.analyze_batch(["dummy.txt"])
        
        # Check call args
        args, _ = mock_model.generate_content.call_args
        prompt = args[0]
        
        self.assertIn("DeepSeek_Adapt", prompt)
        self.assertIn("LinSeerCube", prompt)
        self.assertIn("Context - Active Projects", prompt)

if __name__ == '__main__':
    unittest.main()
