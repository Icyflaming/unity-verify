"""Warn when a rigid body owner writes its own root Transform.

Background (the failure this checker exists for):
    Animating a character by writing transform.localPosition / localScale /
    localRotation on the root -- the same GameObject that carries the
    Rigidbody and the collider -- fights the physics step. The body gets
    pulled back to the origin every frame, or the collider silently changes
    size, or the whole rigid body is rotated. Nothing throws; the character
    just feels wrong.

    The fix is always the same: put the visual on a child node and animate
    that child instead.

    Writing a *child's* transform (bodyVisual.transform.localPosition) is
    fine and is not reported.
"""

import os
import re

from lib.walk import walk, rel

RIGID_RE = re.compile(r"\bRigidbody2?D\b")
# Capture the owner expression so `bodyVisual.transform.local...` can be skipped.
LOCAL_RE = re.compile(
    r"(?:(?P<owner>[A-Za-z_][\w\.]*)\s*\.\s*)?\btransform\s*\.\s*local"
    r"(?:Position|Scale|Rotation)\s*=[^=]"
)


def check(project_root, assets_dir, skip_dirs=None, report=None):
    assets = os.path.join(project_root, assets_dir)
    files = walk(assets, ext=".cs", skip_dirs=skip_dirs)
    print("检查 %d 个 C# 文件" % len(files))

    warns = 0
    for p in files:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
        if not RIGID_RE.search(src):
            continue
        hits = _root_transform_writes(src)
        if hits:
            report.warn(
                rel(project_root, p) + " :: 疑似在含 Rigidbody 的节点上写根 Transform",
                "行 " + ", ".join(str(n) for n in hits) + "；动画应写到子节点",
            )
            warns += 1

    if warns == 0:
        report.ok("%d 个 C# 文件没有在刚体节点上写根 Transform" % len(files))
    return 0  # warnings do not fail the build


def _root_transform_writes(src):
    """Line numbers of `transform.local*` assignments that target the root."""
    lines = []
    for m in LOCAL_RE.finditer(src):
        owner = m.group("owner")
        if owner and owner != "this":
            continue  # animating a child node, which is the correct pattern
        lines.append(src.count("\n", 0, m.start()) + 1)
    return lines
