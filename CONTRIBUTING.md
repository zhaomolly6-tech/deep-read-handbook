# 参与之前

谢谢愿意花时间。这个项目检验标准很单一：**它能不能真的让人把一本书读完。** 所以最有价值的不是你帮我改代码，而是你告诉我它在哪一步让你不想读了。

本仓库是个人技能仓库，每个技能一个目录（`skills/<name>/SKILL.md`）；下文以 `skills/deep-read-handbook/` 为主，其他技能的操作方式类同。

## 提 issue 之前

1. 先看 [`skills/deep-read-handbook/README.md`](skills/deep-read-handbook/README.md) 的「四条硬约束」和「已知缺口」——有些问题已知。
2. 确认一下你的 Agent 装的是不是最新版 `SKILL.md`（看 [`CHANGELOG.md`](CHANGELOG.md)）。
3. 如果只是你自己的书读不下去，先开「新书请求」，我们在那里讨论怎么切。

## 三类 issue

| 类型 | 适合什么 |
|---|---|
| 新书请求 | 想让技能读某本书；或者某本书切得不好 |
| 缺陷报告 | 页面/脚本/推送出了问题，能复现 |
| 规则讨论 | 对写作规则、评分细则有异议 |

写缺陷报告时请带上：Agent 名称与版本、书的体量（字数/篇数）、哪一天、哪一条，最好附上 `check_handbook.py` 的输出。

## 提 PR

- 改 `skills/deep-read-handbook/scripts/` 或 `assets/`：跑一遍 `python3 skills/deep-read-handbook/scripts/check_handbook.py skills/deep-read-handbook/examples/chinese-day/book.json`，必须 PASS。
- 改任何技能时，必须保留 `skills/<name>/SKILL.md` 这层结构，否则 CI 会挂。
- 改 `SKILL.md`：请同时在 `CHANGELOG.md` 记一行，并说明是哪一轮真实评审暴露的问题——**没有真实翻车案例的规则，不要加**，规则越多越没人读。
- 改写作风格：请先开 issue 讨论，带上你觉得更好的一页样例。

## 一件事先说清楚

这个项目不追「每天打卡」的效率幻觉。目标是一本书读完以后，你能用自己的话说出它讲了什么。如果一周后你做不到，那就是 bug，请来骂。
