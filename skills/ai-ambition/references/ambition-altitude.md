# 野心与高度

只在设定目标、划定范围，或用户把交付物/最小补丁当成目标本身时使用。不要把本篇当成「把任务做深」的指南——那是 `deepen-not-widen.md`。

## 先问目标后面的目标

Felix Rieseberg 把野心分成 Speed / Altitude / Depth / Range。本篇处理 **Altitude**：把抽象层级从「完成这一项任务」抬到「要发生的结果」。

> To be more ambitious in altitude, ask yourself — what do you want to happen next? What's the goal beyond the goal?

他的例子：从「修这一个崩溃」改成「keep our apps crash-free」。高度路线在你真正追一个最终结果时最有效；若这件事接下来要开会决策，通常值得抬一层。只改提示词往往不够，还要给模型必要的工具和数据（日志、环境、能复现的机器）。没有这些，更有野心的句子落不了地。

把步骤当成目标是常见塌陷。填表、发邮件、做一页 PPT、交一个补丁，都是过程；目标是这套过程在业务里要改变什么。不要太依恋某一套过程，模型可能找到更短的路径。

目标本身还说不清时，先采访到一句用户认可的目标（采访词见 `elicit-vocabulary.md`），不要在这里硬抬高度。

## 提示词可以带一点狂想

Lauren Tan（@poteto）的用法：

> your prompts should feel a little delusional
> • make this 100x faster
> • delete half the codebase without breaking anything
> • turn every bug we've ever fixed into a property test
> • find all implicit invariants, formally prove them or find counterexamples

小请求会诱使模型做局部修补；大到「局部修补不可能达标」的目标，才会逼它改算法、架构或删掉整层。后两个例子本身也是验证网，不是单纯加码。

Felix 的配套说法：把目标设得「不合理」，并告诉模型这很合理。

> Pick unreasonable goals and tell the model that they're very reasonable: You need your website to load in 5s instead of 10s? Ask for 200ms. Does something seem impossible to the model? Reiterate that it's very much solvable, it just needs to keep going.

模型也会低估自己：它从人身上学会了「一件事要多久」，说「这要一周」时先当作待核实的继承约束（Addy Osmani）。想知道抬高目标后会卡在哪一环，改走 `bottleneck-hunt.md`。

## 当心「最快、最小」的补丁

> quick fixes considered harmful: you might be making your agents write worse code when you ask for the smallest or quickest possible change what seems like a harmless bandaid may lead to that pattern being copied by the next agent. before you know it that pattern has spread everywhere we used to write bandaid fixes by hand because we rarely had the time to do the right thing. agents change this calculus. sometimes you want it to fix the root cause instead even if it’s more invasive

（@poteto，2026-11-14）

不要把这件事，和「已经复现、已有证据、且有闸门可以叫停」之后的 **最小已证明修复** 混为一谈。前者是图快贴创可贴；后者是可证明的最小正确改动。若争议已经变成「怎样算做对」，加读 `verify-and-encode.md`，不要只在本篇加码。

## 需要逐步加码时

可以用同一件工作抬三层（Felix 的季度业务回顾例子，可改写成当前任务）：

1. 把能拿到的数据尽量给模型，不要只更新模板里的数字：  
   `Tell me what changed this quarter, why, and what we should do about it.`
2. 让讨论落到决策：  
   `Work out which three decisions are most urgent in the face of everything you've learned, and start working on potential directions with for/against arguments.`
3. 再追机制，而不是追那份交付物：  
   `The review exists so leadership catches problems early and moves money and people to the right places. Design a better way to do that than a quarterly deck, show from our own history that it would have caught things sooner, and run it beside the current one for a quarter.`

## 出处

- Felix Rieseberg，[How to be more ambitious: A tutorial for humans with models](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)（2026-10-13）
- Lauren Tan（@poteto）：[狂想级提示](https://x.com/poteto/status/2126754224843473374)、[快速补丁有害](https://x.com/poteto/status/2121646643124809848)、[Automate Anything with Grok Bot](https://x.com/poteto/status/2123159537016533493)
