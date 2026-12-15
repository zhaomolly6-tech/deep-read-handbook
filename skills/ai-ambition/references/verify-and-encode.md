# 外部验证，以及先观察再固化

只在即将验收、模型在自我打分、要把做法沉淀成 skill/规则/例行任务、同类错误反复出现，或用户一上来就要堆模板和插件时使用。

## 不要让模型审判自己

> Do not ask the model to judge itself. I assume that this will eventually be solved with increasing model intelligence, but in October 2026, I implore you to insist on outside validation. Ideally that's a tool the model can run to get feedback immediately.

（Felix Rieseberg）

问「这对不对 / 你有多确信」不是验收。改成一个模型能跑、人或外部系统能看见的检查。

先把「好」写下来：开工前对「好」是什么达成一致并写成规格，否则没有任何东西可以拿来核对结果，模型只能猜（Addy Osmani：这是团队最常跳过的一步）。

## 先证明，再交付

Simon Willison 的职责定义：

> Your job is to deliver code you have proven to work.

证明有两步，缺一不可：

1. **先亲眼看见它做对**（手动跑一遍、看输出、看界面）。没看见就不算工作；最后碰巧对了只是运气。
2. **再留下可重复的自动检查**，并且把实现回退之后，这个检查应当失败。

不要因为有了自动测试就跳过「亲眼看」。对 agent：先教它如何自己跑一次（命令、截图、录屏），再让它写回归。证据要出现在交付物里（命令+输出、录屏），而不是一句「我测过了」。

> A computer can never be held accountable. That’s your job as the human in the loop.

这条机制也适用于非代码任务：保留「亲眼看见 + 可重复的外部证据 + 人负责」，不要假装所有事都要写单元测试。

## 先观察失败，再固化

在加 skill、插件、AGENTS.md、例行任务之前：

> start with nothing. don’t download any plugins or skills. no AGENTS.md either. just prompt and observe the failure modes. codify them into skills when they repeat. even better, write lint rules or structure your codebase so certain mistakes are impossible.

（@poteto，[2026-06-12](https://x.com/poteto/status/2065261102888575028)）

可执行顺序：

1. 先亲手做一次，才知道「好」长什么样，然后把你用的工具和信号给 agent。
2. 每个阶段都要证明自己的工作，不达标就停线。「I fixed it」不够。
3. 读实际对话记录，把反复出现的失败做成工具、skill 或检查。
4. 循环只有在赢得信任之后才可自主运行。触发器（例行任务）放最后：先在有人请求时做对，再自动化，否则错误会被无人值守地重复。
   要为某类会重复的任务搭多轮「生成→判分→迭代」闭环（判断要不要搭、选形态、定停止条件）→ `agent-loop.md`。
5. 给 agent 它自己能读的反馈源（而不是只靠人转述投诉），并用稳定 ID 把多源数据对上。

技能和规则应随模型变强而变短，不要把本技能写成越来越厚的说明书。poteto 把 pstack 自称为「disappearing plugin」：它是模型尚未自然做到之前的临时补丁，会越缩越小。

## 已有一堆 skill/规则时：证明每段文字值得占上下文

适用于：手上已经有 AGENTS.md、规则、skill 或规范文档，想知道它们到底有没有用，或准备再加一条。机制：非结构化文字可能**降低**模型表现（@poteto：「most if not all of the unstructured text you have in your codebase is a liability … it can hurt model performance」），只有在消融对照里赢了的文字才配留下。

可粘贴的开头（@poteto 原句，全文见出处；pstack `/no-prose` 是其技能化）：

> Audit all unstructured agent-facing text in this repo (AGENTS.md, skills, cursor rules, architecture/spec markdown docs) and replace as much of it as possible with executable code, types, lints, and tests. Then prove empirically what text actually earns its context window.

要点（中文使用说明）：

1. 逐条分类：复述代码/类型的 → 删；能机械强制的 → 改成 lint、类型、测试后删掉原文；只剩不可编码的判断 → 候选保留，且要短。
2. 先**预先登记**淘汰规则再跑，例如：「drop the larger text set unless its median beats the smaller set by at least 2 points」。
3. 同一真实任务跑三组、每组 3 次独立重复，只改被测文字：A 全量指令/skill；B 只留领域指令；C 只留最小根指令。
4. 审转录，区分「真的被打开」和「只是躺在提示里」；只对去掉标识的产物做盲评，用自动探针测试加另一家模型当裁判（不是让同一模型自评）。
5. 按预登记规则删；反复出现的失败改成测试或 lint，不要再补一段文字。

不是代码库也能用：例如评估一个业务 skill，就拿 1–2 个真实工单，比较「全量 skill / 只留领域要点 / 不带 skill」三组的盲评分数，再决定删哪些段落。

## 把力气放在「默认就做对」上

@poteto 的倒金字塔（力气自上而下）：

1. **结构**：更好的架构、更强的类型与不变量、清晰边界。agent 爱复制已有写法并走最短路径，要把容易的事变成正确的事。
2. **静态检查**：lint、测试、CI、形式化验证。用低成本拦住错误。
3. **散文规则**：注释、AGENTS.md、skills——凡是无法强制、要靠判断的。要少用。
4. **人审**：最难扩展。把精力放在设计默认做对的环境上，而不是审每一处改动。

## 给上下文时，只给最小的高信号集合

上下文是有限的注意力预算，窗口越大，准确取回的能力往往下降。问题常常不是句子够不够漂亮，而是此刻窗口里该有什么、不该有什么。先给原始来源和当前这一步真正需要的材料，按需再取；不要把所有背景一次性倒进去，也不要为了「完整」把本技能的全部 reference 一起加载。

## 出处

- Felix Rieseberg，[How to be more ambitious](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)
- Lauren Tan（@poteto）：[文字是负债](https://x.com/poteto/status/2128593148456898836) 与 [审计提示词](https://x.com/poteto/status/2128595523787431957)（2026-12-03）、[disappearing plugin](https://x.com/poteto/status/2129623012693725272)、[信任的倒金字塔](https://x.com/poteto/status/2111133080526495985)、[Loops You Can Trust](https://x.com/poteto/status/2069824386283319343)、[Automate Anything with Grok Bot](https://x.com/poteto/status/2123159537016533493)
- pstack [`/no-prose`](https://github.com/cursor/plugins/tree/main/pstack/skills/no-prose)（2026-12-04 加入）
- Simon Willison，[Your job is to deliver code you have proven to work](https://simonwillison.net/2025/dec/18/code-proven-to-work/)（2025-12-18）
- Anthropic Applied AI，[Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)（2025-09-29）：只采「注意力预算 / 最小高信号集合」，不把系统设计搬进本篇
