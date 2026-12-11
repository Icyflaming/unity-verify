"""Directory walking that skips Unity's generated folders."""

import os

SKIP_DIRS = {"Library", "Temp", "obj", "Logs", "UserSettings", ".git", "node_modules"}


def walk(root, ext=None, skip_dirs=None):
    """Return files under root, skipping generated dirs. ext like '.meta'."""
    skip = SKIP_DIRS | set(skip_dirs or ())
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for fn in filenames:
            if ext and not fn.endswith(ext):
                continue
            out.append(os.path.join(dirpath, fn))
    return out


def rel(root, path):
    """Relative posix-style path for readable output."""
    return os.path.relpath(path, root).replace("\\", "/")
