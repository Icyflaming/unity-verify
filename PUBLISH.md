# 发布到 GitHub

前提：一个 GitHub 账号（免费，邮箱注册，约 5 分钟）。

## 1. 建仓库

打开 https://github.com/new

- Repository name：`unity-verify`
- 选 **Public**
- **不要**勾选 "Add a README file" / "Add .gitignore" / "Choose a license"（本地都有）

点 Create repository。

## 2. 推送

在 PowerShell 里：

```powershell
cd E:\dshworkplace\unity-verify
git init
git add .
git commit -m "v0.2: meta / png / scene / transform checkers"
git branch -M main
git remote add origin https://github.com/<你的用户名>/unity-verify.git
git push -u origin main
```

把 `<你的用户名>` 换成你的 GitHub 用户名。

`git push` 时浏览器会弹出 GitHub 登录授权，点同意即可，不需要配 SSH key。

## 3. 确认 CI 绿了

进仓库页 → **Actions** 标签 → 应有一个绿色对勾（`verify` 工作流跑 `test/run.py`）。

如果是红的，把日志贴给 Agent。

## 4. 打版本标签（可选）

```powershell
git tag v0.2.0
git push origin v0.2.0
```

## 注意

- `unity-verify\` 是**独立仓库**，外层 `E:\dshworkplace` 已把它加进 `.gitignore`，两者不会打架。
- 仓库公开后，英文版 README 会直接显示；中文版在 `README.zh-CN.md`。
- 这个仓库目前只是工具本身。引流文章（掘金/知乎）和收款渠道是下一步。
