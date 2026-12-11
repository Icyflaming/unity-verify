# unity-verify

Unity / 团结引擎项目的静态体检工具。专治「编译通过、导入通过、只有画面不对」的那类静默失败。

零依赖，Python 3.7+，**不需要 Unity 开着**，可以直接放进 CI。

## 为什么需要

AI 辅助写 Unity 代码，最大的风险不是语法错误——语法错误编译就报。真正致命的是**静默失败**：

- 手写 `.meta` 时 guid 解码成 42 字节，引擎拒绝该资产 → 脚本不编译 → `-executeMethod` 报 "class could not be found"，错误指向十万八千里外
- 贴图被截断，Unity 照样导入，只是渲染成一块纯白方块
- 场景里引用的 asset guid 悬空，序列化成 `null`，代码走兜底分支 → 编译不报、日志不报、只有画面变白

这三类问题**静态读 C# 看不出来，跑起来也不抛异常**。本工具在提交前把它们抓出来。

## 实测结果

在一个真实的 2D 肉鸽工程上跑，`scene` 检查器抓出 **53 处悬空引用**——字段指向的 guid 已经不存在。这些从来没有报过错：代码有兜底分支、美术是运行时程序化生成的，所以画面一直"看起来正常"。

这就是这个工具存在的理由。

## 用法

```bash
# 全量检查
python src/cli.py --project "E:\your\unity\project"

# 只跑某一项
python src/cli.py --project . --only meta

# 显示通过的条目
python src/cli.py --project . --verbose
```

退出码：`0` 全部通过，`1` 有失败，`2` 用法错误。CI 直接看退出码即可。

## 检查器

| 名称 | 级别 | 查什么 | 对应的真实事故 |
|---|---|---|---|
| `meta` | fail | `.meta` 的 guid 必须解码为 41 字节、全局唯一 | 团结引擎 YAML 解析器拒绝 42 字节 guid，资产被静默忽略 |
| `png` | fail | 读 IDAT 字节流，解压后长度必须等于 `h*(w*channels+1)` | 截断贴图导入成功，渲染成白块 |
| `scene` | warn | 场景/预制体引用的 guid 是否存在于项目或 PackageCache；SpriteRenderer 的 `m_Sprite` 是否为 null | 悬空引用解析成 null，代码走兜底，画面变白块 |
| `transform` | warn | 含 `Rigidbody` 的类是否写自己的根 `transform.local*` | 动画和物理抢同一个 Transform，角色被拽回原点、碰撞盒跟着变形 |

`warn` 级不影响退出码。原因很实际：运行时给 SerializedField 赋值、把视觉挂到子节点再改 scale，都是合法模式，静态检查只能提示，不能判定为错。只有 `meta` 和 `png` 是确定性错误，才让 CI 失败。

## 自测

```bash
python test/run.py
```

自测会造一个含坏 guid、重复 guid、截断贴图的临时工程，**断言检查器真的报红**，再断言健康样本不被误报。只打印 OK 的检查器没有价值。

## 配置

工程根目录放 `unity-verify.json`（可选）：

```json
{
  "assets": "Assets",
  "skipDirs": ["ThirdParty"],
  "checkers": { "meta": true, "png": true }
}
```

## 和 unity-bridge 的区别

两者互补，不是竞争：

| | unity-verify | [unity-bridge](https://github.com/Icyflaming/unity-bridge) |
|---|---|---|
| 需要编辑器 | 不需要 | 需要开着 |
| 时机 | 提交前 / CI | 调试中 / 交互 |
| 读什么 | 磁盘上的资产和代码 | 编辑器内存里的实时状态 |
| 输出 | 退出码 + 报告 | JSON 回包 + 落盘文件 |

`unity-verify` 在 CI 里挡坏提交；`unity-bridge` 让工具看得见运行中的编辑器。

## License

MIT
