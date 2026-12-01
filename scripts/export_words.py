"""把云端生词本导出成 README 里的生词总表 + 本地快照 words_snapshot.json

用法:
    python scripts/export_words.py [--project .]

生词本存在云端（word_book 表，device_id 固定），所以任何一台电脑打开页面
看到的都是同一本生词本。这个脚本只是把它抄一份到仓库里，便于离线翻看、
也便于新电脑下载后立刻知道之前收藏过哪些词。
"""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

OWNER_ID = "daily-english-reader-owner"
POS_RE = re.compile(r"^(n|v|vt|vi|adj|adv|prep|conj|pron|num|art|int|abbr)\.\s*", re.I)
PAREN_END = re.compile(r"（[^）]*）\s*$")
PAREN_ANY = re.compile(r"（[^）]*）")
BEGIN = "<!-- WORDS:BEGIN -->"
END = "<!-- WORDS:END -->"


def api(project, path):
    cfg = json.load(open(os.path.join(project, "cloud_config.json"), encoding="utf-8"))
    url = cfg["endpoint"].rstrip("/") + "/.cloud/database/rest/v1/" + path
    req = urllib.request.Request(url, headers={
        "x-wb-webapp-access-key": cfg["publishableKey"],
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_words(project):
    q = ("word_book?select=word,phone,senses,lesson_date,created_at"
         "&device_id=eq." + urllib.parse.quote(OWNER_ID) +
         "&order=lesson_date.desc,created_at.asc")
    return api(project, q)


def brief(senses, limit=46):
    """取第一条释义：去词性，保留括号里的语境提示（那往往是这个词在本期的特别用法）"""
    if not senses:
        return ""
    s = POS_RE.sub("", str(senses[0]).strip())
    s = re.sub(r"（([^）]{28,})）", "", s)   # 只砍过长的括号
    s = s.split("；")[0].strip(" ，,。")
    return s[:limit] + ("…" if len(s) > limit else "")


def render(words):
    if not words:
        return "_还没有收藏任何生词。_\n"
    by_date = {}
    for w in words:
        d = str(w.get("lesson_date") or "")[:10] or "未标日期"
        by_date.setdefault(d, []).append(w)
    out = []
    total = len(words)
    out.append("共 **%d** 个词，按课程日期倒序。这一节由 `scripts/export_words.py` 自动生成，不需要手动维护。\n"
               % total)
    for d in sorted(by_date, reverse=True):
        out.append("\n**%s**（%d 词）\n" % (d, len(by_date[d])))
        out.append("| 词 | 音标 | 释义 |")
        out.append("|---|---|---|")
        for w in by_date[d]:
            word = str(w.get("word", "")).strip()
            phone = str(w.get("phone") or "").strip() or "—"
            zh = brief(w.get("senses")) or "—"
            out.append("| %s | /%s/ | %s |" % (word, phone.strip("/"), zh.replace("|", "/")))
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=".")
    ap.add_argument("--no-readme", action="store_true", help="只写快照，不改 README")
    args = ap.parse_args()
    project = os.path.abspath(args.project)

    try:
        words = fetch_words(project)
    except Exception as e:
        sys.exit("拉取云端生词失败: %s" % e)

    words.sort(key=lambda w: (str(w.get("lesson_date") or ""), str(w.get("created_at") or "")),
               reverse=True)
    snap = os.path.join(project, "words_snapshot.json")
    with open(snap, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)
    print("快照: %s (%d 词)" % (snap, len(words)))

    if args.no_readme:
        return
    readme = os.path.join(project, "README.md")
    if not os.path.exists(readme):
        print("没有 README.md，跳过替换")
        return
    html = open(readme, encoding="utf-8").read()
    if BEGIN not in html or END not in html:
        print("README 缺少 %s / %s 标记，跳过替换" % (BEGIN, END))
        return
    head, rest = html.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    open(readme, "w", encoding="utf-8", newline="\n").write(
        head + BEGIN + "\n\n" + render(words) + "\n" + END + tail)
    print("README 已刷新：%s" % readme)


if __name__ == "__main__":
    main()
