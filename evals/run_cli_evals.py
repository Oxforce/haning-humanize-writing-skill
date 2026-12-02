#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI 契约烟测：参数错误无 traceback，JSON 与行号输出可用。"""

import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import traceback

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "evals" / "fixtures"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_module("check_cli", ROOT / "scripts" / "check.py")
voiceprint = load_module("voiceprint_cli", ROOT / "scripts" / "voiceprint.py")


def invoke(main, args):
    stdout = io.StringIO()
    stderr = io.StringIO()
    error = ""
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = main([str(arg) for arg in args])
            code = 0 if code is None else int(code)
        except SystemExit as exc:
            code = int(exc.code) if isinstance(exc.code, int) else 1
        except Exception:
            code = 1
            error = traceback.format_exc()
    return code, stdout.getvalue(), stderr.getvalue(), error


def main():
    checks = []

    code, _, stderr, error = invoke(check.main, ["--compare", FIX / "human_clean.md"])
    checks.append(("compare 缺参数返回 2", code == 2))
    checks.append(("compare 缺参数无 traceback", not error and "Traceback" not in stderr))

    code, _, stderr, error = invoke(check.main, [FIX / "human_clean.md", "--whitelist"])
    checks.append(("whitelist 缺值返回 2", code == 2))
    checks.append(("whitelist 缺值无 traceback", not error and "Traceback" not in stderr))

    code, stdout, _, error = invoke(
        check.main, [FIX / "ai_zh.md", "--genre", "blog", "--json"])
    try:
        payload = json.loads(stdout)
        json_ok = payload["genre"] == "blog" and payload["matches"]
    except Exception:
        json_ok = False
    checks.append(("check JSON 可解析且含 matches", code == 0 and not error and json_ok))

    code, stdout, _, error = invoke(check.main, [FIX / "mixed_cn_en.md"])
    checks.append(("文本报告含行号", code == 0 and not error and "L3" in stdout))

    code, stdout, _, error = invoke(voiceprint.main, [FIX / "human_clean.md"])
    checks.append(("短声纹明确低置信度", code == 0 and not error and
                   "置信度：低" in stdout and "分号 偶见" in stdout))

    failed = []
    for label, ok in checks:
        print("%s %s" % ("PASS" if ok else "FAIL", label))
        if not ok:
            failed.append(label)
    print("---\n通过 %d/%d" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
