# 中性 SVG 实现（可选）

这不是自主排版引擎。先自己设计本页，再在编辑器实现，或用 python scripts/render_layout.py layout.json new-layout.svg 将已确定的坐标转换成 SVG。没有画布、字体、色板、装饰、栏目、居中规则和行业映射的默认值。每页可用不同结构，手写 SVG 等其它路径也可用。

输入 width、height、layers。每个 layer 需 id 与 items（按绘制顺序），可用 background、artwork、ornaments、typography 便于原文改稿检查；不强制组数或位置。rect: type, x, y, width, height, fill。image: type, x, y, width, height, src（相对路径，真实 PNG/JPEG/WebP）；fit 可选，默认等比完整显示，等比裁切显式 xMidYMid slice；允许显式 bleed。text: type, x, y（基线）, text, size, font, fill，anchor 可选。色值显式写 #RRGGBB。摄影以原字节嵌入；文字保持活字。工具不测实际字体、文字框溢出、对比度和摄影几何；打开编辑器及手机缩览审查。PNG 可从编辑器导出。不支持该接口的造型直接用编辑器，不扩展为固定模板。
