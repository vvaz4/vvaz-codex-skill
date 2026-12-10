# 第三方依赖与分发声明

项目自身的软件、文档与合成测试夹具按 [MIT License](LICENSE) 分发，版权声明为 `Copyright (c) 2026 vvaz4`。本包不附带第三方依赖副本、浏览器、字体文件、品牌素材、参考照片或商业案例。下表记录外部依赖的上游权利声明和许可证，不把它们纳入本项目的 MIT 授权。

| 外部组件 | 使用位置 | 上游许可证及声明 |
| --- | --- | --- |
| Python / CPython | 命令行工具、回归测试 | [PSF License v2 及历史声明](https://docs.python.org/3/license.html)，Python Software Foundation 等 |
| Pillow | 位图读取、验证、归档和部分测试 | [13.0.0 上游 LICENSE](https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE)，上游称 MIT-CMU；保留 Secret Labs AB、Fredrik Lundh 及贡献者、Jeffrey ‘Alex’ Clark 及贡献者的原声明 |
| resvg-py | 可选 SVG 转 PNG | [MIT](https://resvg-py.readthedocs.io/en/latest/license.html)，baseplate-admin；其依赖的 [resvg](https://github.com/linebender/resvg) 及其他传递依赖以所安装版本的许可证为准 |
| Node.js | 可选 HTML 校对 | [MIT 及随发行版的第三方声明](https://github.com/nodejs/node/blob/main/LICENSE)，Node.js contributors 等 |
| Playwright | 可选 HTML 校对 | Microsoft Corporation，[Apache-2.0 LICENSE](https://github.com/microsoft/playwright/blob/main/LICENSE) 和 [上游 NOTICE](https://github.com/microsoft/playwright/blob/main/NOTICE) |
| Edge 或 Chromium | 可选 HTML 校对使用的本机浏览器 | [Microsoft Edge 条款](https://www.microsoft.com/en-us/edge/terms) 或 [Chromium LICENSE](https://chromium.googlesource.com/chromium/src/+/main/LICENSE) 及依所装版本附带的第三方声明 |

Codex、ChatGPT、GPT Image 是开发或运行时可选使用的外部工具／服务，不随包分发服务、模型、客户端或凭据。软件、字体与图像的权利彼此独立。脚本中的字体名称仅是系统字体引用；安装或嵌入字体、分发带素材的作品，应另外确认相关授权。

旧项目别名仅用于兼容，不附历史项目的配色、原始方案、角色、照片或真实品牌视觉资产。商业案例及参考图不在本包授权范围。若再分发第三方软件、字体或素材，按照对应上游版本的条款保留所需版权、许可证和 NOTICE，并重新审计包内容。
