# 母版和图位登记格式 V3.0（V3.0.1 验证器）

以 [通用待审样例](generic.pending.json) 为起点。把字段替换为当前产品的事实，不改示例文件本身。命令可在技能目录执行；登记图片路径始终相对 master-lock.json 所在目录。它们必须是可读本地文件，不是 URL 或外部服务的临时标识。

**实图门槛（V3.0.1）**：所有已提供路径的母图和成图都需同时通过指纹、文件后缀与真实格式、单帧、正尺寸与完整解码检查，人工审图也不例外。接受静态 PNG、JPEG（.jpg/.jpeg）、WebP；SVG 原稿保留作编辑文件，请另交渲染后的位图用于核对。单边最多 16,384 像素，总像素最多 4,000 万，压缩文件最大 192 MiB。除完整解码外，还检查 PNG/JPEG 的文件尾标记与 WebP 的容器长度；不接受动画或格式伪装。人工衍生不能把原文件（含改名的字节副本）当作新视角；原图不变可用 pixel_reuse。这些检查不能证明图片中确实是同一款商品。清单版本仍为 3.0，旧项目无需改字段。

## 母版清单

- version 为 "3.0"；scope 为 project（真项目）或 fixture（测试）；project 与 revision 为非空字符串。改图、规格或批准范围，就递增 revision 并保留上一版。
- invariants 是检查项 ID → 具体可观察标准。使用前后盖方向、指槽与铰链位置、印花朝向等，不用“足够好”。登记字段标识从英文字母开始，可含数字、点、短横、下划线。
- facts 是属性 → {state,value,source}。能引用依据的已核准规格是 verified；概念尺寸是 concept；未知则 unknown、value 为 null。缺省和真实生产只接受 verified 的原文值。概念或探索在 `--mode review --creation-mode commercial_concept`（或 `creative_exploration`）可核对 concept 原值；应另行标注为设定，不能通过 `release`。工具不做 OCR，成图中未登记的额外文字仍须逐项目检。
- views 是视图键 → {state,file,sha256,approval,checks}。还没有图时，pending 配 null；有候选图时可登记路径和哈希，仍保持 pending。只有审核过当前文件，才写 approved、审核者和可回查证据（如版本/原图/回复）；文件存在、命令成功或此前另一图通过，都不是依据。checks 是该视图所需的检查项 ID 列表。
- recipes 是图位种类 → 必须出现的母视图列表。图位必须恰好提供指定的所有来源，不用正面偷换背面。涉及多个同款商品/多个位置时，逐个定义母图槽位并检查数量；程序匹配清单项，不是物体检测器。

## 图位清单

示意（下列摘要、文件名和证据需替换，示意本身不会通过 release）：

```json
{
  "version":"3.0", "project":"示例项目", "revision":"v01-approved",
  "masters_sha256":"<master-lock.json 原始字节的 SHA-256>",
  "items":[{
    "id":"T02.front.v01","recipe":"front_only",
    "file":"outputs/front-v01.png","sha256":"<成图 SHA-256>",
    "uses":{"front":{"source_sha256":"<批准正面母图 SHA-256>","method":"pixel_reuse","xy":[120,80]}},
    "claims":{},
    "checks":{"print":"unseen","silhouette":"unseen","hinge":"unseen","finish":"unseen"},
    "approval":null
  }]
}
```

以 `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('master-lock.json').read_bytes()).hexdigest())"` 获取文件指纹。项目和版本、清单摘要、母图摘要和成图摘要是四道不同核对。修改登记或文件后要核对并登记新版本，而不是只改一个摘要再沿用旧签认。

**原像素复用（pixel_reuse）**：xy 是原尺寸母图在成图中的整数左上角。程序比对母图全部完全不透明像素的 RGBA 值；半透明边缘与全透明区不参与。合成时优先用透明商品抠图，勿把带背景的全景说成抠图。缩放、裁切、旋转、换光、改透视以及没有不透明像素的素材，不能走这条捷径。

**衍生视角（reviewed_render）**：xy 设 null。比对批准母图而非其他生成图，同尺度看轮廓及转折，再检查轴/扣、件数、印花落点、包装与反射。有遮挡导致检查项不可见时标 unseen；换一个适用图位/视图或退回补视图，不能写 pass。可以做“未验证的设计探索”，但不能把它作为已批准商品实照。

**实际放行**：按配方整合所有 checks，每项 pass / fail / unseen；漏项视同未过。完成实图比对后在 approval 填 {"reviewer":"实际审核人","evidence":"可回查的相应图位和版本证据"}。文件哈希不能证明签认真实；一轮复核后替换文件，应保留旧版并重新审。输出必须是项目目录中真实存在的文件，不用 SVG 示意冒充实图。

- review 的 PENDING 是成功读取待审状态（退出 0），不是放行。release 拒绝 fixture，并要求**此输出清单列明的图位**各自具备批准的母版和成图、完整的人审记录。其他未用视图可以保持 pending。test 只接受合成测试集，视觉门槛相同。硬错误退出 2。
- 验证器只做离线校验，release_authorized 始终为 false。单图或子集通过不代表完整套图、真实商品、量产权利或已获批公开发布。**全套交付还须逐个对照批准的图位计划（无缺漏），并单独确认执行与发布权限。**
