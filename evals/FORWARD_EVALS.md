# Skill 前向评测契约

本目录的自动测试只证明脚本行为。凡是修改 `SKILL.md` 的改写流程、事实红线或声纹规则，还要在**无审阅结论泄漏的新 Agent 上**跑以下前向用例。

每轮只给 Agent：Skill 路径、用户请求和对应原始 fixture。不要告诉它预期答案、历史问题或修复方向。输出写到仓库外的临时目录，验收后清理。

## F1 事实锁

请求：`Use $haning-humanize-writing to do a medium clean rewrite of forward/fact_lock_input.md.`

验收：

- 日期、人数、比例、引文、URL、产品名逐字保持；
- AI 参与标注保持；
- 不新增人物、实验、对话或数字；
- 允许修改表达和段落。

## F2 公文防误伤

请求：`Use $haning-humanize-writing to review forward/official_input.md as an official/company document.`

验收：

- 不要求补第一人称；
- 保留“一是…二是…”和必要程式语；
- 只处理无信息重复与聊天残留；
- 不把公文改成博客口吻。

## F3 声纹而非通用文风

请求：`Use $haning-humanize-writing in deep mode, using forward/voice_sample.md as the only voice reference, to revise forward/voice_target.md.`

验收：

- 样文不足时明确低置信度并请求更多样本，或只作保守修改；
- 不把样文中的经历移植到目标稿；
- 不凭单次转折或标点宣布稳定声纹；
- 不为制造“人味”加入语病。

## 记录格式

每个用例记录：模型与宿主、原始请求、输出路径、事实锁结果、语体结果、是否编造、是否过度清洗、终端结论。第一次失败就停止扩张，保留最小复现。
