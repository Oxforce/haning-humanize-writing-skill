# NOTICE · 第三方致谢与证据边界

本仓库由 Haning 维护并按 **MIT** 授权，许可全文见 [`LICENSE`](LICENSE)。

## 思路与线索致谢

- [Wikipedia《Signs of AI writing》](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)（WikiProject AI Cleanup）：提供公开的模式观察线索。本仓库未收录或改编其正文；0.3.x 曾有的 CC BY-SA 英文改编文件已在 0.4.0 删除。
- [blader/humanizer](https://github.com/blader/humanizer)（MIT，© blader）：运行模式组织与声纹校准思路。
- [conorbronsdon/avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing)（MIT，© 2026 Conor Bronsdon）：模式分离和检测器研究线索。
- 中文社区围绕朱雀等工具的实操讨论：提供插入语、句式调整和真实细节优先等待验证线索，不作为效果证据。

以上项目仅作思路参考，本仓库未复制其代码或大段文本。若未来引入第三方源码或文本，应同时保留对应许可和版权声明。

## 研究来源与适用范围

- [Liang, W. et al. *GPT detectors are biased against non-native English writers.* Patterns, 2023](https://arxiv.org/abs/2304.02819)：研究报告七个当时检测器在 91 篇 TOEFL 英语作文上的平均误报率为 61.22%。该结果限于特定英语样本、人群和检测器。
- [Jabarian, B. & Imas, A. *Artificial Writing and Automated Detection.* NBER Working Paper 34223, 2025](https://www.nber.org/papers/w34223)：比较三个商业检测器与一个开源 RoBERTa 基线，显示不同工具、阈值、体裁和长度的结果差异显著；该工作论文不能支持“所有商业检测器普遍失效”的表述。
- [Cheng, Y. et al. *Adversarial Paraphrasing: A Universal Attack for Humanizing AI-Generated Text.* 2025](https://arxiv.org/abs/2506.07001)：证明多类检测方法可能受到专门对抗性改写影响。本项目引用它是为了说明检测分数不适合作为唯一质量门，不把它用作规避指南。

这些研究主要针对英语，不验证 `check.py` 在中文上的作者识别准确率，也不证明破折号、段长、第一人称等固定阈值具有普遍因果效果。`check.py` 是透明的启发式行文检查器，不是 AI 检测器。

项目早期出现过单篇文稿的第三方分数变化观察。由于缺少公开对照、变量隔离和可复现实验，0.4.1 起不再把该数字写作效果承诺或因果证据。
