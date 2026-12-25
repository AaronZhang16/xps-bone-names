# XPS Bone Names

Blender 插件。将 MMD 模型的人体骨骼和服装骨链改成便于在 XPS 中查找、配对的英文名称，同时同步顶点组。所有改名都在新场景的静止副本中完成，原骨架保留。

## 安装与使用

1. 下载仓库源码并解压，或用 Git 克隆。进入包含 `build.py` 的目录，运行 `python build.py`（Python 3.11+）。
2. 在 Blender 的「偏好设置 → 插件 → 从磁盘安装」中选择 **`dist/xps_bone_names.zip`**，启用 **MMD → XPS | Bone Names**。GitHub 的源码 ZIP 不能直接安装。
3. 用 [MMD Tools](https://github.com/MMD-Blender/blender_mmd_tools) 导入 PMX 或 PMD。选中骨架，在 3D 视图按 **N → XPS Names → 预览骨名**。点选一行可改目标名，留空保留原名。
4. 点 **生成导出副本**，再用 [XPS 导出器](https://github.com/Valerie-Bosco/XNALara-io-Tools) 导出新场景中选中的对象。

**服装骨只有编号时**，先预览，再切到姿态模式，同时选中同一件服装左右两侧的完整骨链，排除公共腰骨。选类别后点 **给选中链编号**。例如 `skirt left front 1a` 表示角色左前第 1 链的第一节，下一节为 `1b`，镜像侧为 `skirt right front 1a`。重新预览会清除手动修改。

## 修改和测试

- 改人体别名，例如 `左ひじ` → `arm left elbow`，见 [aliases.py](xps_bone_names/aliases.py)。改服装分区和编号，见 [planning.py](xps_bone_names/planning.py)。
- 修改后重新运行 `python build.py`。普通 Python 测试和 Blender 集成测试分别运行以下命令。

```sh
python -m unittest discover -s tests
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py
```

代码风格参考 [python-code-style](https://skills.sh/wshobson/agents/python-code-style)。可选开发工具为 Ruff 和 mypy，配置见 [pyproject.toml](pyproject.toml)。

已用 Blender 4.3.2 的合成模型测试。插件不处理动画、IK、物理或材质转换，副本沿用原材质。实际摆姿效果请在 XPS 中确认。

[人体骨名参考](https://github.com/Hogarth-MMD/bones_renamer/blob/master/boneMaps_renamer.py) · [镜像逻辑参考](https://github.com/AerysBat/XNALara/blob/master/PoseMirror.cs)
