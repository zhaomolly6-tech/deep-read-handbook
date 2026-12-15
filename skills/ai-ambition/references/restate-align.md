# 先复述再动手

只在即将执行、刚收到长段说明，或问题可能被理解错时使用。目的是在写代码、改文件、发消息之前，把「你以为的目标」摊开给用户看。

## 最常用的一句

> restate in your own words what you think my goals are and what the problem i'm trying to solve is

（@poteto；这也是 pstack `/in-your-own-words` 的核心句。）

长语音或长段倾倒之后，把它当作收尾，而不是开场白：先让人把事情倒完，再复述。

> just yap for 10 minutes over voice and then ask it to restate the problem and your goals

> use voice mode or the transcription option! it’s a good way to just brain dump a lot of information. then, at the end, tell your bot to “restate this in your own words” so you can confirm it understood you

## 先对齐过程，先不执行

当用户要把一件自己会做的事交给 AI 时，复述的对象不只是目标，还有过程。用这句，并真的停下来等确认：

> Potato, this is how I usually do this goal myself: I want you to think about how you can take this over completely from me. Before you begin, restate what you think my goal and process is in simple English so I can give you feedback and confirm it. I don't want you to start executing on this yet, let's focus on getting the process planned first.

倾倒时尽量覆盖：通常步骤；留意什么；用哪些工具；如何检查做对了；信息从哪来；反馈从哪来。缺了这些，先问，不要猜着开干。一次问一件事。

## 间接复述：先别说死你的猜想

排障、读嘈杂的聊天/工单/评论时，不要先把「我猜是因为……」说死——那会缩小模型的搜索空间。先让它用自己的话、用大白话说出底层问题：

`read this [thread/ticket/log]. restate in your own words and in plain english what you think the underlying problem is`

三个好处：把嘈杂讨论压成问题陈述；误解能在动手前被抓住；避免把可能错误的假设变成约束。


## 开一个复杂新项目：尽快到第一个能批评的实物

规划应对齐到可运行的原型或验证，而不是一份看起来很勤奋的抽象计划。Thariq（@trq212，前 Claude Code）的一手做法：

> write a detailed spec, ask the model to interview you
> make interactive html mockups that cover the core flows, design, etc (iterate until it feels good)
> give the agent that context and break down the work, build it piece by piece
> if you end up diverging too much, throw it out and start again with the new information you've learned
> one shotting from a spec (or even worse, a prompt) is still bad, and I usually regret it

@poteto 的同串回应走得更轻：不写 spec，直接追「第一个能对实物给出批评的时刻」，因为「i almost always learn more about what i want as it's being built」。

两种做法的共同机制：偏好要看到实物才说得出来，所以复述之后的第一步是做一个能批评的东西（可点的 HTML 原型、一段样片、一页样稿），而不是一次跑完整件事。用法：

- 先复述目标，再让 AI 只产出最小可批评原型，明确「先别做完」。
- 批评时说清不对在哪；词不够用时转 `elicit-vocabulary.md` 或 `golden-words.md`。
- 偏离太多时，把学到的偏好写进 spec，**丢掉重来**，不要在跑偏的版本上一层层打补丁。

## 要不要停下来等确认

- **要等**：交互式任务、目标还可能被理解错、即将做不可逆的事（发送、删除、付款、对外发布）。
- **复述后继续**：已经对齐，或用户明确授权自主；此时复述是可审计记录，不要为了形式卡住。

可逆的探索不必等人点头才动；但复述仍然要写出来，以便事后对照。

## 出处

- Lauren Tan（@poteto）：[复述目标](https://x.com/poteto/status/2104744961904394699)、[语音倾倒后复述](https://x.com/poteto/status/2116576229319233596)、[Automate Anything with Grok Bot](https://x.com/poteto/status/2123159537016533493)、[pstack 指南 Pt. 2](https://x.com/poteto/status/2097732320606507506)
- Thariq（@trq212）[复杂新项目的做法](https://x.com/trq212/status/2132202069406994826)（2026-12-13）；@poteto [同串回应](https://x.com/poteto/status/2132243920314872156)
- pstack [`/in-your-own-words`](https://github.com/cursor/plugins/tree/main/pstack/skills/in-your-own-words)
