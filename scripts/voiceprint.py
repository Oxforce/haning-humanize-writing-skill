#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Haning
"""从作者 UTF-8 样文生成低风险、带置信度的声纹画像初稿。"""

import argparse
import importlib.util
import io
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check", HERE / "check.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

VERSION = "0.4.1"
MIN_USABLE_CHARS = 1000
HIGH_CONFIDENCE_CHARS = 5000

TURNS = [
    "说白了", "其实", "老实说", "坦白讲", "话说回来", "换句话说", "简单说",
    "说到底", "反过来说", "严格说", "某种意义上", "我觉得", "在我看来",
    "不过", "然而", "所以", "因此", "于是",
]
SPOKEN = r"(其实|说白了|挺|蛮|反正|干脆|压根|到头来|一下子|好多|没准|凑合)"


def load(paths):
    chunks = []
    for path in paths:
        with io.open(path, "r", encoding="utf-8") as handle:
            chunks.append(handle.read())
    return "\n\n".join(chunks)


def usage_label(count, chars, dense_threshold, min_common_count=3):
    if count == 0:
        return "几乎不用"
    density = count / max(chars, 1) * 1000
    if count >= min_common_count and density > dense_threshold:
        return "常用"
    if count == 1:
        return "偶见"
    return "少用"


def profile_text(raw, sample_count=1):
    body = check.strip_noise(raw)
    chars = len(re.sub(r"\s", "", body)) or 1
    mean, cv = check.sentence_stats(body)
    sentences = [s for s in re.split(r"[。！？!?]", re.sub(r"\s+", "", body)) if len(s) >= 2]

    if chars < MIN_USABLE_CHARS:
        confidence = "低"
    elif chars >= HIGH_CONFIDENCE_CHARS and sample_count >= 2:
        confidence = "高"
    else:
        confidence = "中"

    if mean and mean < 22 and cv < 0.5:
        habit = "短促"
    elif mean and mean >= 34:
        habit = "绵长"
    else:
        habit = "混合"

    dash = len(re.findall(r"—+", body))
    dash_per_1000 = round(dash / chars * 1000, 2)
    parens = len(re.findall(r"[（(][^）)]{1,60}[）)]", body))
    paren_per_1000 = round(parens / chars * 1000, 2)
    semicolons = len(re.findall(r"[；;]", body))

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body)
                  if p.strip() and not p.startswith("#")]
    heads = [re.split(r"[，。！？、；：]", p, 1)[0][:14] for p in paragraphs[:6]]
    heads = [head for head in heads if head]
    question_heads = sum(1 for p in paragraphs if re.match(r"[^。！？\n]{0,20}[？?]", p))

    turn_counts = sorted(((word, len(re.findall(word, body))) for word in TURNS),
                         key=lambda item: (-item[1], item[0]))
    habits = [{"text": word, "count": count} for word, count in turn_counts if count >= 2][:6]
    candidates = [{"text": word, "count": count} for word, count in turn_counts if count == 1][:6]

    spoken = len(re.findall(SPOKEN, body))
    spoken_per_1000 = spoken / chars * 1000
    if spoken >= 3 and spoken_per_1000 > 3:
        tier = "口语"
    elif spoken == 0 and chars >= MIN_USABLE_CHARS:
        tier = "书面"
    else:
        tier = "之间"

    return {
        "confidence": confidence,
        "sample_chars": chars,
        "sample_sentences": len(sentences),
        "sample_files": sample_count,
        "sentence_mean": mean,
        "sentence_cv": cv,
        "sentence_habit": habit,
        "wording_tier": tier,
        "spoken_per_1000": round(spoken_per_1000, 2),
        "dash_count": dash,
        "dash_per_1000": dash_per_1000,
        "paren_count": parens,
        "paren_per_1000": paren_per_1000,
        "paren_use": usage_label(parens, chars, 3),
        "semicolon_count": semicolons,
        "semicolon_use": usage_label(semicolons, chars, 1.5),
        "paragraph_heads": heads,
        "question_heads": question_heads,
        "turn_habits": habits,
        "turn_candidates": candidates,
    }


def print_profile(profile):
    print("## 声纹画像（自动初稿，需人工确认）")
    print()
    print("- 置信度：%s（%d 字 / %d 句 / %d 个文件）" %
          (profile["confidence"], profile["sample_chars"], profile["sample_sentences"],
           profile["sample_files"]))
    print("- 句长：均值 %s 字 ｜ CV %s ｜ 暂判：%s" %
          (profile["sentence_mean"], profile["sentence_cv"], profile["sentence_habit"]))
    print("- 用词档位：暂判 %s（口语标记 %.2f/千字）" %
          (profile["wording_tier"], profile["spoken_per_1000"]))
    print("- 标点：破折号 %d 次（%.2f/千字）｜括号 %s（%d 次）｜分号 %s（%d 次）" %
          (profile["dash_count"], profile["dash_per_1000"], profile["paren_use"],
           profile["paren_count"], profile["semicolon_use"], profile["semicolon_count"]))
    print("- 段落开头取样：%s%s" %
          ("；".join(profile["paragraph_heads"]),
           "；含设问 %d 处" % profile["question_heads"] if profile["question_heads"] else ""))
    habits = "、".join("%s×%d" % (item["text"], item["count"])
                        for item in profile["turn_habits"])
    print("- 稳定惯用转折：%s" % (habits or "样本中未见重复证据"))
    if profile["turn_candidates"]:
        candidates = "、".join(item["text"] for item in profile["turn_candidates"])
        print("- 单次候选（不得直接当声纹）：%s" % candidates)
    print()
    if profile["confidence"] == "低":
        print("> 样本不足 1000 字：只把本画像用于提问，不要直接模仿。建议补充 1–2 篇完整样文。")
    else:
        print("> 画像仍需作者确认；统计共现不等于写作偏好。")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="从作者样文生成带置信度的声纹画像。")
    parser.add_argument("files", nargs="+", help="UTF-8 样文，可提供多个")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--version", action="version", version=VERSION)
    return parser, parser.parse_args(argv)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser, args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        raw = load(args.files)
    except FileNotFoundError as exc:
        parser.error("找不到文件：%s" % exc.filename)
    except UnicodeDecodeError:
        parser.error("样文不是 UTF-8；请先转换编码后重试。")
    except OSError as exc:
        parser.error("读取失败：%s" % exc)

    profile = profile_text(raw, len(args.files))
    if args.json:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        print_profile(profile)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
