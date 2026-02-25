import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus_siyuan import SiYuanClient

class TestSiYuanIntegration(unittest.TestCase):
    def setUp(self):
        self.config = {
            "SIYUAN_API_URL": "http://mock-url",
            "SIYUAN_API_TOKEN": "mock_token"
        }
        self.client = SiYuanClient(self.config)

    @patch("nexus_siyuan.SiYuanClient._post")
    def test_ensure_project_doc_creation(self, mock_post):
        # Mock search_notebook_id to return a valid ID
        # The first call to _post in ensure_project_doc is usually search_notebook_id -> lsNotebooks
        # Then run_sql -> sql
        # Then create_doc -> createDocWithMd
        
        # We need to orchestrate the side effects of _post
        def side_effect(endpoint, data):
            if endpoint == "/api/notebook/lsNotebooks":
                return {"code": 0, "data": {"notebooks": [{"id": "nb_123", "name": "NexusWork"}]}}
            elif endpoint == "/api/query/sql":
                # Simulate "Not Found" so it triggers creation
                return {"code": 0, "data": []}
            elif endpoint == "/api/filetree/createDocWithMd":
                # Check the template content here!
                content = data.get("markdown", "")
                if "## 🎯 Goals" in content and "## 📋 Tasks" in content:
                    return {"code": 0, "data": "new_doc_id"}
                else:
                    return {"code": -1, "msg": "Template mismatch"}
            return {"code": -1}

        mock_post.side_effect = side_effect
        
        doc_id = self.client.ensure_project_doc("New Project")
        
        self.assertEqual(doc_id, "new_doc_id")
        
        # Verify calls
        # We expect at least these calls
        # 1. lsNotebooks
        # 2. sql
        # 3. createDocWithMd
        self.assertTrue(mock_post.call_count >= 3)
        
        # Check create doc arguments
        # find the call to createDocWithMd
        create_call = None
        for call in mock_post.call_args_list:
             if call[0][0] == "/api/filetree/createDocWithMd":
                 create_call = call
                 break
        
        self.assertIsNotNone(create_call)
        args, _ = create_call
        data = args[1]
        self.assertIn("# New Project", data["markdown"])
        self.assertIn("## 🎯 Goals", data["markdown"])

if __name__ == '__main__':
    unittest.main()
