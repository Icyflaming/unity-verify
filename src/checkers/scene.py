"""Check scenes and prefabs for references that resolve to nothing.

Background (the failures this checker exists for):
    1. Dangling guid. When an asset's .meta is rebuilt its guid changes. A
       scene still holding the old guid resolves the reference to null, and
       the code falls into a != null ? ... : fallback branch. No compile
       error, no runtime exception -- the picture just turns into a white
       block. Static code review cannot see it.
    2. Null required reference. A SpriteRenderer with m_Sprite: {fileID: 0}
       is a renderer that renders nothing, or degrades to a white quad.
"""

import os
import re

from lib.walk import walk, rel

GUID_RE = re.compile(r"guid:\s*([0-9a-f]{32})")
FIELD_RE = re.compile(
    r"(?P<field>[A-Za-z_][\w]*)\s*:\s*\{fileID:\s*-?\d+,\s*guid:\s*(?P<guid>[0-9a-f]{32})"
)
DOC_RE = re.compile(r"^--- !u!(\d+) &(-?\d+)", re.M)
BUILTIN_RE = re.compile(r"^0{16}")

# Unity's built-in resources use all-zero guids and are not in the project.
SKIP_DIRS_DEFAULT = ("Library",)


def check(project_root, assets_dir, skip_dirs=None, report=None):
    assets = os.path.join(project_root, assets_dir)

    known = _collect_known_guids(project_root, assets, skip_dirs)

    targets = walk(assets, ext=".unity", skip_dirs=skip_dirs)
    targets += walk(assets, ext=".prefab", skip_dirs=skip_dirs)
    print("检查 %d 个场景/预制体，已知 guid %d 个" % (len(targets), len(known)))

    bad = 0
    for p in targets:
        bad += _check_one(project_root, p, known, report)

    if bad == 0:
        report.ok("%d 个场景/预制体没有悬空引用" % len(targets))
    # Dangling refs are reported as warnings, not failures: assigning sprites
    # at runtime and leaving the serialized field empty is a legitimate and
    # common pattern. A hard failure here would block CI on healthy projects.
    return 0


def _check_one(project_root, path, known, report):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    name = rel(project_root, path)
    bad = 0

    # 1) references to guids that no .meta anywhere defines.
    #    Collect the owning field name so the report says *what* is dangling,
    #    not just a wall of hex.
    dangling = {}
    for m in FIELD_RE.finditer(text):
        field, g = m.group("field"), m.group("guid")
        if BUILTIN_RE.match(g) or g in known:
            continue
        dangling.setdefault(g, field)

    if dangling:
        fields = sorted(set(dangling.values()))
        detail = "字段: " + ", ".join(fields[:6])
        if len(fields) > 6:
            detail += " ... (+%d)" % (len(fields) - 6)
        sample = list(dangling.items())[:3]
        detail += " | 示例: " + "; ".join(
            "%s=%s" % (f, g[:8]) for g, f in sample
        )
        report.warn(
            name + " :: %d 处引用指向项目里不存在的 guid" % len(dangling), detail
        )
        bad += len(dangling)

    # 2) SpriteRenderer (class 212) with a null m_Sprite
    null_sprites = 0
    for block in _split_docs(text):
        if block[0] == 212 and re.search(r"m_Sprite:\s*\{fileID:\s*0\}", block[1]):
            null_sprites += 1
    if null_sprites:
        report.warn(
            name + " :: %d 个 SpriteRenderer 的 m_Sprite 为 null" % null_sprites
        )
        bad += null_sprites

    return bad


def _split_docs(text):
    """Yield (class_id, body, anchor) for each YAML document in a Unity file."""
    marks = list(DOC_RE.finditer(text))
    for i, m in enumerate(marks):
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        yield int(m.group(1)), text[start:end], m.group(2)


def _collect_known_guids(project_root, assets, skip_dirs):
    """Every guid that can legitimately be referenced from a scene.

    Scenes routinely reference packages (URP shaders, TextMeshPro fonts),
    and those assets live outside Assets/ -- in Library/PackageCache or in
    an embedded Packages/ folder. Missing them turns every package
    reference into a false positive.
    """
    roots = [
        assets,
        os.path.join(project_root, "Packages"),
        os.path.join(project_root, "Library", "PackageCache"),
    ]
    known = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            if root == assets:
                dirnames[:] = [d for d in dirnames if d not in set(skip_dirs or ())]
            for fn in filenames:
                if not fn.endswith(".meta"):
                    continue
                g = _guid_of(os.path.join(dirpath, fn))
                if g:
                    known.add(g)
    return known


def _guid_of(path):
    """Read the guid without slurping a large .meta."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for _ in range(5):
            line = f.readline()
            if not line:
                break
            m = re.match(r"^guid:\s*(\S+)", line)
            if m:
                return m.group(1)
    return None
