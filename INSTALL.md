# 独立安装与回退 · V4.0

1. 解压完整 ZIP 到一个新的项目文件夹。保留隐藏目录 `.agents/skills/`，其中应有六个 `SKILL.md` 所在目录。打开包含 `.agents` 的目录，不是单个技能目录。
2. 用支持仓库 Skill 发现的 Codex 客户端打开该项目。在 Skills 列表确认 `ip-graphic-design`，新对话中输入 `$ip-graphic-design` 加任务。若列表沿用旧缓存，重开该项目/新会话后复查；不要求先安装浏览器或生成工具。
3. 新项目试用无需覆盖旧版。迁移到已有项目时，先备份旧有同名目录，将六项作为一组更新，别覆盖其它 Skill；同时保留本包文档。不再需要时仅移走这组六个目录。回退使用原项目目录或完整备份。
4. 可选离线核验：在压缩包根目录运行 `python tests/run_all.py`（依赖见 [DEPENDENCIES.md](DEPENDENCIES.md)）。解压和验证不读取旧聊天，也不上传或自动安装。
5. 历史兼容配置不附带；需要旧项目时按[兼容说明](.agents/skills/ip-graphic-design/references/OPTIONAL_TEMPLATES.md)显式指定自己已有获准的资料。旧项目不在通用流程中发现或加载。

Windows 可用资源管理器「全部解压」；macOS/Linux 可用常规 ZIP 工具。源包内无固定用户路径或计算机路径。包级测试不代表所有客户端版本已经逐一验证。
