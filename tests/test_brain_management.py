import sys
import os
import unittest
import shutil

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus_brain import Brain

class TestBrainManagement(unittest.TestCase):
    def setUp(self):
        # Setup temporary config
        self.test_dir = os.path.join(os.path.dirname(__file__), "temp_brain_test")
        os.makedirs(self.test_dir, exist_ok=True)
        
        self.config = {
            "PRIMARY_WORKSPACE": self.test_dir,
            "AI_API_KEY": None 
        }
        
        self.brain = Brain(self.config)
        # Ensure clean state
        self.brain.memory = {"user_rules": [], "active_projects": []}

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_add_active_project(self):
        proj = "New_Project_Alpha"
        self.brain.add_active_project(proj)
        
        self.assertIn(proj, self.brain.memory["active_projects"])
        
        # Verify persistence (mocking save or checking file)
        # Brain.save_memory() writes to memory.json
        mem_path = os.path.join(self.test_dir, ".nexus_config", "memory.json")
        self.assertTrue(os.path.exists(mem_path))
        
        with open(mem_path, 'r', encoding='utf-8') as f:
            saved_data = f.read()
            self.assertIn(proj, saved_data)

    def test_remove_active_project(self):
        proj = "Obsolete_Project"
        self.brain.add_active_project(proj)
        self.assertIn(proj, self.brain.memory["active_projects"])
        
        self.brain.remove_active_project(proj)
        self.assertNotIn(proj, self.brain.memory["active_projects"])

    def test_no_duplicate_project(self):
        proj = "Duplicate_Pro"
        self.brain.add_active_project(proj)
        res = self.brain.add_active_project(proj)
        self.assertFalse(res)
        self.assertEqual(self.brain.memory["active_projects"].count(proj), 1)

if __name__ == '__main__':
    unittest.main()
