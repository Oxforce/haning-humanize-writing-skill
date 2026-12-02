# evals · 回归、烟测与前向评测

自动门验证确定性合同；前向评测验证 Agent 是否真的守住事实、语体和作者声纹。

## 自动测试

```text
python evals/validate_skill.py
python evals/run_evals.py
python evals/run_cli_evals.py
powershell -File evals/test_install.ps1
python tools/verify_package.py
```

- `validate_skill.py`：frontmatter、必要文件、版本一致性、Codex 元数据和公开边界。
- `run_evals.py`：38 条行为断言，覆盖套式表达、上下文词、防误伤、语体覆盖、行号和低样本声纹。
- `run_cli_evals.py`：7 条 CLI 契约，确保错误无 traceback、JSON 可解析、文本报告含行号。
- `test_install.ps1`：首次安装、配置保留、缓存排除和失败关闭。
- `tools/verify_package.py`：发布包清单固定且内容与源码逐字节一致。

任一退出码非 0 都表示本轮不能发布。

## fixtures

| 样文 | 代表类型 | 核心断言 |
|---|---|---|
| `ai_zh.md` | 重度套式中文 | 套式短语为中风险；聊天残留为高风险；标点/emoji 只提示 |
| `edge.md` | 正则边界 | 四连不算三项、参数与术语括号边界 |
| `gongwen.md` | 公文 | `official` 语体保留“一是…二是” |
| `human_clean.md` | 真人控制组 | 不误伤、低样本声纹不伪精确 |
| `mixed_cn_en.md` | 中英混排 | 英文模式词给出第 3 行原文 |
| `false_positive.md` | 噪声结构 | 引用、表格、代码与有来源断言不计 |
| `context_legit.md` | 正当上下文词 | “本质上/抓手/毋庸置疑”不升级为中高风险 |

新增规则时，先写能推翻错误行为的 fixture 与断言，再修改实现。不要改断言迁就 bug。

## 前向评测

涉及改写流程、事实红线、声纹或触发条件的变化，按 [`FORWARD_EVALS.md`](FORWARD_EVALS.md) 在新 Agent 上运行。把原始 fixture 交给 Agent，不泄漏预期答案和已知问题。

当前三类用例：事实锁、公文防误伤、低样本声纹。自动测试通过不等于前向评测通过。
