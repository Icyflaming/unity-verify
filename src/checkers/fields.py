"""Check that editor bootstrap code only sets serialized fields that exist.

Background (the failure this checker exists for):
    Scene-builder scripts write serialized values through reflection:

        var so = new SerializedObject(world);
        so.SetFloat("moveSpeed", 6.5f);

    The field name is a *string*. Rename or remove the field and the compiler
    stays happy, the setter silently does nothing, and the object stays at
    the field's default value. The scene looks assembled but every value the
    script was supposed to apply is missing -- and there is no error anywhere.

    This checker collects every field declared in the project, then reports
    any `Set*("name", ...)` whose name is declared nowhere. It is a warning,
    not a failure: a name may legitimately belong to a field inside a Unity
    package, so a small ignore list covers the common package components.
"""

import os
import re

from lib.walk import walk, rel

SET_RE = re.compile(
    r"\bSet(?:Float|Bool|Int|Object|Sprite|Vector2|Vector3|String|Enum|Color|Texture)"
    r"\(\s*[\w\.]+\s*,\s*\"(\w+)\""
)

# Unity's native form puts the name first: so.SetFloat("speed", 5f).
SET_MEMBER_RE = re.compile(
    r"\.Set(?:Float|Bool|Int|Object|Sprite|Vector2|Vector3|String|Enum|Color|Texture)"
    r"\s*\(\s*\"(\w+)\""
)

FIELD_DECL_RE = re.compile(
    r"\b(?:public|private|protected|internal)\s+"
    r"(?:static\s+)?(?:readonly\s+)?"
    r"[A-Za-z_][\w<>\[\],\.\s]*?\s+(\w+)\s*(?:;|=)"
)

# Unity's most common serialized-field form has *no* access modifier:
#     [SerializeField] float halfLength;
# Without this second pattern those fields are invisible to the checker and
# every SetFloat("halfLength") becomes a false positive.
SERIALIZED_RE = re.compile(
    r"\[SerializeField\]\s*(?:[A-Za-z_][\w<>\[\],\.\s]*?\s+)?(\w+)\s*(?:;|=)"
)

# Fields that live inside Unity packages (PixelPerfectCamera and friends).
# Reporting them would be a false positive on every 2D project.
DEFAULT_IGNORE = {
    "orthographicSize",
    "assetsPPU",
    "refResolutionX",
    "refResolutionY",
    "upscaleRT",
    "pixelSnapping",
    "cropFrameX",
    "cropFrameY",
    "stretchFill",
    # PixelPerfectCamera also exposes the serialized names with the m_ prefix
    "m_AssetsPPU",
    "m_RefResolutionX",
    "m_RefResolutionY",
    "m_UpscaleRT",
    "m_PixelSnapping",
}


def check(project_root, assets_dir, skip_dirs=None, report=None, ignore=None):
    assets = os.path.join(project_root, assets_dir)
    cs_files = walk(assets, ext=".cs", skip_dirs=skip_dirs)
    ignore_names = set(DEFAULT_IGNORE) | set(ignore or ())

    declared = set()
    for p in cs_files:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
        for m in FIELD_DECL_RE.finditer(src):
            declared.add(m.group(1))
        for m in SERIALIZED_RE.finditer(src):
            declared.add(m.group(1))

    print("检查 %d 个 C# 文件，收集到 %d 个字段名" % (len(cs_files), len(declared)))

    suspicious = []
    for p in cs_files:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
        for m in SET_RE.finditer(src):
            name = m.group(1)
            if name in ignore_names or name in declared:
                continue
            line = src.count("\n", 0, m.start()) + 1
            suspicious.append((rel(project_root, p), line, name))
        for m in SET_MEMBER_RE.finditer(src):
            name = m.group(1)
            if name in ignore_names or name in declared:
                continue
            line = src.count("\n", 0, m.start()) + 1
            suspicious.append((rel(project_root, p), line, name))

    for path, line, name in suspicious:
        report.warn(
            path + " 第 %d 行 :: Set* 引用了项目里不存在的字段 \"%s\"" % (line, name),
            "字段可能已改名或删除；装配会静默失效，场景里只剩默认值",
        )

    if not suspicious:
        report.ok("装配脚本引用的字段全部存在")
    return 0  # warnings only: a name may belong to a Unity package
