# SVG 文案白名单与改稿范围

用于遵守此结构的四层 SVG（可来自中性工具、编辑器或兼容模板）：background / artwork / ornaments / typography。文字组中每行一个直接 `<text>`，顺序按 XML 节点，不按肉眼位置。不要从待检稿反向抄一份“批准稿”。批准文案、核定断行和改稿范围来自用户/已核准任务单。故意无文字的 T02 不用本检查；不采用上述结构的 SVG、tspan、转曲或图片内文字不在支持范围，回到可编辑源文件和实图核验。

在本技能目录运行（仅 Python 3 标准库）：

    python scripts/check_svg_copy.py tests/fixtures/mini.svg tests/fixtures/approved.json
    python scripts/check_svg_copy.py 新版.svg 对应的批准文案.json --baseline 上次批准.svg

JSON 例：`{"lines":["微光小集","打开盖子，","看看里面。"],"wrap_after":[2],"edit_lines":[1],"reflow_lines":[]}`。合成测试“微光小集”不属于 MIKU 项目，不作为角色或商品母版。

- `lines` 是本版批准显示的逐行原文（全半角、空格和标点均参与对比）。`wrap_after:[2]` 指第 2 行和第 3 行是同一句的折行，检查禁则；不把独立标题和引号说明误判为同一句。未标记的语义断行需目检。
- 有基线时，用从 1 开始的 `edit_lines` 标记允许修改的行。纯文案改稿其余图层、画布、文字节点数量与属性均冻结。确需在同一行改位置或字号，再在 `reflow_lines` 列出已批准的行（须为 `edit_lines` 的子集）。它仅允许 x/y/dx/dy、字号、字距、对齐方式；改颜色、字体、增删行、替换配图属于新的设计范围，不应放宽本检查冒充通过。
- 0＝声明范围内通过；2＝需要修改；1＝文件/结构/输入不支持。工具不验证缩略图可读性、产品实际外形、字体授权或图片内的字。浏览器检查与手机尺寸实看仍要保留。纯文本 SVG 结构比较也不能代替归档文件的像素校验。
