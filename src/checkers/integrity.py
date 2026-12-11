"""Check that every asset and every folder has a matching .meta, and vice versa.

Background (the failure this checker exists for):
    If a .meta file is missing, Unity creates a new one on import with a
    *new* guid. Every scene or prefab that referenced the old guid now
    resolves to null, and nothing reports it -- the code just takes its
    fallback branch. Deleting a .meta is a silent way to break every
    reference to an asset.

    Orphan .meta files (no asset behind them) are less harmful but are the
    usual precursor of duplicated guids, because the next asset that reuses
    the name inherits the stale guid.
"""

import os

from lib.walk import walk, rel


def check(project_root, assets_dir, skip_dirs=None, report=None):
    assets = os.path.join(project_root, assets_dir)
    skip = set(skip_dirs or ())

    missing = []
    orphans = []

    # Unity requires a .meta for every file and every sub-folder, but not
    # for the Assets folder itself.
    for dirpath, dirnames, filenames in os.walk(assets):
        kept = [d for d in dirnames if d not in skip]
        for d in kept:
            full = os.path.join(dirpath, d)
            if not os.path.exists(full + ".meta"):
                missing.append(full)
        dirnames[:] = kept
        for fn in filenames:
            if fn.endswith(".meta"):
                continue
            full = os.path.join(dirpath, fn)
            if not os.path.exists(full + ".meta"):
                missing.append(full)

    for m in walk(assets, ext=".meta", skip_dirs=skip_dirs):
        if not os.path.exists(m[: -len(".meta")]):
            orphans.append(m)

    for p in missing:
        report.fail(rel(project_root, p) + " :: 缺少 .meta（引擎会重建并换掉 guid）")
    for p in orphans:
        report.warn(rel(project_root, p) + " :: 没有对应资源的孤儿 meta")

    if not missing and not orphans:
        report.ok("所有资源与 .meta 一一对应")
    return len(missing)
