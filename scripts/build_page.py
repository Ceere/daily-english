#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把一节课的 JSON 渲染成可交互阅读页 site/index.html

用法: python scripts/build_page.py lessons/2026-12-01.json --project .
      （--project 省略时用当前工作目录；模板默认取技能自带 assets/template.html，
        项目根目录若放了 template.html 则优先用项目里的）

词典数据来自有道 jsonapi，本地缓存 dict_cache.json，重复词不重复请求。
"""
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# 脚本放在 <skill>/scripts/ 下时，技能根目录是上一级；直接放在项目里时就是脚本所在目录
SKILL_DIR = os.path.dirname(HERE) if os.path.basename(HERE) == "scripts" else HERE


def _resolve_project(argv):
    """--project 指定项目目录（存放 lessons/ site/ dict_cache.json），默认当前工作目录"""
    for i, a in enumerate(argv):
        if a == "--project" and i + 1 < len(argv):
            return os.path.abspath(argv[i + 1])
        if a.startswith("--project="):
            return os.path.abspath(a.split("=", 1)[1])
    return os.getcwd()


PROJECT = _resolve_project(sys.argv)
TEMPLATE = os.path.join(PROJECT, "template.html")
if not os.path.exists(TEMPLATE):
    TEMPLATE = os.path.join(SKILL_DIR, "assets", "template.html")
if not os.path.exists(TEMPLATE):
    sys.exit("找不到页面模板：项目根目录没有 template.html，技能里也没有 assets/template.html")
CACHE_PATH = os.path.join(PROJECT, "dict_cache.json")
OUT_DIR = os.path.join(PROJECT, "site")

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def load_cache():
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def clean_sense(text, limit=48):
    """把词典原始释义压成手机上一眼能读完的一条"""
    text = re.sub(r"\s+", " ", text).strip()
    m = re.match(r"^([a-z]+\.)\s*(.*)$", text, re.I)
    pos, body = (m.group(1), m.group(2)) if m else ("", text)
    frags = [f.strip() for f in body.split("；") if f.strip()]
    frags = [f for f in frags if "人名" not in f and "地名" not in f]
    if not frags:
        return text[:limit]
    out = frags[0]
    if len(out) > limit:
        cut = out.rfind("，", 0, limit)
        out = out[:cut] if cut > 12 else out[:limit]
        out = out.rstrip("，,、 ") + "…"
    if len(frags) > 1 and len(out) < limit - 8:
        second = frags[1]
        if len(out) + len(second) + 1 <= limit:
            out = out + "；" + second
    return (pos + " " + out).strip() if pos else out


INFLECT_RE = re.compile(r"(过去式|过去分词|复数|比较级|最高级|第三人称单数|现在分词|形式)")

# 词典对个别高频变形词/兼类词的释义排序很误导（rose 先给「玫瑰」、fell 先给「山冈/砍伐」、
# said 先给法条形容词），人工钉死第一条，其余候选仍保留在卡片里。
SENSE_OVERRIDES = {
    "rose": "v. 上涨、增加；上升（rise 的过去式；如 debt rose 债务增加）",
    "fell": "v. 下跌、下降；跌落（fall 的过去式）",
    "said": "v. 说，讲；表示（say 的过去式/过去分词）",
    "left": "v. 离开；留下（leave 的过去式/过去分词）",
    "saw": "v. 看见、看到（see 的过去式）",
    "led": "v. 领导；引领；导致（lead 的过去式/过去分词）",
    "held": "v. 举行；持有（hold 的过去式/过去分词）",
    "sent": "v. 发送；派遣（send 的过去式/过去分词）",
    "took": "v. 拿、取；花费；采取（take 的过去式）",
    "made": "v. 制造；使得；做出（make 的过去式/过去分词）",
    "gave": "v. 给；提供（give 的过去式）",
    "found": "v. 找到；发现（find 的过去式/过去分词）",
    "cut": "v. 削减；切、割（cut 的过去式/过去分词，形式不变）",
    "brought": "v. 带来；导致（bring 的过去式/过去分词）",
}


def fetch_word(word):
    """返回 {"phone":..., "senses":[...], "lemma":...} 或 {"miss": True}

    词典按「常见程度」排释义：rose 第一条是「玫瑰」、fall 的过去式 fell 第一条是「山冈」，
    直接截前两条会把变形词最需要的动词义挤掉。这里把「原形 + 过去式/分词/复数…」那条
    提到最前，保留最多 3 条候选，供 prepare() 再按句子里实际成分挑选两条。
    """
    url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(word)
    try:
        d = http_json(url)
    except Exception:
        return {"miss": True}

    phone, raw_lines, lemma = "", [], ""
    ec = d.get("ec") or {}
    entries = ec.get("word") or []
    if isinstance(entries, dict):
        entries = [entries]
    if entries:
        e = entries[0]
        phone = (e.get("ukphone") or e.get("usphone") or "").strip()
        lemma = (e.get("prototype") or "").strip()
        for block in e.get("trs") or []:
            for item in block.get("tr") or []:
                for line in (item.get("l") or {}).get("i") or []:
                    if isinstance(line, str) and line.strip():
                        raw_lines.append(line.strip())

    def is_inflect(line):
        low = line.lower()
        return (bool(lemma) and lemma.lower() != word.lower()
                and lemma.lower() in low and bool(INFLECT_RE.search(line)))

    # 变形词义项优先（如 rose → rise 的过去式），其余保持词典原顺序
    ordered = [x for x in raw_lines if is_inflect(x)] + [x for x in raw_lines if not is_inflect(x)]
    senses = []
    for line in ordered:
        s = clean_sense(line)
        if s and s not in senses:
            senses.append(s)
    if not senses:
        try:
            sug = http_json("https://dict.youdao.com/suggest?q=%s&num=1&doctype=json"
                            % urllib.parse.quote(word))
            ent = ((sug.get("data") or {}).get("entries") or [{}])[0]
            explain = (ent.get("explain") or "").replace("...", "")
            if explain:
                senses = [clean_sense(s) for s in re.split(r";\s*", explain) if s.strip()][:2]
        except Exception:
            pass
    if not senses:
        return {"miss": True}
    ov = SENSE_OVERRIDES.get(word.lower())
    if ov:
        senses = [ov] + [s for s in senses if s != ov]
    return {"phone": phone, "senses": senses[:3], "lemma": "" if lemma == word else lemma}


def token_roles(lesson):
    """每个词在 parse 里出现过的成分，供按语境挑词性（动词位先给 v. 释义）"""
    roles = {}
    for s in lesson.get("sentences", []):
        ps = s.get("parse") or []
        if not ps or "".join(x.get("t", "") for x in ps) != s.get("en", ""):
            continue
        for p in ps:
            for m in TOKEN_RE.finditer(p.get("t", "")):
                w = m.group(0).lower().replace("’", "'")
                roles.setdefault(w, []).append(p.get("r", ""))
    return roles


def pick_senses(senses, rs, word):
    """按句子成分重排词典释义：谓语位优先 v.，主/宾位优先 n./adj.；分词按动词处理"""
    if len(senses) < 2:
        return senses
    verb_roles = sum(1 for r in rs if r in ("v", "cv"))
    noun_roles = sum(1 for r in rs if r in ("s", "o", "p", "cs", "co", "cp", "cs"))
    part = sum(1 for r in rs if r == "m")
    vre = re.compile(r"^(v|vt|vi|aux)\.", re.I)
    nre = re.compile(r"^(n|adj|prep|pron|num)\.", re.I)
    want_v = verb_roles > 0 or (part > 0 and rs and all(r == "m" for r in rs) and
                                re.search(r"(?:ing|ed|en|wn|lt|pt)$", word) is not None)
    want_n = noun_roles > 0 and not want_v
    if want_v and not vre.match(senses[0]):
        for i in range(1, len(senses)):
            if vre.match(senses[i]):
                return [senses[i], senses[0]]
    if want_n and vre.match(senses[0]) and not nre.match(senses[0]):
        for i in range(1, len(senses)):
            if nre.match(senses[i]):
                return [senses[i], senses[0]]
    return senses


# ---------- 语音：Edge 神经网络 TTS（比浏览器 speechSynthesis 自然得多） ----------
VOICE_US = "en-US-AndrewMultilingualNeural"
VOICE_UK = "en-GB-SoniaNeural"
RATE_SENT = "-6%"
RATE_PHRASE = "-8%"
AUDIO_DIR = os.path.join(OUT_DIR, "audio")


def synth_mp3(text, voice, rate, path):
    """合成一段语音到 path；失败返回 False（页面会自动退回系统语音）"""
    try:
        import asyncio
        import edge_tts

        async def run():
            comm = edge_tts.Communicate(text, voice, rate=rate)
            await asyncio.wait_for(comm.save(path), timeout=40)

        asyncio.run(run())
        return os.path.exists(path) and os.path.getsize(path) > 800
    except Exception:
        return False


def prune_audio():
    """删掉已经没有对应课程的音频目录；仍在 lessons/ 里的日子一律保留
    （往期页面要用旧音频，不能按天数滚掉，否则老页面静音）"""
    try:
        dirs = [d for d in os.listdir(AUDIO_DIR)
                if os.path.isdir(os.path.join(AUDIO_DIR, d))]
    except OSError:
        return
    les_dir = os.path.join(PROJECT, "lessons")
    for d in dirs:
        if os.path.exists(os.path.join(les_dir, d + ".json")):
            continue
        shutil.rmtree(os.path.join(AUDIO_DIR, d), ignore_errors=True)


def ensure_audio(lesson):
    """给整句与短语生成 mp3，文件名按内容哈希，重复构建不会重复请求"""
    date = lesson.get("date") or "misc"
    folder = os.path.join(AUDIO_DIR, date)
    os.makedirs(folder, exist_ok=True)
    stat = {"made": 0, "reused": 0, "failed": 0}

    def one(text, voice, rate):
        key = hashlib.sha1((voice + "|" + rate + "|" + text).encode("utf-8")).hexdigest()[:12]
        name = key + ".mp3"
        path = os.path.join(folder, name)
        if os.path.exists(path) and os.path.getsize(path) > 800:
            stat["reused"] += 1
        elif synth_mp3(text, voice, rate, path):
            stat["made"] += 1
            time.sleep(0.15)
        else:
            stat["failed"] += 1
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
            return None
        return "audio/%s/%s" % (date, name)

    for s in lesson.get("sentences", []):
        url = one(s["en"], VOICE_US, RATE_SENT)
        if url:
            s["audio"] = {"us": url}
    for p in lesson.get("phrases", []) or []:
        us = one(p["t"], VOICE_US, RATE_PHRASE)
        uk = one(p["t"], VOICE_UK, RATE_PHRASE)
        got = {k: v for k, v in (("us", us), ("uk", uk)) if v}
        if got:
            p["audio"] = got

    # 这个日期下被引用不到的 mp3 都是旧文本留下的，清掉，保证任何机器构建出的
    # audio/<日期>/ 内容一致（发布目录是整目录镜像，多出文件就成了差异）
    used = set()
    for s in lesson.get("sentences", []):
        if s.get("audio", {}).get("us"):
            used.add(os.path.basename(s["audio"]["us"]))
    for p in lesson.get("phrases", []) or []:
        for v in (p.get("audio") or {}).values():
            used.add(os.path.basename(v))
    for name in os.listdir(folder):
        if name.endswith(".mp3") and name not in used:
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                pass

    prune_audio()
    print("音频 新生成 %d / 复用 %d / 失败 %d" % (stat["made"], stat["reused"], stat["failed"]))
    return stat


def first_phone(phone):
    """取音标字段的第一种读法（去掉 ';' 分隔的变体）"""
    return str(phone or "").replace("；", ";").split(";")[0].strip()


def fill_missing_phones(lesson, words, cache, glosses, fetched):
    """给缺音标的词补音标：连字符复合词按各部件拼接，所有格按词尾清浊加 /s/ /z/ /ɪz/"""
    def lookup(part):
        nonlocal fetched
        if part in glosses and first_phone(glosses[part].get("phone")):
            return first_phone(glosses[part]["phone"])
        if part in words and first_phone(words[part].get("phone")):
            return first_phone(words[part]["phone"])
        entry = cache.get(part)
        if entry is None:
            entry = fetch_word(part)
            cache[part] = entry
            fetched += 1
            time.sleep(0.12)
        return first_phone((entry or {}).get("phone"))

    def possessive(phone):
        tail = phone.rstrip("）)").split("(")[0] if phone.endswith(")") and "(" in phone else phone
        if tail.endswith(("s", "z", "ʃ", "ʒ", "dʒ", "tʃ")):
            return phone + "ɪz"
        if tail.endswith(("p", "t", "k", "f", "θ")):
            return phone + "s"
        return phone + "z"

    for w in list(words.keys()):
        if first_phone(words[w].get("phone")):
            continue
        if "-" in w:
            parts = [p for p in w.split("-") if p]
            phones = [lookup(p) for p in parts]
            if phones and all(phones):
                words[w]["phone"] = " ".join(phones)
        elif w.endswith("'s") and len(w) > 2:
            base = lookup(w[:-2]) or lookup(w[:-1])
            if base:
                words[w]["phone"] = possessive(base)

    # 短语音标：把组成词的音标依次拼接（短语本身没有独立音标时）
    for p in lesson.get("phrases", []) or []:
        if first_phone(p.get("phone")):
            continue
        phones = []
        for m in TOKEN_RE.findall(p.get("t", "")):
            key = m.lower().replace("’", "'")
            ph = first_phone((words.get(key) or {}).get("phone"))
            if ph:
                phones.append(ph)
        if phones:
            p["phone"] = " ".join(phones)
    return fetched


def prepare(lesson, cache):
    """补齐释义与语音，返回 (lesson, tokens, unique, fetched)"""
    glosses = lesson.get("glosses", {})
    tokens = []
    for s in lesson["sentences"]:
        for m in TOKEN_RE.findall(s["en"]):
            tokens.append(m.lower().replace("’", "'"))
    unique = list(dict.fromkeys(tokens))

    words = {}
    fetched = 0
    roles = token_roles(lesson)
    for w in unique:
        if w in glosses:
            words[w] = glosses[w]
            continue
        if w in cache:
            entry = cache[w]
        else:
            entry = fetch_word(w)
            cache[w] = entry
            fetched += 1
            time.sleep(0.12)
        if entry.get("miss"):
            words[w] = {"phone": "", "senses": [], "lemma": ""}
        else:
            entry = dict(entry)
            cand = []
            for s in entry.get("senses", []):
                cs = clean_sense(s)
                if cs not in cand:
                    cand.append(cs)
            entry["senses"] = pick_senses(cand[:3], roles.get(w, []), w)[:2]
            words[w] = entry

    lesson["words"] = words
    fetched = fill_missing_phones(lesson, words, cache, glosses, fetched)
    lesson["words_count"] = len(tokens)
    lesson.setdefault("keywords", list(glosses.keys())[:8])
    lesson["keywords"] = [k for k in lesson["keywords"] if k in words]

    ensure_audio(lesson)
    return lesson, tokens, unique, fetched


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--project")]
    if not args:
        sys.exit("用法: python build_page.py lessons/YYYY-MM-DD.json [--project 项目目录]")
    lesson_path = args[0]
    if not os.path.isabs(lesson_path):
        lesson_path = os.path.join(PROJECT, lesson_path)
    with open(lesson_path, encoding="utf-8") as f:
        lesson = json.load(f)

    cache = load_cache()
    lesson, tokens, unique, fetched = prepare(lesson, cache)
    save_cache(cache)

    # 往期归档：每节课都出一份纯静态 JSON，页面切往期时先读它。
    # 云端 lessons.payload 是历史快照，可能停留在旧版式（没有从句标注），
    # 本地归档与当前部署同源同版本，才能保证「从句主谓宾」永远看得见。
    arch_dir = os.path.join(OUT_DIR, "archive")
    os.makedirs(arch_dir, exist_ok=True)
    archive = []
    les_dir = os.path.join(PROJECT, "lessons")
    for name in sorted(os.listdir(les_dir)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(les_dir, name)
        if os.path.abspath(path) == os.path.abspath(lesson_path):
            data = lesson
        else:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not data.get("words"):
                data, _, _, _ = prepare(data, cache)
                save_cache(cache)
        archive.append({"date": data["date"], "title": data.get("title", "")})
        with open(os.path.join(arch_dir, data["date"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    archive.sort(key=lambda x: x["date"], reverse=True)

    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    payload = json.dumps(lesson, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("__LESSON__", payload)
    html = html.replace("__ARCHIVE__", json.dumps(archive, ensure_ascii=False))
    # 版本号取课程日期而不是构建时刻：同样的 lessons/ 在任何机器上都产出同样的页面
    html = html.replace("__BUILD__", lesson.get("date") or "")

    cfg_path = os.path.join(PROJECT, "cloud_config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, encoding="utf-8") as f:
            cfg = json.load(f)
        html = html.replace("__PUBLIC_CONFIG__", json.dumps(cfg, ensure_ascii=False))
    else:
        html = html.replace("__PUBLIC_CONFIG__", "null")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)

    # 同一份合并后的课程数据，供云端 lessons 表导入与静态兜底
    lesson_out = os.path.join(OUT_DIR, "lesson.json")
    with open(lesson_out, "w", encoding="utf-8") as f:
        json.dump(lesson, f, ensure_ascii=False, indent=1)

    missing = [w for w, v in lesson["words"].items() if not v.get("senses")]

    # 成分标注自检：拼接必须与原文逐字一致，否则页面会退回无色块版本
    marked, broken, fat_c = 0, [], []
    for i, s in enumerate(lesson["sentences"], 1):
        ps = s.get("parse")
        if not ps:
            continue
        if "".join(x.get("t", "") for x in ps) != s["en"]:
            broken.append(str(i))
            continue
        marked += 1
        # `c` 只该装引导词（that / if / when…）；超过 3 个词说明从句没拆出从主/从谓/从宾
        if any(x.get("r") == "c" and len((x.get("t") or "").split()) > 3 for x in ps):
            fat_c.append(str(i))

    # 并列/转折连词必须自己单独成块（r=cc），不许并进主语/谓语块
    # 反例：`but they` 合成一块标成主语 → 页面显示「主but they」，主语标签跑到连词前面
    # 正例：`but `(cc) + `they `(s) → 显示「连but 主they」
    fat_conj = []
    for i, s in enumerate(lesson["sentences"], 1):
        for x in s.get("parse") or []:
            if x.get("r") == "cc":
                continue
            t = (x.get("t") or "").strip()
            if re.match(r"(?i)(and|but|or|yet|nor)\b", t):
                fat_conj.append("%s 句「%s…」" % (i, t[:16]))
                break

    print("写出: %s" % out)
    print("句子 %d 句 / 正文 %d 词 / 释义 %d 词 / 新请求 %d 个"
          % (len(lesson["sentences"]), len(tokens), len(unique) - len(missing), fetched))
    print("语法标注 %d/%d 句" % (marked, len(lesson["sentences"])))
    if missing:
        print("缺释义: " + ", ".join(missing))
    if broken:
        print("警告: 第 %s 句的 parse 与原文对不上，页面会回退成无色块（原文不受影响）" % "、".join(broken))
    if fat_c:
        print("警告: 第 %s 句的 `c` 段太长（从句整块没拆），应把从句内部拆成 cs/cv/co，"
              "`c` 只留着装 that/if/when 这类引导词" % "、".join(fat_c))
    if fat_conj:
        print("警告: 连词没单独成块（%s）——and/but/or/yet/nor 必须单独一块标 r=cc，"
              "主语从前面的名词开始，别把连词并进主语" % "、".join(fat_conj))


if __name__ == "__main__":
    main()
