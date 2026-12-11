"""Check PNG structure by reading the byte stream, never the pixels.

Background (the failure this checker exists for):
    A truncated or malformed PNG can still import into Unity without an
    error. The sprite then resolves to a white 4x4 block, or the texture
    shows garbage -- and because nothing threw, the only symptom is visual.
    Verifying the IDAT stream inflates to exactly h*(w*channels+1) bytes
    catches truncation, wrong CRC-free concatenation and zlib corruption.
"""

import os
import struct
import zlib

from lib.walk import walk, rel

PNG_SIG = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def check(project_root, assets_dir, skip_dirs=None, report=None):
    assets = os.path.join(project_root, assets_dir)
    files = walk(assets, ext=".png", skip_dirs=skip_dirs)
    print("检查 %d 张 PNG" % len(files))

    ok = 0
    bad = 0
    skipped = 0

    for p in files:
        reason = _inspect(p)
        if reason is None:
            ok += 1
        elif reason is False:
            skipped += 1
        else:
            report.fail(rel(project_root, p) + " :: " + reason)
            bad += 1

    if bad == 0:
        report.ok("%d 张 PNG 结构完整" % ok)
    if skipped:
        report.warn(
            "%d 张 PNG 使用索引色/交错/非 8 位，跳过字节校验" % skipped
        )
    return bad


def _inspect(path):
    """Return None (good), False (cannot verify), or a reason string (bad)."""
    with open(path, "rb") as f:
        b = f.read()

    if len(b) < 33 or b[:8] != PNG_SIG:
        return "文件签名不是 PNG"

    w, h = struct.unpack(">II", b[16:24])
    depth, ctype, interlace = b[24], b[25], b[28]

    if interlace != 0:
        return False
    channels = CHANNELS.get(ctype)
    if channels is None or depth not in (8, 16):
        return False

    # collect IDAT payload
    off = 8
    idat = []
    while off + 8 <= len(b):
        length = struct.unpack(">I", b[off : off + 4])[0]
        ctype_chunk = b[off + 4 : off + 8]
        if ctype_chunk == b"IDAT":
            idat.append(b[off + 8 : off + 8 + length])
        off += 12 + length
        if ctype_chunk == b"IEND":
            break

    if not idat:
        return "没有 IDAT 数据块"

    try:
        raw = zlib.decompress(b"".join(idat))
    except zlib.error:
        return "IDAT 解压失败（数据损坏或被截断）"

    bpp = channels * (depth // 8)
    expect = h * (w * bpp + 1)
    if len(raw) != expect:
        return "解压后 %d 字节，应为 %d（可能截断）" % (len(raw), expect)
    return None
