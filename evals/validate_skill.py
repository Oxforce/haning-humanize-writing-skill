#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库级 Skill 结构、版本与公开边界检查。仅使用标准库。"""

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "SKILL.md"
VERSION = "0.4.1"


def fail(errors, message):
    errors.append(message)


def main():
    errors = []
    content = SKILL.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", content, flags=re.S)
    if not match:
        fail(errors, "SKILL.md frontmatter 缺失或格式错误")
    else:
        frontmatter = match.group(1)
        keys = re.findall(r"(?m)^([a-zA-Z0-9_-]+):", frontmatter)
        if keys != ["name", "description"]:
            fail(errors, "frontmatter 只能依次包含 name、description，实际：%r" % keys)
        name_match = re.search(r"(?m)^name:\s*(.+)$", frontmatter)
        description_match = re.search(r"(?m)^description:\s*(.+)$", frontmatter)
        name = name_match.group(1).strip() if name_match else ""
        description = description_match.group(1).strip() if description_match else ""
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            fail(errors, "skill name 不是合法 hyphen-case：%r" % name)
        if len(name) > 64:
            fail(errors, "skill name 超过 64 字符")
        if not description or len(description) > 1024 or "<" in description or ">" in description:
            fail(errors, "description 为空、过长或含尖括号")

    if len(content.splitlines()) > 500:
        fail(errors, "SKILL.md 超过 500 行")

    required = (
        "agents/openai.yaml", "config.example.md", "LICENSE", "NOTICE.md",
        "references/指纹清单.md", "references/改写手法.md",
        "scripts/check.py", "scripts/voiceprint.py",
    )
    for relative in required:
        if not (ROOT / pathlib.Path(*relative.split("/"))).is_file():
            fail(errors, "缺少必要文件：%s" % relative)

    openai_yaml = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
    for key in ("display_name", "short_description", "default_prompt"):
        if not re.search(r"(?m)^\s{%d}%s:\s*\".+\"$" % (2, key), openai_yaml):
            fail(errors, "agents/openai.yaml 缺少或未引用字符串字段：%s" % key)
    if "$haning-humanize-writing" not in openai_yaml:
        fail(errors, "default_prompt 未显式提及 $haning-humanize-writing")

    version_files = (ROOT / "README.md", ROOT / "CHANGELOG.md",
                     ROOT / "scripts" / "check.py", ROOT / "scripts" / "voiceprint.py")
    for path in version_files:
        if VERSION not in path.read_text(encoding="utf-8"):
            fail(errors, "%s 未声明版本 %s" % (path.name, VERSION))

    for path in (ROOT / "README.md", ROOT / "NOTICE.md", ROOT / "evals" / "README.md"):
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if re.match(r"https?://", target) or target.startswith("#"):
                continue
            relative = target.split("#", 1)[0]
            if not (path.parent / relative).exists():
                fail(errors, "失效的本地链接：%s -> %s" % (path.relative_to(ROOT), target))

    forbidden = [
        re.compile(r"[A-Za-z]:\\Users\\", re.I),
        re.compile(r"(?:/Users/|/home/)[^/\s]+/"),
        re.compile(r"\b(?:api[_-]?key|password|secret)\s*[:=]", re.I),
    ]
    extra_terms = [
        term.strip()
        for term in os.environ.get("VALIDATE_EXTRA_FORBIDDEN", "").split(",")
        if term.strip()
    ]
    if extra_terms:
        forbidden.append(
            re.compile(r"\b(?:" + "|".join(re.escape(term) for term in extra_terms) + r")\b", re.I)
        )
    public_suffixes = {".md", ".py", ".ps1", ".yml", ".yaml", ".txt"}
    for path in ROOT.rglob("*"):
        if (not path.is_file() or path.suffix.lower() not in public_suffixes or
                "__pycache__" in path.parts or path.name.endswith(".skill") or
                path.resolve() == pathlib.Path(__file__).resolve()):
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in forbidden:
            if pattern.search(text):
                fail(errors, "疑似私密或敏感字符串：%s / %s" %
                     (path.relative_to(ROOT), pattern.pattern))

    if errors:
        for error in errors:
            print("FAIL " + error)
        return 1
    print("PASS skill structure/version/privacy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
