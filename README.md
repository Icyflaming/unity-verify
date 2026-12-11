# unity-verify

Static verification checks for Unity / Tuanjie projects.

**Discussion & questions: [GitHub Discussions](https://github.com/Icyflaming/unity-verify/discussions)** · [贡献指南](CONTRIBUTING.md)

Catches the class of failure that compiles clean, imports clean, and only shows up as a wrong picture on screen.

Zero dependencies. Python 3.7+. Does **not** need the Unity editor open. Drops straight into CI.

## Why

AI-assisted development in Unity fails in silence. Syntax errors are loud; these are not:

- A hand-written `.meta` whose guid decodes to **42 bytes instead of 41**. The YAML parser refuses the asset, the script never compiles, and `-executeMethod` fails with *"class could not be found"* — an error pointing nowhere near the cause.
- A **truncated PNG**. Unity imports it without complaint and renders a white quad.
- A scene reference whose guid no longer resolves. The field deserializes to null, the code takes its fallback branch, and nothing reports anything — the picture just turns white.

None of these are visible in a C# code review. This tool finds them before you push.

## Real-world result

Run on a real 2D roguelike project, the `scene` checker found **53 dangling references** — fields pointing at guids that no longer exist. None of them had ever produced an error: the code had fallback branches and procedurally generated its art at runtime, so the picture looked fine.

That is the kind of failure this tool exists for.

## Usage

```bash
python src/cli.py --project "E:/your/unity/project"
python src/cli.py --project . --only meta
python src/cli.py --project . --verbose
```

Exit codes: `0` pass, `1` failure, `2` usage error.

## Checkers

| name | level | checks | real incident |
|---|---|---|---|
| `meta` | fail | `.meta` guid decodes to 41 bytes and is unique across the project | Tuanjie YAML parser rejects a 42-byte guid; the asset is silently ignored |
| `png` | fail | IDAT inflates to exactly `h*(w*channels+1)` | truncated texture imports fine, renders as a white quad |
| `scene` | warn | scene/prefab guids resolve to a project or package asset; `SpriteRenderer.m_Sprite` is not null | dangling ref → null → fallback branch → white block |
| `transform` | warn | a class owning a `Rigidbody` does not write its own root `transform.local*` | animation fights physics; the body snaps to the origin or the collider deforms |
| `integrity` | fail | every asset and folder has a matching `.meta`, and no orphan `.meta` | a deleted `.meta` is rebuilt with a new guid; every reference silently breaks |
| `fields` | warn | `Set*("fieldName")` in scene-builder code names a field that exists anywhere in the project | renaming the field makes the reflected assignment a no-op; the scene keeps default values |

`warn` does not affect the exit code. Assigning serialized fields at runtime, and animating a child node, are both legitimate patterns — static analysis can flag them but cannot judge them. Only `meta` and `png` are deterministic errors and fail the build.

## Self-test

```bash
python test/run.py
```

Builds a throwaway Unity-like project containing a bad guid, a duplicate guid, a truncated texture, a dangling scene reference and a root-transform write, then asserts the checkers **actually fail** on it — and that a healthy fixture is **not** flagged. A checker that only ever prints OK is worth nothing.

## Config

Optional `unity-verify.json` in the project root:

```json
{
  "assets": "Assets",
  "skipDirs": ["ThirdParty"],
  "checkers": { "meta": true, "png": true, "scene": true, "transform": true }
}
```

## Use in CI

```yaml
- uses: actions/checkout@v4
- uses: actions/setup-python@v5
  with:
    python-version: '3.9'
- run: python test/run.py
```

## Relationship to unity-bridge

The two are complementary, not competing:

| | unity-verify | [unity-bridge](https://github.com/Icyflaming/unity-bridge) |
|---|---|---|
| Editor required | no | yes, it must be running |
| When | pre-commit / CI | during a session, interactive |
| Reads | assets and code on disk | live editor state |
| Output | exit code + report | JSON replies + files on disk |

`unity-verify` blocks bad commits in CI; `unity-bridge` lets tooling see what the running editor is doing.

## License

MIT
