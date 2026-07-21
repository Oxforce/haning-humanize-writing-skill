# haning-humanize-writing-skill

一个面向中文文稿的自然化与作者声纹修订 skill。它帮助 Agent 减少套式表达、均匀节奏和聊天残留，同时保护事实、数字、术语、引用、语体与 AI 参与说明。

它优化的是读者体验和作者辨识度，不承诺通过任何第三方 AI 检测器。

## 下载安装

1. 从 [v0.4.1 Release](https://github.com/Oxforce/haning-humanize-writing-skill/releases/tag/v0.4.1) 下载 `haning-humanize-writing.skill`。
2. 在支持 `.skill` 的 Agent 客户端中选择导入或安装。
3. 安装后发送下面这句话做首次使用：

```text
使用 haning-humanize-writing 对下面的中文稿做中度清洗。只改表达，不改事实、数字、引用、链接、术语和 AI 参与说明；请另给新版本，不要覆盖原稿。
```

[直接下载 `.skill`](https://github.com/Oxforce/haning-humanize-writing-skill/releases/download/v0.4.1/haning-humanize-writing.skill)

> 如果客户端没有 `.skill` 导入入口，请查阅该客户端的 skill 安装说明；不同产品的安装目录和入口可能不同。

## 五个可直接复制的用法

### 1. 常规自然化

```text
使用 haning-humanize-writing 对这篇中文稿做中度清洗。保留事实、数字、引用、链接、专有名词和 AI 参与说明，另给新版本，并说明主要改动和保留项。
```

### 2. 只检查，不改稿

```text
使用 haning-humanize-writing 的检测模式检查这篇稿子。按严重度列出机器腔、套话、聊天残留和节奏问题，引用行号与原文片段，不要改稿。
```

### 3. 公众号或博客

```text
使用 haning-humanize-writing 按公众号/博客语体做中度清洗。保留我的第一人称、情绪和真实细节，减少套式金句、机械排比和播报感，不要补写我没有提供的经历。
```

### 4. 公文或公司文稿

```text
使用 haning-humanize-writing 按公文/公司文稿语体检查并修订。保留“一是、二是”等必要程式语和正式术语，只处理无信息重复、聊天残留和不自然表达。
```

### 5. 按本人声纹修订

```text
使用 haning-humanize-writing 的深度模式，以我提供的两篇本人样文为声纹参考修订目标稿。不要把样文中的经历、数据或观点移植到目标稿；样本不足时请明确低置信度并保守处理。
```

## 看效果

[`examples.md`](examples.md) 提供三组公开合成的前后对照，分别覆盖公众号/博客、公文/公司文稿和带数字、引文、链接、AI 披露的专业长文。示例同时说明了哪些内容应该改、哪些内容必须保留。

## 它适合什么

- 公众号、博客和专业长文；
- 公文、公司文稿和汇报材料；
- 邮件、短文和中英混排文本；
- 需要保留事实、术语、链接、引用和披露边界的中文稿。

## `.skill` 里面有什么

GitHub 根目录只放一个安装包，但它不是“只有一段提示词”。`haning-humanize-writing.skill` 内含：

- `SKILL.md`：触发条件、三种模式、三档强度、四类语体、事实锁和停机判据；
- `references/`：指纹判断清单和 21 种改写手法；
- `scripts/check.py`：带语体、白名单、前后对比和 JSON 输出的启发式检查器；
- `scripts/voiceprint.py`：带样本置信度的作者声纹画像；
- `config.example.md`：本机偏好配置示例；
- `agents/openai.yaml`、`LICENSE`、`NOTICE.md`：界面元数据、许可和证据边界。

安装包保持单文件，是为了方便下载和转发；Agent 安装后会使用其中的完整工作流与资源。

## 使用边界

- 不承诺“降 AI 率”或通过特定检测器；
- 不故意制造错别字、语病或不准确的同义替换；
- 不伪造经历、对话、数据和引用；
- 不删除必要的 AI 参与说明；
- 不在样本不足时强行模仿作者；
- 未经授权，不把文稿、样文或本机配置上传到外部服务。

## 反馈

遇到安装、触发或改写问题，可在 [GitHub Issues](https://github.com/Oxforce/haning-humanize-writing-skill/issues/new) 反馈。请说明客户端、模型、文稿语体、使用的提示词和预期/实际差异；不要提交客户名称、未公开项目、私密原文或个人配置。

## 版本与校验

当前运行时版本：`v0.4.1`

`haning-humanize-writing.skill` SHA-256：

```text
A4905663A08B2A2666C29EEDD72F4F8D1CF92D12D3B77381553E5C22BEE0C587
```

MIT，见 [`LICENSE`](LICENSE)。第三方思路、研究来源与适用边界见 [`NOTICE.md`](NOTICE.md)。
