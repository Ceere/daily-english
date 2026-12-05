#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按日期顺序重建全部课程，一条命令复现整个 site/。

`lessons/*.json` 是唯一的内容来源：解析释义用仓库里的 dict_cache.json（已入库），
往期归档由脚本扫描 lessons/ 生成，语音按「文本+音色+语速」的哈希命名并按需合成。
所以任何一台电脑 clone 下来跑这个脚本，都得到同样的页面、同样的往期、同样的音频
文件名；缺的只是本机重新合成的 mp3 字节。

用法：
  python scripts/build_all.py            # 全部重建，最后 index.html 是最新一期
  python scripts/build_all.py 2026-12-05 # 只重建指定日期（其余不动）
"""
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LES = os.path.join(REPO, "lessons")
BUILD = os.path.join(REPO, "scripts", "build_page.py")


def build_one(date):
    path = os.path.join(LES, date + ".json")
    proc = subprocess.run([sys.executable, BUILD, path, "--project", REPO],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        return {"date": date, "ok": False, "issues": [(text.strip().splitlines() or ["构建失败"])[-1]]}

    words = re.search(r"正文 (\d+) 词 / 释义 (\d+) 词", text)
    marked = re.search(r"语法标注 (\d+)/(\d+) 句", text)
    audio = re.search(r"音频 新生成 (\d+) / 复用 (\d+) / 失败 (\d+)", text)
    issues = []
    if marked and marked.group(1) != marked.group(2):
        issues.append("语法标注 %s/%s" % (marked.group(1), marked.group(2)))
    if "缺释义" in text:
        issues.append("缺释义" + text.split("缺释义", 1)[1].splitlines()[0].strip(":： "))
    for line in text.splitlines():
        if line.startswith("警告"):
            issues.append(line.replace("警告: ", "")[:40])
            break
    if audio and audio.group(3) != "0":
        issues.append("语音失败 %s 条" % audio.group(3))
    return {
        "date": date,
        "ok": not issues,
        "words": words.group(1) if words else "?",
        "marked": ("%s/%s" % (marked.group(1), marked.group(2))) if marked else "?",
        "audio_new": audio.group(1) if audio else "?",
        "issues": issues,
    }


def main():
    if not os.path.isdir(LES):
        sys.exit("找不到 lessons/，在仓库根目录执行")
    dates = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(LES) if f.endswith(".json"))
    if not dates:
        sys.exit("lessons/ 是空的")

    rows, bad = [], []
    for date in dates:
        r = build_one(date)
        rows.append(r)
        flag = "OK " if r["ok"] else "!! "
        print("%s%s  %s 词  标注 %s  新音频 %s%s" % (
            flag, date, r.get("words", "?"), r.get("marked", "?"), r.get("audio_new", "?"),
            "" if r["ok"] else "  ←  " + "；".join(r["issues"])))
        if not r["ok"]:
            bad.append(date)

    with open(os.path.join(REPO, "history.md"), encoding="utf-8") as f:
        history = f.read()
    lesson_data = {}
    for date in dates:
        with open(os.path.join(LES, date + ".json"), encoding="utf-8") as f:
            lesson_data[date] = json.load(f)
    absent = [d for d in lesson_data if d not in history]
    if absent:
        print("注意: %s 还没写进 history.md（正常，除非要当成已发）" % "、".join(absent))

    print("\n共 %d 期，通过 %d，问题 %d" % (len(rows), len(rows) - len(bad), len(bad)))
    if bad:
        print("有问题: %s" % "、".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
