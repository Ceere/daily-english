#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把仓库里的 site/ 同步到固定的发布目录。

固定分享链接绑定在最早那个应用上，而应用的发布目录是
C:/Users/14024/WorkBuddy/2026-11-22-16-48-47/.workbuddy/english-daily/site
——从别的目录发布会被当成新应用、换掉链接。所以每次构建完先跑这个脚本，
再从发布目录发布。

用法: python scripts/publish_sync.py
"""
import os
import shutil

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
DST = r"C:\Users\14024\WorkBuddy\2026-11-22-16-48-47\.workbuddy\english-daily\site"

KEEP = ("index.html", "lesson.json", "archive", "audio")


def main():
    if not os.path.isdir(SRC):
        raise SystemExit("没有 site/，先跑 build_page.py")
    os.makedirs(DST, exist_ok=True)
    for name in os.listdir(DST):
        if name in KEEP:
            continue
        p = os.path.join(DST, name)
        shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    for name in KEEP:
        s, d = os.path.join(SRC, name), os.path.join(DST, name)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        elif os.path.exists(s):
            shutil.copy2(s, d)
    print("synced -> %s (%d bytes index.html)" % (DST, os.path.getsize(os.path.join(DST, "index.html"))))


if __name__ == "__main__":
    main()
