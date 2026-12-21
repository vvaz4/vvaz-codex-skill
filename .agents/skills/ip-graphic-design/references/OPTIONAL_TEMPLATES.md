# 可选模板与历史资料

只有当前用户指定模板、要求沿用批准版式或明确模板化批量生产时才开启。记录模板来源、授权和范围。项目名、身份稿、参考图或清单里的 project 字段都不会自行启用旧模板。

- 通用校样：`python scripts/compose.py all project-proof --proof`。只输出标识校样，不是最终设计。
- 授权的通用模板：`python scripts/compose.py T01 output --job job.json --template-opt-in`。
- 历史项目资料独立管理，不随公开包分发。旧项目拥有者可保留已授权的配置，显式传入 `--project miku-day --project-dir "项目资料目录"`；三份旧配置位于该目录内，编号冲突时传 `--design-id`。兼容识别旧名，不自动查找用户其它项目；缺资料、越目录引用、配色或编号不符时停下，不用通用配置冒充原项目。旧安装中同名目录只在显式指定历史项目时使用。公开包的测试输入是合成夹具，不是生产用配置。

[layouts.txt](layouts.txt) 的固定宽度、字体和色属于兼容模板。独立构图纸面实现走[中性接口](NEUTRAL_LAYOUT.md)，不调用默认模板。
