#!/usr/bin/env python3
"""听书音频流水线：book.json → 每日「模块」朗读文本 → MP3 清单 → 写回 book.json。

用法：
  python3 make_audio.py texts book.json 1                 # 打印第 1 天各模块的朗读文本（JSON，交给 TTS）
  python3 make_audio.py pack  book.json 1 --wav-dir DIR   # DIR/<id>.wav → assets/audio/day01/<id>.mp3，量时长，写 days[1].audio
  python3 make_audio.py urls  book.json 1 urls.json       # 把 {id: url, "all": 整日url} 写进 days[1].audio
  python3 make_audio.py join  book.json 1                 # 各模块 mp3 → assets/audio/day01/all.mp3（整日单文件，自动连播用）
  python3 make_audio.py norm "…634 篇…"                    # 查看数字归一化结果

「模块」与网页里的模块一一对应：今日一句话 / 骨架 / 原文 1..N / 想多读 / 自测 / 想一下。
页面优先播放整日单文件（模块间无缝自动连播，不受移动端自动播放策略影响）；上一段、下一段按模块跳；
±15 秒直接在同一文件内 seek，跨模块自然接续。没有整日 url 时退回逐模块播放。
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_handbook import load_source  # noqa: E402

CN_D = "零一二三四五六七八九"


def _zh_int(n: int) -> str:
    if n == 0:
        return "零"
    parts, big = [], [(10000, "万"), (1000, "千"), (100, "百"), (10, "十"), (1, "")]
    if n >= 10000:
        return _zh_int(n // 10000) + "万" + ("" if n % 10000 == 0 else _zh_int(n % 10000))
    for unit, name in big[1:]:
        if n >= unit:
            d = n // unit
            n %= unit
            if name == "十" and d == 1 and not parts:
                parts.append("十")
            else:
                parts.append(CN_D[d] + name)
    if n:
        parts.append(CN_D[n])
    return "".join(parts)


def zh_num(s: str) -> str:
    s = s.strip()
    if "." in s:
        a, b = s.split(".", 1)
        return _zh_int(int(a)) + "点" + "".join(CN_D[int(c)] for c in b)
    return _zh_int(int(s))


def normalize(text: str) -> str:
    """把阿拉伯数字改写成读出来的样子：34.9% → 百分之三十四点九；1936 年 → 一九三六年。"""
    text = re.sub(r"(\d+)\s*[–—\-~～]\s*(\d+(?:\.\d+)?)\s*%",
                  lambda m: "百分之" + zh_num(m.group(1)) + "到" + zh_num(m.group(2)), text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%", lambda m: "百分之" + zh_num(m.group(1)), text)
    text = re.sub(r"(?<!\d)((?:19|20)\d{2})\s*年",
                  lambda m: "".join(CN_D[int(c)] for c in m.group(1)) + "年", text)
    text = re.sub(r"(\d{1,2})\s*月\s*(\d{1,2})\s*日",
                  lambda m: zh_num(m.group(1)) + "月" + zh_num(m.group(2)) + "日", text)
    text = re.sub(r"\d+(?:\.\d+)?", lambda m: zh_num(m.group(0)), text)
    # 中文之间的空格去掉（「第 一 天」→「第一天」），数字转换后留下的空格一并清理
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)
    return text


def plain(s: str) -> str:
    return re.sub(r"\*\*", "", s or "")


def join_blocks(*parts: str) -> str:
    out = ""
    for p in parts:
        p = plain(p).strip()
        if not p:
            continue
        if out and out[-1] not in "。！？…”、」』）":
            out += "。"
        out += p
    return out


def src_text(root: Path, item: dict) -> str:
    paras = load_source(root, item["file"])
    skip = {int(x) for x in item.get("skip", [])}
    out = []
    for a, b in item["ranges"]:
        a, b = int(a), int(b)
        for k in range(a, min(b, len(paras)) + 1):
            p = paras[k - 1]
            if k in skip or p.strip("|｜ ") == "":
                continue
            out.append(p)
    return " ".join(out)


def day_modules(book: dict, book_dir: Path, day: int):
    """返回该天要朗读的模块列表 [{id, kind, title, text}]，顺序与页面一致。"""
    d = book["days"][str(day)]
    root = (book_dir / book.get("source_root", ".")).resolve()
    mods = []

    lead = join_blocks(f"第 {day} 天，{plain(d['title'])}", d.get("lead", ""))
    mods.append({"id": "lead", "kind": "lead", "title": "今日一句话", "text": lead})

    r = d.get("recall")
    if r:
        mods.append({"id": "recall", "kind": "recall", "title": "昨日一问",
                     "text": join_blocks("昨日一问：" + plain(r["q"]), "答案：" + plain(r["a"]))})

    sk = d.get("skeleton")
    if sk:
        pts = " ".join(plain(p) for p in sk.get("points", []))
        mods.append({"id": "skel", "kind": "skel", "title": "骨架 · " + plain(sk["title"]),
                     "text": join_blocks(plain(sk["title"]), pts)})

    for i, o in enumerate(d.get("originals", []), 1):
        mods.append({"id": f"orig{i}", "kind": "orig", "title": f"原文 {i} · {plain(o['title'])}",
                     "text": join_blocks(plain(o["title"]), plain(o["guide"]), src_text(root, o))})

    for i, m in enumerate(d.get("more", []), 1):
        title = plain(m["title"]).replace("想多读：", "").strip()
        if "file" in m:
            body = src_text(root, m)
        else:
            t = m.get("text", "")
            body = " ".join(t) if isinstance(t, list) else str(t)
        mods.append({"id": f"more{i}", "kind": "more", "title": "想多读 · " + title,
                     "text": join_blocks(title, body)})

    if d.get("quiz"):
        parts = []
        for i, q in enumerate(d["quiz"], 1):
            parts.append(f"{i}、{plain(q['q'])} 答案：{plain(q['a'])}")
        mods.append({"id": "quiz", "kind": "quiz", "title": "自测", "text": " ".join(parts)})

    if d.get("think"):
        mods.append({"id": "think", "kind": "think", "title": "想一下",
                     "text": join_blocks(d["think"], d.get("think_note", ""))})

    for m in mods:
        m["text"] = normalize(m["text"])
    return mods


def cmd_texts(a):
    book = json.loads(Path(a.book).read_text(encoding="utf-8"))
    mods = day_modules(book, Path(a.book).resolve().parent, a.day)
    print(json.dumps(mods, ensure_ascii=False, indent=1))


def cmd_norm(a):
    print(normalize(a.text))


def cmd_pack(a):
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    mods = day_modules(book, bp.parent, a.day)
    wav_dir = Path(a.wav_dir).resolve()
    out_dir = Path(a.out_dir).resolve() if a.out_dir else bp.parent / "assets" / "audio" / f"day{a.day:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    prev = (book["days"][str(a.day)].get("audio") or {})
    prev_urls = {m["id"]: m.get("url") for m in prev.get("modules", [])}
    out = []
    for m in mods:
        wav = wav_dir / f"{m['id']}.wav"
        if not wav.exists():
            raise SystemExit(f"缺音频：{wav}")
        mp3 = out_dir / f"{m['id']}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", "24000",
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-b:a", "48k", str(mp3)], check=True)
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", str(mp3)]).decode().strip())
        out.append({"id": m["id"], "kind": m["kind"], "title": m["title"], "dur": round(dur, 2),
                    "file": f"assets/audio/day{a.day:02d}/{m['id']}.mp3", "url": prev_urls.get(m["id"], "")})
    book["days"][str(a.day)]["audio"] = {"voice": a.voice, "modules": out}
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(m["dur"] for m in out)
    for m in out:
        print(f"{m['dur']:7.1f}s  {m['id']:7s}  {m['title']}")
    print(f"合计 {total/60:.1f} 分钟 → {out_dir}")


def cmd_join(a):
    """把某天各模块 mp3 按顺序拼成一个整日文件（同编码直接 -c copy），写 days[N].audio.{file,url,dur}。"""
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    day = a.day
    audio = book["days"][str(day)]["audio"]
    src_dir = Path(a.src_dir).resolve() if a.src_dir else bp.parent / "assets" / "audio" / f"day{day:02d}"
    lst = src_dir / "concat.txt"
    lst.write_text("".join(f"file '{(src_dir / (m['id'] + '.mp3')).resolve()}'\n" for m in audio["modules"]), encoding="utf-8")
    out = src_dir / "all.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", str(out)]).decode().strip())
    audio["file"] = f"assets/audio/day{day:02d}/all.mp3"
    audio["dur"] = round(dur, 2)
    audio["url"] = audio.get("url", "") if a.keep_url else ""
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{out}  {dur:.1f}s  {out.stat().st_size/1024:.0f} KB  → 上传后用 urls 写 audio.url")


def cmd_urls(a):
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    urls = json.loads(Path(a.urls).read_text(encoding="utf-8"))
    audio = book["days"][str(a.day)]["audio"]
    n = 0
    for m in audio["modules"]:
        if m["id"] in urls:
            m["url"] = urls[m["id"]]; n += 1
    if urls.get("all") or urls.get("__all__"):
        audio["url"] = urls.get("all") or urls.get("__all__"); n += 1
    missing = [m["id"] for m in audio["modules"] if not m.get("url")]
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已写入 URL：", n, "缺失模块：", missing or "无", "整日 url：", "有" if audio.get("url") else "无")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("texts"); t.add_argument("book"); t.add_argument("day", type=int); t.set_defaults(fn=cmd_texts)
    p = sub.add_parser("pack"); p.add_argument("book"); p.add_argument("day", type=int)
    p.add_argument("--wav-dir", required=True); p.add_argument("--out-dir"); p.add_argument("--voice", default="B-电台夜谈女声")
    p.set_defaults(fn=cmd_pack)
    u = sub.add_parser("urls"); u.add_argument("book"); u.add_argument("day", type=int); u.add_argument("urls"); u.set_defaults(fn=cmd_urls)
    j = sub.add_parser("join"); j.add_argument("book"); j.add_argument("day", type=int)
    j.add_argument("--src-dir"); j.add_argument("--keep-url", action="store_true", help="保留已有整日 url（默认清空，等待重新上传）")
    j.set_defaults(fn=cmd_join)
    n = sub.add_parser("norm"); n.add_argument("text"); n.set_defaults(fn=cmd_norm)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
