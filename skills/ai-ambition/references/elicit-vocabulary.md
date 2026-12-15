# 采访与词汇

只在用户说不清想要什么、缺少专业词，或要把自己的流程/判断标准教给 AI 时使用。你要做的是把词和隐性规则问出来，而不是立刻开工，也不是把提示词写得更长。

## 先承认词穷，再找对的词

> you can only prompt what you can imagine

一句可直接用的开口：

> i lack the vocabulary to describe what i want

然后教词，并用复述确认是否理解（需要对齐时加读 `restate-align.md`）。知道对的词，会改变用户接下来能要求的东西——这就是「语言是界面」在本篇里需要用到的全部，不要展开成作文课。

若已有任务、需要的是更深的做法而不是更准的词，改走 `deepen-not-widen.md`。用户没说词穷、只是目标落在专业领域而需求停留在感觉层面时，改走 `golden-words.md`。

## 目标还不清楚时，先采访到一句目标

> Hi, I'd like you to be responsible for a goal, but I'm not sure how to best describe it. Can you ask me some questions and interview me until we have a goal that I'm happy with?

## 把流程教给 AI：一次一个问题

> help me figure out what I haven't told you about this process yet. Ask me questions about how I make decisions, where I get my information, how I check the work, and when you should ask me for help. Ask one question at a time, then walk me through a few examples so I can give you feedback before we automate this.

用真实例子（含失败）挖隐性规则。专家往往说不清自己的习惯性判断，例如两套系统时间不一致时信哪一个，或「完成」到底是邮件已发出，还是对方已经确认。不必事先枚举所有情况。

低成本的中间产物也可以用来对齐（故事板、草图、小样本），不要一上来就做全量交付。

## 需要系统性地补词汇时（pstack `/reframe`）

适用于：用户知道自己想要什么，但说不出来。从用户自己的文件、代码和描述出发，不要先做摘要。若描述可能对应不止一个问题，先列出 2–3 个可能问题及分界信号，再教最可能那个的词。然后：

1. 给出 8–12 个术语，按「会多大程度上改变将要做出来的东西」排序。每个词附：一句人话定义、它对应描述里的哪一部分、一个你已打开核对过的真实项目/论文/系统及链接、以及它让用户能向 agent 要求什么。无法核对的引用删掉。
2. 选 2–3 个解决过同类问题形状的相邻领域，说明可迁移处、类比破裂处、可带回的词。
3. 指出用户没提到但应该关心的事。
4. 用新词重写用户的描述。

## 仅当要把「我的工作方式」沉淀成规则时

这是 pstack `/automate-me` 的路径，不是每次词穷都要走：

- 先在已有聊天/工作记录里找反复出现的偏好，不要从一张空白问卷开始。
- 用结构化选择题问用户：一次一两题，4–6 个选项，不要一次倒 20 问。
- 只把多次出现的模式写成可执行规则，不写空话。

若下一步是验收或设置例行任务，加读 `verify-and-encode.md`。

## 出处

- Lauren Tan（@poteto）：[you can only prompt what you can imagine](https://x.com/poteto/status/2125029185379008573)、[i lack the vocabulary…](https://x.com/poteto/status/2119313621188849806)、[Automate Anything with Grok Bot](https://x.com/poteto/status/2123159537016533493)
- pstack [`/reframe`](https://github.com/cursor/plugins/tree/main/pstack/skills/reframe)、[`/automate-me`](https://github.com/cursor/plugins/tree/main/pstack/skills/automate-me)
