#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证 .skill 运行时清单与源码逐字节一致。仅使用标准库。"""

import argparse
import pathlib
import sys
import zipfile

SKILL_NAME = "haning-humanize-writing"
EXPECTED = (
    "SKILL.md",
    "config.example.md",
    "LICENSE",
    "NOTICE.md",
    "agents/openai.yaml",
    "references/指纹清单.md",
    "references/改写手法.md",
    "scripts/check.py",
    "scripts/voiceprint.py",
)


def verify(root, package):
    prefix = SKILL_NAME + "/"
    errors = []
    with zipfile.ZipFile(package) as archive:
        raw_names = [info.filename for info in archive.infolist() if not info.is_dir()]
        if len(raw_names) != len(set(raw_names)):
            errors.append("包内存在重复条目")
        for name in raw_names:
            path = pathlib.PurePosixPath(name)
            if ".." in path.parts or "\\" in name or not name.startswith(prefix):
                errors.append("非法包路径：%s" % name)

        relative_names = sorted(name[len(prefix):] for name in raw_names
                                if name.startswith(prefix))
        expected = sorted(EXPECTED)
        missing = sorted(set(expected) - set(relative_names))
        extra = sorted(set(relative_names) - set(expected))
        if missing:
            errors.append("缺少条目：%s" % ", ".join(missing))
        if extra:
            errors.append("多余条目：%s" % ", ".join(extra))

        for relative in EXPECTED:
            archive_name = prefix + relative
            if archive_name not in raw_names:
                continue
            source = root / pathlib.Path(*relative.split("/"))
            if not source.is_file():
                errors.append("源码缺失：%s" % relative)
                continue
            if archive.read(archive_name) != source.read_bytes():
                errors.append("内容不一致：%s" % relative)

    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="验证 haning-humanize-writing.skill。")
    parser.add_argument("package", nargs="?", help=".skill 路径")
    args = parser.parse_args(argv)
    root = pathlib.Path(__file__).resolve().parent.parent
    package = pathlib.Path(args.package).resolve() if args.package else root / (SKILL_NAME + ".skill")
    if not package.is_file():
        parser.error("找不到包：%s" % package)
    errors = verify(root, package)
    if errors:
        for error in errors:
            print("FAIL " + error)
        return 1
    print("PASS package manifest/content: %d files" % len(EXPECTED))
    return 0


if __name__ == "__main__":
    sys.exit(main())
