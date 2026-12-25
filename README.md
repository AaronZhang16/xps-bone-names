# XPS Bone Names

[下载 v0.3.0 安装包](packages/xps_bone_names-0.3.0.zip?raw=true) · [历史版本](packages/)

在 Blender 中为 MMD 模型生成人体和附件骨名，方便在 XPS 中查找、配对和摆姿。插件在新场景中复制骨架与网格，同步修改骨名和顶点组，保留原模型。全程本地运行，无需 AI 服务或额外 Python 包。

## 安装与升级

1. 下载 `xps_bone_names-0.3.0.zip`，不要解压。GitHub 的 **Code → Download ZIP** 是整个仓库的源码，无法直接安装。
2. 打开 **编辑 → 偏好设置 → 插件**（Edit → Preferences → Add-ons）。从旧版升级时，先移除旧插件并重启 Blender。
3. 按下表安装 ZIP，搜索 `Bone Names`，确认已勾选 **MMD → XPS | Bone Names**，版本为 **0.3.0**。

| 已测试的 Blender 版本 | 插件页面的安装入口 |
| --- | --- |
| 2.80 | 顶部 **安装…**（Install…），安装后手动启用 |
| 4.3.2、4.5.18 LTS、5.2.6 LTS、5.3.1 | 右上角 **▼ → 从磁盘安装…**（Install from Disk…） |

## 使用

1. 用 [MMD Tools](https://github.com/MMD-Blender/blender_mmd_tools) 导入 PMX 或 PMD。尽量在合并材质前预览，保留原始骨名和材质信息。
2. 选中骨架，在 3D 视图按 **N → XPS Names → 预览骨名**。点选一行可查看判断依据并修改目标名。留空保留原名。问号表示建议复核，已有目标名仍会写入副本。
3. **纠正整条骨链**。在列表点选任意一节，选择类别，点击 **应用到列表当前链**。也可在姿态模式各选一节，点击 **应用到姿态选中链**，一次调整多条链。
4. 点击 **生成导出副本**，用兼容当前 Blender 的 XPS 导出器导出新场景中已选中的对象。副本沿用原材质，插件不转换动画、IK、物理或贴图。

选择 **保留原名** 可跳过整链，选择 **恢复自动判断** 可撤销该链的手动分类。改类会重新计算同类编号，保留其他链手工编辑的目标名。**重新预览会清除全部手动修改**。若前后方向不明，勾选 **手动指定前方**，选择骨架局部方向后重新预览。

## v0.3.0 的命名规则

插件沿父子关系提取骨链，在人体关节和分叉处停止。先综合挂接位置、整链材质权重和中日英文骨名判断类别，再按位置配对编号。夹在有权重骨骼之间的零权重骨保留原名，不占用字母序号。

| 类别 | 命名示例 |
| --- | --- |
| 前后裙摆 | `skirt left front 1a`、`skirt center back 1a` |
| 尾巴 | `tail 1a`、`tail 1b` |
| 头部与手臂飘带 | `head ribbon left 1a`、`arm right ribbon 2a` |
| 头发、耳朵、挂饰 | `hair left 1a`、`ear right 1a`、`ornament center 1a` |

左右以角色自身为准。`1a` 表示第一条链的第一节，下一节为 `1b`。作者复用的 `Skirt_*` 英文名可能出现在头发和尾巴上，材质合并后也可能缺失线索。请检查多层裙摆、非对称发束和共用材质的附件。

## 验证与开发

上表五个 Linux 版本均通过 ZIP 安装、启停及合成模型测试。在 2.80、4.5.18 和 5.3.1 中另用真实 PMX 验证了改名、整链纠错、层级和权重。在 2.80 中用 [XNALaraMesh 2.0.2](https://github.com/johnzero7/XNALaraMesh) 测试了 XPS 导出及回读。尚未在 Windows、macOS 或 XPS 桌面程序中验证。

修改 [人体别名](xps_bone_names/aliases.py)、[整链分类](xps_bone_names/categories.py) 或 [空间配对和编号](xps_bone_names/planning.py) 后，在仓库根目录执行以下命令。第一条会生成 `dist/xps_bone_names.zip`。

```sh
python build.py
python -m unittest discover -s tests
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/xps_bone_names.zip
```

代码风格参考 [python-code-style](https://skills.sh/wshobson/agents/python-code-style)。可选开发工具为 Ruff 和 mypy，配置见 [pyproject.toml](pyproject.toml)。

[人体骨名参考](https://github.com/Hogarth-MMD/bones_renamer/blob/master/boneMaps_renamer.py) · [镜像逻辑参考](https://github.com/AerysBat/XNALara/blob/master/PoseMirror.cs)
