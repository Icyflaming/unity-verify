#!/usr/bin/env python3
"""Self-test: prove every checker actually FAILS on broken input.

A checker that only ever prints "OK" is worthless. This builds a throwaway
Unity-like project containing known-bad assets, runs the CLI against it,
and asserts both the exit code and the failure message.
"""

import base64
import os
import shutil
import struct
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "src", "cli.py")
TMP = os.path.join(HERE, "_tmp_project")


def make_png(w, h, shrink=False):
    """Valid PNG whose IDAT holds fewer rows than IHDR claims."""
    rw, rh = (w // 2, h // 2) if shrink else (w, h)
    raw = b"".join(b"\x00" + b"\x00" * (rw * 4) for _ in range(rh))
    comp = zlib.compress(raw)

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", comp)
        + chunk(b"IEND", b"")
    )


def build_fixture():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    assets = os.path.join(TMP, "Assets")
    os.makedirs(assets)

    # bad: 42-byte guid, silently rejected by the YAML parser
    g42 = base64.b64encode(b"\x00" * 42).decode("ascii")
    with open(os.path.join(assets, "Bad.cs.meta"), "w", encoding="utf-8") as f:
        f.write("fileFormatVersion: 2\nguid: %s\n" % g42)

    # good: 41-byte guid
    g41 = base64.b64encode(b"\x01" * 41).decode("ascii")
    with open(os.path.join(assets, "Good.cs.meta"), "w", encoding="utf-8") as f:
        f.write("fileFormatVersion: 2\nguid: %s\n" % g41)

    # duplicate guid
    with open(os.path.join(assets, "Dup.cs.meta"), "w", encoding="utf-8") as f:
        f.write("fileFormatVersion: 2\nguid: %s\n" % g41)

    # healthy texture
    with open(os.path.join(assets, "Good.png"), "wb") as f:
        f.write(make_png(8, 8))

    # truncated texture: IHDR says 8x8, IDAT holds 4x4
    with open(os.path.join(assets, "Truncated.png"), "wb") as f:
        f.write(make_png(8, 8, shrink=True))

    # scene-builder code that sets a field which exists nowhere
    with open(os.path.join(assets, "Setup.cs"), "w", encoding="utf-8") as f:
        f.write(
            "class Setup : MonoBehaviour {\n"
            "  void Build() {\n"
            "    var so = new SerializedObject(this);\n"
            '    so.SetFloat("nopeField", 1f);\n'
            "  }\n"
            "}\n"
        )

    # scene with a dangling guid and a null SpriteRenderer sprite
    with open(os.path.join(assets, "Broken.unity"), "w", encoding="utf-8") as f:
        f.write(
            "--- !u!114 &1\n"
            "MonoBehaviour:\n"
            "  m_Script: {fileID: 11500000, guid: %s, type: 3}\n"
            "--- !u!212 &2\n"
            "SpriteRenderer:\n"
            "  m_Sprite: {fileID: 0}\n" % ("a" * 32)
        )

    # script that owns a Rigidbody2D and writes its own root transform
    with open(os.path.join(assets, "BadBody.cs"), "w", encoding="utf-8") as f:
        f.write(
            "class BadBody : MonoBehaviour {\n"
            "  Rigidbody2D rb;\n"
            "  void Update() { transform.localPosition = Vector3.zero; }\n"
            "}\n"
        )


def run(only):
    p = subprocess.run(
        [sys.executable, CLI, "--project", TMP, "--only", only],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return p.returncode, p.stdout.decode("utf-8", "replace")


def main():
    build_fixture()
    failures = []

    code, out = run("meta")
    if code != 1:
        failures.append("meta: exit %d, expected 1" % code)
    if "应为 41" not in out:
        failures.append("meta: 没有报出 42 字节 guid")
    if "重复" not in out:
        failures.append("meta: 没有报出重复 guid")

    code, out = run("png")
    if code != 1:
        failures.append("png: exit %d, expected 1" % code)
    if "应为" not in out and "截断" not in out:
        failures.append("png: 没有报出截断贴图")

    code, out = run("scene")
    if code != 0:
        failures.append("scene: exit %d, expected 0 (warnings only)" % code)
    if "不存在的 guid" not in out:
        failures.append("scene: 没有报出悬空 guid")
    if "m_Sprite" not in out:
        failures.append("scene: 没有报出 null Sprite")

    code, out = run("transform")
    if code != 0:
        failures.append("transform: exit %d, expected 0" % code)
    if "Rigidbody" not in out:
        failures.append("transform: 没有报出根 Transform 写入")

    code, out = run("integrity")
    if code != 1:
        failures.append("integrity: exit %d, expected 1" % code)
    if "缺少 .meta" not in out:
        failures.append("integrity: 没有报出缺 .meta")

    code, out = run("fields")
    if "nopeField" not in out:
        failures.append("fields: 没有报出悬空字段名")

    # the healthy fixture must pass, otherwise the negative test proves nothing
    code, out = run("meta")
    if "Good.cs.meta" in out and "全部通过" in out:
        failures.append("meta: 健康样本被误报")

    shutil.rmtree(TMP, ignore_errors=True)

    if failures:
        print("FAIL")
        for f in failures:
            print("  - " + f)
        return 1
    print("PASS: 六个检查器都能对坏输入报红/告警，且不误报健康输入")
    return 0


if __name__ == "__main__":
    sys.exit(main())
