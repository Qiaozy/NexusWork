import os
import json
import re
import datetime
import shutil
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

def get_env_var(name: str, default: str = None, required: bool = False) -> str:
    """获取环境变量，支持默认值和必填检查"""
    value = os.getenv(name, default)
    
    if required and value is None:
        raise ValueError(
            f"❌ 缺少必要配置：{name}\n"
            f"   请复制 .env.example 为 .env 并填写配置\n"
            f"   文件位置：{env_path}"
        )
    
    return value

def get_env_list(name: str, default: list = None, separator: str = ";") -> list:
    """获取列表类型的环境变量（用分隔符分割）"""
    value = os.getenv(name)
    if value is None:
        return default if default is not None else []
    return [item.strip() for item in value.split(separator)]

def get_env_bool(name: str, default: bool = False) -> bool:
    """获取布尔类型的环境变量"""
    value = os.getenv(name, str(default)).lower()
    return value in ('true', '1', 'yes', 'on')

def validate_config():
    """验证配置完整性，提供友好的错误提示"""
    missing_configs = []
    
    # 检查必填配置
    required_configs = [
        'PRIMARY_WORKSPACE',
        'ARCHIVE_DIR',
    ]
    
    for config in required_configs:
        if not os.getenv(config):
            missing_configs.append(config)
    
    if missing_configs:
        print("\n" + "=" * 60)
        print("⚠️  配置检查失败 - 缺少必要配置")
        print("=" * 60)
        print(f"\n缺失的配置项：{', '.join(missing_configs)}")
        print("\n📝 解决步骤：")
        print(f"   1. 复制 .env.example 为 .env")
        print(f"   2. 编辑 .env 文件，填写所有配置项")
        print(f"   3. 重新运行程序")
        print(f"\n📂 配置文件位置：{env_path}")
        print("=" * 60 + "\n")
        raise SystemExit(1)
    
    print("✅ 配置检查通过")

# --- Configuration from Environment Variables ---
DEFAULT_CONFIG = {
    "PRIMARY_WORKSPACE": get_env_var('PRIMARY_WORKSPACE', r"C:\work"),
    "ARCHIVE_DIR": get_env_var('ARCHIVE_DIR', r"C:\work\99_Archive"),
    "SOURCE_PATHS": get_env_list('SOURCE_PATHS', [
        os.path.expanduser(r"~\Downloads"),
        os.path.expanduser(r"~\Documents"),
    ], separator=";"),
    "SCAN_EXTENSIONS": get_env_list('SCAN_EXTENSIONS', [
        ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".pdf", ".wps"
    ], separator=","),
    "SCAN_EXCLUDES": get_env_list('SCAN_EXCLUDES', [
        "Cache", "FileStorage", "WXWork", "WeChat Files", "Tencent Files"
    ], separator=","),
    "LANGUAGE": get_env_var('LANGUAGE', "zh_CN"),
    "THEME": get_env_var('THEME', "System"),
    "AI_PROVIDER": get_env_var('AI_PROVIDER', "Gemini"),
    "AI_API_KEY": get_env_var('AI_API_KEY', ""),
    "SIYUAN_API_TOKEN": get_env_var('SIYUAN_API_TOKEN', ""),
    "SIYUAN_API_URL": get_env_var('SIYUAN_API_URL', "http://127.0.0.1:6806"),
    "DEBUG": get_env_bool('DEBUG', False),
    "LOG_FILE": get_env_var('LOG_FILE', "nexuswork.log"),
}

CONFIG_PATH = os.path.join(DEFAULT_CONFIG["PRIMARY_WORKSPACE"], ".nexus_config", "config.json")

def validate_config_paths(config):
    """
    Checks if critical paths exist. Returns (bool, list_of_errors).
    """
    errors = []
    
    # Check Paths
    if not os.path.exists(config["PRIMARY_WORKSPACE"]):
        try:
             os.makedirs(config["PRIMARY_WORKSPACE"], exist_ok=True)
        except:
             errors.append(f"Workspace path does not exist and cannot be created: {config['PRIMARY_WORKSPACE']}")

    # Check Source Paths (Just warnings)
    for src in config["SOURCE_PATHS"]:
        if not os.path.exists(src):
            pass 
            
    return len(errors) == 0, errors

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
                # Merge with default to ensure all keys exist
                config = DEFAULT_CONFIG.copy()
                config.update(saved)
                return config
        except Exception as e:
            print(f"Error loading config: {e}")
            return DEFAULT_CONFIG.copy()
    else:
        return DEFAULT_CONFIG.copy()

def save_config(new_config):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(new_config, f, indent=4)
        # Update global reference
        global CONFIG
        CONFIG.update(new_config)
    except Exception as e:
        print(f"Error saving config: {e}")

# 在模块加载时验证配置
if __name__ == "__main__":
    validate_config()
    print("\n当前配置：")
    for key, value in DEFAULT_CONFIG.items():
        if 'KEY' in key or 'TOKEN' in key or 'PASSWORD' in key:
            print(f"  {key}: {'*' * 8}")
        else:
            print(f"  {key}: {value}")

CONFIG = load_config()

# Initialize Brain
from nexus_brain import Brain
brain = Brain(CONFIG)

# Initialize SiYuan
from nexus_siyuan import SiYuanClient
siyuan = SiYuanClient(CONFIG)
