#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Haning
"""中文行文模式检查器 v0.4.1。

这是用于人工修订的启发式工具，不判断作者身份，也不预测或优化第三方
AI 检测器分数。运行时只使用 Python 标准库。
"""

import argparse
import io
import json
import re
import statistics
import sys

VERSION = "0.4.1"

# 套式表达：默认列为中风险审阅项，不是“出现即删”。
ZH_PHRASES = [
    "值得注意的是", "值得一提的是", "需要指出", "需要说明的是", "需要澄清",
    "综上所述", "总而言之", "归根结底", "概言之", "不难发现", "由此可见",
    "众所周知", "让我们", "展望未来", "未来可期",
    "一方面.{0,30}另一方面", "不仅.{0,20}更", "不仅.{0,20}而且", "既是.{0,20}也是",
]

# 上下文词：正当用法多，只给提示。
ZH_SOFT = [
    "本质上", "底层逻辑", "真正的问题在于", "某种程度上", "在这个意义上",
    "毋庸置疑", "赋能", "抓手", "说到底", "闭环", "颗粒度", "打法", "心智",
    "势能", "至关重要", "不可或缺",
]

# 明确的助手对话残留：正文中通常需要处理，引文仍需人工确认。
CHAT_RESIDUE = [
    "希望这对你有帮助", "希望对你有帮助", "如果你需要，我可以", "让我知道",
    "以上就是", "Great question", "I hope this helps", "Let me know if",
    "Would you like me to",
]

EN_VOCAB = [
    r"\bdelve\b", r"\btapestry\b", r"\btestament\b", r"\bunderscor\w*",
    r"\bshowcas\w*", r"\bpivotal\b", r"\bmoreover\b", r"\bfurthermore\b",
    r"\bseamless\b", r"\btransformative\b", r"\bgroundbreaking\b", r"\bnestled\b",
    r"\bboasts\b", r"\bfoster\w*\b", r"\bgarner\w*\b", r"\bintricate\b",
]

HOLLOW_PATTERNS = [
    r"[，,][^。！？\n]{0,14}(?:体现了|彰显了|凸显了|反映了|昭示着|印证了)[^。！？\n]{0,24}[。！？]",
    r"(?:^|[。！？])这(?:体现|彰显|反映|凸显)了",
]
VAGUE_PASSIVE = ["被广泛认为", "据观察", "被认为是", "有观点认为", "研究表明(?![^。]{0,15}[（(])"]
NEG_PARALLEL = r"不是[^。，\n]{2,20}，而是|不仅仅是[^。，\n]{2,20}，更是"
ORDINAL = r"其一[，、]"
YIS = r"一是[^。\n]{0,50}二是"
INLINE_HEADER = re.compile(r"^\s*(?:[-*]\s+)?\*\*[^*\n]{1,24}[：:。]\*\*", re.M)
TERM_PAREN = re.compile(r"[一-鿿]\s*[（(][A-Za-z][^）)]{0,40}[）)]")
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF☀-➿⬀-⯿]")
DUNHAO_RUN = re.compile(r"(?:[一-鿿]{1,6}、){2,}[一-鿿]{1,6}")

DASH_REVIEW_PER_1000 = 1.0
PARA_RUN_REVIEW = 4
SENT_CV_REVIEW = 0.45
FIRST_PERSON_MIN_CHARS = 3000
GENRES = ("general", "academic", "blog", "official", "email")


def _mask_block(match):
    """用等量换行替代代码块，保留后续命中的原始行号。"""
    return "\n" * match.group(0).count("\n")


def strip_noise(text):
    """忽略代码块、表格、引用块和 URL，同时保留行号映射。"""
    text = re.sub(r"```.*?```", _mask_block, text, flags=re.S)
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") or stripped.startswith(">"):
            lines.append("")
        else:
            lines.append(re.sub(r"https?://\S+", "", line))
    return "\n".join(lines)


def _detail(match, text, category, severity):
    start = match.start()
    line_no = text.count("\n", 0, start) + 1
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    if line_end < 0:
        line_end = len(text)
    snippet = text[line_start:line_end].strip()
    if len(snippet) > 140:
        snippet = snippet[:137] + "..."
    hit = re.sub(r"\s+", " ", match.group(0)).strip()
    return {"category": category, "severity": severity, "line": line_no,
            "text": hit, "snippet": snippet}


def scan_patterns(patterns, text, whitelist=(), category="模式", severity="提示",
                  flags=re.I | re.M):
    """返回按模式计数和带行号的命中详情。"""
    hits = {}
    details = []
    for pattern in patterns:
        found = []
        for match in re.finditer(pattern, text, flags=flags):
            hit = match.group(0)
            if hit and not any(word in hit for word in whitelist):
                found.append(match)
        if found:
            hits[pattern] = len(found)
            details.extend(_detail(m, text, category, severity) for m in found)
    return hits, details


def count_hits(patterns, text, whitelist=()):
    """兼容调用方：只返回按模式计数。"""
    return scan_patterns(patterns, text, whitelist)[0]


def wl_count(pattern, text, whitelist, flags=re.M):
    return len([m for m in re.finditer(pattern, text, flags=flags)
                if m.group(0) and not any(word in m.group(0) for word in whitelist)])


def regex_details(patterns, text, whitelist, category, severity, flags=re.M):
    return scan_patterns(patterns, text, whitelist, category, severity, flags)[1]


def paragraph_lengths(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return [len(p) for p in paras if not p.startswith("#")]


def sentence_stats(text):
    body = re.sub(r"\s+", "", text)
    sents = [s for s in re.split(r"[。！？!?]", body) if len(s) >= 2]
    if len(sents) < 2:
        return 0, 0
    mean = statistics.mean(len(s) for s in sents)
    cv = statistics.pstdev(len(s) for s in sents) / mean
    return round(mean, 1), round(cv, 2)


def longest_similar_run(lengths, tol=0.25):
    if len(lengths) < 2:
        return len(lengths)
    run = best = 1
    for first, second in zip(lengths, lengths[1:]):
        if abs(first - second) <= tol * max(first, second, 1):
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best


def section_stats(raw):
    """按二级标题切节，返回节长和含表格的节数。"""
    indexes = [m.start() for m in re.finditer(r"^##[^#]", raw, flags=re.M)]
    if len(indexes) < 3:
        return [], 0
    indexes.append(len(raw))
    sections = [raw[a:b] for a, b in zip(indexes, indexes[1:])]
    lengths = [len(re.sub(r"\s", "", section)) for section in sections]
    tables = sum(1 for section in sections if re.search(r"^\s*\|", section, flags=re.M))
    return lengths, tables


def analyze(path, whitelist=(), genre="general"):
    if genre not in GENRES:
        raise ValueError("unknown genre: %s" % genre)
    with io.open(path, "r", encoding="utf-8") as handle:
        raw = handle.read()
    body = strip_noise(raw)
    chars = len(re.sub(r"\s", "", body))
    prose_lines = "\n".join(line for line in body.splitlines()
                            if not line.strip().startswith("|"))

    zh, zh_details = scan_patterns(ZH_PHRASES, body, whitelist, "套式短语", "中风险")
    soft, soft_details = scan_patterns(ZH_SOFT, body, whitelist, "上下文词", "提示")
    chat, chat_details = scan_patterns(CHAT_RESIDUE, body, whitelist, "聊天残留", "高风险")
    en, en_details = scan_patterns(EN_VOCAB, body, whitelist, "英文模式词", "提示")

    shou = wl_count(r"首先[，,]", body, whitelist)
    ci = wl_count(r"其次[，,]", body, whitelist)
    if shou and ci:
        zh["首先…其次…"] = min(shou, ci)
        zh_details += regex_details([r"首先[，,]", r"其次[，,]"], body, whitelist,
                                    "套式列举", "中风险")

    hollow_details = regex_details(HOLLOW_PATTERNS, body, whitelist,
                                    "空洞评价", "中风险")
    passive, passive_details = scan_patterns(VAGUE_PASSIVE, body, whitelist,
                                             "无主断言", "中风险")
    neg_details = regex_details([NEG_PARALLEL], body, whitelist,
                                "连续对称句", "中风险")
    yis_details = regex_details([YIS], body, whitelist, "一是二是", "中风险")
    yixia_details = regex_details([r"^以下是"], body, whitelist,
                                  "回答框架残留", "提示")
    inline_details = [_detail(m, body, "加粗标签", "中风险")
                      for m in INLINE_HEADER.finditer(body)]
    term_details = [_detail(m, body, "术语括号", "提示")
                    for m in TERM_PAREN.finditer(body)]
    emoji_details = [_detail(m, raw, "emoji", "提示") for m in EMOJI.finditer(raw)]

    hollow = len(hollow_details)
    neg_parallel = len(neg_details)
    ordinal_groups = wl_count(ORDINAL, body, whitelist)
    yis = len(yis_details)
    yixia = len(yixia_details)
    inline_header = len(inline_details)
    term_paren = len(term_details)
    emoji = len(emoji_details)
    dash = len(re.findall(r"—+", body))
    dash_per_1000 = round(dash / max(chars, 1) * 1000, 2)
    bold = len(re.findall(r"\*\*[^*\n]+\*\*", prose_lines))
    triples = sum(1 for match in DUNHAO_RUN.finditer(body)
                  if match.group(0).count("、") == 2)
    para_lengths = paragraph_lengths(body)
    para_run = longest_similar_run(para_lengths)
    sent_mean, sent_cv = sentence_stats(body)
    section_lengths, section_tables = section_stats(raw)
    section_run = longest_similar_run(section_lengths, tol=0.3) if section_lengths else 0
    first_person = len(re.findall("我", body)) - len(re.findall("我[国方司]", body))

    high, mid, tips = [], [], []
    if chat:
        high.append("聊天残留 %d 处（引文仍需人工确认）" % sum(chat.values()))
    if zh:
        mid.append("套式短语 %d 类 %d 处（逐处判断，不机械删除）" %
                   (len(zh), sum(zh.values())))
    if hollow:
        mid.append("空洞评价 %d 处" % hollow)
    if neg_parallel:
        mid.append("连续对称句式 %d 处" % neg_parallel)
    if inline_header:
        mid.append("加粗标签 %d 处" % inline_header)
    if passive:
        mid.append("无主断言 %d 处" % sum(passive.values()))
    if ordinal_groups > 1:
        mid.append("‘其一…其二’%d 组（核对是否机械重复）" % ordinal_groups)
    if yis and genre != "official":
        mid.append("‘一是…二是’%d 处（公文语体可保留）" % yis)
    elif yis:
        tips.append("公文程式‘一是…二是’%d 处（默认保留）" % yis)

    dash_allowed = max(1, chars / 1000.0 * DASH_REVIEW_PER_1000)
    if dash > dash_allowed:
        tips.append("破折号 %d 处 / %.2f 每千非空白字符（高密度，核对声纹）" %
                    (dash, dash_per_1000))
    if para_run >= PARA_RUN_REVIEW:
        tips.append("连续 %d 段长度相近（只作模板感线索）" % para_run)
    if sent_cv and sent_cv < SENT_CV_REVIEW:
        tips.append("句长变异系数 %.2f（偏均匀，需朗读确认）" % sent_cv)
    if triples > 3:
        tips.append("三项顿号列举 %d 处（核对是否装饰性）" % triples)
    if bold > 20:
        tips.append("正文加粗 %d 处（核对是否影响阅读）" % bold)
    if soft:
        tips.append("上下文词 %d 处（正当用法多）" % sum(soft.values()))
    if term_paren >= 3:
        tips.append("术语英文括号 %d 处（核对是否重复释义）" % term_paren)
    if yixia:
        tips.append("‘以下是’段首 %d 处（核对是否为回答框架残留）" % yixia)
    if section_run >= 3:
        tips.append("连续 %d 节长度相近（人工核对章节模板）" % section_run)
    if section_lengths and section_tables == len(section_lengths):
        tips.append("每节都含表格（规范报告可保留）")
    if genre == "blog" and chars >= FIRST_PERSON_MIN_CHARS and first_person == 0:
        tips.append("个人长文无第一人称（只在有真实来源时考虑补入）")
    if en:
        tips.append("混排英文模式词 %d 处（成串才处理）" % sum(en.values()))
    if emoji:
        tips.append("emoji %d 处（按平台与作者习惯判断）" % emoji)

    matches = (chat_details + zh_details + hollow_details + passive_details +
               neg_details + inline_details + soft_details + en_details +
               yis_details + yixia_details + term_details + emoji_details)
    matches.sort(key=lambda item: (item["line"], item["category"], item["text"]))

    return {
        "file": path, "genre": genre, "chars": chars,
        "zh_hits": zh, "soft_hits": soft, "chat_hits": chat, "en_hits": en,
        "hollow": hollow, "vague_passive": sum(passive.values()),
        "neg_parallel": neg_parallel, "ordinal_groups": ordinal_groups, "yis": yis,
        "yixia": yixia, "inline_header": inline_header, "term_paren": term_paren,
        "emoji": emoji, "dash": dash, "dash_per_1000": dash_per_1000, "bold": bold,
        "triples": triples, "paragraphs": len(para_lengths), "para_run": para_run,
        "sent_mean": sent_mean, "sent_cv": sent_cv,
        "sections": len(section_lengths), "sec_run": section_run,
        "sec_tables": section_tables, "first_person": first_person,
        "matches": matches, "high": high, "mid": mid, "tips": tips,
    }


KEYS = [
    ("chars", "非空白字符"), ("dash_per_1000", "破折号/千字"), ("bold", "加粗"),
    ("triples", "三项列举"), ("para_run", "相近段游程"), ("sent_cv", "句长CV"),
    ("hollow", "空洞评价"), ("neg_parallel", "对称句"),
    ("inline_header", "加粗标签"), ("term_paren", "术语括号"), ("emoji", "emoji"),
]


def print_report(result):
    print("== 中文行文模式报告：%s" % result["file"])
    print("语体 %s ｜ %d 非空白字符 ｜ %d 段 ｜ 句均 %s ｜ 句长CV %s" %
          (result["genre"], result["chars"], result["paragraphs"],
           result["sent_mean"], result["sent_cv"]))
    for name, items, mark in (("高风险", result["high"], "!!"),
                              ("中风险", result["mid"], " !"),
                              ("提示", result["tips"], "  ")):
        for item in items:
            print("[%s] %s：%s" % (mark, name, item))
    if result["matches"]:
        print("命中位置（最多显示 30 条）：")
        for item in result["matches"][:30]:
            print("  L%-4d %-10s %s" %
                  (item["line"], item["category"], item["snippet"] or item["text"]))
        if len(result["matches"]) > 30:
            print("  ...另有 %d 条，使用 --json 查看全部。" % (len(result["matches"]) - 30))
    if not (result["high"] or result["mid"]):
        print("无阻断项。仍需人工检查事实守恒、机械收尾和章节模板感。")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="检查中文文稿中的套式表达、节奏与结构线索；不判断作者身份。")
    parser.add_argument("file", nargs="?", help="要检查的 UTF-8 文稿")
    parser.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"),
                        help="对比旧稿和新稿")
    parser.add_argument("--whitelist", default="",
                        help="按命中文本豁免，多个完整词用逗号分隔")
    parser.add_argument("--genre", choices=GENRES, default="general",
                        help="语体：general/academic/blog/official/email")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    if bool(args.file) == bool(args.compare):
        parser.error("请提供一个文稿路径，或使用 --compare OLD NEW；两者不能同时使用。")
    return parser, args


def _analyze_or_exit(parser, path, whitelist, genre):
    try:
        return analyze(path, whitelist, genre)
    except FileNotFoundError:
        parser.error("找不到文件：%s" % path)
    except UnicodeDecodeError:
        parser.error("无法按 UTF-8 读取：%s；请先转为 UTF-8 编码。" % path)
    except OSError as exc:
        parser.error("读取失败：%s（%s）" % (path, exc))


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser, args = parse_args(sys.argv[1:] if argv is None else argv)
    whitelist = tuple(word.strip() for word in args.whitelist.split(",") if word.strip())

    if args.compare:
        old = _analyze_or_exit(parser, args.compare[0], whitelist, args.genre)
        new = _analyze_or_exit(parser, args.compare[1], whitelist, args.genre)
        if args.json:
            print(json.dumps({"old": old, "new": new}, ensure_ascii=False, indent=2))
            return 0
        print("== 清洗前后对比（语体：%s）" % args.genre)
        print("%-14s %14s %14s" % ("指标", "旧稿", "新稿"))
        old_hits = sum(old["zh_hits"].values()) + sum(old["chat_hits"].values())
        new_hits = sum(new["zh_hits"].values()) + sum(new["chat_hits"].values())
        print("%-14s %14s %14s" % ("套式+残留", old_hits, new_hits))
        for key, label in KEYS:
            print("%-14s %14s %14s" % (label, old[key], new[key]))
        print("\n新稿残留与保留审阅项：")
        for item in new["high"] + new["mid"] + new["tips"]:
            print("  - " + item)
        return 0

    result = _analyze_or_exit(parser, args.file, whitelist, args.genre)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_report(result)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
