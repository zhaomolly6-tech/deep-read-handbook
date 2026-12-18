#!/usr/bin/env python3
"""把 book.json（手册内容规格）渲染成单文件、多日、手机优先的阅读手册 HTML。

用法：
  python3 build_handbook.py <book.json 路径> [-o 输出.html]

book.json 结构见 references/content-and-loop.md。
原文段落按「篇文件 + 段落序号区间」从原书切分稿抽取，渲染时逐字保留，不做改写。
"""
import argparse, html, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def load_source(root: Path, rel: str):
    """返回篇文件正文段落列表（去掉 YAML、标题行、引言行、导航行）。"""
    text = (root / rel).read_text(encoding="utf-8")
    body = text.split("---", 2)[2] if text.startswith("---") else text
    paras, started = [], False
    for line in body.split("\n"):
        s = line.strip()
        if not started:
            if s.startswith("> "):
                started = True
            continue
        if not s:
            continue
        if s == "---" or s.startswith("← 上一篇") or s.startswith("下一篇："):
            break
        paras.append(s)
    return paras


def inline(s: str) -> str:
    """仅支持 **加粗**，其余按纯文本转义。"""
    s = html.escape(s or "")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def render_paras(root: Path, rel: str, ranges, skip=(), cls="orig") -> str:
    paras = [p for p in load_source(root, rel)]
    skip = {int(x) for x in skip}
    out, n = [], 0
    for i, (a, b) in enumerate(ranges):
        a, b = int(a), int(b)
        if a < 1:
            raise SystemExit(f"段落越界：{rel} [{a},{b}] 共 {len(paras)} 段")
        b = min(b, len(paras))
        if i:
            out.append('<div class="cut">* * *</div>')
        for k in range(a, b + 1):
            p = paras[k - 1]
            if k in skip or p.strip("|｜ ") == "":
                continue
            out.append(f"<p>{html.escape(p)}</p>")
            n += len(p)
    return "\n".join(out), n


def fb_button(day, m, mn):
    return (f'<div class="fb"><span class="fb-count"></span>'
            f'<button class="fb-btn" data-m="{m}">说一句</button></div>'
            f'<div class="fb-form" data-d="{day}" data-m="{m}" data-mn="{mn}">'
            f'<div class="chips">{"".join(f"<button class=\"chip\">{t}</button>" for t in ["疑问","不同意","想多读","记一句"])}</div>'
            f'<textarea placeholder="写一句：哪里没看懂、不同意、想多读，或记下你的想法。保存后在「我的笔记」里一键复制发给助手。"></textarea>'
            f'<div style="display:flex;justify-content:flex-end;margin-top:8px"><button class="btn primary fb-save">保存到笔记</button></div></div>')


def mod(day, m, mn, tag, small, inner, extra_cls="", no_fb=False):
    return (f'<section class="mod {extra_cls}" data-m="{m}"><div class="tag">{tag}<small>{small}</small></div>'
            f'{inner}{"" if no_fb else fb_button(day, m, mn)}</section>')


def render_day(d, root, sched, next_day):
    day = d["day"]
    units = d.get("originals", [])
    chars, body = 0, ""
    for i, o in enumerate(units, 1):
        txt, n = render_paras(root, o["file"], o["ranges"], o.get("skip", []))
        chars += n
        body += (f'<article class="orig"><h3>{inline(o["title"])}</h3><div class="who">{inline(o["meta"])}</div>'
                f'<div class="guide"><b>读前一句：</b>{inline(o["guide"])}</div>{txt}</article>')
        body += fb_button(day, f"d{day}-orig-{i}", f"原文{i}")
    # 骨架
    sk = d.get("skeleton", {})
    sk_html = ""
    if sk:
        sk_html = f'<h2>{inline(sk["title"])}</h2><ul class="pts">' + "".join(f"<li>{inline(p)}</li>" for p in sk.get("points", [])) + "</ul>"
        if sk.get("table"):
            rows = "".join(f'<li><span>{inline(r[0])}</span><span>{inline(r[1])}<small>{inline(r[2])}</small></span><span>{inline(r[3])}</span></li>' for r in sk["table"]["rows"])
            sk_html += f'<details><summary>{inline(sk["table"]["title"])}</summary><div class="dbody"><ul class="struct">{rows}</ul></div></details>'
    # 想多读
    more = ""
    for item in d.get("more", []):
        if "file" in item:
            txt, _ = render_paras(root, item["file"], item["ranges"])
            more += f'<details><summary>{inline(item["title"])}</summary><div class="dbody"><article class="orig"><div class="who">{inline(item.get("meta","原书节选"))}</div>{txt}</article></div></details>'
        else:
            more += f'<details><summary>{inline(item["title"])}</summary><div class="dbody">{"".join(f"<p>{inline(p)}</p>" for p in item["text"] if isinstance(item["text"], list)) if isinstance(item["text"], list) else "".join(f"<p>{inline(p)}</p>" for p in item["text"].split(chr(10)))}</div></details>'
    # 回顾（昨日一问）
    rec = ""
    if d.get("recall"):
        r = d["recall"]
        rec = mod(day, f"d{day}-recall", "昨日一问", "昨日一问", "先想 20 秒再展开",
                  f'<div class="think recall"><p>{inline(r["q"])}</p><details class="ans"><summary>看我怎么答</summary><div class="dbody"><p>{inline(r["a"])}</p></div></details></div>')
    # 图片
    img = ""
    if d.get("image"):
        img = f'<figure class="cover"><img src="{html.escape(d["image"])}" alt="{html.escape(d.get("image_alt",""))}" loading="lazy"><figcaption>{inline(d.get("caption",""))}</figcaption></figure>'
    listen = ""
    aud = d.get("audio") or {}
    amods = [m for m in aud.get("modules", []) if m.get("url")]
    if amods:
        total = sum(float(m.get("dur", 0)) for m in amods)
        listen = (f'<div class="listen-row"><button class="listen-cta" data-day="{day}">🎧 听书模式'
                  f'<small>{len(amods)} 段 · 约 {max(1, round(total / 60))} 分钟</small></button></div>')
    ins = ""
    if d.get("insight"):
        it = d["insight"]
        ps = "".join(f"<p>{inline(x)}</p>" for x in it.get("paras", []))
        tk = f'<div class="think"><p><b>一句带走：</b>{inline(it["take"])}</p></div>' if it.get("take") else ""
        ins = mod(day, f"d{day}-insight", "总结与解读", "总结与解读", "读完再看",
                  f'<h2>{inline(it.get("title", ""))}</h2>{ps}{tk}')
    think = ""
    if d.get("think"):
        think = mod(day, f"d{day}-think", "想一下", "想一下", "不用写答案",
                    f'<div class="think"><p>{inline(d["think"])}</p>' + (f'<small>{inline(d["think_note"])}</small>' if d.get("think_note") else "") + '</div>')
    quiz = ""
    if d.get("quiz"):
        items = "".join(f'<details><summary>{i}. {inline(q["q"])}</summary><div class="dbody"><p>{inline(q["a"])}</p></div></details>' for i, q in enumerate(d["quiz"], 1))
        quiz = mod(day, f"d{day}-quiz", "自测", "自测", "先自己答，再展开对照", f'<h2>{inline(d.get("quiz_title","自测"))}</h2>{items}', extra_cls="review")
    nxt = ""
    if next_day and next_day.get("ready"):
        nxt = f'<a href="#day-{next_day["day"]}">第{next_day["day"]}天 · {inline(next_day["label"])} →</a>'
    elif next_day:
        nxt = f'<span class="soon">第{next_day["day"]}天 · {inline(next_day["label"])}（制作中）</span>'
    prev = ""
    prevs = [s for s in sched if s["day"] == day - 1]
    if prevs:
        prev = f'<a href="#day-{day-1}">← 第{day-1}天</a>'
    mins = d.get("minutes", 10)
    return f'''
<section class="view dayview" id="day-{day}" data-day="{day}">
  <div class="top"><div class="top-row"><span class="brand"><b>第 {day} 天</b> / {len(sched)} ｜ {inline(d["unit"])}</span><span class="top-links"><a href="#schedule">日程</a><a href="#notes">笔记</a></span></div><div class="bar"><i></i></div></div>
  <div class="hero">
    <div class="kicker">{inline(d.get("kicker","碎片化深读"))}</div>
    <h1>{inline(d["title"])}</h1>
    <div class="sub">{inline(d["sub"])}</div>
    <div class="meta"><span>约 {mins} 分钟</span>{f"<span>原文 {chars:,} 字</span>" if chars else ""}{"".join(f"<span>{inline(x)}</span>" for x in d.get("tags",[]))}</div>
    {img}
    {listen}
  </div>
  {mod(day, f"d{day}-lead", "今日一句话", "30 秒", "先知道今天看什么", f'<p class="lead">{inline(d["lead"])}</p>')}
  {rec}
  {mod(day, f"d{day}-skel", "骨架", "3 分钟", "骨架", sk_html) if sk_html else ""}
  {mod(day, f"d{day}-orig", "原文", "6 分钟", f"原文 · {len(units)} 篇", f'<h2>{inline(d.get("orig_title","读原文"))}</h2>{body}', extra_cls="orig-mod", no_fb=True) if body else ""}
  {mod(day, f"d{day}-more", "想多读", "想多读", "可跳过", more) if more else ""}
  {quiz}
  {ins}
  {think}
  <div class="done-row"><button class="done">标记今天已读完</button><div class="note" id="note-{day}"></div></div>
  <div class="pager">{prev or "<span></span>"}{nxt}</div>
</section>'''


def render_schedule(sched):
    out, week, week_no = [], [], 0
    out.append(f'<div class="view" id="schedule"><div class="hero"><div class="kicker">路线</div><h1 id="sch-title">{len(sched)} 天路线</h1><div class="sub">每周留 1 天回顾，最后 1 天收束。点任意一天进入。</div></div><div class="mod">')
    for s in sched:
        if s.get("week") or s["day"] == 1:
            week_no += 1
            title = s.get("week", f"第{'一二三四五六七八九十'[week_no-1]}周")
            if week_no > 1:
                out.append(f'<div class="week"><h4>{html.escape(prev_title)}</h4><ul class="days">{"".join(week)}</ul></div>')
                week = []
            prev_title = title
        cls = "review" if s["kind"] == "review" else ("locked" if not s.get("ready") else "")
        inner = f'<a href="#day-{s["day"]}">{inline(s["label"])}</a>' if s.get("ready") else f'{inline(s["label"])}（制作中）'
        week.append(f'<li class="{cls}" data-day="{s["day"]}"><span>第{s["day"]}天</span>{inner}</li>')
    out.append(f'<div class="week"><h4>{html.escape(prev_title)}</h4><ul class="days">{"".join(week)}</ul></div>')
    out.append('</div></div>')
    return "".join(out)


def render_notes(title):
    return f'''<div class="view" id="notes"><div class="hero"><div class="kicker">沉淀</div><h1>我的笔记</h1>
<div class="sub">你在各模块写的反馈和划线都存在这里。复制后发给助手，助手会据此更新手册，并把你的笔记整理成读书笔记。</div></div>
<div class="mod"><div class="toolbar"><button class="btn primary" data-copy="new">复制未发送的笔记</button><button class="btn" data-copy="all">复制全部</button></div>
<div class="note" style="margin-bottom:10px">复制后，回到豆包对话粘贴发送即可。</div><div id="notes-list"></div></div></div>'''


DRIVE_HTML = '''
<div id="drive" class="drive" hidden>
  <div class="dv-top">
    <div class="dv-day"><b id="dvDay">第 1 天</b><span id="dvTitle"></span></div>
    <button class="dv-exit" id="dvExit">退出并复制</button>
  </div>
  <div class="dv-mid">
    <div class="dv-idx" id="dvIdx">1 / 7</div>
    <div class="dv-mod" id="dvMod">今日一句话</div>
    <div class="dv-bar"><i id="dvBar"></i></div>
    <div class="dv-time" id="dvTime">00:00 / 00:00</div>
  </div>
  <div class="dv-ctrl">
    <button class="dv-btn" id="dvPrev"><i>⏮</i><span>上一段</span></button>
    <button class="dv-btn" id="dvBack"><i>↺</i><span>15 秒</span></button>
    <button class="dv-btn main" id="dvPlay"><i>▶</i><span>播放</span></button>
    <button class="dv-btn" id="dvFwd"><i>↻</i><span>15 秒</span></button>
    <button class="dv-btn" id="dvNext"><i>⏭</i><span>下一段</span></button>
  </div>
  <button class="dv-note" id="dvNote">🎙 记一句 / 问一下</button>
</div>

<div id="dvSheet" class="dv-sheet" hidden>
  <div class="dv-card">
    <div class="dv-card-h">记一句 / 问一下 · <span id="dvAnchor"></span></div>
    <textarea id="dvText" placeholder="按键盘上的麦克风，用语音输入法说一句…"></textarea>
    <div class="dv-card-b">
      <button class="dv-save" id="dvSave">存下，继续听</button>
      <button class="dv-cancel" id="dvCancel">取消</button>
    </div>
  </div>
</div>

<div id="dvDone" class="dv-done" hidden>
  <div class="dv-done-box">
    <div class="dv-ok" id="dvOk">✓</div>
    <div class="dv-done-t" id="dvDoneT"></div>
    <div class="dv-done-s" id="dvDoneS"></div>
    <button class="dv-back" id="dvBack2">返回豆包</button>
  </div>
</div>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    book_path = Path(a.book).resolve()
    book = json.loads(book_path.read_text(encoding="utf-8"))
    root = (book_path.parent / book.get("source_root", ".")).resolve()
    sched, days = book["schedule"], {int(k): v for k, v in book["days"].items()}
    for s in sched:
        s["ready"] = s["day"] in days
    parts = []
    for i, s in enumerate(sched):
        if s["day"] not in days:
            parts.append(f'<section class="view dayview" id="day-{s["day"]}" data-day="{s["day"]}"><div class="hero"><div class="kicker">第 {s["day"]} 天</div><h1>{inline(s["label"])}</h1><div class="sub">{inline(s.get("short",""))}</div></div><div class="pending">内容制作中，推送前会就绪。</div></section>')
            continue
        nxt = sched[i + 1] if i + 1 < len(sched) else None
        parts.append(render_day(days[s["day"]], root, sched, nxt))
    css = (HERE / "assets" / "handbook.css").read_text(encoding="utf-8")
    js = (HERE / "assets" / "handbook.js").read_text(encoding="utf-8")
    audio = {}
    for k, d in days.items():
        aud = d.get("audio") or {}
        am = [m for m in aud.get("modules", []) if m.get("url")]
        if not am:
            continue
        start, mods = 0.0, []
        gap = float(aud.get("gap", 0))   # 模块间停顿已拼进整日文件，起始秒要把它算进去
        for m in am:
            mods.append({"id": m["id"], "title": m["title"], "dur": m["dur"], "url": m["url"], "start": round(start, 2)})
            start += float(m["dur"]) + gap
        audio[str(k)] = {"voice": aud.get("voice", ""), "modules": mods, "gap": gap,
                         "url": aud.get("url", ""), "dur": aud.get("dur") or round(start, 2)}
    audio_js = json.dumps(audio, ensure_ascii=False).replace("</", "<\\/")
    title = book["title"]
    page = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{html.escape(title)}</title>
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500;700&display=swap">
<style>{css}</style></head><body data-key="{html.escape(book.get("key","drhb"))}" data-title="{html.escape(title)}">
<div class="wrap">
{render_schedule(sched)}
{render_notes(title)}
{"".join(parts)}
<button class="selpop" id="selpop">记一句</button>
<footer class="foot">{inline(book.get("footer",""))}</footer>
</div>
{DRIVE_HTML}
<script>window.TOTAL_DAYS={len(sched)};</script><script>window.AUDIO={audio_js};</script><script>{js}</script></body></html>'''
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"ok -> {a.out}  days={len(days)}/{len(sched)}  {len(page)/1024:.0f} KB")


if __name__ == "__main__":
    main()
