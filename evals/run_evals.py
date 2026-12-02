#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
"""固定样文回归：检查检出、误伤、语体覆盖、行号与声纹置信度。"""

import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_module("check", ROOT.parent / "scripts" / "check.py")
voiceprint = load_module("voiceprint", ROOT.parent / "scripts" / "voiceprint.py")
FIX = ROOT / "fixtures"


def has(items, substring):
    return any(substring in item for item in items)


def has_match(result, category, line=None):
    return any(item["category"] == category and (line is None or item["line"] == line)
               for item in result["matches"])


# (文件, 白名单, 语体, [(说明, 判定 result->bool)])
CASES = [
    ("ai_zh.md", (), "blog", [
        ("套式短语报中风险", lambda r: has(r["mid"], "套式短语")),
        ("套式短语≥6类", lambda r: len(r["zh_hits"]) >= 6),
        ("聊天残留报高风险", lambda r: has(r["high"], "聊天残留")),
        ("emoji只报提示", lambda r: has(r["tips"], "emoji") and not has(r["high"], "emoji")),
        ("破折号高密度只报提示", lambda r: has(r["tips"], "破折号") and not has(r["mid"], "破折号")),
        ("连续对称句命中", lambda r: has(r["mid"], "连续对称")),
        ("加粗标签命中", lambda r: has(r["mid"], "加粗标签")),
        ("空洞评价首尾两式≥2", lambda r: r["hollow"] >= 2),
        ("单组其一其二不误报", lambda r: r["ordinal_groups"] == 1 and not has(r["mid"], "其一")),
        ("命中带原文行号", lambda r: has_match(r, "套式短语", 3)),
    ]),
    ("edge.md", (), "general", [
        ("四连不计作三项列举", lambda r: r["triples"] == 1),
        ("两组其一其二报中风险", lambda r: r["ordinal_groups"] == 2 and has(r["mid"], "其一")),
        ("单个—计入破折号", lambda r: r["dash"] >= 1),
        ("术语英文括号==3", lambda r: r["term_paren"] == 3),
        ("以下是段首提示", lambda r: r["yixia"] == 1 and has(r["tips"], "以下是")),
    ]),
    ("gongwen.md", (), "general", [
        ("公文样文无高风险", lambda r: len(r["high"]) == 0),
        ("通用语体提示一是二是", lambda r: has(r["mid"], "一是")),
    ]),
    ("gongwen.md", (), "official", [
        ("公文语体不把一是二是列为中风险", lambda r: not has(r["mid"], "一是")),
        ("公文语体明确默认保留", lambda r: has(r["tips"], "默认保留")),
    ]),
    ("gongwen.md", ("一是",), "general", [
        ("白名单可豁免一是二是", lambda r: not has(r["mid"], "一是")),
    ]),
    ("human_clean.md", (), "blog", [
        ("真人写作无高风险", lambda r: len(r["high"]) == 0),
        ("真人写作无套式中风险", lambda r: not has(r["mid"], "套式短语")),
        ("单个破折号不提示高密度", lambda r: not has(r["tips"], "破折号")),
        ("句长不判均匀", lambda r: r["sent_cv"] >= check.SENT_CV_REVIEW),
        ("第一人称保留", lambda r: r["first_person"] >= 5),
    ]),
    ("mixed_cn_en.md", (), "general", [
        ("英文模式词成串报提示", lambda r: has(r["tips"], "英文模式词")),
        ("中文部分无高风险", lambda r: len(r["high"]) == 0),
        ("英文命中给出第3行", lambda r: has_match(r, "英文模式词", 3)),
    ]),
    ("false_positive.md", (), "academic", [
        ("引用表格代码内套式短语不计", lambda r: len(r["zh_hits"]) == 0),
        ("带引用的研究表明豁免", lambda r: r["vague_passive"] == 0),
    ]),
    ("context_legit.md", (), "academic", [
        ("正当上下文无高风险", lambda r: len(r["high"]) == 0),
        ("正当上下文无中风险", lambda r: len(r["mid"]) == 0),
        ("三个上下文词仍可见", lambda r: sum(r["soft_hits"].values()) == 3),
        ("否定中的毋庸置疑只作提示", lambda r: has_match(r, "上下文词", 7)),
    ]),
]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    total = passed = 0
    failed = []
    for filename, whitelist, genre, checks in CASES:
        result = check.analyze(str(FIX / filename), whitelist, genre)
        suffix = " [语体:%s%s]" % (genre, ",白名单:%s" % ",".join(whitelist) if whitelist else "")
        tag = filename + suffix
        print("\n== %s" % tag)
        for label, assertion in checks:
            total += 1
            try:
                ok = bool(assertion(result))
            except Exception as exc:
                ok, label = False, label + " (异常:%s)" % exc
            print("  %s %s" % ("PASS" if ok else "FAIL", label))
            if ok:
                passed += 1
            else:
                failed.append("%s → %s" % (tag, label))

    raw = (FIX / "human_clean.md").read_text(encoding="utf-8")
    profile = voiceprint.profile_text(raw, sample_count=1)
    voice_checks = [
        ("短样本置信度为低", profile["confidence"] == "低"),
        ("单个分号只算偶见", profile["semicolon_use"] == "偶见"),
        ("单次转折不判稳定习惯", not profile["turn_habits"]),
        ("单次转折保留为候选", len(profile["turn_candidates"]) >= 1),
    ]
    print("\n== voiceprint / human_clean.md")
    for label, ok in voice_checks:
        total += 1
        print("  %s %s" % ("PASS" if ok else "FAIL", label))
        if ok:
            passed += 1
        else:
            failed.append("voiceprint → %s" % label)

    print("\n---\n通过 %d/%d" % (passed, total))
    if failed:
        print("回归失败：")
        for failure in failed:
            print("  - " + failure)
        return 1
    print("全部通过。")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
