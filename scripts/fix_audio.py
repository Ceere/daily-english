#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""补齐某节课缺失的整句/短语语音，并把音频路径写回 lesson JSON。

edge-tts 偶发返回 NoAudioReceived（多为瞬时故障），build_page.py 只试一个声线，
失败就不写 audio 字段、页面退回系统语音。本脚本按声线列表逐个重试，成功后写回
lesson JSON，再跑一次 build_page.py 即固化进页面。

用法:
    python scripts/fix_audio.py --date 2026-12-01 [--project .]
"""
import argparse
import asyncio
import hashlib
import json
import os

import edge_tts

US_TRY = ["en-US-AndrewMultilingualNeural", "en-US-AvaMultilingualNeural",
          "en-US-BrianMultilingualNeural", "en-US-GuyNeural"]
UK_TRY = ["en-GB-SoniaNeural", "en-GB-RyanNeural", "en-GB-LibbyNeural"]
RATE_SENT = "-6%"
RATE_PHRASE = "-8%"


def synth(text, voice, rate, path):
    async def run():
        c = edge_tts.Communicate(text, voice, rate=rate)
        await asyncio.wait_for(c.save(path), timeout=40)

    try:
        asyncio.run(run())
        return os.path.exists(path) and os.path.getsize(path) > 800
    except Exception as e:
        print("   fail", voice, type(e).__name__, str(e)[:60])
        return False


def pick(text, voices, rate, folder, date):
    for v in voices:
        key = hashlib.sha1((v + "|" + rate + "|" + text).encode("utf-8")).hexdigest()[:12]
        name = key + ".mp3"
        path = os.path.join(folder, name)
        if os.path.exists(path) and os.path.getsize(path) > 800:
            return "audio/%s/%s" % (date, name), v
        if synth(text, v, rate, path):
            return "audio/%s/%s" % (date, name), v
        if os.path.exists(path):
            os.remove(path)
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="课程日期，如 2026-12-01")
    ap.add_argument("--project", default=".", help="项目目录（含 lessons/ 与 site/）")
    args = ap.parse_args()

    project = os.path.abspath(args.project)
    date = args.date
    folder = os.path.join(project, "site", "audio", date)
    os.makedirs(folder, exist_ok=True)

    lesson_path = os.path.join(project, "lessons", date + ".json")
    with open(lesson_path, encoding="utf-8") as f:
        lesson = json.load(f)

    for i, s in enumerate(lesson["sentences"], 1):
        if s.get("audio", {}).get("us"):
            print("S%d 已有" % i)
            continue
        url, v = pick(s["en"], US_TRY, RATE_SENT, folder, date)
        print("S%d ->" % i, v, url)
        if url:
            s.setdefault("audio", {})["us"] = url

    for p in lesson.get("phrases", []):
        a = p.setdefault("audio", {})
        if not a.get("us"):
            url, v = pick(p["t"], US_TRY, RATE_PHRASE, folder, date)
            print("P us", p["t"], "->", v, url)
            if url:
                a["us"] = url
        if not a.get("uk"):
            url, v = pick(p["t"], UK_TRY, RATE_PHRASE, folder, date)
            print("P uk", p["t"], "->", v, url)
            if url:
                a["uk"] = url

    with open(lesson_path, "w", encoding="utf-8") as f:
        json.dump(lesson, f, ensure_ascii=False, indent=1)
    print("已写回", lesson_path)
    print("下一步：再运行 build_page.py 把音频固化进页面")


if __name__ == "__main__":
    main()
