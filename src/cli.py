#!/usr/bin/env python3
"""unity-verify: static checks for Unity / Tuanjie projects.

Catches the class of failure that compiles clean, imports clean, and only
shows up as a wrong picture on screen.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.report import Report
from checkers import meta, png, scene, transform, integrity, fields

CHECKERS = {
    "meta": meta.check,
    "png": png.check,
    "scene": scene.check,
    "transform": transform.check,
    "integrity": integrity.check,
    "fields": fields.check,
}


def load_config(root):
    p = os.path.join(root, "unity-verify.json")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def main():
    ap = argparse.ArgumentParser(prog="unity-verify")
    ap.add_argument("--project", default=".", help="Unity project root")
    ap.add_argument("--only", default="", help="comma separated checker names")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    root = os.path.abspath(args.project)
    cfg = load_config(root)
    assets = cfg.get("assets", "Assets")
    skip = cfg.get("skipDirs", [])
    enabled = cfg.get("checkers", {})

    only = [s.strip() for s in args.only.split(",") if s.strip()]
    names = only or [n for n in CHECKERS if enabled.get(n, True)]

    if not os.path.isdir(os.path.join(root, assets)):
        print("找不到目录 %s（project=%s）" % (assets, root))
        return 2

    for name in names:
        if name not in CHECKERS:
            print("未知检查器: %s（可用: %s）" % (name, ", ".join(CHECKERS)))
            return 2

    total_bad = 0
    for name in names:
        print("\n== %s ==" % name)
        rep = Report(name)
        total_bad += CHECKERS[name](root, assets, skip, rep) or 0
        rep.print(args.verbose)

    print("\n---")
    if total_bad:
        print("失败 %d 项" % total_bad)
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
