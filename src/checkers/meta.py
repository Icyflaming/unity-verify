"""Check that .meta guid values are valid and unique.

Background (the failure this checker exists for):
    Hand-writing a .meta file easily produces a guid that looks right but
    the engine rejects. Tuanjie/Unity script guids are 56 base64 chars that
    must decode to exactly 41 bytes. A 42-byte version is refused by the
    YAML parser:

        The GUID inside 'xxx.cs.meta' cannot be extracted by the YAML Parser.

    The asset is then silently ignored, the script does not compile, and
    -executeMethod reports "class could not be found" -- an error that
    points nowhere near the real cause. No static code review can see it.
"""

import base64
import re

from lib.walk import walk, rel

_HEX32 = re.compile(r"^[0-9a-f]{32}$")


def check(project_root, assets_dir, skip_dirs=None, report=None):
    import os

    assets = os.path.join(project_root, assets_dir)
    metas = walk(assets, ext=".meta", skip_dirs=skip_dirs)
    print("检查 %d 个 .meta 文件" % len(metas))

    seen = {}
    bad = 0

    for p in metas:
        g = _guid_of(p)
        r = rel(project_root, p)

        if not g:
            report.fail(r + " :: 没有 guid 字段")
            bad += 1
            continue

        # Only script metas are forced to the base64 form; textures and
        # scenes legitimately use the 32-char hex form.
        if r.endswith(".cs.meta"):
            dl = _decode_len(g)
            if dl != 41:
                report.fail(
                    r + " :: guid 解码 %d 字节，应为 41（引擎会拒绝该资产）" % dl
                )
                bad += 1
                continue

        if g in seen:
            report.fail(r + " :: guid 与 " + seen[g] + " 重复")
            bad += 1
            continue
        seen[g] = r

    if bad == 0:
        report.ok("%d 个 .meta guid 格式合法且唯一" % len(metas))
    return bad


def _guid_of(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"^guid:\s*(\S+)", line)
            if m:
                return m.group(1)
    return None


def _decode_len(g):
    if not g:
        return -1
    if _HEX32.match(g):
        return 16
    try:
        padded = g + "=" * (-len(g) % 4)
        buf = base64.b64decode(padded)
        # strict round-trip: rejects input that only decodes "by accident"
        if base64.b64encode(buf).decode("ascii").rstrip("=") != g.rstrip("="):
            return -1
        return len(buf)
    except Exception:
        return -1
