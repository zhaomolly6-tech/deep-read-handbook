#!/usr/bin/env python3
"""发布前的机械自检：把评审能查出来的硬伤，在发布前用脚本挡掉。

用法：
  python3 check_handbook.py <book.json>

检查项（任一 FAIL 退出码非 0）：
  1. 每日原文字数在预算区间内（默认 1500–2500，可在 book.json 用 daily_min/daily_max 覆盖）
  2. 想多读总量不超过当日原文
  3. 绝对表述（最多/唯一/始终/只说/全部/所有/从未/第一）逐条列出，需人工核对
  4. 每篇原文标题序号连续且不重复（一、二、三……）
  5. 同一天内没有重复配图；不同天不共用配图
  6. 标题里的数字与正文条目数一致（如「读六条」需 6 条原文）
  7. 骨架要点数量 3–4 条；字数上限提示
  8. 输出全书数字清单，便于逐条回查出处
  9. 模块间原文不重叠：同一自然段不得被两个模块引用；导语/骨架/回顾/想一下不得连续 ≥10 字照抄当日原文
"""
import json
import re
import sys
from pathlib import Path

NUM = "一二三四五六七八九十"


def paras(root: Path, rel: str):
    text = (root / rel).read_text(encoding="utf-8")
    body = text.split("---", 2)[2] if text.startswith("---") else text
    out, started = [], False
    for line in body.split("\n"):
        s = line.strip()
        if not started:
            if s.startswith("> "):
                started = True
            continue
        if not s:
            continue
        if s == "---" or s.startswith("← 上一篇"):
            break
        out.append(s)
    return out


def day_text(root, units):
    parts = []
    for u in units:
        if "file" not in u:
            parts.append(u.get("text", ""))
            continue
        ps = paras(root, u["file"])
        skip = {int(x) for x in u.get("skip", [])}
        for a, b in u["ranges"]:
            for i in range(int(a), min(int(b), len(ps)) + 1):
                if i in skip:
                    continue
                parts.append(ps[i - 1])
    return "\n".join(parts)


def sem_text(root, units):
    """语义层与元信息：综述、编综述、单篇 YAML（字数等）。仅作二级来源。"""
    chunks = []
    for f in [root / "00-全书综述.md"]:
        if f.exists():
            chunks.append(f.read_text(encoding="utf-8"))
    dirs = set()
    for u in units:
        if "file" not in u:
            continue
        fp = root / u["file"]
        dirs.add(fp.parent)
        head = fp.read_text(encoding="utf-8").split("---")
        if len(head) >= 3:
            chunks.append(head[1])
    seen = set()
    for dr in dirs:
        for d2 in [dr, dr.parent, dr.parent.parent]:   # 单篇可能在「编/节」子目录里，往上找到编综述
            if d2 in seen:
                continue
            seen.add(d2)
            for g in d2.glob("*_综述.md"):
                chunks.append(g.read_text(encoding="utf-8"))
    return "\n".join(chunks)


def count(root, units, key="originals"):
    total = 0
    for u in units:
        if "file" not in u:
            total += len(u.get("text", ""))
            continue
        ps = paras(root, u["file"])
        skip = {int(x) for x in u.get("skip", [])}
        for a, b in u["ranges"]:
            for i in range(int(a), min(int(b), len(ps)) + 1):
                if i in skip or ps[i - 1].strip("|｜ ") == "":
                    continue
                total += len(ps[i - 1])
    return total


def main():
    book_path = Path(sys.argv[1]).resolve()
    book = json.loads(book_path.read_text(encoding="utf-8"))
    root = (book_path.parent / book.get("source_root", ".")).resolve()
    dmin = book.get("daily_min", 1500)
    dmax = book.get("daily_max", 2500)
    fails, warns = [], []
    images = {}
    num_inventory = []

    for key in sorted(book.get("days", {}), key=lambda x: int(x)):
        d = book["days"][key]
        day = d["day"]
        origs = d.get("originals", [])
        o = count(root, origs)
        m = count(root, d.get("more", []), "more")
        tag = f"第{day}天"

        if origs:
            if o < dmin:
                fails.append(f"{tag} 原文 {o} 字 < {dmin}")
            elif o > dmax:
                fails.append(f"{tag} 原文 {o} 字 > {dmax}（上限定 {dmax}，超了要拆天或删段）")
            if m > o:
                fails.append(f"{tag} 想多读 {m} 字 > 原文 {o} 字")

        # 篇数 vs 标题
        t = d.get("orig_title", "")
        mm = re.search(r"读([一二三四五六七八九十\d]+)(条|篇)", t)
        if mm:
            want = NUM.index(mm.group(1)) + 1 if mm.group(1) in NUM else int(mm.group(1))
            if want != len(origs):
                fails.append(f"{tag} 标题写「读{want}条」，实际 {len(origs)} 条原文")

        # 序号连续
        seq = []
        for u in origs:
            mt = re.match(r"^([一二三四五六七八九十])、", u.get("title", ""))
            if mt:
                seq.append(NUM.index(mt.group(1)) + 1)
        if seq and seq != list(range(1, len(seq) + 1)):
            fails.append(f"{tag} 原文序号不连续或重复：{seq}")

        # 骨架要点
        pts = d.get("skeleton", {}).get("points", [])
        if pts and not 3 <= len(pts) <= 4:
            warns.append(f"{tag} 骨架 {len(pts)} 条（建议 3–4 条）")

        # 配图
        img = d.get("image")
        if img:
            if img in images:
                fails.append(f"{tag} 配图与第{images[img]}天重复")
            images[img] = day
        elif origs:
            warns.append(f"{tag} 无配图")

        # 绝对表述
        texts = [d.get("title", ""), d.get("sub", ""), d.get("lead", ""), t,
                 " ".join(pts), " ".join(u.get("guide", "") for u in origs),
                 " ".join(u.get("title", "") for u in d.get("more", []))]
        for txt in texts:
            for w in ["最多", "唯一", "始终", "只说", "全都", "所有", "从未", "第一", "最陡", "最长"]:
                if w in txt:
                    warns.append(f"{tag} 绝对表述「{w}」→ 需回原文核对：{txt[:60]}")

        # 引号引文比对 + 骨架落点（骨架说了当日读不到的东西，是最常见的错）
        if origs:
            dtext = day_text(root, origs + d.get("more", []))
            quoted = []
            it0 = d.get("insight") or {}
            itxt = " ".join(it0.get("paras", [])) + " " + str(it0.get("take", ""))
            for txt in [d.get("lead", ""), d.get("sub", ""), t, " ".join(pts), itxt] + [u.get("guide", "") for u in origs]:
                quoted += re.findall(r"“([^”]{8,})”", txt)
            stext = sem_text(root, origs + d.get("more", []))
            own = d.get("title", "") + d.get("sub", "") + d.get("lead", "") + t
            for q in quoted:
                if "…" in q:
                    continue
                if q not in dtext:
                    if q in stext:
                        warns.append(f"{tag} 引文只在综述里（当日原文读不到）：{q[:40]}")
                    else:
                        fails.append(f"{tag} 引文对不上原文（删改/跨日/错字）：{q[:40]}")
            for n in re.findall(r"\d+(?:\.\d+)?", " ".join(pts)):
                if n in dtext or n in own:
                    continue
                if n in stext:
                    warns.append(f"{tag} 骨架数字 {n} 仅在综述/字数里有落点")
                else:
                    fails.append(f"{tag} 骨架数字 {n} 当日原文/想多读里没有落点")
            for name in re.findall(r"《([^》]{2,})》", " ".join(pts)):
                if name in dtext or name in own:
                    continue
                fails.append(f"{tag} 骨架提到的《{name}》当日读不到")

            # 模块间原文不重叠：① 同一自然段不得被两个模块引用；② 导语/骨架/回顾/想一下不得照抄当日原文（连续 ≥10 字）
            units = [(f"原文{i}", u) for i, u in enumerate(origs, 1)] + \
                    [(f"想多读{i}", u) for i, u in enumerate(d.get("more", []), 1)]
            seen_para = {}
            for utag, u in units:
                if "file" not in u:
                    continue
                ps = paras(root, u["file"])
                uskip = {int(x) for x in u.get("skip", [])}
                for a, b in u["ranges"]:
                    for i in range(int(a), min(int(b), len(ps)) + 1):
                        if i in uskip or ps[i - 1].strip("|｜ ") == "":
                            continue
                        pk = (u["file"], i)
                        if pk in seen_para and seen_para[pk] != utag:
                            fails.append(f"{tag} {utag} 与 {seen_para[pk]} 引用了同一段原文：{u['file']} 第{i}段（不同模块间原文不得重叠）")
                        else:
                            seen_para[pk] = utag
            dz = re.sub(r"\s+", "", dtext)
            rc = d.get("recall") or {}
            scan = [("导语", d.get("lead", "")),
                    ("回顾", (str(rc.get("q", "")) + str(rc.get("a", ""))) if isinstance(rc, dict) else str(rc)),
                    ("想一下", str(d.get("think", "")) + str(d.get("think_note", ""))),
                    ("解读", itxt)]
            scan += [("解读标题", str(it0.get("title", "")))]
            scan += [(f"骨架{i}", p) for i, p in enumerate(pts, 1)]
            for nm, txt in scan:
                tz = re.sub(r"\s+", "", txt or "")
                hits, i, L = [], 0, 10
                while i <= len(tz) - L:
                    if tz[i:i + L] in dz:
                        j = i + L
                        while j < len(tz) and tz[i:j + 1] in dz:
                            j += 1
                        hits.append(tz[i:j]); i = j
                    else:
                        i += 1
                if hits:
                    top = "；".join(h[:24] for h in sorted(hits, key=len, reverse=True)[:3])
                    fails.append(f"{tag} {nm}照抄当日原文 {len(hits)} 处（不同模块间原文不得重叠）：{top}")

        # 数字清单
        for txt in [d.get("lead", ""), " ".join(pts)] + [u.get("guide", "") for u in origs]:
            for n in re.findall(r"[0-9][0-9,\.]*%?|[一二三四五六七八九十百千万]+(?:篇|字|元|人|家|℃|时)", txt):
                num_inventory.append((tag, n, txt[:50]))

        print(f"{tag:>6}  原文 {o:>5}  想多读 {m:>5}  比例 {m/max(o,1):.2f}  篇 {len(origs)}")

    print("\n== 数字清单（逐条回查出处）==")
    for tag, n, ctx in num_inventory[:80]:
        print(f"  {tag}  {n:<8} {ctx}")
    if len(num_inventory) > 80:
        print(f"  ……共 {len(num_inventory)} 项")

    print("\n== 告警（需人工核对）==")
    for w in warns:
        print("  !", w)
    print("\n== 失败（必须修）==")
    for f in fails:
        print("  ✗", f)
    if fails:
        print(f"\nFAIL {len(fails)} 项")
        return 1
    print(f"\nPASS（{len(warns)} 项告警待人工核对）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
