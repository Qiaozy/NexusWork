import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                               QVBoxLayout, QStackedWidget, QPushButton, QLabel, QMessageBox)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
import nexus_core
import ui_resources
import ui_components

class Sidebar(QWidget):
    def __init__(self, res_mgr, parent=None):
        super().__init__(parent)
        self.setProperty("id", "Sidebar") # For QSS
        self.setFixedWidth(240)
        self.res_mgr = res_mgr
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(5)
        
        # Logo Area
        logo = QLabel("NexusWork")
        logo.setStyleSheet("font-size: 20px; font-weight: 800; padding: 10px 10px 20px 10px; color: #333;")
        layout.addWidget(logo)
        
        # Nav Buttons
        self.btn_dashboard = self._add_btn(res_mgr.tr("Dashboard"))
        self.btn_secretary = self._add_btn(res_mgr.tr("Secretary"))
        self.btn_review = self._add_btn(res_mgr.tr("File Tidy"))
        self.btn_settings = self._add_btn(res_mgr.tr("Settings"))
        
        layout.addStretch()
        
    def _add_btn(self, text):
        btn = QPushButton(text)
        btn.setProperty("class", "sidebar")
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        self.layout().addWidget(btn)
        return btn

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 0. Load Config & Validate
        self.config = nexus_core.CONFIG
        self.res_mgr = ui_resources.ResourceManager(self.config)
        
        # 1. Setup Window
        self.setWindowTitle("NexusWork (v5)")
        self.resize(1100, 750)
        
        # Apply Global Stylesheet
        qss = self.res_mgr.get_stylesheet()
        self.setStyleSheet(qss)
        
        # 2. Main Layout
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 3. Sidebar
        self.sidebar = Sidebar(self.res_mgr)
        main_layout.addWidget(self.sidebar)
        
        # 4. Content Stack
        self.stack = QStackedWidget()
        self.dashboard_page = ui_components.DashboardPage(self.res_mgr)
        self.secretary_page = ui_components.SecretaryPage(self.res_mgr)
        self.review_page = ui_components.ReviewPage(self.res_mgr)
        self.settings_page = ui_components.SettingsPage(self.res_mgr)
        
        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.secretary_page)
        self.stack.addWidget(self.review_page)
        self.stack.addWidget(self.settings_page)
        
        main_layout.addWidget(self.stack)
        
        # 5. Connections
        self.sidebar.btn_dashboard.clicked.connect(lambda: self.nav(0))
        self.sidebar.btn_secretary.clicked.connect(lambda: self.nav(1))
        self.sidebar.btn_review.clicked.connect(lambda: self.nav(2))
        self.sidebar.btn_settings.clicked.connect(lambda: self.nav(3))
        
        # 6. Init State
        self.nav(0)
        
        # 7. Validation Check
        ok, errors = nexus_core.validate_config(self.config)
        if not ok:
            msg = "\n".join(errors)
            QMessageBox.warning(self, "Configuration Issue", f"Please check your settings:\n{msg}")
            self.nav(3) # Jump to settings

    def nav(self, index):
        self.stack.setCurrentIndex(index)
        
        # Update sidebar state
        self.sidebar.btn_dashboard.setChecked(index == 0)
        self.sidebar.btn_secretary.setChecked(index == 1)
        self.sidebar.btn_review.setChecked(index == 2)
        self.sidebar.btn_settings.setChecked(index == 3)
        
        if index == 1:
            # Auto refresh review ? Maybe not, let user click or auto scan only once
            pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
