# 变深，不摊大

只在已经有一项任务或提示词，用户想要「更好、更专业、更扎实」时使用。本篇的目标是提高方法、材料和验收的深度，而不是把范围做大、把清单写长、或多加几个角色。

若其实是目标太窄、把交付物当成了目标，改走 `ambition-altitude.md`，不要两篇一起加载。任务被锁在单一专业视角、用户想「扮演 XX / 换一种语气」或明确要跨领域方法时，也用本篇，看末尾「拓宽视角」一节。

## 先做这四问，再重写提示词

下面是目前能核对到的首次公开发表措辞，出自 Felix Rieseberg（2026-10-13）。pstack `/sharpen` 将其技能化，并补了最后一段（实验与偏好的分界）。不要把四问写成 @poteto 的原创。

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

`/sharpen` 的增量，重写时应保留：

> Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.

执行顺序：先按四问回答（短而具体），再交出重写后的提示词。不要跳过四问直接「写得更完整」——那很容易摊成更长的清单。

## 用专家的工具，不要只用专家的词汇

> When prompted to act like a professional, models often switch vocabulary without actually switching methods. … When Claude reaches for markdown tables, insist on the use of databases and statistical models. You don't necessarily have to know what the experts use, Claude usually does.

如果模型在用行话，但方法仍停在表层（表、摘要、二手综述），把提示词改回要求一手材料与领域工具。

## 用一手数据对抗假设，并要求新知识

先检验已有信念：

> Give the model access to the raw information and data and ask it to adversarially check assumptions. "We believe churn is an onboarding problem. Try to reproduce that from the raw data."

已经深入数据之后，再要求它生产尚未被写出的东西，而不是再综述一遍已知结论：

> "Build a simulation of our customers that reproduces the last year from our logs. Then find the earliest signal of churn we don't know about yet, and show it predicts on data it has not seen."

第 4 问里的「除你我之外，什么能证明结果是对的」，验收细节见 `verify-and-encode.md`。这里只坚持：不要用模型自评来结束一次加深。

## 拓宽视角：换领域找方法，不加角色

适用于任务被锁在单一专业视角、用户正在「扮演专家 / 换一种语气」，或明确需要跨领域方法时。广度最容易变成「再加十个角色」的摊大；若其实只是方法太浅，先用上面的四问。

### 先把名词换成动词

出自 *The Art of Innovation*（Tom Kelley & Jonathan Littman），Felix 用来发现该引入哪些领域：

> Try to replace the nouns with verbs: … A quarterly review isn't "a deck". It's "getting busy people to believe a story about cause and effect, and to decide under uncertainty, in 30 minutes".

先动词化当前任务，再问：完成这个动作，还缺哪一类工作。不要先点一份角色名单。

### 做专家的工作，不要演专家

> It is easy to accidentally engage in role play, which will make your transcript weirder without improving the actual outcome. Use this method to find fields and techniques. Don't ask the model to write like a short seller, ask it to do what a short seller does to research their position.

反模式：`acting as a lawyer, write in a more professional tone`。正例：让它做律师做尽职调查时会做的事（查什么材料、用什么标准、出具什么可检验的结论）。

引入相邻领域是为了找到方法（分析、红队、编辑、实证），不是为了换形容词。跨领域往往要真的用上那些领域的工具和数据；否则只是角色扮演。

## 出处

- Felix Rieseberg，[How to be more ambitious](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)（2026-10-13）：四问首发
- pstack [`/sharpen`](https://github.com/cursor/plugins/tree/main/pstack/skills/sharpen)：技能化，并补充实验/偏好分界（2026-10-20 起与四问对齐）
- 「拓宽视角」一节由原「拓宽视角」单篇并入（2026-12-08），出处同上 Felix 文；Tom Kelley & Jonathan Littman，*The Art of Innovation*（名词换动词）
