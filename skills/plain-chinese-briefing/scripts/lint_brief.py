#!/usr/bin/env python3
"""中文压缩表达的机械自检：篇幅预算、句长、禁用词。

用法：
  python3 lint_brief.py <文件.json|.txt>... [--budget key=max ...] [--max-sentence 40] [--max-sentence-on]

  扫描文件里所有字符串（JSON 会递归；txt 整篇当作一个字符串）：
  1. 篇幅：键名命中预算的字符串超过上限 → FAIL（默认预算见 DEFAULT_BUDGET，--budget 可覆盖或新增）
  2. 句长：一句超过 --max-sentence 字 → FAIL（默认只告警；加 --max-sentence-on 才算 FAIL）
  3. 禁用词：命中 BANNED → FAIL
  任一 FAIL 退出码非 0。禁用词表按项目在顶部增删。
"""
import json
import re
import sys
from pathlib import Path

# 常见「需要读者二次翻译」的词；按项目增删
BANNED = ["重演", "底噪", "自供", "末端", "最硬", "拿走方式", "一条线", "一台机器", "三张手", "程序单", "底片",
          "摊派", "钟点", "两套时钟", "执行末梢", "下行链", "空转"]

# 键名 → 字数上限（匹配时忽略复数 s，如 points → point）
DEFAULT_BUDGET = {"title": 24, "sub": 70, "lead": 120, "think": 110, "guide": 60, "point": 70, "a": 180,
                  "para": 210, "take": 110}

SKIP_KEYS = {"id", "file", "image", "url", "key", "name", "voice", "unit", "kicker", "tags", "day", "caption",
             "image_alt", "label", "short", "source_root", "footer", "title_"}


def plain(s: str) -> str:
    return re.sub(r"\*\*|`", "", s).strip()


SKIP_DICTS = {"audio", "voice"}   # 整个子树不扫


def walk(obj, path, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in SKIP_DICTS:
                continue
            walk(v, path + [str(k)], out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk(v, path + ["-"], out)
    elif isinstance(obj, str):
        keys = [p for p in path if p != "-"]
        key = keys[-1] if keys else ""
        if key in SKIP_KEYS or len(key) < 2:
            return
        out.append(("/".join(path), key, obj))


def sentences(text: str):
    for s in re.split(r"[。！？；\n]", plain(text)):
        s = s.strip(" ，,、：:“”\"'")
        if s:
            yield s


def main():
    args = sys.argv[1:]
    budget = dict(DEFAULT_BUDGET)
    max_sentence, sentence_fail, files = 40, False, []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--budget":
            k, v = args[i + 1].split("=")
            budget[k.rstrip("s")] = int(v)
            i += 2
        elif a == "--max-sentence":
            max_sentence = int(args[i + 1]); i += 2
        elif a == "--max-sentence-on":
            sentence_fail = True; i += 1
        else:
            files.append(a); i += 1
    if not files:
        print(__doc__); return 2

    fails, warns, count = [], [], 0
    for f in files:
        p = Path(f)
        if p.suffix == ".json":
            items = []
            walk(json.loads(p.read_text(encoding="utf-8")), [p.name], items)
        else:
            items = [(p.name, "text", p.read_text(encoding="utf-8"))]
        for path, key, text in items:
            count += 1
            t = plain(text)
            if not t:
                continue
            n = len(t)
            limit = budget.get(key) or budget.get(key.rstrip("s"))
            if limit and n > limit:
                fails.append(f"[篇幅] {path} {n} 字 > {limit}：{t[:40]}…")
            for s in sentences(t):
                if len(s) > max_sentence:
                    msg = f"[句长] {path} {len(s)} 字：{s[:40]}…"
                    (fails if sentence_fail else warns).append(msg)
            for w in BANNED:
                if w in t:
                    fails.append(f"[禁用词「{w}」] {path}：{t[:50]}")
    print(f"扫描 {len(files)} 个文件，{count} 段文本；预算 {budget}；句长上限 {max_sentence}")
    for w in warns:
        print("  !", w)
    for f in fails:
        print("  ✗", f)
    if fails:
        print(f"\nFAIL {len(fails)} 项"); return 1
    print(f"\nPASS（{len(warns)} 项告警）"); return 0


if __name__ == "__main__":
    sys.exit(main())
