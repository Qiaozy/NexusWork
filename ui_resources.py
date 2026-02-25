from PySide6.QtGui import QColor, QFont

# --- i18n ---
TRANSLATIONS = {
    "zh_CN": {
        "Dashboard": "仪表盘",
        "Friday Review": "周五归档",
        "Secretary": "AI 秘书",
        "Settings": "设置",
        "Welcome back": "欢迎回来",
        "NexusWork Hub": "NexusWork",
        "Documents found": "个文档待处理",
        "Projects": "项目",
        "Active": "进行中",
        "Refresh Scan": "刷新扫描",
        "Execute Archive": "执行归档",
        "Original File": "原文件名",
        "Category": "分类",
        "Proposed Name": "建议名称",
        "Target Path": "目标路径",
        "Remember?": "记住?",
        "Save Configuration": "保存配置",
        "Smart Generate Plan": "智能生成计划",
        "Sync to SiYuan": "同步至思源",
        "Monthly Focus": "本月重点",
        "Week": "第",
        "AI Provider": "AI 服务商",
        "AI API Key": "AI API 密钥",
        "SiYuan Token": "思源 Token",
        "Primary Workspace": "主工作区",
        "Archive Dir": "归档目录",
        "Source Paths": "监控目录 (每行一个)",
        "Scan File Types": "扫描文件类型",
        "Language": "语言",
        "Theme": "主题",
        "Loading...": "正在扫描中...",
        "No new files": "暂无新文件",
        "Unclassified": "未分类",
        "Success": "成功",
    },
    "en_US": {
        # Default keys are basically English, so mapping is identity or explicit
        "Dashboard": "Dashboard",
        "Friday Review": "Friday Review",
        "Secretary": "Secretary",
        "Settings": "Settings",
    }
}

class ResourceManager:
    def __init__(self, config):
        self.lang = config.get("LANGUAGE", "zh_CN")
        self.theme = config.get("THEME", "System")
        
    def tr(self, text):
        """Simple translation lookup."""
        if self.lang == "zh_CN":
            return TRANSLATIONS["zh_CN"].get(text, text)
        return text

    def get_stylesheet(self):
        """Returns the Apple-style QSS."""
        # Common variables
        # Light Theme colors
        bg_color = "#F5F5F7" # Apple Gray
        sidebar_bg = "#FFFFFF" 
        text_color = "#1D1D1F"
        accent_color = "#0071E3" # Apple Blue
        border_color = "#D2D2D7"
        
        if self.theme == "Dark":
            bg_color = "#1E1E1E"
            sidebar_bg = "#252526"
            text_color = "#F5F5F7"
            accent_color = "#2997FF"
            border_color = "#424242"

        return f"""
            QMainWindow {{
                background-color: {bg_color};
            }}
            QWidget {{
                font-family: 'Segoe UI', 'SF Pro Text', sans-serif;
                font-size: 10pt;
                color: {text_color};
            }}
            /* Sidebar */
            QWidget#Sidebar {{
                background-color: {sidebar_bg};
                border-right: 1px solid {border_color};
            }}
            
            /* Buttons */
            QPushButton {{
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: 500;
            }}
            
            /* Modern Primary Button */
            QPushButton[class="primary"] {{
                background-color: {accent_color};
                color: white;
                border: none;
            }}
            QPushButton[class="primary"]:hover {{
                background-color: {self.adjust_color(accent_color, 110)};
            }}
            
            /* Sidebar Buttons */
            QPushButton[class="sidebar"] {{
                text-align: left;
                padding-left: 24px;
                background-color: transparent;
                border: none;
                color: {text_color};
                height: 40px;
                border-radius: 8px; /* Rounded items like macOS sidebar */
                margin: 2px 10px;
            }}
            QPushButton[class="sidebar"]:checked {{
                background-color: {self.adjust_color(accent_color, 150) if self.theme == "Light" else "#3A3A3C"};
                color: {accent_color};
                font-weight: bold;
            }}
            QPushButton[class="sidebar"]:hover {{
                background-color: rgba(0,0,0,0.05);
            }}

            /* Cards */
            QFrame[class="card"] {{
                background-color: {sidebar_bg};
                border: 1px solid {border_color};
                border-radius: 12px;
            }}
            
            /* Table */
            QTableWidget {{
                background-color: {sidebar_bg};
                border: 1px solid {border_color};
                border-radius: 8px;
                gridline-color: {border_color};
                selection-background-color: {self.adjust_color(accent_color, 180)};
                selection-color: {text_color};
            }}
            QHeaderView::section {{
                background-color: {bg_color};
                border: none;
                border-bottom: 1px solid {border_color};
                padding: 8px;
                font-weight: bold;
            }}
            
            /* Inputs */
            QLineEdit, QTextEdit, QPlainTextEdit {{
                border: 1px solid {border_color};
                border-radius: 6px;
                padding: 6px;
                background-color: {sidebar_bg};
                selection-background-color: {accent_color};
            }}
            QLineEdit:focus, QTextEdit:focus {{
                border: 1px solid {accent_color};
            }}
        """

    def adjust_color(self, hex_color, factor):
        # Placeholder for color math. For now just return original or hardcoded variations
        # Getting proper lighten/darken in python without library is verbose.
        # Returning original for safety in v1
        return hex_color
