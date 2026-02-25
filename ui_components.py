from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QProgressBar, QMessageBox, QFrame,
                             QSplitter, QComboBox, QLineEdit, QTextEdit,
                             QScrollArea, QFormLayout, QFileDialog, QTabWidget,
                             QListWidget, QApplication)
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QPixmap, QIcon
import nexus_core
import nexus_files
from nexus_files import FileScannerWorker, ArchiveAnalyzer
import os
import datetime

# Helper for consistent buttons
class PrimaryButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setProperty("class", "primary")
        self.setCursor(Qt.PointingHandCursor)

class SecretaryPage(QWidget):
    def __init__(self, res_mgr, parent=None):
        super().__init__(parent)
        self.res_mgr = res_mgr
        self.tr = res_mgr.tr
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        # Header (Minimalist)
        header_layout = QHBoxLayout()
        title = QLabel(self.tr("Work Insight"))
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #333;")
        
        cur_month = datetime.datetime.now().strftime("%B %Y")
        month_lbl = QLabel(cur_month)
        month_lbl.setStyleSheet("font-size: 16px; color: #888;")
        
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(month_lbl)
        layout.addLayout(header_layout)
        
        layout.addSpacing(20)
        
        # Main Editor (Unified Plan)
        self.plan_editor = QTextEdit()
        self.plan_editor.setPlaceholderText("AI is analyzing your work context...")
        self.plan_editor.setStyleSheet("""
            QTextEdit {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 15px;
                font-size: 14px;
                line-height: 1.5;
            }
        """)
        layout.addWidget(self.plan_editor)
        
        # Bottom Actions
        bottom_layout = QHBoxLayout()
        
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #999; font-size: 12px;")
        
        self.btn_refresh = QPushButton(self.tr("Refresh Analysis"))
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self.btn_refresh.setFlat(True)
        self.btn_refresh.setStyleSheet("color: #0078d4; font-weight: bold;")
        
        self.btn_sync = QPushButton(self.tr("Sync to SiYuan"))
        self.btn_sync.setCursor(Qt.PointingHandCursor)
        self.btn_sync.setStyleSheet("""
            QPushButton {
                background-color: #333; 
                color: white; 
                border: none; 
                padding: 8px 20px; 
                border-radius: 18px; 
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #555;
            }
        """)
        
        bottom_layout.addWidget(self.lbl_status)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.btn_refresh)
        bottom_layout.addWidget(self.btn_sync)
        
        layout.addLayout(bottom_layout)
        
        # Connections
        self.btn_refresh.clicked.connect(self.generate_plan)
        self.btn_sync.clicked.connect(self.sync_plan)
        
        # Auto-load on show? For now, user manual trigger but cleaner UI.
        # Ideally, we should trigger this automatically on first load.
        # But scanning takes time, so manual is safer for now.

    def generate_plan(self):
        self.plan_editor.setPlaceholderText("Analyzing work patterns from your Source Paths...")
        self.lbl_status.setText("Scanning directories...")
        self.btn_refresh.setEnabled(False)
        self.worker = FileScannerWorker(days=30)
        self.worker.finished.connect(self.on_scan_finished)
        self.worker.error.connect(self.on_scan_error)
        self.worker.start()
        
    def on_scan_error(self, msg):
        self.lbl_status.setText("Error")
        self.btn_refresh.setEnabled(True)
        QMessageBox.warning(self, "Analysis Failed", msg)
        
    def on_scan_finished(self, files):
        self.btn_refresh.setEnabled(True)
        self.lbl_status.setText(f"Analyzed {len(files)} files")
        
        if not files:
            self.plan_editor.setText("# No recent activity detected.\n\nTry adding more Source Paths in Settings.")
            return
            
        try:
            tasks = nexus_core.brain.infer_tasks_from_files(files)
            
            # Minimalist Markdown Format
            md_text = f"# Work Plan: {datetime.datetime.now().strftime('%Y-%m')}\n\n"
            
            if tasks:
                md_text += "## Focus Areas\n"
                for task in tasks:
                    md_text += f"- [ ] **{task}**\n"
            else:
                md_text += "## Focus Areas\n- [ ] Review recent documents\n- [ ] Organize workspace\n"
            
            md_text += "\n## Notes\n- \n"
            
            self.plan_editor.setText(md_text)
                  
        except Exception as e:
            self.lbl_status.setText("AI Error")
            QMessageBox.critical(self, "Error", str(e))

    def sync_plan(self):
        month = datetime.datetime.now().strftime("%Y-%m")
        content = self.plan_editor.toPlainText()
        
        # Adapt for SiYuan API which expects simple dict structure in previous implementation,
        # or we update nexus_siyuan to handle raw markdown?
        # nexus_siyuan.push_work_plan expects 'focus' and 'weeks' list.
        # We need to bridge this new simple UI to the backend, OR update the backend to accept raw MD.
        # Let's try to parse the simple MD back to the structure, or simplify basic sync.
        
        # For 'Minimalist' philosophy, we shouldn't force specific structure if the user edits freely.
        # We will package the whole content as 'focus' for now if possible, or dummy weeks.
        
        # Simple parsing
        lines = content.split('\n')
        tasks = [line for line in lines if "- [ ]" in line]
        
        plan_data = {
            "month": month,
            "focus": content, # Send full content as focus/summary
            "weeks": [{"title": "Weekly Tasks", "tasks": tasks}] # Dummy week structure for compatibility
        }
            
        success, msg = nexus_core.siyuan.push_work_plan(month, plan_data)
        if success:
            self.lbl_status.setText("Synced")
            QMessageBox.information(self, self.tr("Success"), f"Synced to SiYuan!\n{msg}")
        else:
            self.lbl_status.setText("Sync Failed")
            QMessageBox.warning(self, "Sync Failed", msg)

class DashboardPage(QWidget):
    def __init__(self, res_mgr, parent=None):
        super().__init__(parent)
        self.res_mgr = res_mgr
        self.tr = res_mgr.tr
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Header
        title = QLabel(self.tr("Dashboard"))
        title.setStyleSheet("font-size: 28px; font-weight: bold;")
        layout.addWidget(title)
        
        subtitle = QLabel(self.tr("Welcome back"))
        subtitle.setStyleSheet("font-size: 16px; color: #666;")
        layout.addWidget(subtitle)
        
        # Stats Cards
        stats_layout = QHBoxLayout()
        self.card_proj = self._create_card(self.tr("Projects"), "PROJ")
        self.card_tech = self._create_card("Tech", "TECH")
        self.card_mgt = self._create_card("Management", "MGT")
        
        stats_layout.addWidget(self.card_proj)
        stats_layout.addWidget(self.card_tech)
        stats_layout.addWidget(self.card_mgt)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        # Archive Analysis
        analysis_frame = QFrame()
        analysis_frame.setProperty("class", "card")
        af_layout = QVBoxLayout(analysis_frame)
        af_layout.addWidget(QLabel("Current Workspace Analysis"))
        self.analysis_label = QLabel("Loading data...")
        af_layout.addWidget(self.analysis_label)
        
        layout.addWidget(analysis_frame)
        layout.addStretch()
        
        # Load Data
        self.refresh_stats()

    def _create_card(self, title, key):
        frame = QFrame()
        frame.setProperty("class", "card")
        frame.setFixedSize(220, 140)
        layout = QVBoxLayout(frame)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #666; font-size: 14px;")
        
        lbl_count = QLabel("0")
        lbl_count.setStyleSheet("font-size: 36px; font-weight: bold; color: #0078d4;")
        lbl_count.setObjectName(f"count_{key}")
        
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_count)
        layout.addStretch()
        
        return frame

    def refresh_stats(self):
        # Scan archive
        analyzer = ArchiveAnalyzer()
        results = analyzer.analyze()
        
        self.card_proj.findChild(QLabel, "count_PROJ").setText(str(results['counts'].get('PROJ', 0)))
        self.card_tech.findChild(QLabel, "count_TECH").setText(str(results['counts'].get('TECH', 0)))
        self.card_mgt.findChild(QLabel, "count_MGT").setText(str(results['counts'].get('MGT', 0)))
        
        txt = f"Total Files: {results['total_files']}\n"
        txt += f"Disk Usage: {results['total_size_mb']:.1f} MB"
        self.analysis_label.setText(txt)

class ReviewPage(QWidget):
    def __init__(self, res_mgr, parent=None):
        super().__init__(parent)
        self.res_mgr = res_mgr
        self.tr = res_mgr.tr
        
        main_layout = QHBoxLayout(self)
        
        # Left Panel (Table)
        left_widget = QWidget()
        layout = QVBoxLayout(left_widget)
        
        header = QLabel(self.tr("File Tidy"))
        header.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(header)
        
        self.table = QTableWidget()
        # Columns: Original, Category, Project, Proposed Name, Target Path, Tools
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([self.tr("Original File"), self.tr("Category"), self.tr("Project"), self.tr("Proposed Name"), self.tr("Target Path"), ""])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False) 
        layout.addWidget(self.table)
        
        # Controls
        ctrl_layout = QHBoxLayout()
        self.loading_bar = QProgressBar()
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setVisible(False)
        self.loading_bar.setFixedWidth(200)
        
        self.refresh_btn = QPushButton(self.tr("Refresh Scan"))
        self.execute_btn = PrimaryButton(self.tr("Execute Archive"))
        
        ctrl_layout.addWidget(self.loading_bar)
        ctrl_layout.addStretch()
        ctrl_layout.addWidget(self.refresh_btn)
        ctrl_layout.addWidget(self.execute_btn)
        layout.addLayout(ctrl_layout)
        
        # Connection
        self.refresh_btn.clicked.connect(self.start_scan)
        self.execute_btn.clicked.connect(self.execute_archive)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        
        # Right Panel (Explorer Style Preview)
        right_widget = QWidget()
        right_widget.setFixedWidth(350)
        right_widget.setStyleSheet("background-color: transparent;")
        r_layout = QVBoxLayout(right_widget)
        
        # Info Card
        self.preview_card = QFrame()
        self.preview_card.setProperty("class", "card")
        pc_layout = QVBoxLayout(self.preview_card)
        pc_layout.setContentsMargins(20, 20, 20, 20)
        
        self.prev_icon = QLabel()
        self.prev_icon.setAlignment(Qt.AlignCenter)
        self.prev_icon.setFixedHeight(64)
        
        self.prev_name = QLabel("Select file")
        self.prev_name.setWordWrap(True)
        self.prev_name.setAlignment(Qt.AlignCenter)
        self.prev_name.setStyleSheet("font-weight: bold; font-size: 14px; margin: 10px 0;")
        
        self.prev_meta = QLabel("-")
        self.prev_meta.setStyleSheet("color: #666; font-size: 12px;")
        self.prev_meta.setAlignment(Qt.AlignCenter)
        
        self.prev_img = QLabel()
        self.prev_img.setAlignment(Qt.AlignCenter)
        self.prev_img.setStyleSheet("background-color: #eee; border-radius: 8px;")
        self.prev_img.setFixedSize(300, 200)
        self.prev_img.hide()
        
        self.prev_content = QTextEdit()
        self.prev_content.setReadOnly(True)
        self.prev_content.hide()
        
        pc_layout.addWidget(self.prev_icon)
        pc_layout.addWidget(self.prev_name)
        pc_layout.addWidget(self.prev_meta)
        pc_layout.addSpacing(10)
        pc_layout.addWidget(self.prev_img)
        pc_layout.addWidget(self.prev_content)
        pc_layout.addStretch()
        
        r_layout.addWidget(self.preview_card)
        
        # Splitter integration
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 0)
        
        main_layout.addWidget(splitter)
        
        self.scanned_items = []
        self.worker = None

    def start_scan(self):
        self.table.setRowCount(0)
        self.scanned_items = []
        self.loading_bar.setVisible(True)
        self.refresh_btn.setEnabled(False)
        self.prev_name.setText("Scanning...")
        
        self.worker = FileScannerWorker(days=365)
        self.worker.finished.connect(self.on_scan_finished)
        self.worker.error.connect(lambda e: self.loading_bar.setVisible(False))
        self.worker.start()

    def on_scan_finished(self, files):
        self.loading_bar.setVisible(False)
        self.refresh_btn.setEnabled(True)
        self.prev_name.setText("Select file")
        
        filenames = [f['filename'] for f in files]
        
        # Batch Analysis
        # results: {filename: result_dict}
        # Progress indication
        self.prev_name.setText(f"Analyzing {len(files)} files...")
        QApplication.processEvents() # Force UI update
        
        batch_results = nexus_core.brain.analyze_batch(filenames)
        active_projects = nexus_core.brain.memory.get("active_projects", [])
        
        self.table.setRowCount(len(files))
        for i, f in enumerate(files):
            # 1. Filename
            fname = f['filename']
            self.table.setItem(i, 0, QTableWidgetItem(fname))
            
            # --- Analysis Result ---
            match = batch_results.get(fname)
            cat = "Unclassified"
            matched = False
            origin = "Unknown"
            explanation = ""
            matched_proj = None

            if match:
                 cat = match['category']
                 matched = True
                 origin = match.get("matched_by", "rule")
                 explanation = match.get("explanation", "")
                 if origin == "active_project" or origin == "ai_active_project":
                     matched_proj = match.get("keyword")

            # 2. Category Combo
            combo = QComboBox()
            categories = ["Unclassified", "PROJ", "TECH", "MGT"]
            if cat not in categories: categories.append(cat)
            combo.addItems(categories)
            combo.setCurrentText(cat)
            
            if origin == "ai":
                combo.setToolTip(f"AI: {explanation}")
                combo.setStyleSheet("background-color: #e3f2fd;") 
            elif origin == "ai_active_project":
                combo.setToolTip(f"AI Context Match: Found active project relevance.\n{explanation}")
                combo.setStyleSheet("background-color: #fff3e0;") # Orange-ish for attention
            elif origin == "memory" or origin == "active_project":
                combo.setToolTip(f"Matched by {origin}")
                combo.setStyleSheet("background-color: #e8f5e9;")
            
            self.table.setCellWidget(i, 1, combo)

            # 3. Project Combo (NEW)
            proj_combo = QComboBox()
            proj_items = ["(None)"] + active_projects
            proj_combo.addItems(proj_items)
            current_proj = matched_proj if matched_proj else "(None)"
            proj_combo.setCurrentText(current_proj)
            self.table.setCellWidget(i, 2, proj_combo)
            
            # 4. Proposed Name
            self.table.setItem(i, 3, QTableWidgetItem("-"))
            
            # 5. Target Path
            self.table.setItem(i, 4, QTableWidgetItem("-"))
            
            # 6. Path Select Button
            btn_path = QPushButton("...")
            btn_path.setFixedWidth(30)
            btn_path.clicked.connect(lambda _, r=i: self.manual_select_path(r))
            self.table.setCellWidget(i, 5, btn_path)
            
            item_data = {
                "file": f,
                "matched": matched,
                "category": cat,
                "project": current_proj,
                "template": match['naming_template'] if match else "",
                "subpath": match['target_subpath'] if match else "",
                "dest": None,
                "manual_path": False,
                "origin": origin,
                "explanation": explanation
            }
            self.scanned_items.append(item_data)
            
            self.update_row_logic(i, cat, current_proj)
            combo.currentTextChanged.connect(lambda t, r=i: self.update_row_logic(r, category=t))
            proj_combo.currentTextChanged.connect(lambda t, r=i: self.update_row_logic(r, project=t))
            
        self.prev_name.setText("Ready")

    def manual_select_path(self, row):
        d = QFileDialog.getExistingDirectory(self, "Select Goal Folder", nexus_core.CONFIG["PRIMARY_WORKSPACE"])
        if d:
            data = self.scanned_items[row]
            data["manual_path"] = d
            data["subpath"] = "" 
            self.update_row_logic(row, data["category"], data["project"])
            nexus_core.brain.add_known_path(d, "User Selected")

    def update_row_logic(self, row, category=None, project=None):
        data = self.scanned_items[row]
        if category: data['category'] = category
        if project: data['project'] = project
        
        filename = data['file']['filename']
        start_year = str(datetime.date.today().year)

        # Refined Logic
        # Priority: Manual Path > Active Project > Category Rules
        
        target_dir = ""
        template = data.get("template", "")
        
        if data.get("manual_path"):
            target_dir = data["manual_path"]
        elif data['project'] != "(None)":
            # Active Project Logic
            proj = data['project']
            target_dir = os.path.join(nexus_core.CONFIG["PRIMARY_WORKSPACE"], f"02_Projects\\{proj}_{start_year}")
            template = f"{{date}}_PROJ_{proj}_"
            # Auto-switch category to PROJ if project is selected?
            # Optional: self.table.cellWidget(row, 1).setCurrentText("PROJ") 
        else:
            # Category Logic
            cat = data['category']
            if cat == "Unclassified":
                self.table.setItem(row, 3, QTableWidgetItem(filename))
                self.table.setItem(row, 4, QTableWidgetItem("-"))
                data['dest'] = None
                return
            
            # Use rules
            if not data['matched'] or True: # Force re-eval if category changed manually
                 sub, name = nexus_core.brain.get_template_for_category(cat)
                 if "{subject}" in name:
                      name = name.replace("{subject}", "General") 
                 template = name
                 subject = "General"
                 year = start_year
                 if sub:
                     data['subpath'] = sub.format(subject=subject, year=year)
            
            target_dir = os.path.join(nexus_core.CONFIG["PRIMARY_WORKSPACE"], data['subpath'])
            
        # Generate Final Name
        new_name = filename
        if template:
             new_name, final_path = nexus_core.generate_new_name(filename, data['category'], template, target_dir)
             data['dest'] = final_path
        else:
             data['dest'] = os.path.join(target_dir, filename)
             new_name = filename
             
        self.table.setItem(row, 3, QTableWidgetItem(new_name))
        
        display_path = target_dir
        ws = nexus_core.CONFIG["PRIMARY_WORKSPACE"]
        if target_dir.startswith(ws):
            display_path = os.path.relpath(target_dir, ws)
            
        self.table.setItem(row, 4, QTableWidgetItem(display_path))


    def on_selection_changed(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row = rows[0].row()
        if row < len(self.scanned_items):
             f = self.scanned_items[row]['file']
             path = f['path']
             ext = f['ext']
             
             self.prev_name.setText(f['filename'])
             size_kb = os.path.getsize(path) / 1024
             date_str = f['mtime'].strftime("%Y-%m-%d %H:%M")
             self.prev_meta.setText(f"{ext.upper()} | {size_kb:.1f} KB | {date_str}")
             
             self.prev_img.hide()
             self.prev_content.hide()
             
             if ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                 pixmap = QPixmap(path)
                 if not pixmap.isNull():
                     self.prev_img.setPixmap(pixmap.scaled(300, 200, Qt.KeepAspectRatio))
                     self.prev_img.show()
                 else:
                     self.prev_icon.setText("Image Error")
             elif ext in ['.txt', '.md', '.py', '.json', '.log']:
                 try:
                     with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                         content = f.read(1000)
                     self.prev_content.setText(content)
                     self.prev_content.show()
                 except:
                     pass
             else:
                 self.prev_icon.setText(ext.upper())

    def execute_archive(self):
        count = 0
        for data in self.scanned_items:
             if data['dest']:
                 # Pass Project Context for SiYuan Integration
                 ok, _ = nexus_core.execute_archive(
                     data['file']['path'], 
                     data['dest'], 
                     project_name=data.get('project'),
                     category=data.get('category')
                 )
                 if ok: count += 1
        QMessageBox.information(self, "Done", f"Archived {count}")
        self.start_scan() 

class SettingsPage(QWidget):
    def __init__(self, res_mgr, parent=None):
        super().__init__(parent)
        self.res_mgr = res_mgr
        self.tr = res_mgr.tr
        
        layout = QVBoxLayout(self)
        
        header = QLabel(self.tr("Settings"))
        header.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(header)
        
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # --- Tab 1: General ---
        self.tab_general = QWidget()
        self.setup_general_tab()
        self.tabs.addTab(self.tab_general, self.tr("General"))
        
        # --- Tab 2: Active Projects (New) ---
        self.tab_projects = QWidget()
        self.setup_projects_tab()
        self.tabs.addTab(self.tab_projects, self.tr("Active Projects"))
        
        # --- Tab 3: Source Paths ---
        self.tab_sources = QWidget()
        self.setup_sources_tab()
        self.tabs.addTab(self.tab_sources, self.tr("Scan Sources"))
        
        # --- Tab 3: Rules (Markdown) ---
        self.tab_rules = QWidget()
        self.setup_rules_tab()
        self.tabs.addTab(self.tab_rules, self.tr("Rules Manager"))
        
        # --- Tab 4: Path Manager ---
        self.tab_paths = QWidget()
        self.setup_paths_tab()
        self.tabs.addTab(self.tab_paths, self.tr("Path Manager"))
        
        # Save All Button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.save_btn = PrimaryButton(self.tr("Save All Settings"))
        self.save_btn.clicked.connect(self.save_all)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def setup_general_tab(self):
        t_layout = QVBoxLayout(self.tab_general)
        
        form_frame = QFrame()
        form_frame.setProperty("class", "card") 
        form = QFormLayout(form_frame)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(15)
        
        # Language
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["zh_CN", "en_US"])
        self.lang_combo.setCurrentText(nexus_core.CONFIG.get("LANGUAGE", "zh_CN"))
        form.addRow("Language", self.lang_combo)
        
        # Workspace
        self.primary_edit = QLineEdit(nexus_core.CONFIG["PRIMARY_WORKSPACE"])
        btn_browse = QPushButton("Browse")
        btn_browse.clicked.connect(lambda: self.browse_dir(self.primary_edit))
        
        ws_layout = QHBoxLayout()
        ws_layout.addWidget(self.primary_edit)
        ws_layout.addWidget(btn_browse)
        form.addRow("Primary Workspace", ws_layout)
        
        # Archive Dir
        self.archive_edit = QLineEdit(nexus_core.CONFIG.get("ARCHIVE_DIR", ""))
        form.addRow("Archive Directory", self.archive_edit)
        
        # Extensions
        self.ext_edit = QLineEdit(", ".join(nexus_core.CONFIG.get("SCAN_EXTENSIONS", [])))
        form.addRow("Scan Extensions", self.ext_edit)

        # AI Settings
        self.ai_provider_combo = QComboBox()
        self.ai_provider_combo.addItems(["Gemini", "OpenAI"])
        self.ai_provider_combo.setCurrentText(nexus_core.CONFIG.get("AI_PROVIDER", "Gemini"))
        form.addRow("AI Provider", self.ai_provider_combo)
        
        self.api_key_edit = QLineEdit(nexus_core.CONFIG.get("AI_API_KEY", ""))
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        form.addRow("AI API Key", self.api_key_edit)
        
        # SiYuan Settings
        self.siyuan_token_edit = QLineEdit(nexus_core.CONFIG.get("SIYUAN_API_TOKEN", ""))
        self.siyuan_token_edit.setEchoMode(QLineEdit.Password)
        form.addRow("SiYuan Token", self.siyuan_token_edit)
        
        t_layout.addWidget(form_frame)
        t_layout.addStretch()

    def setup_projects_tab(self):
        layout = QVBoxLayout(self.tab_projects)
        layout.addWidget(QLabel("Manage Active Projects for priority classification:"))
        
        self.projects_list = QListWidget()
        self.refresh_projects_list()
        layout.addWidget(self.projects_list)
        
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Add Project")
        btn_remove = QPushButton("Remove Selected")
        
        btn_add.clicked.connect(self.add_project)
        btn_remove.clicked.connect(self.remove_project)
        
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_remove)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def refresh_projects_list(self):
        self.projects_list.clear()
        active_projects = nexus_core.brain.memory.get("active_projects", [])
        for proj in active_projects:
            self.projects_list.addItem(proj)

    def add_project(self):
        # Simple input dialog
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, "Add Project", "Project Name:")
        if ok and text:
            if nexus_core.brain.add_active_project(text.strip()):
                self.refresh_projects_list()
                QMessageBox.information(self, "Success", f"Project '{text}' added.")
            else:
                QMessageBox.warning(self, "Warning", "Project already exists or invalid.")

    def remove_project(self):
        row = self.projects_list.currentRow()
        if row >= 0:
            proj = self.projects_list.item(row).text()
            confirm = QMessageBox.question(self, "Confirm", f"Remove project '{proj}'?", QMessageBox.Yes | QMessageBox.No)
            if confirm == QMessageBox.Yes:
                nexus_core.brain.remove_active_project(proj)
                self.refresh_projects_list()

    def setup_sources_tab(self):
        layout = QVBoxLayout(self.tab_sources)
        layout.addWidget(QLabel("Directories to scan for new files:"))
        
        self.sources_list = QListWidget()
        for path in nexus_core.CONFIG.get("SOURCE_PATHS", []):
            self.sources_list.addItem(path)
        layout.addWidget(self.sources_list)
        
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Add Folder")
        btn_remove = QPushButton("Remove Selected")
        
        btn_add.clicked.connect(self.add_source_path)
        btn_remove.clicked.connect(self.remove_source_path)
        
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_remove)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def setup_rules_tab(self):
        layout = QVBoxLayout(self.tab_rules)
        layout.addWidget(QLabel("Manage auto-classification rules. Saved as Markdown."))
        
        self.rules_table = QTableWidget()
        self.rules_table.setColumnCount(4)
        self.rules_table.setHorizontalHeaderLabels(["Keywords (comma sep)", "Category", "Subpath Template", "Naming Template"])
        self.rules_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.rules_table)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Add Rule")
        btn_del = QPushButton("Delete Rule")
        btn_add.clicked.connect(self.add_rule_row)
        btn_del.clicked.connect(self.del_rule_row)
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_del)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Load rules
        self.load_rules_ui()

    def setup_paths_tab(self):
        layout = QVBoxLayout(self.tab_paths)
        layout.addWidget(QLabel("Manage known paths and their descriptions."))
        
        self.paths_table = QTableWidget()
        self.paths_table.setColumnCount(2)
        self.paths_table.setHorizontalHeaderLabels(["Path", "Note/Description"])
        self.paths_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(self.paths_table)
        
        self.load_paths_ui()

    def browse_dir(self, line_edit):
        d = QFileDialog.getExistingDirectory(self, "Select Directory", line_edit.text())
        if d:
            line_edit.setText(d)

    def add_source_path(self):
        d = QFileDialog.getExistingDirectory(self, "Select Source Folder")
        if d:
            # Check for duplicates
            items = [self.sources_list.item(i).text() for i in range(self.sources_list.count())]
            if d not in items:
                self.sources_list.addItem(d)

    def remove_source_path(self):
        row = self.sources_list.currentRow()
        if row >= 0:
            self.sources_list.takeItem(row)

    def add_rule_row(self):
        row = self.rules_table.rowCount()
        self.rules_table.insertRow(row)
        self.rules_table.setItem(row, 0, QTableWidgetItem("NewKeyword"))
        self.rules_table.setItem(row, 1, QTableWidgetItem("PROJ"))
        self.rules_table.setItem(row, 2, QTableWidgetItem(r"02_Projects\{subject}_{year}"))
        self.rules_table.setItem(row, 3, QTableWidgetItem(r"{date}_PROJ_{subject}_"))

    def del_rule_row(self):
        current = self.rules_table.currentRow()
        if current >= 0:
            self.rules_table.removeRow(current)

    def load_rules_ui(self):
        rules = nexus_core.brain.rules
        self.rules_table.setRowCount(len(rules))
        for i, r in enumerate(rules):
            kw_str = ", ".join(r["keywords"])
            self.rules_table.setItem(i, 0, QTableWidgetItem(kw_str))
            self.rules_table.setItem(i, 1, QTableWidgetItem(r["category"]))
            self.rules_table.setItem(i, 2, QTableWidgetItem(r["subpath_tmpl"]))
            self.rules_table.setItem(i, 3, QTableWidgetItem(r["name_tmpl"]))

    def load_paths_ui(self):
        paths = nexus_core.brain.known_paths
        self.paths_table.setRowCount(len(paths))
        for i, (path, note) in enumerate(paths.items()):
            self.paths_table.setItem(i, 0, QTableWidgetItem(path))
            self.paths_table.setItem(i, 1, QTableWidgetItem(note))

    def save_all(self):
        # 1. Save General
        exts = [e.strip() for e in self.ext_edit.text().split(",") if e.strip()]
        
        # Get Source Paths
        src_paths = [self.sources_list.item(i).text() for i in range(self.sources_list.count())]
        
        new_conf = {
            "LANGUAGE": self.lang_combo.currentText(),
            "PRIMARY_WORKSPACE": self.primary_edit.text(),
            "ARCHIVE_DIR": self.archive_edit.text(),
            "SOURCE_PATHS": src_paths,
            "SCAN_EXTENSIONS": exts,
            "AI_PROVIDER": self.ai_provider_combo.currentText(),
            "AI_API_KEY": self.api_key_edit.text(),
            "SIYUAN_API_TOKEN": self.siyuan_token_edit.text()
        }
        nexus_core.save_config(new_conf)
        
        # 2. Save Rules
        new_rules = []
        for r in range(self.rules_table.rowCount()):
            kw_item = self.rules_table.item(r, 0)
            cat_item = self.rules_table.item(r, 1)
            sub_item = self.rules_table.item(r, 2)
            name_item = self.rules_table.item(r, 3)
            
            if kw_item and cat_item:
                kws = [k.strip() for k in kw_item.text().split(",")]
                new_rules.append({
                    "keywords": kws,
                    "category": cat_item.text(),
                    "subpath_tmpl": sub_item.text() if sub_item else "",
                    "name_tmpl": name_item.text() if name_item else ""
                })
        nexus_core.brain.save_rules(new_rules)
        
        # 3. Save Paths
        # Paths are stored in Brain memory
        # We need to update Brain.known_paths and save memory
        new_paths = {}
        for r in range(self.paths_table.rowCount()):
            p_item = self.paths_table.item(r, 0)
            n_item = self.paths_table.item(r, 1)
            if p_item:
                new_paths[p_item.text()] = n_item.text() if n_item else ""
        
        nexus_core.brain.memory["known_paths"] = new_paths
        nexus_core.brain.save_memory()
        
        QMessageBox.information(self, "Saved", "All settings saved. Some changes may require restart.")        
        new_rules = []
        for r in range(self.rules_table.rowCount()):
            kw_item = self.rules_table.item(r, 0)
            cat_item = self.rules_table.item(r, 1)
            sub_item = self.rules_table.item(r, 2)
            name_item = self.rules_table.item(r, 3)
            
            if kw_item and cat_item:
                kws = [k.strip() for k in kw_item.text().split(",")]
                new_rules.append({
                    "keywords": kws,
                    "category": cat_item.text(),
                    "subpath_tmpl": sub_item.text() if sub_item else "",
                    "name_tmpl": name_item.text() if name_item else ""
                })
        nexus_core.brain.save_rules(new_rules)
        
        new_paths = {}
        for r in range(self.paths_table.rowCount()):
            p_item = self.paths_table.item(r, 0)
            n_item = self.paths_table.item(r, 1)
            if p_item:
                new_paths[p_item.text()] = n_item.text() if n_item else ""
        
        nexus_core.brain.memory["known_paths"] = new_paths
        nexus_core.brain.save_memory()
        
        QMessageBox.information(self, "Saved", "All settings saved. Please restart the app.")
