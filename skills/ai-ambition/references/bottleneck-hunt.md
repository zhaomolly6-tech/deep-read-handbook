# 找下一个瓶颈

只在这些时候使用：不知道现在卡在哪；问「下一步该推哪个」「为什么没进展」；一轮做完想知道下一轮改什么；怀疑在不卡的地方继续优化。
本篇只做**诊断**：定位瓶颈在哪一环、给出证据、把解法交给对应的已有 reference。不要在这里重复那些篇目的做法。

## 0. 先看瓶颈台账

台账不放在技能目录里，固定路径规则：`${AI_AMBITION_DATA:-~/ai-ambition-data}/bottleneck-log.md`（设了环境变量 `AI_AMBITION_DATA` 就用它，否则用家目录下的 `ai-ambition-data/`）。所有调用本技能的 Agent 都用这一路径，不要另起位置。

- 文件不存在：自动创建目录和文件，写入下面的表头，再继续。
- 文件存在：先读，看上一次记下的瓶颈和「下次复查」日期。
- 运行环境没有文件系统：把台账条目附在回复末尾，请用户代存，不要假装已写入。

表头模板：

```markdown
# 瓶颈台账（ai-ambition）

> 只记诊断结论与复查结果。六环：① 野心/目标 ② 目标表达 ③ 理解对齐 ④ 上下文/材料 ⑤ 验证/决策 ⑥ 固化/沉淀；⓪ 外部真约束。

| 日期 | 项目/任务 | 当前瓶颈（六环之一） | 证据 | 解法与路由 | 下次复查 | 复查结果 |
|---|---|---|---|---|---|---|
```

已经解决的，标「已解」并找下一个；没解决的，先确认它是不是还在卡。

## 1. 定位：现在在阶梯的哪一级

问一句：“If this were 2x, 5x, 10x or 100x cheaper to make, what would I do?”

| 倍数 | 实际在做什么 | 必须变的是什么 | 瓶颈挪到哪里 |
|---|---|---|---|
| 2x | 同一件事，更快 | 工具 | 打字 → 评审 |
| 5x | 并行的流，不等交接 | 流程 | 评审 → 协调 |
| 10x | 做不同的事 | 验证 | 协调 → 检查 |
| 100x | 问不同的问题 | 决策 | 检查 → 判断与品味 |

判断口诀：“You can't get to 5x if you just double down on the 2x approach.” 如果现在的做法只是把原来的流程做得更快，多半还在 2x。“Start with the hardest version you can check.”

## 2. 逼出挡路的东西：除以 30

“Take the estimate and divide by 30 … Don't commit to this estimate, instead ask yourself ‘what would it take to make this happen by (date)?’”
不是承诺日期，是一个实验：列出「要在那个日期前做到，什么必须成立」。

## 3. 分三堆

| 那一堆 | 听起来像 | 怎么办 |
|---|---|---|
| 真约束 | 合规要审、数据拿不到、要别的团队确认 | 真正的计划；今天就并行启动，列出找谁 |
| 继承来的约束 | 「一向先……」「这是一个 sprint 的活」「agent 说要一周」 | 逐条质疑，很多会消失 |
| 缺的检查 | 「没法知道它成不成」「没人审得完」 | 先把检查建出来 |

也可以直接贴这段（Addy Osmani 原文）：

> Here's our roadmap for next quarter: [roadmap]. Here's our prioritized backlog: [backlog].
>
> Assume it's now 10x cheaper to build things, but we have the same review capacity, the same amount of user attention and the same decision-making process. Taking that seriously, how would you rewrite the roadmap? What could we try that isn't on it? Divide each estimate by 30. What would have to be true to hit that, sorted into real constraints, inherited constraints and verification gaps? Which decisions are we debating that we should test instead, and what's the cheapest test, with success criteria and kill dates? What would we need to ship safely at this pace? What should we stop doing? Don't water the answer down to fit our current pace.

## 4. 落到六环，选**一个**当前瓶颈

按这个顺序检查，第一个「有证据卡住」的就是当前瓶颈；不要一次列五个。

| 环 | 卡住的信号 | 去哪解 |
|---|---|---|
| ① 野心/目标 | 只在原计划上打折；把方案、PPT 当结果 | `ambition-altitude.md` |
| ② 目标表达 | 只有感觉词；说不出「好」的规格 | 领域感觉 → `golden-words.md`；自述词穷 → `elicit-vocabulary.md` |
| ③ 理解对齐 | 做出来的不是想要的 | `restate-align.md` |
| ④ 上下文/材料 | 缺原始数据、工具、环境 | `deepen-not-widen.md` |
| ⑤ 验证/决策 | 产出多但不敢用；返工变多；证据出来了不拍板 | `verify-and-encode.md` |
| ⑥ 固化/沉淀 | 同样做法每次重来；同一失败反复出现 | `verify-and-encode.md`；任务会重复发生且能外部判分、适合搭闭环 → `agent-loop.md` |
| ⓪ 外部真约束 | 合规、数据、跨团队、人的时间 | 列「今天并行启动 + 找谁确认」；不硬塞进提示词技巧 |

## 5. 给解法：固定输出格式

回答只给这四行，短：
1. **当前瓶颈**：哪一环 + 一句证据（来自用户材料或项目记录，不编）。
2. **为什么是它，不是别的**：一句，说明为什么相邻那一环不卡了。
3. **解决思路**：路由到的那篇里的一个具体动作（本篇不展开）。
4. **下一处瓶颈的预告**：这一环解开后，按阶梯会冒出来的下一处。

## 6. 连续找：记台账、定复查

把第 5 步的结论追加到台账（路径见第 0 步）；同一项目已有未解条目时，更新那一行的「复查结果」再追加新行，不要重复建。失败时先分清三种原因：“Maybe the goal was vague, the checks were missing or the model can't do it yet.” 能修的修；修不了的记「待模型/待外部条件」，下次重跑时换更好的输入和检查（“many things that are impossible are simply underspecified”）。
加码前看信号：回滚/返工率、从证据到决定的时间。“Only add zeros as fast as your checks can keep up.”

## 出处

- Addy Osmani，[Your Ambition is your Agent's Bottleneck.](https://x.com/addyosmani/article/2128026328871952420)（2026-12-02）：阶梯、除以 30、三堆、每一个零都得挣、impossible 清单、推进计划提示词（原文图片）
- 与 Felix Rieseberg《How to be more ambitious》（2026-10-13）互补：Addy 自注 2x≈Felix 的 Speed、100x≈Felix 的 Range
