# XPS Bone Names

[下载 v0.3.4 安装包](packages/xps_bone_names-0.3.4.zip?raw=true) · [历史版本](packages/)

在 Blender 中为 MMD 模型生成人体和附件骨名，方便在 XPS 中查找、配对和摆姿。插件在新场景中复制骨架与网格，同步修改骨名和顶点组，保留原模型。全程本地运行，无需 AI 服务或额外 Python 包。

## 安装与升级

1. 下载 `xps_bone_names-0.3.4.zip`，不要解压。GitHub 的 **Code → Download ZIP** 是整个仓库的源码，无法直接安装。
2. 打开 **编辑 → 偏好设置 → 插件**（Edit → Preferences → Add-ons）。升级前请先保存工作，移除旧插件并完全重启 Blender，避免沿用旧版界面。
3. 按下表安装 ZIP，搜索 `Bone Names`，勾选 **MMD → XPS | Bone Names**。在 3D 视图按 **N → XPS Names**，确认面板标题显示 **0.3.4**。

| 已测试的 Blender 版本 | 插件页面的安装入口 |
| --- | --- |
| 2.80 | 顶部 **安装…**（Install…），安装后手动启用 |
| 4.3.2、4.5.18 LTS、5.2.6 LTS、5.3.1 | 右上角 **▼ → 从磁盘安装…**（Install from Disk…） |

## 使用

1. 用 [MMD Tools](https://github.com/MMD-Blender/blender_mmd_tools) 导入 PMX 或 PMD。尽量在合并材质前预览，保留原始骨名和材质信息。
2. 选中骨架，在 3D 视图按 **N → XPS Names → 预览骨名**。点击 **已命名** 或 **未命名** 切换列表，两个标签会显示各自的骨骼数量。
3. 点击骨名在 3D 视图中核对位置。单条链选好类别后点击 **应用到列表当前链**。多条链可在 **未命名** 中分别勾选一节，选择同一类别，点击 **应用到勾选项**。生成目标名的骨骼会移入 **已命名**。
4. 点击 **生成导出副本**，用兼容当前 Blender 的 XPS 导出器导出新场景中已选中的对象。副本沿用原材质，插件不转换动画、IK、物理或贴图。

### 翅膀与自定义类别

选择 **类别 → 翅膀** 可手动标记翅膀。选择 **类别 → 自定义** 后，在下方输入类别名（例如 `aura flare` 或 `流光`），再应用到当前链、勾选项或姿态选中链。更换输入内容时，其他链已指定的类别会保留。

插件会将英文转为小写、合并多余空格，按类别独立配对和编号。只需输入名称，方向词（`left`、`right`、`center`）和编号由插件添加。若类别为空、包含冒号、与内置选项重复，或生成的骨名重名、超过 63 个 UTF-8 字节，插件会提示修改，保留原有勾选。

### 定位与批量改类

- **点击名称**会进入姿态模式，选中并高亮原骨架上的对应骨骼。原名和目标名都可点击。一次定位一根，列表勾选保持不变。若看不到骨骼，请开启视图叠加层中的骨骼显示。
- **恢复骨架显示**会还原定位时临时开启的前置显示和骨骼可见性。切换定位会先还原上一根骨骼的显示设置，保存文件、重新预览及生成副本前也会还原。
- **勾选框**决定哪些链参与批量操作。例如勾选左披风的两节和右披风的一节，按钮会显示 **3 根 / 2 条链**。两条链各处理一次，完成后清空对应勾选。灰色框表示该骨骼不参与整链分类，可直接填写目标名。
- **拖选时自动下滚**。在 **未命名** 列表里按住鼠标左键，沿复选框一列向下拖到当前可见的最后一行，稍停后列表会继续向下滚动并勾选新行。从已勾选的框开始拖动可连续取消勾选。移回列表中部会暂停，松开鼠标或到达列表末尾会停止。
- 点击 **清空勾选** 可返回单链操作。也可在姿态模式中直接选中多根骨骼，点击 **应用到姿态选中链**。

**问号**表示目标名为空，导出时保留原名。直接填写或清空目标名会自动换组。选择 **保留原名** 可将整链移回 **未命名**，**恢复自动判断** 可撤销该链的手动分类。

改类会更新选中链的所有节并重新计算同类编号，保留其他链手工编辑的目标名。**无需重新预览，重新预览会清除全部手动修改和勾选。** 若前后方向不明，可在预览前勾选 **手动指定前方** 并选择骨架局部方向。

## 命名规则

插件沿父子关系提取骨链，在人体关节和分叉处停止。先综合挂接位置、整链材质权重和中日英文骨名判断类别，再按位置配对编号。夹在有权重骨骼之间的零权重骨保留原名，不占用字母序号。

| 类别 | 命名示例 |
| --- | --- |
| 前后裙摆 | `skirt left front 1a`、`skirt center back 1a` |
| 尾巴 | `tail 1a`、`tail 1b` |
| 翅膀 | `wing left 1a`、`wing right 1a` |
| 自定义 | `aura flare left 1a`、`流光 center 1a` |
| 头部与手臂飘带 | `head ribbon left 1a`、`arm right ribbon 2a` |
| 头发、耳朵、挂饰 | `hair left 1a`、`ear right 1a`、`ornament center 1a` |

左右以角色自身为准。`1a` 表示第一条链的第一节，下一节为 `1b`。作者复用的 `Skirt_*` 英文名可能出现在头发和尾巴上，材质合并后也可能缺失线索。请检查多层裙摆、非对称发束和共用材质的附件。

## 验证与开发

v0.3.4 在表中五个 Linux 版本上通过 ZIP 安装、启停和后台功能测试。用真实 PMX 的骨架验证了三组对称附件链的批量命名与独立编号。另在 Blender 2.80 中用 [XNALaraMesh 2.0.2](https://github.com/johnzero7/XNALaraMesh) 导出并回读合成模型，核对了翅膀、中英文自定义骨名和层级。尚未在图形界面、Windows、macOS 或 XPS 桌面程序中验证。

修改 [人体别名](xps_bone_names/aliases.py)、[整链分类](xps_bone_names/categories.py) 或 [空间配对和编号](xps_bone_names/planning.py) 后，在仓库根目录执行以下命令。第一条会生成 `dist/xps_bone_names.zip`。

```sh
python build.py
python -m unittest discover -s tests
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/xps_bone_names.zip
```

代码风格参考 [python-code-style](https://skills.sh/wshobson/agents/python-code-style)。可选开发工具为 Ruff 和 mypy，配置见 [pyproject.toml](pyproject.toml)。

[人体骨名参考](https://github.com/Hogarth-MMD/bones_renamer/blob/master/boneMaps_renamer.py) · [镜像逻辑参考](https://github.com/AerysBat/XNALara/blob/master/PoseMirror.cs)
