import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QStackedWidget, 
                               QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
                               QFrame, QCheckBox, QSplitter, QListWidget, QComboBox, QLineEdit, QFormLayout, QTextEdit)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont, QColor

import nexus_core

class ModernButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(40)
        self.setStyleSheet("""
            QPushButton {
                background-color: #0078D4; 
                color: white; 
                border-radius: 5px;
                border: none;
                font-weight: bold;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #1084E3;
            }
            QPushButton:pressed {
                background-color: #006CC1;
            }
        """)

class SidebarButton(QPushButton):
    def __init__(self, text, icon_name=None, parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setFixedHeight(45)
        self.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding-left: 20px;
                background-color: transparent;
                border: none;
                color: #333;
                font-size: 14px;
            }
            QPushButton:checked {
                background-color: #E5F3FF;
                color: #0078D4;
                border-left: 4px solid #0078D4;
            }
            QPushButton:hover {
                background-color: #F0F0F0;
            }
        """)

class ReviewPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel("Friday Review Pending")
        header.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(header)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["", "Original File", "Category", "Proposed Name", "Target Path", "Remember?"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                border-radius: 4px;
                background-color: white;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                padding: 5px;
                border: none;
                border-bottom: 1px solid #ddd;
            }
        """)
        layout.addWidget(self.table)
        
        # Actions
        btn_layout = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh Scan")
        self.execute_btn = ModernButton("Execute Archive")
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.refresh_btn)
        btn_layout.addWidget(self.execute_btn)
        layout.addLayout(btn_layout)
        
        self.refresh_btn.clicked.connect(self.scan)
        self.execute_btn.clicked.connect(self.execute_archive)
        
        self.scanned_items = [] 

    def scan(self):
        self.table.setRowCount(0)
        self.scanned_items = []
        
        files = nexus_core.scan_files(days=7)
        if not files:
            self.table.setRowCount(1)
            self.table.setItem(0, 1, QTableWidgetItem("No new files found in Source Paths."))
            return

        self.table.setRowCount(len(files))
        
        for i, file_info in enumerate(files):
            # Checkbox
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.Checked)
            self.table.setItem(i, 0, chk)
            
            # Original Name
            self.table.setItem(i, 1, QTableWidgetItem(file_info['filename']))
            
            # Match Logic
            match = nexus_core.match_keyword(file_info['filename'])
            
            # Category ComboBox
            combo = QComboBox()
            combo.addItems(["Unclassified", "PROJ", "TECH", "MGT"])
            
            # Remember Checkbox
            remember_chk = QCheckBox()
            remember_widget = QWidget()
            remember_layout = QHBoxLayout(remember_widget)
            remember_layout.addWidget(remember_chk)
            remember_layout.setAlignment(Qt.AlignCenter)
            remember_layout.setContentsMargins(0,0,0,0)
            
            if match:
                cat = match['category']
                target_sub = match['target_subpath']
                naming_tmpl = match['naming_template']
                matched = True
                
                # Set Combo
                index = combo.findText(cat)
                if index >= 0:
                    combo.setCurrentIndex(index)
                    
            else:
                cat = "Unclassified"
                target_sub = ""
                naming_tmpl = ""
                matched = False
                combo.setCurrentIndex(0) # Unclassified
            
            self.table.setCellWidget(i, 2, combo)
            self.table.setCellWidget(i, 5, remember_widget)
            
            # Store initial data
            item_data = {
                "src": file_info['path'],
                "filename": file_info['filename'],
                "matched": matched,
                "category": cat,
                "target_sub": target_sub,
                "naming_tmpl": naming_tmpl
            }
            self.scanned_items.append(item_data)
            
            # Connect Combo Change
            # Use closure to capture row index
            combo.currentTextChanged.connect(lambda text, r=i: self.on_category_changed(r, text))
            
            # Initial UI Update
            self.update_row_ui(i)

    def on_category_changed(self, row, new_category):
        # Update internal data
        data = self.scanned_items[row]
        
        if new_category == "Unclassified":
            data["matched"] = False
            data["category"] = "Unclassified"
            data["target_sub"] = ""
            data["naming_tmpl"] = ""
        else:
            data["matched"] = True
            data["category"] = new_category
            # Fetch default template for this category from Brain
            sub, name = nexus_core.brain.get_template_for_category(new_category)
            
            # Resolve basic dynamic path (year)
            year = nexus_core._get_start_year()
            # We don't have subject from keyword here, so default to "General" or reuse original filename logic?
            # For robustness, let's treat subject as "General" or extract from filename
            subject = "General" 
            # Ideally Brain should do this resolution, but for UI quick switch:
            if sub:
                 data["target_sub"] = sub.format(subject=subject, year=year)
            if name:
                 # Pre-resolve subject for UI flow as well
                 if "{subject}" in name:
                     name = name.replace("{subject}", subject)
                 data["naming_tmpl"] = name
        
        self.update_row_ui(row)

    def update_row_ui(self, row):
        data = self.scanned_items[row]
        
        if data["matched"]:
             # Calculate full path
             target_full_dir = os.path.join(nexus_core.CONFIG["PRIMARY_WORKSPACE"], data["target_sub"])
             new_name, final_path = nexus_core.generate_new_name(
                data['filename'], 
                data['category'], 
                data['naming_tmpl'],
                target_full_dir
             )
             
             self.table.setItem(row, 3, QTableWidgetItem(new_name))
             self.table.setItem(row, 4, QTableWidgetItem(data["target_sub"])) # Show subpath
             
             # Store final dest for execution
             data["final_dest"] = final_path
             
             # Visual
             # self.table.item(row, 1).setBackground(QColor("#E6F4EA")) 
        else:
             self.table.setItem(row, 3, QTableWidgetItem(data['filename']))
             self.table.setItem(row, 4, QTableWidgetItem("N/A"))
             data["final_dest"] = None

    def execute_archive(self):
        count = 0
        errors = []
        
        for i in range(self.table.rowCount()):
            if self.table.item(i, 0).checkState() == Qt.Checked:
                data = self.scanned_items[i]
                
                # Check Remember
                remember_widget = self.table.cellWidget(i, 5)
                # navigate to checkbox inside widget
                chk = remember_widget.findChild(QCheckBox)
                if chk and chk.isChecked() and data["matched"]:
                     nexus_core.brain.update_memory(
                         data["filename"], 
                         data["category"], 
                         data["target_sub"], # Note: this might be the resolved path not template
                         data["naming_tmpl"]
                     )
                
                if data["matched"] and data["final_dest"]:
                    success, msg = nexus_core.execute_archive(data["src"], data["final_dest"])
                    if success:
                        count += 1
                    else:
                        errors.append(f"{data['filename']}: {msg}")
        
        if errors:
            QMessageBox.warning(self, "Archive Completed with Errors", f"Archived {count} files.\nErrors:\n" + "\n".join(errors))
        else:
            QMessageBox.information(self, "Success", f"Successfully archived {count} files.")
            self.scan() # Refresh

class DashboardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        title = QLabel("NexusWork Hub")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")
        layout.addWidget(title)
        
        subtitle = QLabel("Welcome back. Here is your weekly summary.")
        subtitle.setStyleSheet("font-size: 14px; color: #666; margin-bottom: 20px;")
        layout.addWidget(subtitle)
        
        # Stats Cards (Mockup)
        stats_layout = QHBoxLayout()
        
        card_style = """
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
            QLabel { border: none; background: transparent; }
        """
        
        # Card 1
        card1 = QFrame()
        card1.setStyleSheet(card_style)
        card1.setFixedSize(200, 120)
        c1_layout = QVBoxLayout(card1)
        c1_lbl = QLabel("Documents")
        c1_val = QLabel("12")
        c1_val.setStyleSheet("font-size: 32px; font-weight: bold; color: #0078D4;")
        c1_layout.addWidget(c1_lbl)
        c1_layout.addWidget(c1_val)
        
        # Card 2
        card2 = QFrame()
        card2.setStyleSheet(card_style)
        card2.setFixedSize(200, 120)
        c2_layout = QVBoxLayout(card2)
        c2_lbl = QLabel("Projects")
        c2_val = QLabel("3 Active")
        c2_val.setStyleSheet("font-size: 24px; font-weight: bold; color: #107C10;")
        c2_layout.addWidget(c2_lbl)
        c2_layout.addWidget(c2_val)
        
        stats_layout.addWidget(card1)
        stats_layout.addWidget(card2)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        layout.addStretch()

class SecretaryPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Secretary & Work Plan")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")
        
        # Month Label (Mockup: Current Month)
        import datetime
        cur_month = datetime.datetime.now().strftime("%Y-%m")
        month_lbl = QLabel(cur_month)
        month_lbl.setStyleSheet("font-size: 18px; color: #666; font-weight: bold;")
        
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(month_lbl)
        layout.addLayout(header_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.btn_generate = ModernButton("Smart Generate Plan")
        self.btn_sync = ModernButton("Sync to SiYuan")
        self.btn_sync.setStyleSheet("background-color: #d13438; color: white; border-radius: 5px; padding: 5px 15px; font-weight: bold; border: none;") 
        
        btn_layout.addWidget(self.btn_generate)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_sync)
        layout.addLayout(btn_layout)
        
        # Monthly Focus
        layout.addWidget(QLabel("Monthly Focus:"))
        self.month_focus = QTextEdit()
        self.month_focus.setFixedHeight(60)
        layout.addWidget(self.month_focus)
        
        # Weeks
        self.week_edits = []
        weeks_layout = QVBoxLayout()
        for i in range(4):
            w_layout = QVBoxLayout()
            w_lbl = QLabel(f"Week {i+1}")
            w_lbl.setStyleSheet("font-weight: bold; margin-top: 10px;")
            w_edit = QTextEdit()
            w_edit.setFixedHeight(80)
            self.week_edits.append(w_edit)
            
            w_layout.addWidget(w_lbl)
            w_layout.addWidget(w_edit)
            weeks_layout.addLayout(w_layout)
            
        layout.addLayout(weeks_layout)
        
        # Connect
        self.btn_generate.clicked.connect(self.generate_plan)
        self.btn_sync.clicked.connect(self.sync_plan)

    def generate_plan(self):
        # 1. Scan recent files (30 days)
        files = nexus_core.scan_files(days=30)
        if not files:
            QMessageBox.information(self, "Info", "No recent files found to analyze.")
            return
            
        # 2. Call Brain
        try:
            tasks = nexus_core.brain.infer_tasks_from_files(files)
            
            # 3. Fill UI
            if tasks:
                self.month_focus.setText("Focus on: " + ", ".join(tasks[:2]))
                
                # Distribute tasks
                for i, task in enumerate(tasks):
                    if i < 4:
                        self.week_edits[i].setText(f"- {task}")
                    else:
                        # Append to last week
                        self.week_edits[3].append(f"- {task}")
            else:
                 self.month_focus.setText("Review recent work.")
                 
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def sync_plan(self):
        import datetime
        month = datetime.datetime.now().strftime("%Y-%m")
        
        plan_data = {
            "month": month,
            "focus": self.month_focus.toPlainText(),
            "weeks": []
        }
        
        for i, edit in enumerate(self.week_edits):
            content = edit.toPlainText()
            tasks = [line.strip() for line in content.split('\n') if line.strip()]
            plan_data["weeks"].append({
                "title": f"Week {i+1}",
                "tasks": tasks
            })
            
        success, msg = nexus_core.siyuan.push_work_plan(month, plan_data)
        if success:
            QMessageBox.information(self, "Success", f"Synced to SiYuan Note!\n{msg}")
        else:
            QMessageBox.warning(self, "Sync Failed", msg)

class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        title = QLabel("Settings")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        # AI Provider
        self.ai_provider_combo = QComboBox()
        self.ai_provider_combo.addItems(["Gemini", "OpenAI"])
        self.ai_provider_combo.setCurrentText(nexus_core.CONFIG.get("AI_PROVIDER", "Gemini"))
        form_layout.addRow("AI Provider:", self.ai_provider_combo)
        
        # AI API Key
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setText(nexus_core.CONFIG.get("AI_API_KEY", ""))
        self.api_key_edit.setPlaceholderText("Enter your API Key")
        form_layout.addRow("AI API Key:", self.api_key_edit)
        
        # SiYuan Token
        self.siyuan_token_edit = QLineEdit()
        self.siyuan_token_edit.setEchoMode(QLineEdit.Password)
        self.siyuan_token_edit.setText(nexus_core.CONFIG.get("SIYUAN_API_TOKEN", ""))
        self.siyuan_token_edit.setPlaceholderText("Enter SiYuan API Token")
        form_layout.addRow("SiYuan Token:", self.siyuan_token_edit)

        layout.addLayout(form_layout)
        layout.addStretch()
        
        # Save Button
        save_btn = ModernButton("Save Configuration")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn, alignment=Qt.AlignRight)

    def save_settings(self):
        new_config = {
            "AI_PROVIDER": self.ai_provider_combo.currentText(),
            "AI_API_KEY": self.api_key_edit.text(),
            "SIYUAN_API_TOKEN": self.siyuan_token_edit.text()
        }
        nexus_core.save_config(new_config)
        QMessageBox.information(self, "Settings Saved", "Configuration has been updated successfully.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NexusWork")
        self.resize(1000, 700)
        
        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(200)
        self.sidebar.setStyleSheet("background-color: #F3F3F3; border-right: 1px solid #E0E0E0;")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        
        self.btn_dashboard = SidebarButton("Dashboard")
        self.btn_review = SidebarButton("Friday Review")
        self.btn_secretary = SidebarButton("Secretary")
        self.btn_settings = SidebarButton("Settings")
        
        sidebar_layout.addWidget(self.btn_dashboard)
        sidebar_layout.addWidget(self.btn_review)
        sidebar_layout.addWidget(self.btn_secretary)
        sidebar_layout.addWidget(self.btn_settings)
        sidebar_layout.addStretch()
        
        # Content Area
        self.stacked_widget = QStackedWidget()
        self.dashboard_page = DashboardPage()
        self.review_page = ReviewPage()
        self.secretary_page = SecretaryPage()
        self.settings_page = SettingsPage()
        
        self.stacked_widget.addWidget(self.dashboard_page)
        self.stacked_widget.addWidget(self.review_page)
        self.stacked_widget.addWidget(self.secretary_page)
        self.stacked_widget.addWidget(self.settings_page)
        
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stacked_widget)
        
        # Connections
        self.btn_dashboard.clicked.connect(lambda: self.switch_page(0, self.btn_dashboard))
        self.btn_review.clicked.connect(lambda: self.switch_page(1, self.btn_review))
        self.btn_secretary.clicked.connect(lambda: self.switch_page(2, self.btn_secretary))
        self.btn_settings.clicked.connect(lambda: self.switch_page(3, self.btn_settings))
        
        # Initial State
        self.btn_dashboard.click()

    def switch_page(self, index, button):
        self.stacked_widget.setCurrentIndex(index)
        
        # Update checked state
        self.btn_dashboard.setChecked(False)
        self.btn_review.setChecked(False)
        self.btn_secretary.setChecked(False)
        self.btn_settings.setChecked(False)
        button.setChecked(True)
        
        # Trigger scan if entering review page
        if index == 1:
            self.review_page.scan()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set app font
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
