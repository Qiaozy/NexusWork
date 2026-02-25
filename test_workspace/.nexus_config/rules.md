# NexusWork Classification Rules

Determine how files are classified based on keywords.

| Keyword | Category | Subpath Template | Naming Template |
| :--- | :--- | :--- | :--- |
| 集采, 客户, 验收, SOW, 投标文件, 标书 | PROJ | 02_Projects\{subject}_{year} | {date}_PROJ_{subject}_ |
| 调优, 性能, 测试, Benchmark | TECH | 03_Tech\{subject} | {date}_TECH_调优_ |
| 标准, 研发, 规范, Spec, 白皮书 | TECH | 03_Tech\Standard | TECH_标准_ |
| 会议, 项目, 汇报, Minutes, 周报, 月报 | MGT | 01_Management\{year}\Meeting | {date}_MGT_Meeting_ |
