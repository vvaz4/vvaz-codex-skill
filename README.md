# IP Commercial Design Skill V4.0

## 下载与安装

- [下载 V4.0 完整安装包](https://raw.githubusercontent.com/vvaz4/vvaz-codex-skill/main/downloads/VVAZ_Commercial_Design_Skill_V4.0_Public.zip?v=4.0-win1)（含 6 个 Skill）。解压后用 Codex 打开包含 `.agents` 的目录，输入 `$ip-graphic-design` 加上你的任务。
- [下载旗舰消费电子风格包 1.0](downloads/Premium_Consumer_Electronics_可选风格包_1.0.zip?raw=true)（可选）。将解压后的 `premium-consumer-electronics` 文件夹放进项目的 `.agents/skills/`，需要时用 `$premium-consumer-electronics` 调用。[查看使用说明](optional/premium-consumer-electronics/README.md)

本项目由 [vvaz4](https://github.com/vvaz4) 发起、设计、测试及维护，开发过程使用 OpenAI Codex 和 ChatGPT 辅助。项目采用 [MIT License](LICENSE)。

基于Gpt image面向广告、电商图、商品视觉与包装的自主设计 Skill。相同工具与专业分工支持三种模式分别为：真实生产、商业概念和创意探索。参考图、版本与历史模板按授权使用；不规定默认风格或固定构图。完成时会给你提交可编辑的白底图与全部图形文件。自由度非常高。

sol与Astra都已经尝试，在提示词良好的情况之下实际效果相差不大，按自己的额度选择，Astra的3d空间理解还是强大更多，可以弥补提示词不准确的问题。想产出优质内容最好和chat聊，毕竟codex真的理解能力不太行，跑这个skill的时候最好要求开一个子代理，主代理负责搜审美，出策划，审核结果，子代理负责执行，效果会好不少，节约生命。我给的参考除了耳机都是一轮出，耳机实际也就3轮，看的就是下限，可以让chat生成你想要的格式样板，codex执行起来就不会跑偏。

另外，弱水时砂没给我打钱不是广告不是广告不是广告，只是顺手拍的。

<table>
<tr>    
<td valign="top"><img width="360" alt="随身拉链包设计示例" src="https://github.com/user-attachments/assets/8e188ac1-0f9c-4371-b78f-e75549e126d5" /></td>    
<td valign="top"><img width="360" alt="针织音箱设计示例" src="https://github.com/user-attachments/assets/ba3e4c61-513c-47c2-a9d4-164d47733855" /></td>  
</tr>
<tr>    
<td valign="top"><img width="360" alt="鲸织_立体公仔与原画贴图_六图预览" src="https://github.com/user-attachments/assets/90cdee10-948f-444b-a181-5a905eb703fa" /></td>    
<td valign="top"><img width="360" alt="b7c1bc6b-718c-4b4b-8309-24c5b9e7ca4b" src="https://github.com/user-attachments/assets/70c69499-766d-49c3-8e0b-cd42964531d8" /></td>  
</tr>
<tr>    
<td valign="top"><img width="360" alt="desktop-contact" src="https://github.com/user-attachments/assets/2166348f-8df1-4683-9481-1bbcabc88a89" /><br><br><img width="360" alt="H00-white" src="https://github.com/user-attachments/assets/36e32d49-8600-4cb8-ad3e-36d3b4cacc8f" /></td>    
<td valign="top"><img width="360" alt="desktop-long" src="https://github.com/user-attachments/assets/1f443683-fe8d-478d-b083-b8408c92b1f3" /></td>  
</tr>
</table>

- [安装与升级](INSTALL.md) · [快速开始](QUICK_START.md)
- [三种创作模式](.agents/skills/ip-graphic-design/references/CREATION_MODES.md) · [外部美术协作](.agents/skills/ip-graphic-design/references/ART_DIRECTION_HANDOFF.md) · [后续修改与资产保护](.agents/skills/ip-graphic-design/references/REVISION.md)
- [运行环境](DEPENDENCIES.md) · [已知限制](KNOWN_ISSUES.md) · [更新日志](CHANGELOG.md)
- [验证方法](INDEPENDENT_TEST.md) · [许可范围与第三方说明](THIRD_PARTY_NOTICES.md)

本包含总控与五个专业 Skill、零生图测试及兼容模板代码。不附真实项目、生产图、客户信息、模型、字体或浏览器。
