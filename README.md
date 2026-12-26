# XPS Bone Names

**XPS Bone Names** is a Blender add-on for batch renaming bones when converting MikuMikuDance models (`.pmx` or `.pmd`) to XNALara/XPS. Import the model, review the proposed names, then export a renamed copy. Your original rig and meshes stay intact.

**v0.3.7** · [English ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true) · [中文版 ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true) · [中文说明](#项目简介) · [Previous versions / 历史版本](packages/) · [Project structure / 项目结构](#project-structure--项目结构)

## Requirements

- **Blender** — See the table below for versions tested with this add-on.
- **MMD model** — Import it with [CATS][cats-home] or [MMD Tools][mmd], or use a model already in Blender. To create an export copy, at least one mesh must reference the selected rig through an **Armature** modifier.
- **XPS exporter** — Only needed to write the `.xps` file. Choose one for your Blender version.

| Tested Blender version | XPS exporter | ZIP to install |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2, 4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS, 5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

## What gets renamed?

The add-on uses existing names, the bone hierarchy, joint positions and mesh weights to suggest XPS-style names. You can review every suggestion before creating the copy.

- **Body bones** — `左ひじ` and `Elbow.L` on different models can both become `arm left elbow`.
- **Clothing and accessories** — `skirt left front 1b` identifies the second joint in the first skirt chain on the character’s front left. You can correct a whole chain at once.
- **Vertex groups** — When you create the `XPS Export` scene, the add-on renames matching vertex groups along with the bones on the copy. Bones without a target keep their original names.

These examples from [PMX to XPS Bone Renamer][reference] show how the names look in Blender and XPS. The exact order of words and numbers can differ in v0.3.7.

| Before renaming | After renaming |
| --- | --- |
| ![Blender Outliner with numbered skirt bones](docs/images/blender-before.png) | ![Blender Outliner with skirt bones labeled by side and position](docs/images/blender-after.png) |
| ![XPS bone list with separate entries for elbows and fingers](docs/images/xps-before.png) | ![XPS tree with arm and finger bones grouped by name](docs/images/xps-after.png) |

## Why rename MMD bones?

A numbered skirt bone gives you few clues about which part of the skirt will move. Names that share a prefix let XPS group related bones together. When posing a pair of wings, you can find the counterpart of `wing left 1b` by looking for `wing right 1b`.

When a tail hangs close to a skirt, the add-on may classify it as another skirt chain. Click the bone to check it in the viewport and correct the category if needed. You can reuse your corrections on the same rig using the two TXT files saved with each export copy.

## How to use it

### 1. Install the add-on

1. Download the [English ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true) or [Chinese ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true). Leave it zipped. GitHub’s **Code → Download ZIP** downloads the full source tree.
2. Open **Edit → Preferences → Add-ons**. In Blender 2.80 click **Install…** as shown below. In Blender 4.3 and later choose **▼ → Install from Disk…**.
3. Select the v0.3.7 ZIP in the file list. The screenshot shows an old `0.3.4` filename in the text field. Check that it updates to the ZIP you selected, then click **Install Add-on from File…** in Blender 2.80.
4. Search for `Bone Names` and check **MMD → XPS | Bone Names** to enable it.

| Blender 2.80 · Edit → Preferences | Add-ons → Install… |
| --- | --- |
| ![Preferences in the Blender Edit menu](docs/images/blender-preferences.png) | ![Install button in the Add-ons tab](docs/images/blender-install.png) |
| **Select the ZIP and confirm** | **Enable the add-on** |
| ![Blender file browser showing the v0.3.7 English ZIP and the Install Add-on from File button](docs/images/install-zip.webp) | ![Checked MMD → XPS Bone Names entry in Blender Preferences](docs/images/enable-addon.webp) |

**Install only one language edition.** Both use the `xps_bone_names` folder and produce the same bone names. To switch languages or upgrade, save your work, remove the old edition and restart Blender before installing the new one.

### 2. Import the MMD model

If your model is already in Blender, continue to step 3. Otherwise, choose one importer.

- **[CATS Blender Plugin][cats-home]** combines model import, rig cleanup and material optimization. Choose [original CATS for Blender 2.80][cats] or a [NeoNeko release for your Blender version][cats-new]. Press **N** in the 3D Viewport and open the PMX or PMD from the **CATS** panel. Skip **Fix Model** and bone translation initially to preserve the original names, hierarchy and weights.
- **[MMD Tools][mmd]** ([Blender 2.80 version][mmd-old]) opens PMX and PMD files directly through **File → Import → MikuMikuDance Model**.

### 3. Preview and edit names

1. Select the armature in Object or Pose Mode. In the 3D Viewport, press **N** and choose **XPS Names → Preview Bone Names**.

   ![XPS Bone Names panel with Preview Bone Names and Set Forward Axis](docs/images/preview-bone-names.webp)

2. Check front and back before editing. If they are reversed, enable **Set Forward Axis**, select an armature-local axis and preview again. **A new preview clears manual edits, imported names and checkmarks.**
3. Review **Named** to check the suggestions. Open **Unnamed** to find bones marked with a question mark.

| Named · Review a hair chain | Unnamed · Assign a category to several wing chains |
| --- | --- |
| ![Named tab with suggested hair names and the target name field](docs/images/named-bones.webp) | ![Unnamed tab with wing bones checked and Wing highlighted in the category menu](docs/images/unnamed-wing-chains.webp) |
| Select a row to check the original and proposed names. The first bone here has the target `hair center 1a`. | Check one bone per chain, choose **Category → Wing**, then click **Apply to Checked**. Bones with new names move to **Named**. |

| Task | Action |
| --- | --- |
| Locate a bone | Click its original or target name to highlight it in Pose Mode. **Restore Armature Display** resets temporary visibility changes. |
| Rename one bone | Edit **Target Name**. Clear the field to keep the original name on export. |
| Rename a chain | Select one bone, choose **Category → Wing** and click **Apply to Current Chain**. For a custom prefix, choose **Custom** and enter a name such as `aura flare`. Direction and numbering are automatic. |
| Rename several chains | Drag down the checkbox column in **Unnamed** and hold at the last visible row to scroll. Choose a category and click **Apply to Checked**. In Pose Mode you can also use **Apply to Selected Pose Chains**. |
| Reset a chain | Choose **Keep Original Names** or **Restore Auto Detection**, then apply it to the chain. |

A category change affects the whole chain up to a branch. Check the warning about already named bones before applying. If a checkbox is disabled, edit the target directly.

### 4. Create the copy and export XPS

1. Check **Model Folder** and click **Create Export Copy**. Choose the original model folder if prompted. The add-on saves two TXT files there and selects the copies in the new **XPS Export** scene.
2. In Object Mode, keep the copied armature and at least one bound mesh selected. Check UVs and material nodes, then use the [XPS exporter](#requirements) under **File → Export → XNALara / XPS → XNALara/XPS Model**. The usual CATS **Export Model** command targets FBX.
3. Enable **Export Only Selected**, set **File Format** to **XPS** and choose **V3**. Some exporters default to ASCII. Open the exported file in XPS and check the rig and textures.

The add-on prepares a static copy and leaves animation, IK, physics and texture conversion to other tools. If a bone appears to lose its parent on reimport in Blender 5.x, check the file with another reader. The [mayloglog reader][reader] can misinterpret parent index 0.

### Reuse a TXT mapping (optional)

`bones_before.txt` lists original names and `bones_after.txt` lists the names on the copy. Both use UTF-8, one name per line, with no header. Lines follow the original armature order, including helpers and unchanged bones. Later exports use matching numbers such as `bones_001_before.txt` and `bones_001_after.txt`.

1. Keep the original list and edit the matching lines in the target list. Repeat the original name for unchanged bones. Leave no blank lines.
2. Select the original armature. Choose **Preview Bone Names → Import Names from TXT**, select **Before** and **After**, then click **Load TXT into Preview**.
3. Review the imported names and click **Create Export Copy** directly.

Both line counts must match the armature’s bone count. The add-on matches by original name and rejects missing or repeated originals, duplicate targets ignoring case, colons and targets longer than 63 UTF-8 bytes. Failed imports leave the preview intact. Successful imports replace it and preserve capitalization and spaces.

---

## 项目简介

**XPS Bone Names** 是一款 Blender 插件，用于批量重命名骨骼，方便把 MikuMikuDance 模型（`.pmx` 或 `.pmd`）转换为 XNALara/XPS 模型。导入模型后，你可以预览并调整骨名，再用改好名的副本导出 `.xps` 文件。原场景中的骨架和网格保持不变。

**v0.3.7** · [中文版 ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true) · [英文版 ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true) · [历史版本](packages/) · [项目结构](#project-structure--项目结构)

## 使用条件

- 本插件已在下表列出的 **Blender** 版本中测试。
- **MMD 模型** 可用 [CATS][cats-home] 或 [MMD Tools][mmd] 导入。已导入的模型可跳过这一步。生成导出副本时，至少要有一个网格通过 **骨架修改器** 绑定到所选骨架。
- **XPS 导出器** 仅在写出 `.xps` 文件时需要。请按 Blender 版本选择安装包。

| 已测试的 Blender 版本 | XPS 导出器发行页 | 应安装的 ZIP |
| --- | --- | --- |
| 2.80 | [XPS Tools 2.0.2][xps28] | `XNALaraMesh.2.0.2.zip` |
| 4.3.2、4.5.18 LTS | [XNALara-io-Tools 1.4.7][xps4] | `XNALara-io-Tools.zip` |
| 5.2.6 LTS、5.3.1 | [XNALaraMesh-blenderNEW 5.3.1][xps5] | `io_xnalara.zip` |

## 插件会重命名哪些内容？

插件根据原骨名、父子关系、关节位置和网格权重生成命名建议，供你在预览中核对。

- 对于 **人体骨骼**，不同模型中的 `左ひじ` 和 `Elbow.L` 都可以统一为 `arm left elbow`。
- 对于 **服装和饰品骨骼**，插件会标出方向和编号。例如，`skirt left front 1b` 表示角色左前方第一条裙摆骨链的第二节。类别判断有误时，可以一次修改整条骨链。
- 创建 `XPS Export` 场景时，插件会同步重命名副本中的骨骼和 **对应的顶点组**。未填写目标名的骨骼保留原名。

下图来自 [PMX to XPS Bone Renamer][reference]，展示了改名前后在 Blender 和 XPS 中的显示效果。v0.3.7 生成的骨名中，单词与编号的顺序可能与图中不同。

| 重命名前 | 重命名后 |
| --- | --- |
| ![Blender 大纲视图中按数字编号的裙摆骨骼](docs/images/blender-before.png) | ![Blender 大纲视图中标出方向和位置的裙摆骨骼](docs/images/blender-after.png) |
| ![XPS 中分散显示的肘部和手指骨骼](docs/images/xps-before.png) | ![XPS 中按名称分组显示的手臂和手指骨骼](docs/images/xps-after.png) |

## 为什么要重命名 MMD 骨骼？

仅看编号，很难判断一根骨骼会带动裙摆的哪一部分。统一名称后，XPS 可以按共同前缀将相关骨骼分组。给双翼摆姿势时，找到 `wing left 1b`，就能按相同的编号找到另一侧的 `wing right 1b`。

尾巴紧贴裙摆时，插件可能把它识别成后侧裙摆。点击骨名就能在视图中高亮对应骨骼，核对后可修改整条链的类别。保留生成副本时写出的两份 TXT 文件，下次处理同一套骨架时就能复用这些修改。

## 如何使用

### 1. 安装插件

1. 下载[中文版 ZIP](packages/xps_bone_names-0.3.7-zh_CN.zip?raw=true) 或[英文版 ZIP](packages/xps_bone_names-0.3.7-en.zip?raw=true)，无需解压。GitHub 的 **Code → Download ZIP** 下载的是整个仓库的源码。
2. 打开 **编辑 → 偏好设置 → 插件**。Blender 2.80 点击下图的 **安装…**，Blender 4.3 及以上版本选择 **▼ → 从磁盘安装…**。
3. 在文件列表中选中 v0.3.7 的 ZIP。截图中的文件名输入框还显示旧版 `0.3.4`，请确认文件名已更新为所选安装包。Blender 2.80 点击 **Install Add-on from File…** 完成安装。
4. 搜索 `Bone Names`，勾选 **MMD → XPS | Bone Names** 启用插件。

| Blender 2.80 · 编辑 → 偏好设置 | 插件 → 安装… |
| --- | --- |
| ![Blender 编辑菜单中的偏好设置](docs/images/blender-preferences.png) | ![插件选项卡顶部的安装按钮](docs/images/blender-install.png) |
| **选择 ZIP 并确认安装** | **勾选并启用插件** |
| ![Blender 文件列表中的 v0.3.7 英文版安装包与右上角安装按钮](docs/images/install-zip.webp) | ![偏好设置中已勾选的 MMD → XPS Bone Names 插件](docs/images/enable-addon.webp) |

**两个语言版本只需安装一个。** 两者共用 `xps_bone_names` 目录，生成的骨名一致。升级或切换语言时，先保存工程，移除旧版并重启 Blender，再安装所选版本。

### 2. 导入 MMD 模型

如果模型已经导入 Blender，可直接进入第 3 步。否则任选以下一种工具。

- **[CATS Blender Plugin][cats-home]** 集成了模型导入、骨架整理和材质优化。Blender 2.80 可用 [CATS 原版][cats]，其他版本可在 [NeoNeko 发行页][cats-new]选择对应的安装包。在 3D 视图按 **N**，打开 **CATS** 面板，导入 PMX 或 PMD。建议先跳过 **Fix Model** 和骨名翻译，以免原骨名、层级或权重发生变化。
- **[MMD Tools][mmd]**（[Blender 2.80 旧版][mmd-old]）可通过 **文件 → 导入 → MikuMikuDance Model** 直接打开 PMX 或 PMD。

### 3. 预览和修改骨名

1. 在物体或姿态模式下选中骨架，在 3D 视图按 **N**，打开 **XPS Names → 预览骨名**。下图展示英文界面中的 **Preview Bone Names** 按钮。

   ![XPS Bone Names 面板中的预览骨名按钮和手动指定前方选项](docs/images/preview-bone-names.webp)

2. 先核对模型的前后方向。如果方向颠倒，勾选 **手动指定前方**，选择骨架局部坐标轴后重新预览。**重新预览会清除手工修改、TXT 导入结果和勾选。**
3. 在 **已命名（Named）** 中核对命名建议。切换到 **未命名（Unnamed）**，查看带问号、尚未指定目标名的骨骼。

| 已命名 · 核对头发骨链 | 未命名 · 批量指定翅膀骨链 |
| --- | --- |
| ![已命名列表中的头发骨骼及其目标名](docs/images/named-bones.webp) | ![未命名列表中已勾选多根翅膀骨骼，类别菜单高亮 Wing](docs/images/unnamed-wing-chains.webp) |
| 选中一行即可对照原名和目标名。图中第一根骨骼的目标名为 `hair center 1a`。 | 每条链勾选一节，选择 **类别 → 翅膀（Wing）**，再点击 **应用到勾选项**。获得新名称的骨骼会移到 **已命名**。 |

| 想做的操作 | 使用方法 |
| --- | --- |
| 定位骨骼 | 点击原名或目标名，在姿态模式中高亮对应骨骼。点击 **恢复骨架显示** 可还原临时可见性设置。 |
| 修改单根骨骼 | 直接编辑 **目标名**。清空目标名即可在导出时保留原名。 |
| 修改整条骨链 | 选中其中一节，选择 **类别 → 翅膀**，点击 **应用到列表当前链**。也可选择 **自定义** 并输入 `aura flare` 等前缀，插件自动添加方向和编号。 |
| 批量修改多条骨链 | 在 **未命名** 中沿复选框拖选，在末行停留可自动下滚。选好类别后点击 **应用到勾选项**。也可在姿态模式中多选骨骼，点击 **应用到姿态选中链**。 |
| 重置骨链 | 选择 **保留原名** 或 **恢复自动判断**，再应用到对应骨链。 |

指定类别会更新整条骨链，遇到分叉时停止。应用前请留意面板提示，确认同一条链上已有名称的骨骼是否需要一起修改。若复选框为灰色，仍可直接填写目标名。

### 4. 生成副本并导出 XPS

1. 核对 **模型原目录**，点击 **生成导出副本**。若未能自动定位目录，按提示选择模型所在文件夹。插件会在该目录保存两份 TXT，切换到 **XPS Export** 场景并选中副本的骨架和网格。
2. 在物体模式下，保持副本的骨架和至少一个绑定网格处于选中状态。检查 UV 和材质节点后，打开 **文件 → 导出 → XNALara / XPS → XNALara/XPS Model**。如果找不到该菜单，请确认已启用 [XPS 导出器](#使用条件)。CATS 的常规 **Export Model** 命令用于导出 FBX。
3. 勾选 **Export Only Selected**，将 **File Format** 设为 **XPS**，选择 **V3**。部分导出器默认选中 ASCII。导出后，在 XPS 中打开文件，检查骨骼与贴图。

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
| [`docs/images/`](docs/images/) | v0.3.7 screenshots (WebP) and examples from [PMX to XPS Bone Renamer][reference] (PNG) | WebP 为本插件的安装和操作截图，PNG 为参考项目的骨名对比图和安装示例 |
| [`pyproject.toml`](pyproject.toml) | Ruff and mypy settings | 代码风格和类型检查配置 |

**Preview / 预览** — `xpn.scan` → `scene.extract()` → `planning.plan()` → `ui.py`

**Export copy / 生成副本** — `xpn.build` → `scene.create_copy()` → `text_map.write_pair()`

The preview sorts rows for display. TXT files follow the source armature order. Match edits by original bone name, never by the visible row number.

预览列表会重新排序，TXT 则沿用原骨架顺序。维护导入和批量编辑逻辑时，请用原骨名匹配记录，避免按列表行号错配。

---

## Usage guidelines and disclaimer / 使用说明与免责声明

**For non-commercial use only.** You’re welcome to use and improve this add-on without asking me first. This permission applies only to the add-on. It grants no rights to any MMD model.

Please follow MMD community rules and respect the original model author’s terms. Before you start, read the model’s README or license. If the terms are unclear, ask the author first.

**Recommended uses**

1. Rename bones on models whose authors allow editing.
2. Convert a model to XPS when its license or the author explicitly allows format conversion.
3. Practice bone renaming or test a conversion privately, within the author’s terms and without redistributing the model.

You’re responsible for checking what the author allows. Never use this tool to bypass restrictions or share an original, edited or converted model without permission.

If you find a better tool, let me know. I’d love to try it too! Enjoy!

---

**本插件仅限非商业用途。** 欢迎使用和改进这款插件，无需另行征得我的同意。这份许可仅适用于插件本身，不包含任何 MMD 模型的使用授权。

请遵守 MMD 社区规则和模型原作者的使用规定。操作前请阅读模型附带的说明文件或许可协议。如果授权范围不明确，请先向原作者确认。

**推荐使用场景**

1. 为原作者允许修改的模型重命名骨骼。
2. 在许可协议或原作者明确允许转换格式的前提下，将模型转换为 XPS。
3. 在授权范围内进行个人学习和测试，不对外分发模型。

请自行确认使用方式符合原作者的规定。严禁利用本插件绕过模型的使用限制，或未经许可对外分发原模型、修改版或格式转换后的模型。

如果你发现了更好用的工具，欢迎告诉我，我也想试试！祝你玩得开心！

[reference]: https://github.com/AaronZhang16/PMX-to-XPS-Bone-Renamer
[cats-home]: https://github.com/absolute-quantum/cats-blender-plugin
[cats]: https://github.com/absolute-quantum/cats-blender-plugin/releases
[cats-new]: https://git.neoneko.org/NeoNeko/Cats-Blender-Plugin/releases
[mmd]: https://github.com/MMD-Blender/blender_mmd_tools/releases
[mmd-old]: https://github.com/powroupi/blender_mmd_tools/tree/dev_test
[xps28]: https://github.com/johnzero7/XNALaraMesh/releases/tag/v2.0.2
[xps4]: https://github.com/Valerie-Bosco/XNALara-io-Tools/releases/tag/v1.4.7
[xps5]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/releases/tag/5.3.1
[reader]: https://github.com/mayloglog/XNALaraMesh-blenderNEW/blob/5.3.1/read_bin_xps.py#L334
