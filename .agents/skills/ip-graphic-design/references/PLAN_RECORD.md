# 设计决策记录（仅复杂任务或交付约定需要）

- `product`、`audience`、`channel`、`art_direction` 是文字。内容用途 `creation_mode` 使用三个 [模式键](CREATION_MODES.md)；省略沿用 V3.4 的 verified-only 校验。版式 `mode` 默认为 `autonomous`。只有 `template` 模式填 template 的 source 与 authorization；其他模式不得写模板或历史配置选择。概念身份不会自动授权模板。
- `facts` 以标识映射 `{status:"verified", statement:"…", source:"…"}`、`{status:"concept", statement:"…", source:"设定表条目…"}` 或 `{status:"pending"}`。`claims` 引用相应键。生产只接纳 verified，概念/探索可用有来源的设定，pending 不作为主张。商业概念以及使用虚构主张的探索写 `concept_disclosure`；机器只能看到登记文字，无法判断它有没有真的出现在成图或入口。
- 修改可填 `revision`：`permission` 用 `precise_edit`、`creative_refinement` 或 `redesign`；`baseline`、`version`、`scope`、`protected` 各用短文字指定。
- 每个 `pages` 项含 id、buyer_question、evidence、first_read、composition、composition_reason、tool_reason、mobile。艺术探索可将 buyer_question 解释为希望观众首先理解的问题；无移动版填不适用及原因。相同构图签名只是人工检查提示，不限制实际版式。

用 `python scripts/check_plan.py plan.json` 做记录预检。它不推断自然语言用途、证明核验真伪、从成图识别虚构细节或允许平台发布。
