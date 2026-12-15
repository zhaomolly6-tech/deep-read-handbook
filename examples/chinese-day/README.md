# 《中国的一日》28 天样例

茅盾 1936 年主编，634 篇、约 71.7 万字（含卷首与编者自编的报纸要闻），18 编。切成了 **28 天**，每天 07:00 推送。

- `book.json`：这个样例的完整配置（7 天内容 + 28 天日程），可直接当新书的模板参考
- `preview-day1.html`：第 1 天的单日预览，**下载后用浏览器直接打开**（不需要服务器）
- 完整 28 天线上版：<https://4mr3s0mgds836.doubao.link/app/app_17m0k05u2xu>
- `source/`：原书切分稿目录（**不随仓库分发**，版权与体积原因，见 `source/README.md`）

## 这一份好在哪里

不是「AI 写得好看」，而是可核验：

- 每日原文 1,952–2,255 字，与切分稿逐段 `difflib` 比对 `ratio=1.000`，零字差异
- 骨架每一条都能在当日原文或「想多读」里指到落点（早期版本在这一条上翻了三次车）
- 事实回查：张仲实整理 55 条、成书约 490 篇、整理稿 634 篇、军事一节 518 字、催租「十八元七角六分」等，每处都能回原文
- 移动端 390px：无横向溢出、正文最小 17px、0 裂图、手册自身 0 控制台报错

这七天的内容经过了 6 轮独立盲审，分数轨迹 80.2 → 90.2 → 90.1 → 92 → 92 → 94，每一轮修了什么见 [`docs/iteration-ledger.md`](../../docs/iteration-ledger.md)。

## 怎么跑

```bash
# 1. 把原书切分稿放到 examples/chinese-day/source/
# 2. 自检
python3 scripts/check_handbook.py examples/chinese-day/book.json
# 3. 构建（产物是单个 HTML）
python3 scripts/build_handbook.py examples/chinese-day/book.json -o 手册.html
```

`book.json` 里每个原文块只存「篇文件 + 段落区间」，**不存正文文本**。所以换书时你不需要把正文拄进 JSON，只需把切分稿放好、标好区间，原文永远是逐字的。
