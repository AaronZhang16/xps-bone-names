# XPS Bone Names

[下载 v0.2.2 安装包](packages/xps_bone_names-0.2.2.zip?raw=true) · [查看安装包目录](packages/)

在 Blender 中将 MMD 人体骨骼和服装骨链改为 XPS 常用的英文名称，并同步重命名顶点组。插件在新场景中生成静止副本，保留原骨架和网格。

## 兼容性与安装

下载 `xps_bone_names-0.2.2.zip`，保留 ZIP 格式。安装时使用 Blender 自带的 Python，无需另装依赖。GitHub 的 **Code → Download ZIP** 是整个仓库的源码，不能直接作为插件安装。

1. 打开 **编辑 → 偏好设置 → 插件**（Edit → Preferences → Add-ons）。从旧版升级时，先移除旧插件并重启 Blender。
2. 按下表选择安装入口，选中下载的插件 ZIP 并确认。
3. 搜索 `Bone Names`，确认 **MMD → XPS | Bone Names** 已勾选。回到 3D 视图按 `N`，侧栏应出现 **XPS Names**。

| 已测试的 Blender 版本 | 插件页面的安装入口 |
| --- | --- |
| 2.80 | 顶部 **安装…**（Install…），安装后手动勾选启用 |
| 4.3.2、4.5.18 LTS | 右上角 **▼ → 从磁盘安装…**（Install from Disk…） |
| 5.2.6 LTS、5.3.1 | 右上角 **▼ → 从磁盘安装…**（Install from Disk…） |

以上版本均在 Linux 下通过安装、启用和合成模型测试，覆盖骨链编号、顶点组权重、骨骼层级与单侧变形。尚未验证 Windows、macOS 和第三方导入导出插件的组合。

## 使用

1. 用 [MMD Tools](https://github.com/MMD-Blender/blender_mmd_tools) 导入 PMX 或 PMD，选中骨架，点击 **XPS Names → 预览骨名**。点选一行可修改目标名，留空则保留原名。
2. 如果服装骨只有编号，切到姿态模式，选中同一件服装左右两侧的完整骨链，排除公共腰骨。选择类别，点击 **给选中链编号**。重新预览会清除手动修改。
3. 点击 **生成导出副本**，再用 [XPS 导出器](https://github.com/Valerie-Bosco/XNALara-io-Tools) 导出新场景中选中的对象。请使用与 Blender 版本匹配的导入和导出插件。

例如，`skirt left front 1a` 表示角色左前第 1 链的第一节，下一节为 `1b`，镜像侧为 `skirt right front 1a`。副本沿用原材质，插件不转换动画、IK 或物理效果。

## 修改和测试

人体别名（如 `左ひじ` → `arm left elbow`）见 [aliases.py](xps_bone_names/aliases.py)，服装分区和编号见 [planning.py](xps_bone_names/planning.py)。在仓库根目录运行以下命令，第一条会生成可安装的 `dist/xps_bone_names.zip`。

```sh
python build.py
python -m unittest discover -s tests
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/xps_bone_names.zip
```

代码风格参考 [python-code-style](https://skills.sh/wshobson/agents/python-code-style)。可选开发工具为 Ruff 和 mypy，配置见 [pyproject.toml](pyproject.toml)。

[人体骨名参考](https://github.com/Hogarth-MMD/bones_renamer/blob/master/boneMaps_renamer.py) · [镜像逻辑参考](https://github.com/AerysBat/XNALara/blob/master/PoseMirror.cs)
