---
name: product-identity-lock
description: 锁定二维设计中的商品母版、视角、结构、印面与物料归属，离线核对图片、指纹和来源，区分像素复用和经人工审查的衍生图。
---

# 商品一致性

先读[登记约定](references/contract.md)，复制[通用待审清单](references/generic.pending.json)到项目目录，再填写该产品能观察到的结构、物料、适用视图与证据，真实生产不写未核实规格；概念可登记已知是设定的值。登记当前文件及 SHA-256，实际人工审核才登记批准者及依据。图案源、商品整机和包装为不同母版；批准某一张不自动批准其他视图。

新机位、光照和透视是被允许的摄影变化，不是改款。复用确定像素、注册成对视图、原稿印面合成、局部返修及比对的方法见[多视角流程](references/multiview-v311.md)。位置、遮挡或光线改变后仍须用实际图像核对同一结构和物件数量。看不见的项写 unseen，不能靠软件通过或审稿高分补齐。

预检命令：`python scripts/verify.py master-lock.json --json`；比对成图：`python scripts/verify.py master-lock.json --outputs outputs.json --mode review --json`。只有真实人审、对应版本及批准证据具备时才能检查 `--mode release`；工具不会发布，也不能证明三维结构、反射或实际性能。静态实图走 Pillow 完整解码和文件指纹。概念使用 `--mode review --creation-mode commercial_concept` 比对，可校验已登记的虚构值，但不能放行真实销售。保持上一版本不变。

母版锁定可证实的商品结构、印面及来源，不锁美术方案、摄影机位、光照、构图或版式。项目模板授权另行判断；不从已登记母版继承任何页面结构。
