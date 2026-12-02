# haning-humanize-writing · 中文行文自然化 skill

把 AI 深度参与的中文文稿修到自然、可信并像作者本人，同时保护事实、引用、术语、披露与作者声纹。

**v0.4.1** ｜ 中文优先 ｜ Python 标准库 ｜ 兼容 Claude Code / Codex / Cursor / Antigravity 及其他 `SKILL.md` 客户端

> **English (TL;DR):** A Chinese-first editing skill that removes formulaic phrasing, repetitive rhythm, and assistant-chat residue while preserving facts, terminology, disclosure, genre, and author voice. Its detector is a transparent heuristic linter—not an authorship classifier or an AI-detector evasion tool. It never promises a detector score or fabricates personal detail.

## 它解决什么

- **三种模式**：检测、清洗、最多两轮的收敛修订。
- **三档强度**：轻度、中度、需要作者样文的深度声纹校准。
- **四类语体**：学术/长文、公众号/博客、公文/公司文稿、邮件/短文。
- **上下文优先**：一个词或一个标点不下结论；看语境和特征簇。
- **事实锁**：数字、年份、引文、链接、专有名词、限定语和 AI 标注不得擅改。
- **可运行检查器**：带语体、白名单、前后对比、JSON、行号和原文片段。
- **低风险声纹画像**：给出样本置信度；单次用词和标点不会被宣布为稳定习惯。
- **回归与发布门**：38 条行为断言、7 条 CLI 烟测、安装故障注入、包清单校验和前向评测契约。

## 重要边界

这个项目优化的是读者体验和作者辨识度，不优化任何第三方 AI 检测器分数。

- 不承诺“降 AI 率”或通过特定检测器；
- 不为制造随机性加入错别字、语病或不准确的同义词；
- 不伪造经历、对话、数据和引用；
- 不删除必要的 AI 参与标注；
- 不把英语检测研究外推成中文检测结论。

## 安装

运行脚本要求 Python 3.8+，文稿使用 UTF-8。

1. **支持 `.skill` 导入的桌面端**：从 [Releases](https://github.com/Oxforce/haning-humanize-writing-skill/releases) 下载 `haning-humanize-writing.skill`（或使用仓库根同名文件），通过客户端提供的 Save / Install skill 功能导入。
2. **macOS / Linux（Claude Code / Codex / Cursor / Antigravity）**：克隆仓库后，仅复制运行时文件到对应客户端的 skills 目录（以下以 Claude Code 为例，按需替换 `TARGET`）：

```bash
TARGET=~/.claude/skills/haning-humanize-writing
mkdir -p "$TARGET"
cp -R SKILL.md config.example.md LICENSE NOTICE.md agents references scripts "$TARGET/"
```

常用客户端 skills 目录参考：

- **Claude Code**：`~/.claude/skills/haning-humanize-writing`（Cursor 亦可兼容读取该路径或工作区 `.cursor/skills/`）
- **Codex**：`~/.codex/skills/haning-humanize-writing`（已内置 `agents/openai.yaml` 元数据）
- **Antigravity**：`~/.gemini/antigravity/skills/haning-humanize-writing`（或个人插件的 `skills/` 目录）

3. **Windows（Claude Code 或自定义目录）**：在仓库根运行 `powershell -File install.ps1`，默认安装到 `~/.claude/skills/haning-humanize-writing`，可用 `-DestinationRoot <skills父目录>` 指定其他客户端目录。

Windows 安装器使用与 `.skill` 相同的运行时白名单，在暂存目录完成校验后再替换旧版本；失败时恢复旧目录，并保留已有 `config.md`。

## 用法

对 Agent 明确说：

- “把这篇中文稿去一下 AI 味，但不要改事实和术语。”
- “只检查机器腔，列问题，不要改稿。”
- “用我提供的两篇样文做深度声纹修订。”

手动运行检查器（macOS / Linux 可将 `python` 替换为 `python3`）：

```text
python scripts/check.py 文稿.md --genre blog
python scripts/check.py --compare 旧稿.md 新稿.md --genre academic
python scripts/check.py 公司文稿.md --genre official --whitelist "完整术语,另一术语"
python scripts/check.py 文稿.md --json
```

语体可选：`general`、`academic`、`blog`、`official`、`email`。白名单按实际命中文本匹配，请使用完整词，不要用单个常用字。

三种语体的改写前后完整示例见 [`examples.md`](examples.md)。

声纹画像：

```text
python scripts/voiceprint.py 样文1.md 样文2.md
python scripts/voiceprint.py 样文1.md --json
```

少于 1000 字会明确标为低置信度，只能用于提问，不应直接模仿。

## 原理与证据范围

脚本统计套式短语、聊天残留、段落和句长节奏、重复结构等**表面线索**，再把判断交给语体、声纹与人工阅读。固定阈值只是无声纹时的审阅起点，不是中文写作规律。

关于 AI 检测器，现有研究结论依赖人群、语种、模型、阈值、文本长度和具体检测器：

- Liang et al.（2023）在 91 篇 TOEFL 英语作文上观察到七个当时检测器的平均误报率为 61.22%；这是特定英语样本，不是所有商业检测器的普遍性能。
- Jabarian & Imas（2025）发现其测试的三个商业检测器与一个开源 RoBERTa 基线表现差异很大；不能概括成“所有检测器都不可靠”。
- Cheng et al.（2025）展示了检测器面对对抗性改写的脆弱性，说明分数不应作为作者身份或本项目质量的唯一依据。

完整链接和适用边界见 [`NOTICE.md`](NOTICE.md)。本仓库没有把这些英语研究当作中文准确率证明。

## 仓库与运行时包

仓库包含用户文档、评测、CI、安装与构建工具；`.skill` 运行时包只包含：

```text
SKILL.md
agents/openai.yaml
config.example.md
LICENSE
NOTICE.md
references/*.md
scripts/check.py
scripts/voiceprint.py
```

构建和校验：

```text
powershell -File tools/build-skill.ps1
python tools/verify_package.py
```

包采用显式白名单，不会带入 `README.md`、`CHANGELOG.md`、CI、评测、`__pycache__`、个人配置或样文。

## 验证

```text
python -m py_compile scripts/check.py scripts/voiceprint.py evals/run_evals.py evals/run_cli_evals.py evals/validate_skill.py tools/verify_package.py
python evals/validate_skill.py
python evals/run_evals.py
python evals/run_cli_evals.py
powershell -File evals/test_install.ps1
python tools/verify_package.py
```

自动测试证明脚本、安装和包合同（其中 `.ps1` 命令仅用于 Windows PowerShell，其余 Python 检查可在 macOS / Linux / Windows 直接运行）；模型实际改写仍需按 [`evals/FORWARD_EVALS.md`](evals/FORWARD_EVALS.md) 在无上下文泄漏的新 Agent 上前向测试。

## 文件清单

| 路径 | 作用 |
|---|---|
| `SKILL.md` | 触发边界、流程、停机判据与红线 |
| `agents/openai.yaml` | Codex UI 元数据 |
| `examples.md` | 三种语体的改写前后示例（合成文本） |
| `references/` | 模式判断与 21 种改写手法 |
| `scripts/check.py` | 中文行文模式检查器 v0.4.1 |
| `scripts/voiceprint.py` | 带置信度的声纹画像 v0.4.1 |
| `evals/` | 自动回归、CLI、安装烟测与前向评测契约 |
| `tools/` | 白名单打包和发布包校验 |
| `config.example.md` | 本机偏好模板 |
| `LICENSE` / `NOTICE.md` | MIT 许可、致谢和研究边界 |

## 许可与版本

MIT，见 [`LICENSE`](LICENSE)。第三方思路与论文来源见 [`NOTICE.md`](NOTICE.md)。版本历史见 [`CHANGELOG.md`](CHANGELOG.md)。由 Haning（[@Oxforce](https://github.com/Oxforce) · [haning.me](https://haning.me)）维护。

当前 **0.4.1**：定位从“降检测率”收敛为“自然化与声纹保护”，修复安装假成功、上下文词误伤、低样本声纹过判、CLI 报错和运行时包污染。

## 维护状态

当前为 **v0.4.1 稳定版本**，核心修订流程、中文模式词表与自动化回归已完备，适合作为日常中文行文自然化 Skill 直接使用。后续按需响应 Issue 与真实使用反馈，不再为追求功能数量频繁迭代。
