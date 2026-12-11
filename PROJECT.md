# unity-verify

> 卖给「用 AI 写 Unity」的开发者的静态体检工具。开源免费版引流，Pro 版卖反向验证框架。

## 目标

把 `E:\unitywork\0012d` 里验证出来的「静默失败」检查抽象成通用 CLI。
变现链路：GitHub 免费版 → 掘金/知乎踩坑文引流 → Gumroad Pro 版（$29）+ 定制接入。

## 状态（2026-12-11）

- v0.3 可用：六个检查器 `meta` / `png` / `integrity`（fail）+ `scene` / `transform` / `fields`（warn）
- 自测覆盖六个检查器：坏 guid、重复 guid、截断贴图、悬空引用、null Sprite、根 Transform 写入、缺 .meta、悬空字段名
- `CHECKS.md` 汇总 30 个静默失败检查项，已实现 6 个
- **已发布**：https://github.com/Icyflaming/unity-verify（Public），CI `verify` 通过
- 0012d 实测：139 meta + 37 png 通过；scene 报 53 处悬空引用（场景是 32 hex guid，.meta 是团结引擎 56 字符 base64，无法互推，运行时靠程序化生成兜底）；transform 通过

## 入口

`src/cli.py`（零依赖，Python 3.7+）；自测 `test/run.py`

## 下一步

1. 补 `scene`（悬空 guid / `{fileID: 0}`）和 `transform`（动画写根节点）两个检查器
2. 发 GitHub 公开仓库 + 英文 README
3. 写第一篇引流文（那三条静默失败）发掘金，末尾挂仓库
4. Gumroad 上 Pro 版：反向验证框架 + 无头自检模板
