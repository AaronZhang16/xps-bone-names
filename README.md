# XPS Bone Names

**v0.3.7** · [English ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true) · [中文版 ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true) · [中文说明](#插件能做什么) · [Previous versions / 历史版本](packages/) · [Project structure / 项目结构](#project-structure--项目结构)

## What it does

XPS Bone Names is a Blender add-on for renaming bones when converting MMD models (`.pmx` or `.pmd`) to XPS. Preview the proposed names, edit them, then create a separate `XPS Export` scene with the renamed armature, bound meshes and matching vertex groups. A separate XPS exporter writes the `.xps` file.

## Why rename MMD bones?

One model might call the left elbow `左ひじ` and another `Elbow.L`. Both can become `arm left elbow`. For accessories, a label like `wing left 1b` tells you which side, chain and joint to pose. Its counterpart is `wing right 1b`. Left and right follow the character’s perspective.

The add-on uses names, hierarchy, positions and material weights to suggest matches. You can highlight uncertain bones in the viewport, assign a category to several chains at once and reuse edits from TXT files. The original scene stays intact.

## How to use it

### 1. Install the add-on

1. Download the [English ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true) and leave it zipped. Install one language edition only. Both use the `xps_bone_names` folder and produce identical bone names. To upgrade or switch languages, save your work, remove the old edition and restart Blender.
2. Open **Edit → Preferences → Add-ons**. In Blender 2.80 click **Install…**. In Blender 4.3 and later choose **▼ → Install from Disk…**.
3. Select the ZIP, search for `Bone Names` and enable **MMD → XPS | Bone Names**. GitHub’s **Code → Download ZIP** contains the entire repository.

### 2. Import the MMD model

If your model is already in Blender, continue to step 3. Otherwise, choose one importer.

- **[CATS Blender Plugin][cats-home]** combines model import, rig cleanup and material optimization. Choose [original CATS for Blender 2.80][cats] or a [NeoNeko release for your Blender version][cats-new]. Press **N** in the 3D Viewport and open the PMX or PMD from the **CATS** panel. Skip **Fix Model** and bone translation initially to preserve the original names, hierarchy and weights.
- **[MMD Tools][mmd]** ([Blender 2.80 version][mmd-old]) opens PMX and PMD files directly through **File → Import → MikuMikuDance Model**.

### 3. Preview and edit names

Select the armature in Object or Pose Mode. In the 3D Viewport, press **N** and choose **XPS Names → Preview Bone Names**. If front and back are reversed, enable **Set Forward Axis**, choose an armature-local axis and preview again **before editing**. A new preview clears edits, imported names and checkmarks.

| Task | Action |
| --- | --- |
| Locate a bone | Click its original or target name to highlight it in Pose Mode. **Restore Armature Display** resets temporary visibility changes. |
| Rename one bone | Edit **Target Name**. A blank target appears under **Unnamed** with a question mark and keeps its original name on export. |
| Rename a chain | Select one bone, choose **Category → Wing** and click **Apply to Current Chain**. For a custom prefix, choose **Custom** and enter a name such as `aura flare`. Direction and numbering are automatic. |
| Rename several chains | Under **Unnamed**, check one bone per chain, choose a category and click **Apply to Checked**. Drag down the checkbox column and hold at the last visible row to scroll. In Pose Mode you can also use **Apply to Selected Pose Chains**. |
| Reset a chain | Choose **Keep Original Names** or **Restore Auto Detection**, then apply it to the chain. |

Chain selection stops at branches. If a checkbox is disabled, edit the target directly.

### 4. Create the copy and export XPS

Check **Model Folder** and click **Create Export Copy**. If Blender cannot locate the model folder, select it when prompted. The add-on saves two TXT files and selects the copied armature and meshes in the new scene.

The usual CATS **Export Model** command targets FBX. To write `.xps`, install and enable one of these exporters.

| Blender | Exporter release | ZIP to install |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2, 4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS, 5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

In Object Mode, keep the copied armature and at least one bound mesh selected. Choose **File → Export → XNALara / XPS → XNALara/XPS Model**. Enable **Export Only Selected**, set **File Format** to **XPS** and choose **V3**. Some exporters default to ASCII. Check UVs and material nodes before export, then inspect the rig and textures in the target application.

The add-on prepares a static copy and leaves animation, IK, physics and texture conversion to other tools. If a bone loses its parent when you reimport in Blender 5.x, the [mayloglog reader][reader] can misread parent index 0. Check the file with another reader.

### Reuse a TXT mapping (optional)

`bones_before.txt` lists original names and `bones_after.txt` lists the names on the copy. Both use UTF-8, one name per line, with no header. Lines follow the original armature order, including helpers and unchanged bones. Later exports use matching numbers such as `bones_001_before.txt` and `bones_001_after.txt`.

1. Keep the original list and edit the matching lines in the target list. Repeat the original name for unchanged bones. Leave no blank lines.
2. Select the original armature. Choose **Preview Bone Names → Import Names from TXT**, select **Before** and **After**, then click **Load TXT into Preview**.
3. Review the imported names and click **Create Export Copy** directly.

Both line counts must match the armature’s bone count. The add-on matches by original name and rejects missing or repeated originals, duplicate targets ignoring case, colons and targets longer than 63 UTF-8 bytes. Failed imports leave the preview intact. Successful imports replace it and preserve capitalization and spaces.

---

## 插件能做什么

XPS Bone Names 是一款 Blender 骨骼重命名插件，用于将 MMD 模型（`.pmx`、`.pmd`）转换为 XPS 时整理骨名。你可以先预览和修改命名建议，再生成独立的 `XPS Export` 场景。插件会复制骨架和绑定网格，同步修改骨名和顶点组。最后由 XPS 导出器写出 `.xps` 文件。

## 为什么要重命名 MMD 骨骼

同一根左肘骨，在不同模型里可能叫 `左ひじ` 或 `Elbow.L`。插件可以将它们统一为 `arm left elbow`。调整翅膀时，`wing left 1b` 表示角色左翼第一条骨链的第二节，对应的右翼骨骼是 `wing right 1b`。这样就能按名称找到两侧对应的骨骼，方便对称摆姿。

插件结合原名、父子关系、空间位置和材质权重给出建议。遇到难以判断的骨骼，可以直接在视图中高亮定位，批量指定类别，再用 TXT 保存修改结果，方便下次复用。原场景保持不变。

## 如何使用

### 1. 安装插件

1. 下载[中文版 ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true)，无需解压。两个语言版本共用 `xps_bone_names` 目录，生成的骨名一致，**只需安装一个版本**。升级或切换语言时，先保存工程，移除旧版并重启 Blender。
2. 打开 **编辑 → 偏好设置 → 插件**。Blender 2.80 点击 **安装…**，Blender 4.3 及以上版本点击 **▼ → 从磁盘安装…**。
3. 选择安装包，搜索 `Bone Names`，启用 **MMD → XPS | Bone Names**。GitHub 的 **Code → Download ZIP** 下载的是整个仓库的源码。

### 2. 导入 MMD 模型

如果模型已经导入 Blender，可直接进入第 3 步。否则任选以下一种工具。

- **[CATS Blender Plugin][cats-home]** 集成了模型导入、骨架整理和材质优化。Blender 2.80 可用 [CATS 原版][cats]，其他版本可在 [NeoNeko 发行页][cats-new]选择对应的安装包。在 3D 视图按 **N**，打开 **CATS** 面板，导入 PMX 或 PMD。建议先跳过 **Fix Model** 和骨名翻译，以免原骨名、层级或权重发生变化。
- **[MMD Tools][mmd]**（[Blender 2.80 旧版][mmd-old]）可通过 **文件 → 导入 → MikuMikuDance Model** 直接打开 PMX 或 PMD。

### 3. 预览和修改骨名

在物体或姿态模式下选中骨架，在 3D 视图按 **N**，打开 **XPS Names → 预览骨名**。如果前后方向颠倒，请在编辑前勾选 **手动指定前方**，选择骨架局部坐标轴后重新预览。**重新预览会清除手工修改、TXT 导入结果和勾选。**

| 想做的操作 | 使用方法 |
| --- | --- |
| 定位骨骼 | 点击原名或目标名，在姿态模式中高亮对应骨骼。点击 **恢复骨架显示** 可还原临时可见性设置。 |
| 修改单根骨骼 | 直接编辑 **目标名**。留空时该骨骼会移到 **未命名**，左侧显示问号，导出时保留原名。 |
| 修改整条骨链 | 选中其中一节，选择 **类别 → 翅膀**，点击 **应用到列表当前链**。也可选择 **自定义** 并输入 `aura flare` 等前缀，插件自动添加方向和编号。 |
| 批量修改多条骨链 | 在 **未命名** 中每条链勾选一节，选好类别后点击 **应用到勾选项**。沿复选框拖到末行并停留可自动下滚。也可在姿态模式中多选骨骼，点击 **应用到姿态选中链**。 |
| 重置骨链 | 选择 **保留原名** 或 **恢复自动判断**，再应用到对应骨链。 |

整链处理会在分叉处停止。若复选框为灰色，仍可直接填写目标名。

### 4. 生成副本并导出 XPS

核对 **模型原目录**，点击 **生成导出副本**。若未能自动定位目录，按提示选择模型所在文件夹。插件会保存两份 TXT，切换到新场景并选中副本的骨架和网格。

CATS 的常规 **Export Model** 命令面向 FBX。要写出 `.xps` 文件，请根据 Blender 版本安装并启用一个 XPS 导出器。

| Blender | 导出器发行页 | 应安装的 ZIP |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2、4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS、5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

在物体模式下，保持副本的骨架和至少一个绑定网格处于选中状态。打开 **文件 → 导出 → XNALara / XPS → XNALara/XPS Model**，勾选 **Export Only Selected**，将 **File Format** 设为 **XPS**，选择 **V3**。部分导出器默认选中 ASCII。导出前检查 UV 和材质节点，导出后在目标程序中检查骨骼与贴图。

插件生成静态副本，不转换动画、IK、物理或贴图。若在 Blender 5.x 回读时发现父骨丢失，可换一个读取器核对。[mayloglog 读取器][reader] 可能将父骨编号 0 误读为无父骨。

### 可选步骤 · 复用 TXT 骨名对照

`bones_before.txt` 记录原名，`bones_after.txt` 记录副本中的实际名称。两份文件均为 UTF-8，无表头，每行一根，按原骨架顺序排列，包括辅助骨和未改名的骨骼。重复导出时会使用 `bones_001_before.txt` 和 `bones_001_after.txt` 等成对编号，避免覆盖旧文件。

1. 保留原名表，编辑目标表的对应行。无需改名时填入原名，不能留空。
2. 选中原骨架，打开 **预览骨名 → 从 TXT 导入骨名**，分别选择 **转换前** 和 **转换后** 文件，点击 **导入 TXT 到预览**。
3. 核对导入结果，直接点击 **生成导出副本**。

两份文件的行数都必须等于当前骨架的骨骼总数。插件按原名匹配。原名缺失或重复、目标名重名（忽略大小写）、含冒号或超过 63 个 UTF-8 字节都会导致导入失败。失败时保留原有预览，成功时替换预览并保留外部骨名的大小写和空格。

---

## Project structure / 项目结构

The Blender add-on lives in [`xps_bone_names/`](xps_bone_names/). Start with `ui.py` for an action in the panel, or `planning.py` for a naming decision.

插件源码位于 [`xps_bone_names/`](xps_bone_names/)。排查面板操作时从 `ui.py` 入手，排查命名结果时先看 `planning.py`。

| File | Responsibility | 维护说明 |
| --- | --- | --- |
| [`__init__.py`](xps_bone_names/__init__.py) | Add-on metadata, version, language and registration | 插件信息、版本号、界面语言及注册入口 |
| [`ui.py`](xps_bone_names/ui.py) | Sidebar, preview state and operators | 侧栏、已命名与未命名分组、批量改类、TXT 导入和生成副本按钮 |
| [`scene.py`](xps_bone_names/scene.py) | Reads the rig and mesh weights, locates the model folder and creates the export copy | 读取骨架与网格权重，定位模型目录，复制场景对象并同步顶点组 |
| [`aliases.py`](xps_bone_names/aliases.py) | Maps multilingual body bone aliases to XPS names | 新增人体别名时修改 `BODY_NAMES` 或 `PAIRED_NAMES` |
| [`categories.py`](xps_bone_names/categories.py) | Splits and classifies accessory chains, validates custom prefixes | 附件骨链拆分、类别判断和自定义前缀校验 |
| [`planning.py`](xps_bone_names/planning.py) | Determines character axes, pairs chains and resolves naming conflicts | 判断左右前后、镜像配对、编号和处理重名 |
| [`focus.py`](xps_bone_names/focus.py) · [`drag.py`](xps_bone_names/drag.py) | Viewport highlighting and checkbox drag scrolling | 前者负责高亮和恢复显示，后者负责拖选与自动滚动 |
| [`text_map.py`](xps_bone_names/text_map.py) | Reads, validates and writes paired TXT files | 核对数量、原名与目标名，处理成对写入和文件编号 |
| [`i18n.py`](xps_bone_names/i18n.py) | Selects bilingual labels and translates planner notes | `tr()` 选择界面文案，`explain()` 翻译命名原因，骨名本身保持不变 |
| [`tests/`](tests/) | Naming, TXT and language tests. `fixture.py` builds a sample rig for `blender_smoke.py` | 命名、TXT 和双语用例。`fixture.py` 提供测试骨架，`blender_smoke.py` 操作 Blender 插件 |
| [`build.py`](build.py) · [`packages/`](packages/) | Builds both ZIPs in `dist/`. Published archives live in `packages/` | 打包脚本将两个 ZIP 写入 `dist/`，仓库下载链接指向 `packages/` 下的发布包 |
| [`pyproject.toml`](pyproject.toml) | Ruff and mypy settings | 代码风格和类型检查配置 |

**Preview / 预览** — `xpn.scan` → `scene.extract()` → `planning.plan()` → `ui.py`

**Export copy / 生成副本** — `xpn.build` → `scene.create_copy()` → `text_map.write_pair()`

The preview sorts rows for display. TXT files follow the source armature order. Match edits by original bone name, never by the visible row number.

预览列表会重新排序，TXT 则沿用原骨架顺序。维护导入和批量编辑逻辑时，请用原骨名匹配记录，避免按列表行号错配。

[cats-home]: https://github.com/absolute-quantum/cats-blender-plugin
[cats]: https://github.com/absolute-quantum/cats-blender-plugin/releases
[cats-new]: https://git.neoneko.org/NeoNeko/Cats-Blender-Plugin/releases
[mmd]: https://github.com/MMD-Blender/blender_mmd_tools/releases
[mmd-old]: https://github.com/powroupi/blender_mmd_tools/tree/dev_test
[xps28]: https://github.com/johnzero7/XNALaraMesh/releases/tag/v2.0.2
[xps4]: https://github.com/Valerie-Bosco/XNALara-io-Tools/releases/tag/v1.4.7
[xps5]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/releases/tag/5.3.1
[reader]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/blob/5.3.1/read_bin_xps.py#L334
