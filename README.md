# Jiu Live2D Studio — Zero-SDK WebGL2 2.5D Rigging & Asset Pipeline

> Astra 6.3-style skeleton and fixed-step physics reconstruction is included in the runtime.

> Self-contained WebGL2 2.5D skeletal/mesh animation workbench and Python-based layer extraction pipeline — featuring four rigged avatars, coupled-pendulum secondary dynamics, layered PSD serialization, and an audio-reactive chibi companion.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Renderer](https://img.shields.io/badge/renderer-WebGL2%20%2B%20Stencil-brightgreen.svg)](#system-architecture)
[![Runtime](https://img.shields.io/badge/runtime-Zero--SDK%20Standalone-success.svg)](#system-architecture)
[![Avatars](https://img.shields.io/badge/avatars-45%20%2F%2046%20%2F%2046%20%2F%2044%20parts-orange.svg)](#character-roster)
[![Toolchain](https://img.shields.io/badge/python-3.8%2B-3776AB.svg)](#build--extraction-pipeline)

**English** | [中文](#中文技术说明)

---

## Overview

Conventional 2.5D avatar runtimes rely on proprietary `.moc3` binaries and closed-source Cubism SDK bindings. **Jiu Live2D Studio** implements an open, self-contained 2.5D mesh-deformation and compositing pipeline directly on **WebGL2 and standard JavaScript**, coupled with a **Python 3 asset-slicing and bundling toolchain**.

Each avatar is defined declaratively by an open `rig.json` manifest and a directory of `864×1152` RGBA sprite layers. The bundler serializes the shader runtime, kinematic solver, and base64-encoded textures into a single offline HTML artifact—requiring no Node.js runtime, no external CDN, and no commercial SDK license.

---

## Technical Capabilities

### Mesh Deformation & GPU Compositing
- **Uniform Cubic B-Spline 2D Cage (`evalBSplineCage2D`)**: Evaluates Bernstein basis polynomials ($B_i(u)B_j(v)$) across a 16-control-point lattice to drive cheek inflation, mandible expansion, and S-curve rear-hair undulation.
- **Catmull-Rom 1D Spine Curve (`evalCatmullRom1D`)**: Parameterizes upper eyelashes, eyebrows, and open-mouth lip contours along 4 control points.
- **Hardware Stencil-Buffer Clipping**: Constrains ocular components (`ref = 1, 2`), oral cavity internals (`ref = 3`), and cervical jaw shadows (`ref = 4`) in a single WebGL2 pass with `premultipliedAlpha: true`.
- **Unified Torso–Neck–Cranium Forward Kinematics**: Propagates `RigSkeleton.evalTorsoPoint` through a three-tier cervical blend (`0% → 45% → 100%`) into `craniumAnchor`, eliminating head-neck detachment under large roll/yaw angles.

### Secondary Dynamics & Stylized Shading
- **Position-Based Verlet Strand Solver (`VerletStrand`)**: Simulates 10+ independent multi-link spring-pendulum chains (front/side/back hair, cowlick, horns/ears, specular eye-jelly, lash micro-wiggle, skirt, ribbons, and arms) with clamped timestep integration ($\Delta t \in [0.001, 0.05]\,\text{s}$).
- **Stylized Anime Overdraw Passes**: Composites foreground brows (`alpha = 0.68`) and upper lashes (`alpha = 0.28`) over fringe hair, alongside a pose-offset multiplicative fringe shadow pass (`u_mode == 3`) clipped to the face silhouette.

### Interactive Workbench Modules
| Subsystem | Capabilities |
| --- | --- |
| **Avatar Roster & Duet** | Hot-swapping across Pink Demon, Silver Crown, Blue Rose Cafe, and Cyber Diva, plus dual-avatar stage mode |
| **Expression Blending** | Additive/layered presets (Happy, Shy, Angry, Tired, Starry) over an Idle baseline |
| **Pose & Gesture Presets** | Manual parameter control, dual-arm cheer, right-hand wave, and idle arm swing |
| **Stage & Theme** | Five selectable backdrops (pink bedroom, wilderness, city, underwater, wasteland) and three UI themes |
| **Accessory Toggles** | Independent visibility switches for neckwear, dorsal accessories, and headwear |
| **Facial Capture** | Webcam-driven pose, blink, and mouth aperture tracking, plus deterministic simulation mode |
| **Audio-Reactive Chibi** | Microphone or local-weight audio envelope driving the companion chibi sprite |
| **Diagnostics & Export** | PNG snapshot capture, ZH/EN localization, and live parameter tuning (blink interval, mouth gain, switch cadence) |

---

## Quick Start

### 1. Offline Single-File Execution (Zero Dependencies)
Open `dist/pink_demon_rig_preview.html` directly in any WebGL2-capable browser. This 11.2 MB self-contained bundle embeds all four rigged avatars and base64 assets. The sibling files (`silver_crown_rig_preview.html`, `blue_rose_rig_preview.html`, `cyber_diva_rig_preview.html`) are ~300-byte entry shims that route to the main bundle via `?char=...` query parameters.

### 2. Local HTTP Server
```bash
# Windows one-click launcher
start_web.bat

# macOS / Linux one-click launcher
./start_web.sh
```
Or serve the repository root manually:
```bash
python -m http.server 8765
# Open http://127.0.0.1:8765/index.html
```

---

## Repository Layout

```text
jiu_live2dstudio/
├── index.html                        # Four-avatar selection portal
├── setup.iss                         # Inno Setup 6 Windows installer definition
├── README.md / LICENSE (MIT) / .gitignore
├── .github/workflows/
│   ├── build-windows-setup.yml       # CI build for Windows installer artifact
│   └── deploy.yml                    # GitHub Pages static deployment
├── character0.md                     # Silver Crown layer contract (45 base slots, 2 † parts)
├── character_pink_demon.md           # Pink Demon layer contract (46 base slots)
├── character_blue_rose.md            # Blue Rose Cafe layer contract (46 base slots, 1 † part)
├── docs/
│   ├── character_physic.md           # Master sheet, alpha extraction & manifest specification
│   └── runtime-rendering-spec.md   # WebGL2 math, stencil masking & dynamics specification
├── scripts/
│   ├── process_rig.py                # Pink Demon slicer & rig.json emitter
│   ├── process_silver_crown_rig.py   # Silver Crown slicer & rig.json emitter
│   ├── process_blue_rose_rig.py      # Blue Rose Cafe slicer & rig.json emitter
│   ├── process_cyber_diva_rig.py     # Cyber Diva slicer & rig.json emitter
│   ├── add_expression_layers.py      # Injects shy_blush, sleep_zzz, and skirt_press_fx
│   ├── build_preview.py              # Single-file HTML bundler (--char all)
│   └── export_psd.py                 # Binary PSD serializer (46 layers)
├── assets/
│   ├── model/                        # Pink Demon: rig.json + RGBA sprites
│   ├── silver_crown_model/           # Silver Crown: rig.json + RGBA sprites
│   ├── blue_rose_model/              # Blue Rose Cafe: rig.json + RGBA sprites
│   ├── cyber_diva_model/             # Cyber Diva: rig.json + RGBA sprites
│   ├── stage_bgs.json                # Base64-encoded stage backdrops
│   ├── chibi_sprites.json            # Companion chibi sprite sheets
│   └── hand_grab_cursor.png          # Custom interaction cursor
└── dist/
    ├── pink_demon_rig_preview.html   # Self-contained 4-avatar WebGL2 Studio bundle
    ├── silver_crown_rig_preview.html # Query-redirect shim (?char=silver_crown)
    ├── blue_rose_rig_preview.html    # Query-redirect shim (?char=blue_rose)
    ├── cyber_diva_rig_preview.html   # Query-redirect shim (?char=cyber_diva)
    └── pink_demon_rig.psd            # 864×1152 46-layer PSD export
```

---

## System Architecture

### Runtime Source Location
- There is **no `src/` directory** and no standalone `.ts` or `.js` engine files in this repository.
- The complete WebGL2 renderer, Bézier deformation kernels, pendulum solver, and Studio UI reside inside the Python template in **`scripts/build_preview.py`**.
- Any modification to shaders, kinematics, or UI behavior should be applied to `scripts/build_preview.py` followed by re-bundling.

### Pipeline Data Flow
```text
Canonical Master Sheet (864×1152 RGBA PNG)
   │  Governed by character*.md slot & zIndex contract
   ▼
scripts/process_*_rig.py  (Python + NumPy + Pillow)
   │  Extracts padded RGBA sprites & emits rig.json
   ▼
assets/<model_dir>/parts/*.png  +  rig.json
   │  Serialized & base64-inlined by scripts/build_preview.py
   ▼
dist/*_rig_preview.html  (Self-contained offline WebGL2 Studio)
   ├─ scripts/export_psd.py → dist/pink_demon_rig.psd
   └─ setup.iss → dist/setup.exe (Windows)
```

### Coordinate Space & Kinematic Anchors
Every avatar targets an `864 × 1152` (`3:4`) virtual canvas. `rig.json` links body, neck, and cranium motion through three reference pivots (e.g., Pink Demon uses `bodyPivot: [432, 460]`, `neckPivot: [432, 266]`, `headPivot: [432, 242]`). Each part entry specifies `id`, `group`, `zIndex`, `meshCols`, `meshRows`, `bounds`, `pivot`, and `src`, while `waveArms` stores alternate arm sprites outside the `zIndex` stack.

---

## Character Roster

| Avatar | Base Parts | Canvas | Distinctive Components | Non-Mirrored (`†`) |
| --- | --- | --- | --- | --- |
| **Pink Demon** (Barmaid of the Night) | 46 | 864×1152 | `ahoge`, `horn_L/R`, `neck_bow_bell` | None (symmetric) |
| **Silver Crown** (Royalty of the Night) | 45 | 864×1152 | `crown`, `hair_rose_bow_L`, `neck_choker_pendant` | `hair_rose_bow_L`, `crown` |
| **Blue Rose Cafe** (Cat Girl Maid) | 46 | 864×1152 | `cat_ear_L/R`, `cat_tail`, `hair_bow_L/R`, `neck_choker` | `cat_tail` |
| **Cyber Diva** (Virtual Idol) | 44 | 864×1152 | `ear_L/R` headphones, `hair_clip_L/R`, `neck_tie`, twin tails | None (symmetric) |

- **Asymmetry Contract (`†`)**: Parts marked `†` are unilateral and must never be mirrored during extraction. Symmetric `L/R` pairs must be synthesized in the same generation pass to maintain consistent stroke weight and shading.
- **Expression Augmentation**: `scripts/add_expression_layers.py` appends `shy_blush` and `sleep_zzz` to the `zIndex` stack alongside the bone-bound `skirt_press_fx` overlay.

---

## Build & Extraction Pipeline

```bash
# 1. Extract RGBA parts & generate rig.json (requires numpy, Pillow)
python scripts/process_rig.py
python scripts/process_silver_crown_rig.py
python scripts/process_blue_rose_rig.py
python scripts/process_cyber_diva_rig.py
python scripts/add_expression_layers.py

# 2. Bundle standalone HTML (Python standard library only)
python scripts/build_preview.py --char all
#    Options: pink_demon | silver_crown | blue_rose | cyber_diva | all

# 3. Serialize multi-layer PSD (requires numpy, Pillow)
python scripts/export_psd.py
```

### Integrating a New Character (AI / Automated SOP)
> When a user uploads a new character image alongside this archive and asks to follow `README.md`, execute the **AI 添加新角色工作流（SOP）** below end-to-end:
1. Use **nano banana3** (image generation/editing) to transform the uploaded character image into a canonical character reference sheet matching the layout and style of `character/character_preview.jpeg`.
2. Author a new character spec based on `character/character0.md` (save as `character/character_<char_id>.md` so existing `character1.md`–`character3.md` are not overwritten), preserving the 10-band depth hierarchy, contiguous `0..N-1` slots, and `†` tags on unilateral parts.
3. Execute `docs/character_physic.md` (`scripts/process_<char_id>_rig.py`) to extract `864×1152` RGBA sprites and `assets/<char_id>_model/rig.json` (plus expression layers), and verify the sanity composite.
4. Execute `docs/runtime-rendering-spec.md` by registering `<char_id>` in `scripts/build_preview.py` and `index.html` (including character selector & Duo Mode), run `python3 scripts/build_preview.py --char all`, and repackage the updated project directory as a `.zip` archive.

---

## Packaging & Deployment

- **Windows Installer**: Run `iscc setup.iss` locally with Inno Setup 6, or push to `main` to trigger `.github/workflows/build-windows-setup.yml`.
- **GitHub Pages**: Enable **Settings → Pages → GitHub Actions** and run `.github/workflows/deploy.yml` to publish `index.html` and `dist/`.

## Known Constraints
- **Monolithic Template Bundler**: Because the JS/WebGL2 engine lives inside `scripts/build_preview.py`, edits require re-running `--char all`.
- **Script Input Paths**: The `process_*_rig.py`, `export_psd.py`, and `add_expression_layers.py` scripts reference local staging paths and external expression source sheets not bundled in the repository.
- **Cyber Diva Manifest**: `character_cyber_diva.md` is not yet authored; its 44-slot layout is defined directly in `assets/cyber_diva_model/rig.json` and `scripts/process_cyber_diva_rig.py`.
- **Artifact Size & PSD Format**: Base64 asset inlining yields an ~11.2 MB HTML bundle and ~7.9 MB binary-packed PSD (flat layer records without nested groups or smart objects).
- **Webcam Permissions**: Facial tracking requires `https://` or `127.0.0.1` and explicit browser camera authorization.

## Dependencies

| Task | Requirement |
| --- | --- |
| Studio Execution | Modern browser with WebGL2 & Stencil Buffer support |
| HTML Bundling | Python 3.8+ (standard library only) |
| Sprite Extraction / PSD Export | Python 3.8+, `numpy`, `Pillow` |
| Windows Installer | Inno Setup 6 |

## License

[MIT](LICENSE) © 2026 Pink Demon Live2D Studio Contributors

---

# 中文技术说明

> 基于 **WebGL2 原生渲染管线** 与 **Python 自动化资产管线** 的 2.5D 角色绑定与动画工作台——内置四套角色资产、耦合阻尼摆锤物理求解器、二进制 PSD 序列化导出及语音驱动 Q 版伴随精灵。

## 项目概述

传统 2.5D 虚拟形象方案普遍强依赖闭源的 Cubism SDK 与 `.moc3` 二进制格式。**Jiu Live2D Studio** 采用全栈自研路径：在前端利用 **WebGL2 + 原生 JavaScript** 实现网格变形、硬件模板遮罩与动力学求解；在构建端通过 **Python 3** 完成透明图层切分、清单生成与单文件静态打包。

每套角色仅由开放的 `rig.json` 清单与 `864×1152` RGBA 部件图集构成。打包脚本将着色器、运动学管线与 Base64 纹理内联为单一离线 HTML 产物，双击即可运行，无需 Node.js 环境或外部网络请求。

## 核心技术特性

### 网格变形与 GPU 合成
- **均匀三次 B 样条 2D 笼形变形（`evalBSplineCage2D`）**：基于 16 个控制点与 Bernstein 基函数（$B_i(u)B_j(v)$）实时驱动鼓腮（`ParamCheek`）、下颌轮廓扩张与后发 S 形波动。
- **一维 Catmull-Rom 样条曲线（`evalCatmullRom1D`）**：沿 4 控制点样条曲线平滑形变上睫毛、眉毛及张嘴唇线。
- **硬件 Stencil 模板裁剪管线**：在启用 `premultipliedAlpha: true` 的 WebGL2 上下文中，通过模板缓冲区分层裁剪眼球内部（`ref = 1/2`）、口腔内壁（`ref = 3`）及颈部投影（`ref = 4`），避免离屏 FBO 开销。
- **躯干—颈部—颅骨统一前向运动学（FK）**：通过 `RigSkeleton.evalTorsoPoint` 与三级颈部混合函数 `RigSkeleton.evalNeckPoint`（`0% → 45% → 100%`）实时计算 `craniumAnchor`，彻底消除大角度偏航/侧倾时的头颈错位。

### 二次动力学与二次元渲染通道
- **基于位置的 Verlet 粒子链求解器（`VerletStrand`）**：并发运行 10+ 组多级摆锤链（前/侧/后发、呆毛、角/耳饰、瞳孔高光果冻感、睫毛微颤、裙摆、飘带及双臂），并对时间步长做 $\Delta t \in [0.001, 0.05]\,\text{s}$ 钳位以抵御掉帧抖动。
- **二次元透视与投影通道**：在刘海之后以半透明叠加（`alpha = 0.68` / `0.28`）重绘眉毛与上睫毛轮廓以保证表情可读性，并通过 `u_mode == 3` 正片叠底着色器绘制随头部姿态偏移的面部刘海投影。

### 交互工作台功能
| 子系统 | 能力说明 |
| --- | --- |
| **角色切换与同台** | Pink Demon / Silver Crown / Blue Rose Cafe / Cyber Diva 实时热切换，支持双人同台模式 |
| **表情叠加** | Idle 待机基线上叠加开心、害羞、生气、疲惫、星芒惊喜等表情预设 |
| **姿态与动作** | 手动滑杆控制、双手欢呼、右手挥手、待机摆臂 |
| **舞台与界面主题** | 五套场景背景（粉色卧室 / 旷野 / 城市 / 海底世界 / 末日废土）与三套暗色主题 |
| **配饰显隐控制** | 颈饰、背部饰品、头部饰品独立开关 |
| **面部捕捉** | 本地摄像头驱动头部姿态、眨眼与张嘴，附带自动模拟演示模式 |
| **语音驱动 Q 版精灵** | 支持麦克风输入或本地权重驱动后台 Q 版伴随角色 |
| **调试与导出** | PNG 快照导出、中英双语切换、眨眼频率与口型增益实时调节 |

## 快速启动

1. **零依赖离线打开**：直接用支持 WebGL2 的现代浏览器打开 `dist/pink_demon_rig_preview.html`（11.2 MB 单文件全量包，含全部四位角色）；其余三个 `*_rig_preview.html` 为约 300 字节的跳转入口（通过 `?char=...` 参数定位角色）。
2. **本地 HTTP 服务**：Windows 运行 `start_web.bat`，macOS/Linux 运行 `./start_web.sh`，或执行 `python -m http.server 8765` 后访问 `http://127.0.0.1:8765/index.html`。

## 技术架构与构建管线

- **引擎真实位置**：仓库**不存在 `src/` 目录或独立 `.ts/.js` 源码**；全部 WebGL2 着色器、变形核、物理求解器与 UI 均内嵌于 `scripts/build_preview.py` 的模板字符串中。修改渲染或物理逻辑后需重新运行打包脚本。
- **核心指令**：
```bash
# 1) 切分 RGBA 部件并生成 rig.json（需 numpy 与 Pillow）
python scripts/process_rig.py
python scripts/process_silver_crown_rig.py
python scripts/process_blue_rose_rig.py
python scripts/process_cyber_diva_rig.py
python scripts/add_expression_layers.py

# 2) 打包单文件独立 HTML（仅依赖 Python 标准库）
python scripts/build_preview.py --char all

# 3) 序列化导出 46 图层 PSD（需 numpy 与 Pillow）
python scripts/export_psd.py
```

## 角色资产清单

| 角色 | 基础部件数 | 画布 | 特征部件 | 禁镜像部件（`†`） |
| --- | --- | --- | --- | --- |
| **Pink Demon**（暗夜女仆） | 46 | 864×1152 | `ahoge`、`horn_L/R`、`neck_bow_bell` | 无（全对称） |
| **Silver Crown**（暗夜皇室） | 45 | 864×1152 | `crown`、`hair_rose_bow_L`、`neck_choker_pendant` | `hair_rose_bow_L`、`crown` |
| **Blue Rose Cafe**（蓝玫瑰猫耳女仆） | 46 | 864×1152 | `cat_ear_L/R`、`cat_tail`、`hair_bow_L/R`、`neck_choker` | `cat_tail` |
| **Cyber Diva**（虚拟歌姬） | 44 | 864×1152 | `ear_L/R` 耳机、`hair_clip_L/R`、`neck_tie`、双马尾 | 无（全对称） |
| **Neon Candy**（霓虹甜心） | 45 | 864×1152 | `bun_top`、`sunglasses`、`back_jacket`、`neck_choker` | `sunglasses` |

## AI 添加新角色工作流（SOP）

当用户上传**新角色原图**与本项目压缩包，并要求“按照 `README.md` 添加新角色”时，请按以下 5 个阶段完整执行，无需用户重复粘贴长提示词：

1. **生成标准角色设定图（nano banana3）**：
   - 使用 **nano banana3**（图像生成/编辑工具），严格参照压缩包内 `character/character_preview.jpeg` 的三视图/设定图版式、比例与背景风格修改用户上传的新角色原图，生成新角色设定图并保存为 `character/character_preview_<char_id>.jpeg`。
2. **生成新角色规范文档**：
   - 以 `character/character0.md` 为基础模板，结合新得到的角色设定图修改并生成新角色规范文档。
   - **防覆盖命名**：工程中已存在 `character/character1.md`～`character3.md`，请将新文档保存为 `character/character_<char_id>.md`（仅在独立空白工程中才命名为 `character1.md`），保持 10 个深度层级、连续 `0..N-1` 槽位编号，并在单侧非对称部件上标注 `†`。
3. **运行部件切分与物理绑定（`docs/character_physic.md`）**：
   - 基于新角色规范文档，参照 `docs/character_physic.md` 编写并执行 `scripts/process_<char_id>_rig.py`，提取 `864×1152` RGBA 部件图层至 `assets/<char_id>_model/parts/*.png`，生成 `assets/<char_id>_model/rig.json`（含 `bodyPivot` / `neckPivot` / `headPivot` 与 `shy_blush`、`sleep_zzz` 表情层），并合成预览图校验无误。
4. **接入 WebGL2 引擎与角色选择选项（`docs/runtime-rendering-spec.md`）**：
   - 按照 `docs/runtime-rendering-spec.md` 更新 `scripts/build_preview.py` 与 `index.html`，将新角色注册到 `CHAR_CONFIGS`、单人角色选择面板（`#charGrid`）、双人同台模式（`#duoGridL` / `#duoGridR`）、`CHAR_TITLES`、`CHAR_PHYSICS_MULT` 及对应部件变形/配色/配饰分支。
5. **构建预览并重新打包**：
   - 运行 `python3 scripts/build_preview.py --char all` 与 `python3 scripts/build_preview.py --char <char_id>` 重新生成 `dist/` 下的单文件 HTML 产物（如需在 Canvas 在线预览，可同步生成 WebP 压缩版预览 HTML）。
   - 将更新后的完整项目文件夹重新打包为 `.zip` 压缩包提供给用户。

## 已知限制与环境依赖

- **运行环境**：支持 WebGL2 与 Stencil Buffer 的现代浏览器；摄像头面捕需 `https://` 或 `127.0.0.1` 上下文。
- **构建依赖**：HTML 打包仅需 Python 3.8+ 标准库；切图与 PSD 导出需 `numpy` 与 `Pillow`；Windows 安装包编译需 Inno Setup 6（`iscc setup.iss`）。
- **脚本路径约束**：`scripts/process_*_rig.py`、`scripts/export_psd.py` 与 `scripts/add_expression_layers.py` 中包含本地工作路径或外部表情源图依赖，跨环境复用前需先替换输入路径。
- **Cyber Diva 清单**：目前尚未单独编写 `character_cyber_diva.md`，其 44 个基础槽位定义直接保存在 `assets/cyber_diva_model/rig.json` 与 `scripts/process_cyber_diva_rig.py` 中。

## 开源协议

[MIT License](LICENSE) © 2026 Pink Demon Live2D Studio Contributors
