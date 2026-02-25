# NexusWork (枢纽工坊)

专为硬件厂商技术主管设计的本地文件自动化管理工具。

## 功能特性
- **周五助手**: 自动扫描 Downloads/Documents 中最近 7 天的文件。
- **智能归档**: 基于关键词（如 "验收", "调优"）自动分类至 `C:\work` 下的 `PROJ`, `TECH`, `MGT` 目录。
- **规范命名**: 自动重命名为 `YYYYMMDD_类别_名称` 格式。

## 快速开始

### 1. 环境准备
本项目使用 Python (PySide6)。推荐使用内置脚本启动，它会自动使用虚拟环境。

若需手动设置：
```powershell
python -m venv .venv
.venv\Scripts\pip install PySide6
```

### 2. 运行
双击 `run_nexuswork.bat` 即可启动应用。

### 3. 测试
运行单元测试验证核心逻辑：
```powershell
.venv\Scripts\python tests/test_core.py
```

## 更多文档
请参阅 `walkthrough.md` 获取完整的演示和验证指南。
