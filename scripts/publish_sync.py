#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把仓库里的 site/ 同步到「本机固定的发布目录」。

平台按「本地目录」认应用：同一个目录反复发布，分享链接不变；换一个目录发布就会
新建一个应用、换掉链接。所以发布目录必须固定，而且**绝不能是仓库里的 site/**——
仓库换个 clone 位置、或换台电脑，路径就变了，链接会跟着变。

发布目录记在本机的一个固定位置（跟仓库无关，删库重 clone 也不丢）：
    ~/.workbuddy/english-daily-publish/publish_dir.txt
没记过就用同目录下的 site/。

目录选择顺序：
1. `--dir` 参数（会重置绑定，换链接）
2. 环境变量 DAILY_ENGLISH_PUBLISH_DIR
3. `~/.workbuddy/english-daily-publish/publish_dir.txt` 里记的路径
4. 默认 `~/.workbuddy/english-daily-publish/site`

用法：
  python scripts/publish_sync.py              # 同步 site/ 过去，并打印发布目录
  python scripts/publish_sync.py --show       # 只看当前发布目录，不复制
  python scripts/publish_sync.py --dir 新目录  # 重置绑定（会换链接，慎用）
"""
import argparse
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "site")
HOME_STATE = os.path.join(os.path.expanduser("~"), ".workbuddy",
                          "english-daily-publish")
STATE = os.path.join(HOME_STATE, "publish_dir.txt")
DEFAULT_DST = os.path.join(HOME_STATE, "site")


def resolve(cli_dir=None):
    """返回 (发布目录, 来源说明)"""
    if cli_dir:
        return os.path.abspath(os.path.expanduser(cli_dir)), "--dir"
    env = os.environ.get("DAILY_ENGLISH_PUBLISH_DIR")
    if env:
        return os.path.abspath(os.path.expanduser(env)), "环境变量"
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            saved = f.read().strip()
        if saved:
            return os.path.abspath(os.path.expanduser(saved)), "本机记录"
    return DEFAULT_DST, "默认"


def save_state(path):
    os.makedirs(HOME_STATE, exist_ok=True)
    old = None
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            old = f.read().strip()
    if old and os.path.normcase(os.path.abspath(old)) == os.path.normcase(path):
        return
    with open(STATE, "w", encoding="utf-8") as f:
        f.write(path + "\n")


def same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def mirror(src, dst):
    """把 src 完全镜像到 dst（多余文件删掉）"""
    os.makedirs(dst, exist_ok=True)
    wanted = set()
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        for name in files:
            r = (name if rel == "." else os.path.join(rel, name)).replace("\\", "/")
            wanted.add(r)
            target = os.path.join(dst, r)
            os.makedirs(os.path.dirname(target) or dst, exist_ok=True)
            shutil.copy2(os.path.join(root, name), target)
    for root, dirs, files in os.walk(dst, topdown=False):
        rel = os.path.relpath(root, dst)
        for name in files:
            r = (name if rel == "." else os.path.join(rel, name)).replace("\\", "/")
            if r not in wanted:
                os.remove(os.path.join(root, name))
        if rel != "." and not os.listdir(root):
            os.rmdir(root)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="指定发布目录（会换掉应用绑定，慎用）")
    ap.add_argument("--show", action="store_true", help="只打印当前发布目录")
    a = ap.parse_args()

    dst, how = resolve(a.dir)
    if same(dst, SRC):
        sys.exit("发布目录不能是仓库里的 site/：平台会当成另一个应用，链接就变了。\n"
                 "用 --dir 指定一个仓库之外的固定目录。")
    if a.show:
        print(dst)
        return
    if not os.path.isdir(SRC):
        sys.exit("没有 site/，先跑 python scripts/build_page.py lessons/<日期>.json")
    mirror(SRC, dst)
    save_state(dst)
    print("发布目录（%s）: %s" % (how, dst))
    print("同步完成: index.html %d 字节" % os.path.getsize(os.path.join(dst, "index.html")))


if __name__ == "__main__":
    main()
