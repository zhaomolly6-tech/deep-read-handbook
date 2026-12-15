# Skills

> 我给 AI Agent 写的技能（Skill）。每个目录一个技能，装进 Agent 的技能目录就能用。

这里是我自己的技能仓库：遇到可复用的工作流就抽成技能放进来，而不是留在某一次对话里。所有技能都遵循同一个约定：**一个目录、一份 `SKILL.md`、按需读 `references/`**。

## 目录

| 技能 | 干什么 | 跑起来靠什么 |
|---|---|---|
| [`deep-read-handbook`](skills/deep-read-handbook/) | 把一本厚书拆成每天 10 分钟的一页：先诊断体量，与你确认周期与风格，再一天一页陪你读完，每页可写反馈、一键提回 | Python 3（无第三方依赖）+ 任何能发定时消息的 Agent |
| [`ai-ambition`](skills/ai-ambition/) | 向 AI 下指令前的对齐器：复述目标、抬高一档、找真正卡住的那颗螺丝；也用于开工前把需求问清楚 | 无，纯提示词 |
| [`闭环迭代优化`](skills/闭环迭代优化/) | 高质量成品的打磨模式：先定可度量标准 → 独立生成 → 独立盲审 → 有状态迭代，连续两轮达标才收工 | 需要两个相互隔离的 Agent（一个生成、一个评审） |

## 它们是怎么串起来的

一个真实跑过的例子：《中国的一日》（1936，茅盾主编，634 篇、71.7 万字）拆成 28 天手册。

1. **`ai-ambition`** 先把「我想读完这本书」变成可验收的约束：每天 10 分钟、原文 2000 字、早 7 点推送、页面内可反馈、笔记落飞书。
2. **`deep-read-handbook`** 把书写成 28 页内容、生成自包含 HTML、建 28 天定时任务。
3. **`闭环迭代优化`** 让一只独立的评审 Agent 只拿成品和评分细则盲审，跑 6 轮：**80.2 → 90.2 → 90.1 → 92 → 92 → 94**，0 条红线收工。

结果：[线上可读](https://4mr3s0mgds836.doubao.link/app/app_17m0k05u2xu)，过程账本在 [`docs/`](skills/deep-read-handbook/docs/)。

## 怎么装

技能就是目录，拷到 Agent 的技能目录即可（Claude Code 是 `~/.claude/skills/`，豆包是 `.skills/` 或 `.user_skills/`）：

```bash
git clone https://github.com/zhaomolly6-tech/deep-read-handbook.git
cp -r deep-read-handbook/skills/* ~/.claude/skills/
```

然后在对话里点名：「用 deep-read-handbook 帮我读《XXX》」。

## 目录结构

```
.
├── README.md                      # 本文件：仓库索引
├── CONTRIBUTING.md / LICENSE
├── skills/
│   ├── deep-read-handbook/
│   │   ├── SKILL.md               # 技能本体：七步流程、硬约束、检查表
│   │   ├── references/            # 按需读的细则（内容规范 + 闭环细则）
│   │   ├── scripts/               # build_handbook.py / check_handbook.py
│   │   ├── assets/                # 页面样式与交互
│   │   ├── examples/chinese-day/  # 《中国的一日》28 天样例
│   │   └── docs/                  # 评分细则、迭代账本
│   ├── ai-ambition/
│   └── 闭环迭代优化/
└── .github/workflows/             # CI：语法检查 + 最小样本跑通自检与构建
```

## 写新技能时遵守的三条

- **一份 `SKILL.md` 就能跑**：正文只写「何时用、怎么做、别踩什么坑」，细节抽到 `references/`，用哪篇读哪篇，不一次倒给模型。
- **每条约束都是踩过的坑**：不写「要严谨」这种话，写「标题里的『最多』必须回原文核对」。
- **给 Agent 看的自检入口**：能机器判的就写成脚本，剩下确实判不了的，明写在「已知缺口」里。

## 参与

- 想让它读一本新书 → [新书请求](https://github.com/zhaomolly6-tech/deep-read-handbook/issues/new?template=new-book.yml)
- 页面/脚本出问题 → [缺陷报告](https://github.com/zhaomolly6-tech/deep-read-handbook/issues/new?template=bug.yml)
- 对写作规则有异议 → [规则讨论](https://github.com/zhaomolly6-tech/deep-read-handbook/issues/new?template=rule.yml)

详见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 许可

MIT。样例中《中国的一日》原文（1936，茅盾编）在中国已进入公有领域；页面插画为 AI 生成的木刻风意象，非史料图片。
