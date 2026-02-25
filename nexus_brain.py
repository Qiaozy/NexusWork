import os
import json
import re
import datetime
# Placeholder for AI library (e.g. google.generativeai or openai)
# import google.generativeai as genai

class Brain:
    def __init__(self, config):
        self.config = config
        self.config_dir = os.path.join(config["PRIMARY_WORKSPACE"], ".nexus_config")
        self.memory_path = os.path.join(self.config_dir, "memory.json")
        self.rules_path = os.path.join(self.config_dir, "rules.md")
        
        self.memory = self.load_memory()
        self._ensure_default_active_projects() # Ensure defaults exists
        self.rules = self.load_rules() # Load from Markdown
        self.known_paths = self.load_known_paths() # Load known paths (from memory for now)

    def _ensure_default_active_projects(self):
        defaults = [
            "01_京东自动化平台",
            "02_智算项目",
            "03_金融行业分析",
            "04_售前数据平台",
            "05_售前测试评审"
        ]
        if "active_projects" not in self.memory:
            self.memory["active_projects"] = defaults
            self.save_memory()
        else:
            # Optional: Start with defaults if empty or just ensure they are there?
            # User might have deleted them. Let's strictly add them if list is empty to avoid overriding user deletions?
            # Or just merge? The requirement was "Pre-load".
            # Let's check if the list is empty.
            if not self.memory["active_projects"]:
                 self.memory["active_projects"] = defaults
                 self.save_memory()

    def load_rules(self):
        """Loads rules from rules.md Markdown table."""
        if not os.path.exists(self.rules_path):
            return self._create_default_rules()
            
        rules = []
        try:
            with open(self.rules_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Simple Markdown Table Parser
            # Expects: | Keyword | Category | Subpath | Naming |
            in_table = False
            for line in lines:
                line = line.strip()
                if line.startswith("|") and "Keyword" in line and "Category" in line:
                    in_table = True
                    continue
                if in_table and line.startswith("|") and "---" in line:
                    continue
                if in_table and line.startswith("|"):
                    parts = [p.strip() for p in line.split("|") if p.strip()]
                    if len(parts) >= 4:
                        # parts: [Keyword, Category, Subpath, Naming]
                        # Keyword might be comma separated string
                        keywords = [k.strip() for k in parts[0].split(",")]
                        rules.append({
                            "keywords": keywords,
                            "category": parts[1],
                            "subpath_tmpl": parts[2],
                            "name_tmpl": parts[3]
                        })
        except Exception as e:
            print(f"Error loading rules.md: {e}")
            return self._create_default_rules()
            
        return rules

    def save_rules(self, rules_data):
        """
        Saves rules to Markdown.
        rules_data: list of dicts {keywords: [], category, subpath_tmpl, name_tmpl}
        """
        try:
            os.makedirs(self.config_dir, exist_ok=True)
            with open(self.rules_path, 'w', encoding='utf-8') as f:
                f.write("# NexusWork Classification Rules\n\n")
                f.write("Determine how files are classified based on keywords.\n\n")
                f.write("| Keyword | Category | Subpath Template | Naming Template |\n")
                f.write("| :--- | :--- | :--- | :--- |\n")
                
                for r in rules_data:
                    kw_str = ", ".join(r["keywords"])
                    f.write(f"| {kw_str} | {r['category']} | {r['subpath_tmpl']} | {r['name_tmpl']} |\n")
            
            self.rules = rules_data
        except Exception as e:
            print(f"Error saving rules: {e}")

    def _create_default_rules(self):
        default_rules = [
            {
                "keywords": ["集采", "客户", "验收", "SOW", "投标文件", "标书"],
                "category": "PROJ",
                "subpath_tmpl": r"02_Projects\{subject}_{year}",
                "name_tmpl": r"{date}_PROJ_{subject}_"
            },
            {
                "keywords": ["调优", "性能", "测试", "Benchmark"],
                "category": "TECH",
                "subpath_tmpl": r"03_Tech\{subject}",
                "name_tmpl": r"{date}_TECH_调优_"
            },
            {
                "keywords": ["标准", "研发", "规范", "Spec", "白皮书"],
                "category": "TECH",
                "subpath_tmpl": r"03_Tech\Standard",
                "name_tmpl": r"TECH_标准_"
            },
            {
                "keywords": ["会议", "项目", "汇报", "Minutes", "周报", "月报"],
                "category": "MGT",
                "subpath_tmpl": r"01_Management\{year}\Meeting",
                "name_tmpl": r"{date}_MGT_Meeting_"
            }
        ]
        self.save_rules(default_rules)
        return default_rules

    def load_known_paths(self):
        # Stored in memory.json under "known_paths"
        return self.memory.get("known_paths", {})

    def add_known_path(self, path, note=""):
        if "known_paths" not in self.memory:
            self.memory["known_paths"] = {}
        self.memory["known_paths"][path] = note
        self.save_memory()

    def load_memory(self):
        """Loads learned rules from JSON."""
        if os.path.exists(self.memory_path):
            try:
                with open(self.memory_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading memory: {e}")
                return {"user_rules": []}
        else:
            return {"user_rules": []}

    def save_memory(self):
        """Persists memory to JSON."""
        try:
            os.makedirs(os.path.dirname(self.memory_path), exist_ok=True)
            with open(self.memory_path, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving memory: {e}")

    def update_memory(self, filename, category, target_subpath, naming_template):
        """
        Learns from user correction. 
        Stores a specific rule for this file structure or keyword.
        For simplicity v1: Stores exact filename regex or simplified pattern.
        """
        # Create a simplified pattern/keyword from the filename
        # E.g. "UnusualName_v2.docx" -> Keyword "UnusualName"
        # This is a heuristic; could be improved.
        name_stem = os.path.splitext(filename)[0]
        # Remove date if present
        name_stem = re.sub(r"^\d{8}[-_]?", "", name_stem) 
        
        new_rule = {
            "keyword": name_stem, # Treat the whole stem as a keyword for now
            "category": category,
            "target_subpath": target_subpath,
            "naming_template": naming_template,
            "type": "learned"
        }
        
        # Check if exists and update
        for rule in self.memory["user_rules"]:
            if rule["keyword"] == name_stem:
                rule.update(new_rule)
                self.save_memory()
                return

        self.memory["user_rules"].append(new_rule)
        self.save_memory()

        self.memory["user_rules"].append(new_rule)
        self.save_memory()

    def add_active_project(self, project_name):
        """Adds a new active project to memory."""
        if "active_projects" not in self.memory:
            self.memory["active_projects"] = []
            
        if project_name not in self.memory["active_projects"]:
            self.memory["active_projects"].append(project_name)
            self.save_memory()
            return True
        return False

    def remove_active_project(self, project_name):
        """Removes an active project from memory."""
        if "active_projects" in self.memory:
            if project_name in self.memory["active_projects"]:
                self.memory["active_projects"].remove(project_name)
                self.save_memory()
                return True
        return False

    def _get_start_year(self):
        return str(datetime.date.today().year)

    def analyze_file(self, filename):
        """
        Determines the category and target path for a file.
        Priority:
        1. Memory (User Learned Rules)
        2. Static Keyword Matrix (Rule-based)
        3. AI Analysis (Cloud API) - TODO
        """
        
    def analyze_batch(self, filenames):
        """
        Analyzes a batch of files.
        1. Checks rules/memory first for each file.
        2. Sends UNMATCHED files to AI in a single batch request.
        3. Returns a dict {filename: result_dict}.
        """
        results = {}
        unmatched = []
        
        # 1. Local Check
        for f in filenames:
            res = self.analyze_file(f, skip_ai=True) # Modified analyze_file to skip AI
            if res:
                results[f] = res
            else:
                unmatched.append(f)
                
        # 2. Batch AI (Chunked)
        if unmatched and self.config.get("AI_API_KEY"):
            BATCH_SIZE = 100
            for i in range(0, len(unmatched), BATCH_SIZE):
                chunk = unmatched[i:i + BATCH_SIZE]
                print(f"Processing AI batch {i//BATCH_SIZE + 1}/{(len(unmatched)-1)//BATCH_SIZE + 1} ({len(chunk)} files)...")
                try:
                    ai_results = self._call_ai_batch(chunk)
                    results.update(ai_results)
                except Exception as e:
                    print(f"Batch chunk failed: {e}")
            
        return results

        return None

    def analyze_file(self, filename, skip_ai=False):
        """
        Determines the category and target path for a file.
        Priority:
        1. Memory (User Learned Rules)
        2. **Active Projects** (New - check against project names)
        3. Configurable Rules (from rules.md)
        4. AI Analysis (Cloud API)
        """
        
        # 1. Check Memory
        for rule in self.memory.get("user_rules", []):
            if rule["keyword"] in filename:
                return self._construct_result(filename, rule, "memory", matched_keyword=rule["keyword"])

        # 2. Check Active Projects (New)
        active_projects = self.memory.get("active_projects", [])
        for proj in active_projects:
            # Simple check: if project name is in filename (case-insensitive perhaps?)
            # Project names like "LinSeerCube" might not match "灵犀Cube", but "Cube" might.
            # For now, let's assume direct match or partial match if the project is a keyword itself.
            if proj in filename:
                # Construct a project result
                year = self._get_start_year() # Get current year
                return {
                    "matched_by": "active_project",
                    "keyword": proj,
                    "category": "PROJ",
                    "target_subpath": f"02_Projects\\{proj}_{year}",
                    "naming_template": f"{{date}}_PROJ_{proj}_",
                    "original_filename": filename
                }

        # 3. Check Configurable Rules
        for rule in self.rules:
            for kw in rule["keywords"]:
                if kw in filename:
                    return self._construct_result(filename, rule, "rule", matched_keyword=kw)

        # 4. AI Analysis
        if not skip_ai and self.config.get("AI_API_KEY"):
            return self._call_ai_for_analysis(filename)

        return None

    def _construct_result(self, filename, rule, source, matched_keyword=None):
        # Result construction Logic
        if not matched_keyword:
             matched_keyword = rule.get("keyword", "General")
             
        subject = matched_keyword
        year = self._get_start_year()
        
        # Handle templates
        subpath = rule.get("target_subpath")
        if not subpath and "subpath_tmpl" in rule:
             subpath = rule["subpath_tmpl"].format(subject=subject, year=year)
        
        naming = rule.get("naming_template")
        if not naming and "name_tmpl" in rule:
            naming = rule["name_tmpl"]
            
        if naming and "{subject}" in naming:
            naming = naming.replace("{subject}", subject)
            
        return {
            "matched_by": source,
            "keyword": matched_keyword,
            "category": rule.get("category"),
            "target_subpath": subpath,
            "naming_template": naming,
            "original_filename": filename
        }

    def _call_ai_batch(self, filenames):
        """
        Sends a list of filenames to AI for batch classification.
        Returns dict {filename: result}
        """
        api_key = self.config.get("AI_API_KEY")
        if not api_key: return {}
        
        # Prepare Context
        paths_ctx = ""
        if self.known_paths:
            paths_ctx = "Context - Existing Folders (Use these if relevant):\n"
            for p, note in list(self.known_paths.items())[:20]: 
                paths_ctx += f"- {p} ({note})\n"
        
        # Inject Active Projects Context
        active_projects = self.memory.get("active_projects", [])
        projects_ctx = ""
        if active_projects:
            projects_ctx = "Context - Active Projects (Target these if partially related):\n"
            for p in active_projects:
                projects_ctx += f"- {p}\n"

        files_str = "\n".join(filenames)
        
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            
            candidates = ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-1.0-pro']
            model = None
            for m in candidates:
                try:
                    model = genai.GenerativeModel(m)
                    break
                except: continue
            
            if not model: return {}

            prompt = f"""
            You are a file organization assistant. Analyze the following list of filenames and recommend a category and folder structure for each.
            
            Guidelines:
            1. **Active Projects** (Highest Priority): Check the provided "Context - Active Projects". If a file is related to one of them, assign category "01_进行中项目" and set "project" to the exact Active Project name.
            2. **Technical Knowledge** (Reference): If a file is a manual, guide, whitepaper, or spec (and NOT specific to an active project's daily work), assign category "02_技术知识库". Subject examples: "01_技术规格书", "02_行业研究报告", "03_学习培训资料".
            3. **Admin** (Routine): If a file is a weekly report, reimbursement, or HR process, assign category "03_行政事务". Subject examples: "01_工作汇报", "02_人事流程", "03_财务报销".
            4. **Subject**: Extract a short Chinese subject/topic.
            
            {projects_ctx}
            {paths_ctx}
            
            Filenames:
            {files_str}
            
            Return a JSON object where keys are filenames and values are objects:
            {{
                "filename1.docx": {{ "category": "01_进行中项目", "project": "01_京东自动化平台", "subject": "需求", "explanation": "..." }},
                "manual.pdf": {{ "category": "02_技术知识库", "project": null, "subject": "01_技术规格书", "explanation": "..." }}
            }}
            """
            
            response = model.generate_content(prompt)
            # Cleanup Markdown wrapper
            text = response.text.replace("```json", "").replace("```", "").strip()
            
            batch_data = json.loads(text)
            results = {}
            
            year = self._get_start_year()
            
            for fname, data in batch_data.items():
                if fname not in filenames:
                    continue
                    
                cat = data.get("category", "Unclassified")
                subj = data.get("subject", "General")
                expl = data.get("explanation", "")
                ai_proj = data.get("project")
                
                # Dynamic Template Construction
                # Dynamic Template Construction
                # Default fallback
                target_subpath = f"09_其他归档\\{cat}\\{subj}_{year}"
                matched_by = "ai"
                
                # Standard mapping
                if ai_proj and ai_proj in active_projects:
                    # AI identified an active project
                    target_subpath = f"01_进行中项目\\{ai_proj}" # Project folder is flat or per year? User proposal implied flat "01_京东自动化平台"
                    cat = "01_进行中项目"
                    matched_by = "ai_active_project"
                    subj = ai_proj
                elif "01_进行中项目" in cat:
                     target_subpath = f"01_进行中项目\\{subj}"
                     cat = "01_进行中项目"
                elif "02_技术知识库" in cat:
                    target_subpath = f"02_技术知识库\\{subj}"
                    cat = "02_技术知识库"
                elif "03_行政事务" in cat:
                    # For Admin, we often want year separation
                    target_subpath = f"03_行政事务\\{subj}\\{year}年"
                    cat = "03_行政事务"
                elif "Project" in cat or "PROJ" in cat:
                    target_subpath = f"01_进行中项目\\{subj}"
                    cat = "01_进行中项目"
                elif "Tech" in cat or "Code" in cat or "TECH" in cat:
                    target_subpath = f"02_技术知识库\\{subj}"
                    cat = "02_技术知识库"
                elif "Management" in cat or "Meeting" in cat or "MGT" in cat:
                    target_subpath = f"03_行政事务\\工作汇报\\{year}年"
                    cat = "03_行政事务"
                 
                naming = f"{{date}}_{cat}_{subj}_"
                
                results[fname] = {
                    "matched_by": matched_by,
                    "keyword": ai_proj if ai_proj else "AI_Batch",
                    "category": cat,
                    "target_subpath": target_subpath,
                    "naming_template": naming,
                    "original_filename": fname,
                    "explanation": expl,
                    "ai_project": ai_proj 
                }
            return results
            
        except Exception as e:
            print(f"Batch AI Failed: {e}")
            return {}

    def _call_ai_for_analysis(self, filename):
        # Legacy single file wrapper
        res = self._call_ai_batch([filename])
        return res.get(filename)

    def get_template_for_category(self, category):
        """Returns default templates for a given category from rules."""
        for rule in self.rules:
            if rule["category"] == category:
                return rule["subpath_tmpl"], rule["name_tmpl"]
        
        # Fallback if no rule matches category
        if category == "PROJ":
             return r"02_Projects\{subject}_{year}", "{date}_PROJ_{subject}_"
        # ... others ...
        return None, None

    def infer_tasks_from_files(self, file_list):
        """
        Analyzes a list of filenames to infer current work tasks.
        Returns a list of task strings.
        """
        if not file_list:
            return []
            
        # 1. Prepare list string
        files_str = "\n".join([f['filename'] for f in file_list])
        
        # 2. Try AI if available
        api_key = self.config.get("AI_API_KEY")
        if api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=api_key)
                
                # Use a lightweight model for this simple task
                model = genai.GenerativeModel('gemini-1.5-flash')
                
                prompt = f"""
                You are a secretary. Based on the following list of files worked on recently, infer the 3-5 key tasks the user is currently working on.
                Group related files into a task.
                
                Files:
                {files_str}
                
                Return a JSON list of strings, e.g. ["Project X Acceptance", "Server Performance Tuning"].
                """
                
                response = model.generate_content(prompt)
                text = response.text.replace("```json", "").replace("```", "").strip()
                tasks = json.loads(text)
                if isinstance(tasks, list):
                    return tasks
            except Exception as e:
                print(f"AI Task Inference failed: {e}")
        
        # 3. Fallback: Simple heuristic
        # Group by common words or return generic summary
        return ["Review recent files to update plan"]
