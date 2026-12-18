#!/usr/bin/env python3
"""听书音频流水线：book.json → 每日「模块」朗读文本 → MP3 清单 → 写回 book.json。

用法：
  python3 make_audio.py plan  book.json 1 -o plan.json      # 拆片段：默认全部文生（原文 gen 音色 / 非原文 host 音色）
  python3 make_audio.py todo  plan.json --cache audio_cache --out prompts.json   # 列出未缓存片段与完整 prompt
  python3 make_audio.py seed  plan.json --clip-dir DIR --cache audio_cache        # 旧 wav 按已内容哈希灌入缓存
  python3 make_audio.py fetch urls.json --cache audio_cache  # {hash/id: url} 并行下载 wav
  （文生片段由 Agent 并行调 audio_to_audio_plus；连续两次审核失败 → downgrade 或 plan 里改 engine=tts）
  python3 make_audio.py assemble plan.json --book book.json --cache audio_cache --clip-dir DIR
  python3 make_audio.py upload --book book.json 1
  python3 make_audio.py join  book.json 1                 # 各模块 mp3 → assets/audio/day01/all.mp3
  python3 make_audio.py norm "…634 篇…"
"""
import argparse, hashlib, html, json, os, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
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
    text = html.unescape(text)
    text = re.sub(r"\[\d+\]", "", text)   # 脚注序号 [1] 不读出来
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
        tail = out.rstrip("”’」』）")   # 结尾是引号/括号时，看引号里面的最后一个字是不是句末标点
        if out and tail and tail[-1] not in "。！？…":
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
                     "text": join_blocks("昨日一问：" + plain(r["q"]), "我的回答：" + plain(r["a"]))})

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

    ins = d.get("insight")
    if ins:
        mods.append({"id": "insight", "kind": "insight", "title": "总结与解读 · " + plain(ins.get("title", "")),
                     "text": join_blocks("总结与解读：" + plain(ins.get("title", "")), " ".join(plain(p) for p in ins.get("paras", [])),
                                         ("一句带走：" + plain(ins["take"])) if ins.get("take") else "")})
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


GAP_CLIP = 0.45      # 同一模块内，段与段之间的停顿（秒）
GAP_MODULE = 1.5     # 模块之间的停顿（秒）
MAX_GEN_CHARS = 420  # 文生音频单次上限；超出的自然段在一句完整的话结束后切分
MIN_GEN_CHARS = 60   # 短于这个数的自然段（多为对话行）与相邻段合并成一个片段，减少调用、朗读更连贯
TTS_VOICE = {"voice": "zh-CN-XiaoxiaoNeural", "rate": "-8%", "pitch": "-4Hz"}   # 晓晓 · 夜谈慢速


def src_paras(root: Path, item: dict):
    """返回 item 引用到的原书自然段列表（顺序、逐字）。"""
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
    return out


def split_sentences(text: str, max_chars: int = MAX_GEN_CHARS):
    """按句切分；一句完整的话结束后才断开。单句超长时才硬切。"""
    # re.M：以「……」结尾、没有句号的段（如「唉！明天……」）在换行处也要算一句，否则会被丢掉
    sents = re.findall(r"[^。！？；!?;]*[。！？；!?;][”’」』）)]*|.+$", text, re.M)
    sents = [s for s in sents if s.strip()]
    out, cur = [], ""
    for s in sents:
        if cur and len(cur) + len(s) > max_chars:
            out.append(cur)
            cur = ""
        cur += s
        while len(cur) > max_chars:          # 单句就超长：硬切
            out.append(cur[:max_chars])
            cur = cur[max_chars:]
    if cur:
        out.append(cur)
    return out


def voice_ref(book: dict, role: str) -> str:
    """某类文本（orig 原文 / host 非原文）的参考音色标识：优先 ref_url，其次 ref_file。"""
    vc = book.get("voice") if isinstance(book.get("voice"), dict) else {}
    v = vc.get(role) if isinstance(vc.get(role), dict) else {}
    if role == "host" and not v:
        v = vc.get("gen") if isinstance(vc.get("gen"), dict) else {}
    return v.get("ref_url") or v.get("ref_file") or ""


def clip_hash(ref: str, text: str) -> str:
    """内容寻址：同一参考音色 + 同一段文本 → 同一片段，永不重复生成（缓存跨天、跨重建复用）。"""
    return hashlib.sha1(f"{ref}\n{text}".encode("utf-8")).hexdigest()[:12]


def day_clips(book: dict, book_dir: Path, day: int, legacy_gen: bool = False, legacy_tts: bool = False):
    """把一天拆成「模块 → 片段」：默认全部走文生音频精录（原文用 gen 音色，非原文用 host 音色）。
    legacy_gen=True 保留旧的原书自然段拆法（一段一片、不合并短段），用于复用已生成的旧片段；
    legacy_tts=True 把非原文退回固定音色 TTS（旧流程/应急）。"""
    d = book["days"][str(day)]
    root = (book_dir / book.get("source_root", ".")).resolve()
    mods = []

    def add(mid, kind, title, clips):
        for i, c in enumerate(clips):
            c["id"] = f"{mid}_{i:02d}"
            c["text"] = normalize(c["text"])
            if c["engine"] == "gen":
                c.setdefault("role", "orig")
                c["hash"] = clip_hash(voice_ref(book, c["role"]), c["text"])
        mods.append({"id": mid, "kind": kind, "title": title, "clips": clips})

    def tts(*parts):
        """非原文（主持人/导读）片段：默认走文生 host 音色；--tts 时才退回固定 TTS。"""
        if legacy_tts:
            return {"engine": "tts", "role": "host", "text": join_blocks(*parts)}
        return {"engine": "gen", "role": "host", "text": join_blocks(*parts)}

    def gen(paras):
        """短自然段（多为对话行，< MIN_GEN_CHARS）与相邻段合并成一个片段，凑到 MAX_GEN_CHARS 为止；整段只在一句话结束后切分。
        分隔符行（* * *）和脚注段（[1]…）只用于页面阅读，不朗读。"""
        if legacy_gen:   # 早期版本：一段一个片段，不合并短段；用于复用已生成的旧片段文件
            return [{"engine": "gen", "role": "orig", "text": s} for p in paras for s in split_sentences(p)]
        out, cur = [], ""
        paras = [p for p in paras if not re.match(r"^\[\d+\]\s*", p) and not re.match(r"^[\s*＊·]+$", p)]
        for p in paras:
            if cur and (len(cur) + len(p) > MAX_GEN_CHARS
                        or (len(cur) >= MIN_GEN_CHARS and len(p) >= MIN_GEN_CHARS)):
                out.append(cur)
                cur = ""
            cur += ("\n" if cur else "") + p
        if cur:
            out.append(cur)
        return [{"engine": "gen", "role": "orig", "text": s} for o in out for s in split_sentences(o)]

    add("lead", "lead", "今日一句话", [tts(f"第 {day} 天，{plain(d['title'])}", d.get("lead", ""))])
    r = d.get("recall")
    if r:
        add("recall", "recall", "昨日一问", [tts("昨日一问：" + plain(r["q"]), "我的回答：" + plain(r["a"]))])
    sk = d.get("skeleton")
    if sk:
        add("skel", "skel", "骨架 · " + plain(sk["title"]),
            [tts(plain(sk["title"]), " ".join(plain(p) for p in sk.get("points", [])))])
    for i, o in enumerate(d.get("originals", []), 1):
        add(f"orig{i}", "orig", f"原文 {i} · {plain(o['title'])}",
            [tts(plain(o["title"]), plain(o["guide"]))] + gen(src_paras(root, o)))
    for i, m in enumerate(d.get("more", []), 1):
        title = plain(m["title"]).replace("想多读：", "").strip()
        if "file" in m:
            add(f"more{i}", "more", "想多读 · " + title, [tts(title)] + gen(src_paras(root, m)))
        else:
            t = m.get("text", "")
            add(f"more{i}", "more", "想多读 · " + title, [tts(title, " ".join(t) if isinstance(t, list) else str(t))])
    if d.get("quiz"):
        add("quiz", "quiz", "自测", [tts(" ".join(f"{i}、{plain(q['q'])} 答案：{plain(q['a'])}"
                                               for i, q in enumerate(d["quiz"], 1)))])
    ins = d.get("insight")
    if ins:
        add("insight", "insight", "总结与解读 · " + plain(ins.get("title", "")),
            [tts("总结与解读：" + plain(ins.get("title", "")), " ".join(plain(p) for p in ins.get("paras", [])),
                 ("一句带走：" + plain(ins["take"])) if ins.get("take") else "")])
    if d.get("think"):
        add("think", "think", "想一下", [tts(d["think"], d.get("think_note", ""))])
    return mods


def cmd_plan(a):
    """输出片段清单 plan.json；文生音频按它生成，最后 assemble 按它拼接。"""
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    mods = day_clips(book, bp.parent, a.day, getattr(a, "legacy_gen", False), getattr(a, "legacy_tts", False))
    vc = book.get("voice") if isinstance(book.get("voice"), dict) else {}
    tts = dict(TTS_VOICE)
    if isinstance(vc.get("tts"), dict):
        for k in ("voice", "rate", "pitch"):
            if vc["tts"].get(k):
                tts[k] = vc["tts"][k]
    if a.tts_voice:
        tts["voice"] = a.tts_voice
    if a.tts_rate:
        tts["rate"] = a.tts_rate
    if a.tts_pitch:
        tts["pitch"] = a.tts_pitch
    gen_voice = vc.get("gen") if isinstance(vc.get("gen"), dict) else {}
    host_voice = vc.get("host") if isinstance(vc.get("host"), dict) else gen_voice
    tts_name = (vc.get("tts") or {}).get("name") or ("晓晓" if tts["voice"] == "zh-CN-XiaoxiaoNeural" else tts["voice"])
    gen_name = f"{gen_voice['name']}(原文)" if gen_voice.get("name") else "文生精录(原文)"
    host_name = f"{host_voice.get('name', '主持人')}(非原文)" if host_voice else tts_name
    label = a.voice or (f"{tts_name}(非原文) + {gen_name}" if a.legacy_tts else f"{host_name} + {gen_name}")
    plan = {"day": a.day, "gap_clip": GAP_CLIP, "gap_module": GAP_MODULE, "tts": tts,
            "gen_voice": gen_voice, "host_voice": host_voice, "voice": label, "modules": mods}
    Path(a.out).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    for m in mods:
        n_t = sum(1 for c in m["clips"] if c["engine"] == "tts")
        n_o = sum(1 for c in m["clips"] if c["engine"] == "gen" and c.get("role") == "orig")
        n_h = sum(1 for c in m["clips"] if c["engine"] == "gen" and c.get("role") == "host")
        print(f"{m['id']:7s} 原文 {n_o} 片  非原文 {n_h} 片  TTS {n_t} 片  {sum(len(c['text']) for c in m['clips'])} 字")
    print("TTS:", tts)
    for nm, v in (("原文音色", gen_voice), ("非原文音色", host_voice)):
        if v:
            print(f"{nm}:", v.get("name"), v.get("ref_url") or v.get("ref_file") or "")
    print("→", a.out)


def cmd_tts(a):
    """用 edge-tts 生成 engine=tts 的片段（以及 --with-missing 时缺文件的片段）到 --out-dir/<clip>.mp3。"""
    import asyncio
    import edge_tts
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    out_dir = Path(a.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    v = plan.get("tts", TTS_VOICE)
    ids = set(a.ids) if a.ids else None
    jobs = []
    for m in plan["modules"]:
        for c in m["clips"]:
            want = c["engine"] == "tts" or (a.with_missing and not (out_dir / f"{c['id']}.wav").exists()
                                            and not (out_dir / f"{c['id']}.mp3").exists())
            if want and (ids is None or c["id"] in ids):
                jobs.append(c)

    async def run():
        sem = asyncio.Semaphore(4)

        async def one(c):
            async with sem:
                for attempt in range(4):
                    try:
                        await edge_tts.Communicate(c["text"], v["voice"], rate=v["rate"], pitch=v["pitch"]).save(
                            str(out_dir / f"{c['id']}.mp3"))
                        return
                    except Exception as e:  # noqa: BLE001
                        if attempt == 3:
                            raise
                        await asyncio.sleep(1.5 * (attempt + 1))
        await asyncio.gather(*(one(c) for c in jobs))
    asyncio.run(run())
    print(f"TTS {len(jobs)} 片 → {out_dir}")


def cmd_downgrade(a):
    """把某个文生片段改为 TTS（连续两次审核失败后用），并顺手生成。"""
    p = Path(a.plan)
    plan = json.loads(p.read_text(encoding="utf-8"))
    hit = False
    for m in plan["modules"]:
        for c in m["clips"]:
            if c["id"] in a.ids and c["engine"] == "gen":
                c["engine"] = "tts"
                c["downgraded"] = True
                hit = True
    p.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    if not hit:
        raise SystemExit("没有找到可降级的文生片段")
    a.with_missing, a.ids = False, a.ids
    cmd_tts(a)


def _silence(path: Path, secs: float):
    """以与模块同参数（24k 单声道 48k mp3）生成的静音文件，供 concat -c copy 插停顿。"""
    if not path.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                        "-t", f"{secs}", "-c:a", "libmp3lame", "-b:a", "48k", str(path)], check=True)
    return path


def _concat(parts, out: Path):
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)
    lst.unlink(missing_ok=True)


def _dur(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode().strip())


def cmd_assemble(a):
    """按 plan 把片段拼成模块 mp3（段间停顿）→ 写 days[N].audio；再 join 成整日单文件（模块间停顿）。"""
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    clip_dir = Path(a.clip_dir).resolve() if a.clip_dir else None
    cache_dir = Path(a.cache).resolve() if getattr(a, "cache", None) else None
    if not clip_dir and not cache_dir:
        raise SystemExit("assemble 需要 --cache 或 --clip-dir")
    day = plan["day"]
    out_dir = Path(a.out_dir).resolve() if a.out_dir else bp.parent / "assets" / "audio" / f"day{day:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "_clips"
    tmp.mkdir(exist_ok=True)
    sil_c = _silence(tmp / f"sil_{plan['gap_clip']}.mp3", plan["gap_clip"])
    out, report = [], []
    # 先把所有片段并行转码成统一参数（24k 单声道 48k + loudnorm），再顺序拼接
    from concurrent.futures import ThreadPoolExecutor
    jobs = []
    def find_clip(c):
        cands = []
        if c.get("engine") == "gen" and cache_dir and c.get("hash"):
            cands.append(cache_dir / f"{c['hash']}.wav")   # 内容寻址缓存（跨天复用）
        if clip_dir:
            cands += [clip_dir / f"{c['id']}.wav", clip_dir / f"{c['id']}.mp3"]
        return next((p for p in cands if p.exists()), None)

    for m in plan["modules"]:
        for c in m["clips"]:
            src = find_clip(c)
            if src is None:
                raise SystemExit(f"缺片段：{c['id']}（{c['engine']}/{c.get('role','')} hash={c.get('hash','')}）")
            jobs.append((c, src))

    def _norm(job):
        c, src = job
        norm = tmp / f"{c['id']}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", "24000",
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-b:a", "48k", str(norm)], check=True)
        return c["id"], src.suffix

    with ThreadPoolExecutor(max_workers=min(8, (os.cpu_count() or 2))) as ex:
        normed = dict(ex.map(_norm, jobs))
    for m in plan["modules"]:
        parts = []
        for c in m["clips"]:
            norm = tmp / f"{c['id']}.mp3"
            if parts:
                parts.append(sil_c)
            parts.append(norm)
            report.append((c["id"], c["engine"], normed[c["id"]], round(_dur(norm), 1)))
        mp3 = out_dir / f"{m['id']}.mp3"
        _concat(parts, mp3)
        out.append({"id": m["id"], "kind": m["kind"], "title": m["title"], "dur": round(_dur(mp3), 2),
                    "file": f"assets/audio/day{day:02d}/{m['id']}.mp3", "url": "",
                    "engines": sorted({c["engine"] for c in m["clips"]})})
    prev = (book["days"][str(day)].get("audio") or {})
    prev_urls = {m["id"]: m.get("url") for m in prev.get("modules", [])}
    for m in out:
        m["url"] = prev_urls.get(m["id"], "") if a.keep_urls else ""
    book["days"][str(day)]["audio"] = {"voice": plan.get("voice", ""), "gap": plan.get("gap_module"),
                                      "gap_clip": plan.get("gap_clip"), "modules": out}
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in report:
        print(f"  {r[0]:10s} {r[1]:3s} {r[2]:5s} {r[3]:6.1f}s")
    for m in out:
        print(f"{m['dur']:7.1f}s  {m['id']:7s}  {m['title']}")
    a.src_dir, a.keep_url, a.day = str(out_dir), False, day
    cmd_join(a)


def cmd_join(a):
    """把某天各模块 mp3 按顺序拼成一个整日文件，模块之间插 GAP 秒静音；写 days[N].audio.{file,url,dur}。"""
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    day = a.day
    audio = book["days"][str(day)]["audio"]
    src_dir = Path(a.src_dir).resolve() if a.src_dir else bp.parent / "assets" / "audio" / f"day{day:02d}"
    gap = float(audio.get("gap", GAP_MODULE))
    sil = _silence(src_dir / f"_sil_{gap}.mp3", gap)
    parts = []
    for i, m in enumerate(audio["modules"]):
        if i:
            parts.append(sil)
        parts.append(src_dir / f"{m['id']}.mp3")
    out = src_dir / "all.mp3"
    _concat(parts, out)
    dur = _dur(out)
    audio["file"] = f"assets/audio/day{day:02d}/all.mp3"
    audio["dur"] = round(dur, 2)
    audio["url"] = audio.get("url", "") if a.keep_url else ""
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{out}  {dur:.1f}s  {out.stat().st_size/1024:.0f} KB  模块间停顿 {gap}s  → 上传后用 urls 写 audio.url")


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


def cmd_fetch(a):
    """按 {片段id或hash: url} 的 JSON 并行下载文生片段（--cache → <hash>.wav；--clip-dir → <id>.wav）。
    已存在且非空的文件跳过，重复跑不会重下。"""
    urls = json.loads(Path(a.urls).read_text(encoding="utf-8"))
    clip_dir = Path(a.clip_dir).resolve() if a.clip_dir else None
    cache_dir = Path(a.cache).resolve() if a.cache else None
    if not clip_dir and not cache_dir:
        raise SystemExit("fetch 需要 --cache 或 --clip-dir")
    for dd in (clip_dir, cache_dir):
        if dd:
            dd.mkdir(parents=True, exist_ok=True)
    def target(k):
        return (cache_dir / f"{k}.wav") if cache_dir else (clip_dir / f"{k}.wav")
    todo = {k: v for k, v in urls.items() if not target(k).exists() or target(k).stat().st_size < 1024}

    def one(kv):
        k, u = kv
        out = target(k)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(u, timeout=120) as r:
                    data = r.read()
                if len(data) > 1024:
                    out.write_bytes(data); return k, True, ""
                err = f"too small ({len(data)}B)"
            except Exception as e:  # noqa: BLE001
                err = str(e)
        return k, False, err

    fails = []
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(todo)))) as ex:
        for k, ok, err in ex.map(one, todo.items()):
            if not ok:
                fails.append((k, err))
    print(f"fetch {len(todo)-len(fails)}/{len(todo)} → {cache_dir or clip_dir}" + (f"；失败：{fails}" if fails else ""))


PROMPT_ORIG = "参考 @音频1 的音色、语气和语速，逐字朗读下面这段中文，纯人声，不要背景音乐和音效：\n{text}"
PROMPT_HOST = "参考 @音频1 的音色、语气和语速，用清晰自然、平实亲切的主持人口吻逐字朗读下面这段中文，纯人声，不要背景音乐和音效：\n{text}"


def cmd_seed(a):
    """旧片段 → 内容缓存：把旧 clip-dir 里已生成的 wav 按 (参考音色 + 文本) 哈希复制进 cache。"""
    import shutil
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    clip_dir, cache = Path(a.clip_dir).resolve(), Path(a.cache).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    hit = miss = 0
    for m in plan["modules"]:
        for c in m["clips"]:
            if c["engine"] != "gen" or c.get("role") == "host":
                continue          # 只收旧流程里文生精录的原文 wav；旧的 TTS mp3 不进缓存
            dst = cache / f"{c['hash']}.wav"
            if dst.exists() and dst.stat().st_size >= 1024:
                hit += 1
                continue
            src = clip_dir / f"{c['id']}.wav"
            if not (src.exists() and src.stat().st_size >= 1024):
                miss += 1
                continue
            shutil.copy2(src, dst)
            hit += 1
    print(f"seed {hit} 片进缓存，仍缺 {miss} 片 → {cache}")


def cmd_todo(a):
    """未命中缓存的文生片段 → prompts.json（[{id, hash, role, ref_url, prompt}]），并按 8 片一批分好。"""
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    cache = Path(a.cache).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    vc = {"orig": plan.get("gen_voice") or {}, "host": plan.get("host_voice") or plan.get("gen_voice") or {}}
    todo, cached = [], 0
    for m in plan["modules"]:
        for c in m["clips"]:
            if c["engine"] != "gen":
                continue
            if (cache / f"{c['hash']}.wav").exists() and (cache / f"{c['hash']}.wav").stat().st_size >= 1024:
                cached += 1
                continue
            role = c.get("role", "orig")
            ref = (vc.get(role) or {}).get("ref_url") or ""
            if not ref:
                raise SystemExit(f"缺 {role} 音色的 ref_url（book.json voice.{'gen' if role == 'orig' else 'host'}）")
            tmpl = PROMPT_ORIG if role == "orig" else PROMPT_HOST
            todo.append({"id": c["id"], "hash": c["hash"], "role": role, "chars": len(c["text"]),
                         "ref_url": ref, "prompt": tmpl.format(text=c["text"])})
    out = Path(a.out)
    out.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    n_o = sum(1 for t in todo if t["role"] == "orig"); n_h = len(todo) - n_o
    print(f"缓存命中 {cached} 片；待生成 {len(todo)} 片（原文 {n_o} / 非原文 {n_h}）→ {out}")
    for t in todo:
        print(f"  {t['id']:9s} {t['hash']} {t['role']:4s} {t['chars']:3d}字  {t['prompt'].splitlines()[-1][:26]}")


def cmd_upload(a):
    """并行上传某天各模块 mp3 与 all.mp3（lark-cli drive +html-image-upload），把 URL 写回 book.json。"""
    import time
    bp = Path(a.book).resolve()
    book = json.loads(bp.read_text(encoding="utf-8"))
    day = a.day
    audio = book["days"][str(day)]["audio"]
    base = bp.parent / "assets" / "audio" / f"day{day:02d}"
    ids = [m["id"] for m in audio["modules"]] + ["all"]

    def up(i):
        for attempt in range(3):
            r = subprocess.run(["lark-cli", "drive", "+html-image-upload", "--file", str(base / f"{i}.mp3"),
                                "--format", "json"], capture_output=True, text=True)
            try:
                return i, json.loads(r.stdout)["data"]["url"], ""
            except Exception:  # noqa: BLE001
                err = (r.stdout or r.stderr)[:120]; time.sleep(2)
        return i, "", err

    urls, fails = {}, []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, u, err in ex.map(up, ids):
            (urls.__setitem__(i, u) if u else fails.append((i, err)))
    for m in audio["modules"]:
        if urls.get(m["id"]):
            m["url"] = urls[m["id"]]
    if urls.get("all"):
        audio["url"] = urls["all"]
    bp.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"upload {len(urls)}/{len(ids)}；失败：{fails or '无'}；整日 url：{'有' if audio.get('url') else '无'}")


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
    pl = sub.add_parser("plan", help="拆片段：全量文生（原文 gen / 非原文 host）")
    pl.add_argument("book"); pl.add_argument("day", type=int); pl.add_argument("-o", "--out", required=True)
    pl.add_argument("--voice", default="", help="days[N].audio.voice 的展示名；省略时按 book.json voice 生成")
    pl.add_argument("--tts-voice", default="", help="非原文 TTS 音色（默认取 book.json voice.tts，缺省 zh-CN-XiaoxiaoNeural）")
    pl.add_argument("--tts-rate", default="", help="语速，如 --tts-rate=-8%%（默认取 book.json voice.tts）")
    pl.add_argument("--tts-pitch", default="", help="音高，如 --tts-pitch=-4Hz（默认取 book.json voice.tts）")
    pl.add_argument("--legacy-gen", action="store_true", help="旧拆法（一段一个片段，不合并短段）：复用早先生成的片段文件时用")
    pl.add_argument("--tts", dest="legacy_tts", action="store_true", help="非原文退回固定音色 TTS（旧流程/应急）")
    pl.set_defaults(fn=cmd_plan)
    ts = sub.add_parser("tts", help="用 edge-tts 生成 TTS 片段")
    ts.add_argument("plan"); ts.add_argument("--out-dir", required=True); ts.add_argument("--ids", nargs="*")
    ts.add_argument("--with-missing", action="store_true", help="顺带生成缺文件的文生片段（降级用）")
    ts.set_defaults(fn=cmd_tts)
    dg = sub.add_parser("downgrade", help="把文生片段降级为 TTS 并生成")
    dg.add_argument("plan"); dg.add_argument("--out-dir", required=True); dg.add_argument("ids", nargs="+")
    dg.set_defaults(fn=cmd_downgrade)
    asm = sub.add_parser("assemble", help="片段 → 模块 mp3（段间停顿）→ 整日单文件（模块间停顿）")
    asm.add_argument("plan"); asm.add_argument("--book", required=True); asm.add_argument("--clip-dir")
    asm.add_argument("--cache"); asm.add_argument("--out-dir"); asm.add_argument("--keep-urls", action="store_true")
    asm.set_defaults(fn=cmd_assemble)
    f = sub.add_parser("fetch", help="按 urls.json 并行下载文生片段 wav")
    f.add_argument("urls"); f.add_argument("--clip-dir"); f.add_argument("--cache"); f.set_defaults(fn=cmd_fetch)
    sd = sub.add_parser("seed", help="把旧计划已生成的 wav 按内容哈希灌进缓存（复用已有片段）")
    sd.add_argument("plan"); sd.add_argument("--clip-dir", required=True); sd.add_argument("--cache", required=True); sd.set_defaults(fn=cmd_seed)
    td = sub.add_parser("todo", help="列出还没缓存的文生片段，生成带参考音色与提示词的 prompts.json")
    td.add_argument("plan"); td.add_argument("--cache", required=True); td.add_argument("--out", required=True); td.set_defaults(fn=cmd_todo)
    up = sub.add_parser("upload", help="并行上传某天模块 mp3 并写回 URL")
    up.add_argument("--book", required=True); up.add_argument("day", type=int); up.set_defaults(fn=cmd_upload)
    n = sub.add_parser("norm"); n.add_argument("text"); n.set_defaults(fn=cmd_norm)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
