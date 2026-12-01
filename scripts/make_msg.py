#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按固定版式生成企业微信 markdown 消息，写成 msg.json。

只负责拼内容、不负责发送——发送用 CLI：
    wecom-cli message aibot send --json "$(cat msg.json)"

用法:
    python scripts/make_msg.py --lesson lessons/2026-12-01.json \
        --link "https://xxx.app.workbuddy.host/?sharecode=XXX" \
        --chat-id "wo..." --project .

生词那一行自动取 lesson 的 keywords，并用 glosses 里的第一条中文释义（去掉词性前缀）。
"""
import argparse
import json
import os
import re

POS_RE = re.compile(r"^(n\.|v\.|vt\.|vi\.|adj\.|adv\.|prep\.|conj\.|pron\.|num\.|art\.|int\.|abbr\.)\s*", re.I)
PAREN_END = re.compile(r"[（(][^）)]*[）)]\s*$")
PAREN_HEAD = re.compile(r"^[（(][^）)]{1,10}[）)]")


def brief(sense, limit=12):
    """把一条释义压成消息里能一眼读完的短句：去词性、去括号说明、截到第一个顿号"""
    s = POS_RE.sub("", (sense or "").strip())
    # 括号没闭合（说明里带分号被截断）时，从第一个左括号起全部丢掉
    if s.count("（") > s.count("）"):
        s = s[:s.index("（")]
    for _ in range(3):
        s2 = PAREN_END.sub("", s).strip()
        if s2 == s:
            break
        s = s2
    s = PAREN_HEAD.sub("", s).strip()
    s = re.split(r"[；，;]", s)[0]
    s = s.split("、")[0].strip(" ，,。")
    return s[:limit]


def word_count(lesson):
    if lesson.get("words_count"):
        return lesson["words_count"]
    return sum(len(re.findall(r"[A-Za-z][A-Za-z'’\-]*", s["en"])) for s in lesson["sentences"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lesson", required=True, help="lessons/YYYY-MM-DD.json")
    ap.add_argument("--link", required=True, help="发布后的分享链接")
    ap.add_argument("--chat-id", required=True, help="企业微信 chat_id（授权人 ID）")
    ap.add_argument("--project", default=".", help="项目目录")
    ap.add_argument("--out", default="msg.json", help="输出文件名")
    args = ap.parse_args()

    path = args.lesson
    if not os.path.isabs(path):
        path = os.path.join(os.path.abspath(args.project), path)
    with open(path, encoding="utf-8") as f:
        lesson = json.load(f)

    glosses = lesson.get("glosses", {})
    words = lesson.get("words", {})
    parts = []
    for k in lesson.get("keywords", []):
        d = glosses.get(k) or words.get(k) or {}
        senses = d.get("senses") or []
        zh = brief(senses[0]) if senses else ""
        parts.append(("%s %s" % (k, zh)).strip())

    # 来源 "CBC · 2026-11-30" → "CBC（2026-11-30）"
    src = lesson.get("source", "")
    if " · " in src:
        name, when = src.split(" · ", 1)
        src = "%s（%s）" % (name.strip(), when.strip())

    content = """**📖 Daily English · {date} · {topic_short}**

**今日短文：{title}**
{words} 词 · 来源 {source}

**读法**：句中用彩色小块标出主谓宾与从句，点任意单词立刻弹出音标和中文释义、同时自动发音（可切美音/英音）；每段可展开译文与语法，工具栏「朗读」听整句。

👉 {link}

**先看一眼**
{first}

**本课生词**
{kw}""".format(
        date=lesson.get("date", ""),
        topic_short=(lesson.get("topic", "").split(" ")[0] or "阅读"),
        title=lesson.get("title", ""),
        words=word_count(lesson),
        source=src,
        link=args.link,
        first=lesson["sentences"][0]["en"],
        kw=" · ".join(parts),
    )

    payload = {"chat_id": args.chat_id, "msg_type": "markdown",
               "markdown": {"content": content}}
    out = os.path.join(os.path.abspath(args.project), args.out)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print("写出 %s（%d 字）" % (out, len(content)))
    print("发送: wecom-cli message aibot send --json \"$(cat %s)\"" % args.out)


if __name__ == "__main__":
    main()
