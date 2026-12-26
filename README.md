# XPS Bone Names

**v0.3.7** · [简体中文说明](#简体中文) · [English guide](#english) · [历史版本 / Previous versions](packages/)

| 界面 / Interface | 安装包 / Download |
| --- | --- |
| 简体中文 | [xps_bone_names-0.3.7-zh_CN.zip](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true) |
| English | [xps_bone_names-0.3.7-en.zip](packages/xps_bone_names-0.3.7-en.zip?raw=true) |

**两个版本只选一个。** 两者使用相同的 `xps_bone_names` 插件目录，生成的骨名和 TXT 文件一致。

**Install one edition.** Both use the same `xps_bone_names` folder and produce identical bone names and TXT files.

## 简体中文

### 适用场景

将 MMD 模型（`.pmx`、`.pmd`）转成 XPS 时，原骨名可能是日文、缩写或连续编号，很难在 XPS 中找到左右对应的骨骼。本插件根据原名、父子关系、位置和材质权重建议名称，例如 `wing left 1a` 和 `wing right 1a`。左右以角色自身为准，`1a` 和 `1b` 表示第一条骨链的前两节。

插件在 Blender 中新建 `XPS Export` 场景，复制骨架和绑定网格，同步修改骨名与顶点组，保留原场景。实际的 `.xps` 文件由下表中的导出器写出。插件在本地运行，不转换动画、IK、物理或贴图。

### 安装

1. 下载上方**简体中文**安装包，保留 ZIP 格式。升级或切换语言时先保存工程，移除旧版并重启 Blender。GitHub 的 **Code → Download ZIP** 是整个项目的源码。
2. 打开 **编辑 → 偏好设置 → 插件**。Blender 2.80 点击顶部的 **安装…**，4.3 及以上版本点击右上角 **▼ → 从磁盘安装…**。选择下载的 ZIP，搜索 `Bone Names`，启用 **MMD → XPS | Bone Names**。
3. 准备一个 MMD 导入工具和一个 XPS 导出器。若已有导入完成的模型，只需准备导出器。

**MMD 导入工具**可任选其一。

- [CATS 原版][cats]（Blender 2.80）或 [NeoNeko 版发行包][cats-new]（按 Blender 版本选择）。[CATS Blender Plugin][cats-home] 集成了 MMD 导入、骨架整理和材质优化。在 3D 视图按 **N**，用 **CATS** 面板的模型导入功能打开 PMX 或 PMD。建议先跳过 **Fix Model** 和骨名翻译，以免改动原骨名、层级和权重。CATS 常规的 **Export Model** 面向 FBX，最后一步请使用 XPS 导出器。
- [MMD Tools][mmd]（[旧版 Blender 2.80][mmd-old]）可通过 **文件 → 导入 → MikuMikuDance Model (.pmd, .pmx)** 直接导入。

**XPS 导出器**按下表选择一个，在发行页下载对应插件 ZIP 并启用。以下组合已用测试模型验证。

| Blender | 导出器发行页 | 下载文件 |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2、4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS、5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

### 从 MMD 到 XPS

1. **预览。** 导入模型后，在物体或姿态模式下选中骨架，在 3D 视图按 **N → XPS Names → 预览骨名**。若前后方向有误，先勾选 **手动指定前方**，选择骨架局部坐标轴再预览。**重新预览会清除手工修改、TXT 导入结果和勾选。**
2. **检查。** 在 **已命名** 和 **未命名** 之间切换。点击原名或目标名可进入姿态模式并高亮对应骨骼。点击 **恢复骨架显示** 可还原临时可见性设置。问号表示当前没有目标名，导出时保留原名。
3. **修改。** 可直接编辑 **目标名**。处理附件时，选一节骨骼，选择 **类别 → 翅膀** 等选项，点击 **应用到列表当前链**。也可以选 **自定义**，例如输入 `aura flare`，插件自动添加方向和编号。使用 **保留原名** 或 **恢复自动判断** 可以重置整链。
4. **批量处理。** 在 **未命名** 中每条链勾选一节，选好类别后点击 **应用到勾选项**。沿复选框拖到末行并停留可自动下滚。也可以在姿态模式中多选骨骼，点击 **应用到姿态选中链**。整链处理会在分叉处停止，灰色复选框对应的骨骼可单独填写目标名。
5. **生成副本。** 核对 **模型原目录**，点击 **生成导出副本**。若未识别到原目录，按提示选择模型所在文件夹。插件写入两份 TXT，并切换到新场景，自动选中副本的骨架和网格。
6. **导出。** 保持骨架和网格选中，打开 **文件 → 导出 → XNALara / XPS → XNALara/XPS Model**。勾选 **Export Only Selected**，将 **File Format** 设为 **XPS**，选择 **V3** 并保存为 `.xps`。部分版本默认选中 ASCII。若菜单不可用，确认处于物体模式且至少选中一个网格。导出前检查网格有 UV 和材质节点，导出后在目标程序中检查骨骼与贴图。

### 复用 TXT 骨名对照

`bones_before.txt` 记录原名，`bones_after.txt` 记录副本中的实际名称。两份文件均为 UTF-8，无表头，每行一根，按 Blender 原骨架顺序排列，包括辅助骨和未改名的骨骼。重复导出时自动改用 `bones_001_before.txt` 和 `bones_001_after.txt` 等编号，不覆盖旧文件。

保留原名表，编辑目标表对应行。无需改名时填写原名，不能留空。选中**原骨架**，点击 **预览骨名 → 从 TXT 导入骨名**，分别选择 **转换前** 和 **转换后**，点击 **导入 TXT 到预览**。核对后直接生成副本。

插件检查两份文件的行数是否都等于模型骨骼数，并按原名匹配。原名缺失或重复、目标名重名（忽略大小写）、含冒号或超过 63 个 UTF-8 字节等错误都会中止导入并保留预览。导入成功会替换预览，保留外部骨名的大小写和空格。

## English

### When to use it

When converting an MMD model (`.pmx` or `.pmd`) to XPS, numbered bones, abbreviations and Japanese names can make matching left and right chains difficult. XPS Bone Names suggests names such as `wing left 1a` and `wing right 1a` using the original labels, hierarchy, positions and material weights. Left and right follow the character's perspective. The first two bones of chain 1 end in `1a` and `1b`.

The add-on copies the armature and bound meshes into a new `XPS Export` scene in Blender, renames bones and matching vertex groups, and leaves the original scene intact. A separate exporter writes the `.xps` file. The add-on runs locally and leaves animation, IK, physics and texture conversion to other tools.

### Installation

1. Download the **English** ZIP above and leave it zipped. To upgrade or switch languages, save your work, remove the previous edition and restart Blender. GitHub's **Code → Download ZIP** contains the entire source repository.
2. Open **Edit → Preferences → Add-ons**. In Blender 2.80 click **Install…** at the top. In Blender 4.3 and later choose **▼ → Install from Disk…** at the top right. Select the ZIP, search for `Bone Names` and enable **MMD → XPS | Bone Names**.
3. Install one MMD importer and one XPS exporter. If your model is already in Blender, you only need the exporter.

**Choose one MMD importer.**

- [Original CATS][cats] for Blender 2.80 or a [NeoNeko CATS release][cats-new] for your Blender version. [CATS Blender Plugin][cats-home] combines model import, rig cleanup and material optimization. Press **N** in the 3D Viewport and use the model import tool in the **CATS** tab to open a PMX or PMD. Skip **Fix Model** and bone translation initially to preserve the original names, hierarchy and weights. The usual CATS **Export Model** command targets FBX. Use an XPS exporter for the final step.
- [MMD Tools][mmd] ([legacy version for Blender 2.80][mmd-old]) imports models directly through **File → Import → MikuMikuDance Model (.pmd, .pmx)**.

**Choose one XPS exporter.** Download the indicated ZIP from the release page and enable it in Blender. These combinations were tested with a sample model.

| Blender | Exporter release | Download |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2, 4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS, 5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

### From MMD to XPS

1. **Preview.** After import, select the armature in Object or Pose Mode. In the 3D Viewport, press **N → XPS Names → Preview Bone Names**. If front and back are reversed, enable **Set Forward Axis** and choose an armature-local axis before previewing again. **A new preview clears manual edits, imported names and checkmarks.**
2. **Review.** Switch between **Named** and **Unnamed**. Click either name to highlight the original bone in Pose Mode. **Restore Armature Display** restores temporary visibility changes. A question mark means the target is blank and the original name will be kept.
3. **Edit.** Type a **Target Name** directly or select one accessory bone, choose a category such as **Wing** and click **Apply to Current Chain**. Choose **Custom** and enter a prefix such as `aura flare` to add direction and numbering automatically. **Keep Original Names** and **Restore Auto Detection** reset a chain.
4. **Edit several chains.** Under **Unnamed**, check one bone per chain, choose a category and click **Apply to Checked**. Drag down the checkbox column and hold at the last visible row to scroll. You can also select bones in Pose Mode and click **Apply to Selected Pose Chains**. Chains stop at branches. A disabled checkbox means you can still edit the target directly.
5. **Create the copy.** Check **Model Folder** and click **Create Export Copy**. If the original folder could not be detected, select it when prompted. The add-on writes two TXT files and selects the copied armature and meshes in the new scene.
6. **Export.** Keep the armature and meshes selected. Choose **File → Export → XNALara / XPS → XNALara/XPS Model**. Enable **Export Only Selected**, set **File Format** to **XPS**, choose **V3** and save as `.xps`. Some exporters default to ASCII. If the command is disabled, switch to Object Mode and select at least one mesh. Check UVs and material nodes before export, then inspect the rig and textures in the target application.

### Reuse a TXT mapping

`bones_before.txt` contains the original names and `bones_after.txt` contains the actual names on the copy. Both are UTF-8, with no header and one name per line in the original Blender armature order, including helpers and unchanged bones. Later exports use matching numbers such as `bones_001_before.txt` and `bones_001_after.txt` to preserve existing files.

Keep the original list and edit the corresponding lines in the target list. Repeat the original name for unchanged bones. Leave no blank lines. Select the **original armature**, click **Preview Bone Names → Import Names from TXT**, choose **Before** and **After**, then click **Load TXT into Preview**. Review the names and create the export copy directly.

Both line counts must equal the armature's bone count. The add-on matches by original name. Missing or repeated original names, duplicate targets ignoring case, colons and targets longer than 63 UTF-8 bytes cancel the import without changing the preview. A successful import replaces the preview and preserves capitalization and spaces.

## 验证与开发 / Testing and development

两个版本均在上表五个 Linux 版 Blender 中通过后台安装、启停和功能测试。用 MMD Tools 导入真实 PMX 后，两版骨名和 TXT 文件逐字节一致。另用带 UV 和材质节点的测试模型导出 XPS V3，核对了骨名、层级与权重。尚未验证 Windows、macOS、图形界面或 XPS 桌面程序。

Both editions passed background installation, enable/disable and functional tests on the five Linux Blender versions above. A real PMX imported through MMD Tools produced identical bone names and byte-for-byte matching TXT files. A separate sample with UVs and material nodes verified names, hierarchy and weights in XPS V3 exports. Windows, macOS, the graphical UI and the XPS desktop application remain untested.

Blender 5.x 的 [mayloglog 读取器][reader] 可能将父骨编号 0 误读为无父骨。若回读时层级异常，请用独立读取器核对。

The [mayloglog reader][reader] for Blender 5.x can misread parent index 0 as a missing parent. Check the file with another reader if the hierarchy changes on reimport.

在 `xps-bone-names` 根目录运行以下命令，`build.py` 会在 `dist/` 生成两个 ZIP。

Run these commands in `xps-bone-names`. The build creates both ZIPs in `dist/`.

```sh
python build.py
python -m unittest discover -s tests
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/xps_bone_names-0.3.7-zh_CN.zip
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py -- dist/xps_bone_names-0.3.7-en.zip
```

[人体别名 / Aliases](xps_bone_names/aliases.py) · [分类 / Categories](xps_bone_names/categories.py) · [空间配对 / Pairing](xps_bone_names/planning.py) · [TXT](xps_bone_names/text_map.py) · [翻译 / Localization](xps_bone_names/i18n.py)

[命名参考 / Naming](https://github.com/Hogarth-MMD/bones_renamer/blob/master/boneMaps_renamer.py) · [镜像参考 / Mirroring](https://github.com/AerysBat/XNALara/blob/master/PoseMirror.cs) · [代码风格 / Style](https://skills.sh/wshobson/agents/python-code-style) · [Ruff & mypy](pyproject.toml)

[cats-home]: https://github.com/absolute-quantum/cats-blender-plugin
[cats]: https://github.com/absolute-quantum/cats-blender-plugin/releases
[cats-new]: https://git.neoneko.org/NeoNeko/Cats-Blender-Plugin/releases
[mmd]: https://github.com/MMD-Blender/blender_mmd_tools/releases
[mmd-old]: https://github.com/powroupi/blender_mmd_tools/tree/dev_test
[xps28]: https://github.com/johnzero7/XNALaraMesh/releases/tag/v2.0.2
[xps4]: https://github.com/Valerie-Bosco/XNALara-io-Tools/releases/tag/v1.4.7
[xps5]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/releases/tag/5.3.1
[reader]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/blob/5.3.1/read_bin_xps.py#L334
