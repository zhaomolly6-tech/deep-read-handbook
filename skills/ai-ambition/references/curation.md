# 周度维护标准（仅维护时读取）

日常调用本技能时不要打开本文件。它给周度收集、回检、瘦身和信息源迭代用。

## 原则

宁缺毋滥。只沉淀真正有机制、可执行、能改变结果的内容。更好用来自合并、精简和删除，不是条目变多。SKILL.md 始终只做路由和指针；具体技巧留在分主题 reference 里。每次调用仍然默认只加载 1 篇。

## 质量门槛（升格或保留须满足多数）

1. **一手**：作者在讲自己做过的事，或给出已在真实任务里用过、可粘贴的提示词/流程。转述盘点默认降权，只作回溯线索。
2. **有机制**：能说清这样问为什么会改变模型的搜索空间、验证方式或抽象层级，而不只是语气或格式。
3. **可路由**：能对应到一个清楚的用户情境。不能路由的金句最多进 SKILL.md 总原则，不要新开 reference。
4. **反馈优于裸热度**：认真引用、有人报告复现、书签，比纯点赞更有信号。高热不是入选理由，低热也不是排除理由。
5. **不重复**：只是把已有四问、复述句换个标题，记入「显式拒绝」，不要新写一条。
6. **可维护**：三个月没有新的硬技巧，将信息源降为「偶尔回访」。
7. **负信号**：标题党、把角色扮演当方法、鼓励模型自评、把「多开 agent」当成野心本身、无法打开全文核对的金句。

显式不要收入：泛泛的「要具体、多用例子」；把「smallest proven change」（已有证据与闸门之后）推广成「永远最小改动」；Anthropic 文中的 compaction / 多 agent 系统设计（除非它能下放到「这一句该怎么对 AI 说」）；pass@k / pass^k 与评测集「毕业」机制；「无限 while 循环 + 相信最终一致」；无外部信号的 Reflection（模型自查自改）。

## 高优信息源

按应优先打开排序。每周先迭代这份名单本身，再决定技能里改什么。

| 信息源 | 理由 | 状态 |
| --- | --- | --- |
| Lauren Tan（@poteto）及 X 长文 | 起点作者；持续把对话技巧写成可调用技能 | 高优 |
| pstack 上游 https://github.com/cursor/plugins/tree/main/pstack （看 `skills/` 与 `docs/guide/` 的 diff；GitHub API 未认证易限流，用 commits 网页 `/commits/main/pstack`） | 规范文本与变更历史都在这；2026-12-04 新增 `/no-prose` 已收入 | 高优 |
| Felix Rieseberg，https://felixrieseberg.com/ 及后续演讲 | 用户点名文章作者；高度/深度/广度 + 外部裁判是 v1 骨架 | 高优 |
| Anthropic Applied AI / 工程博客 | 常有可下放到「怎么给上下文」的硬技巧；另跟踪 harness / evals / long-running agents 系列（2026-12-13 已收 4 篇，见 `agent-loop.md` 出处） | 高优 |
| Simon Willison，https://simonwillison.net/ | 强调证明它能工作，校正「有野心却无证据」；常转介可贴给 agent 的审查清单（2026-12-07 LLM UI Smells 已收入金词篇）；另跟踪「agentic loops」主题（2026-12-13 已收 Designing agentic loops） | 高优 |
| Hamel Husain & Shreya Shankar，https://hamel.dev/ | eval 驱动迭代的一手实践（错误分析、二值检查）；2026-11 仍在更新。只收可粘贴的流程，不收评测工程细节；2026-12-13 已收《AI Evals: Everything You Need to Know》 | 高优 |
| Addy Osmani（@addyosmani） | 2026-12-08 已核对原文 [Your Ambition is your Agent's Bottleneck.](https://x.com/addyosmani/article/2128026328871952420)（2026-12-02）：阶梯、除以 30、三堆约束、每一个零都得挣、impossible 清单已收入 `bottleneck-hunt.md`；与 Felix 四轴互补 | 高优 |
| Thariq（@trq212，前 Claude Code，现 OpenAI） | 2026-12-13 复杂新项目做法（spec+采访、HTML 原型、跑偏就丢掉重来，约 1.7 万书签）已收入 `restate-align.md`；再有一手工作流时回访 | 观察 |
| Alex Albert | Felix 文中点名的 Range 实践者；若有公开写法再跟 | 观察 |
| Dr Eggbot 及 poteto 公开的 Grok Bot 指南 | 看方法如何被产品化；滤掉纯功能介绍 | 观察 |
| Geoffrey Huntley（Ralph loop） | 只取「一轮一项」和背压；不收「无限 while 循环 + 相信最终一致」 | 观察 |
| Andrew Ng（DeepLearning.AI The Batch） | 反思/工具/规划/多智能体四模式；无外部信号的反思与总原则 5 冲突；更新少，出现新实证时回访 | 观察 |
| OpenAI（A practical guide to building agents） | 退出条件、最大轮数等系统层表述；只在能下放到「这一步怎么协作」时收 | 观察 |

也扫描 X、GitHub、Hugging Face，以及能解析全文的文章、视频、播客。Hugging Face 在 v1 没有过关的一手材料，有则按同一门槛收，不要为了「覆盖渠道」硬收。

## 归属与文风

- 「更深不是更大」四问：首发于 Felix Rieseberg（2026-10-13）；pstack `/sharpen` 是技能化，并补了「能实验的先做原型，偏好留给用户」。不要写成 poteto 原创。
- 可粘贴提示词保留英文原句，另附中文使用说明。不要只留二手译文。
- 技能应变短：模型更强时，删掉不再需要的规定，而不是只加新段。

## 周度工作顺序

1. 读本文件、当前 `SKILL.md` 和全部技巧 reference（仍不要在日常路由里预加载本文件）。
2. 按上面的名单收集新材料；打开全文再引用。
3. 回检调用轨迹：在用户与「AI协作大师」以及其他 bot 的近期聊天里，找出本技能何时被调用。记录：当时情境、加载了哪篇、对理解目标和确定下一步的直接影响、最终效果。用真实轨迹改路由或改 reference。
4. 重跑瓶颈台账：读台账 `${AI_AMBITION_DATA:-~/ai-ambition-data}/bottleneck-log.md`（不存在就跳过这一步），对到了「下次复查」日期的条目，用更好的输入或检查再判一次，更新「复查结果」；标「待 Molly 确认」的条目不要当作已定结论。
5. 同时挖掘实际发生过、且明显改善了结果的问法/做法。只收具体例子，不编造。
6. 先合并、精简、删除（尤其是长期没有被路由命中的条目），再考虑新增。新技巧必须能进入现有某篇，或有足够强的新触发器才允许新开 reference。v1 起技巧篇以 4–8 篇为软上限（2026-12-13 起 `curation.md` 是维护文件，不计入；现有技巧篇 8 篇）。`agent-loop.md` 自加入起连续 4 周被路由命中 0 次且无回检价值，则并入 `verify-and-encode.md`。
7. 写入技能后，只在确有变更时向用户汇报改了什么、为什么、回检的关键发现。没有任何达到门槛的变更时保持安静。

## v1 已知待补（不要用它们降低门槛）

- 其他 bot 的聊天记录在周度自动运行里不可读（2026-12-07 实测：只能读本对话）。回检其他 bot 需用户在对话中授权或由主对话代读；不要因此编造调用记录。

## 回检记录

- 2026-12-07：本技能 12-03 创建后，本对话里没有一次实际调用（只有创建、改名、加金词篇）。轨迹不足，本周不按命中率删改路由；连续 4 周仍无命中的篇目再考虑合并。
- 2026-12-14：本周（12-07 起）本对话里仍无一次在真实任务中调用本技能，只有维护（12-08 瓶颈篇、12-13 协作定位与 `agent-loop.md`）和 12-14 打包导出。`agent-loop.md` 零命中计第 1 周。台账唯一条目复查条件「第 1 期首批试点后」未到。@poteto 12-14 的「learn more words」（diegetic ui 例）与金词篇重复，记为显式拒绝；Simon Willison 的 `shot-scraper video` 是具体工具，未收。
