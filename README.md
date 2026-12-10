# GDR OSDT 演讲幻灯片（Slidev + AI 混合图解流水线）

OSDT 开源开发工具大会演讲《用 Agent 造一个多 RTOS GDB 调试框架：GDR 架构演进与实验驱动开发实践》的 Slidev 源码仓库，同时提供一套可复用的**「Slidev 原生 + Gemini Nano Banana 2K 图解 + Pillow 统一水印 + 可选 PaddleOCR 校验/真字体重绘」**混合制图工程流水线。

## 核心特性

- **混合制图工作流**：普通文字、表格与代码页使用 Slidev 原生 Markdown/CSS；复杂多层架构图与流程图通过 `assets/slide-prompts.yaml` 声明式管理，由 Gemini 图像生成 API 输出 2K 无水印底图，再由脚本下采样至 `1920×1080` 并叠加与 Slidev 像素级一致的右下角单色 GDR 水印。
- **跨页视觉一致**：全局锁定浅白单线手绘白板风（`#FAFAF7` 纯底无网格），通过 `style.css` 与 `scripts/postprocess_slide.py` 严格同步水印位置、比例与透明度。
- **可选 OCR 术语门控与真字体重绘**：支持通过 PaddleOCR 自动核验 `require` / `forbid` 关键术语并失败重试；另提供实验性 `--retype-fonts` 选项，对底图文本区域进行背景色擦除并用系统真字体（TrueType）重绘。
- **`uv` + `pnpm` 标准化依赖管理**：前端基于 `pnpm` + Slidev，Python 自动化流水线由 `uv` + `pyproject.toml` 管理（重型 OCR 依赖放在可选分组 `[ocr]` 中按需安装）。

## 目录结构

```text
├── slides.md                       # Slidev 入口、封面页与章节编排
├── pages/
│   ├── 01-intro.md                 # 开场：需求背景、痛点与 GDR 演进全貌
│   ├── 02-gdr-architecture.md      # 第一部分：GDR 架构、多 RTOS 设计、CLI、SDD/TDD 与栈回溯
│   ├── 03-agent-experience.md      # 第二部分：Agent 协作与实验驱动的架构演进
│   └── 04-roadmap.md               # 第三部分：待推进工作项与开源路线图
├── style.css                       # 全局白板风排版、便签/警示卡片与统一右下角水印
├── setup/mermaid.ts                # Mermaid 浅色单线主题配置
├── assets/
│   ├── slide-prompts.yaml          # 核心图解页 Prompt、全局风格前缀与 OCR 校验词表
│   └── slides-raw/                 # AI 生成的无水印原始底图（中间产物）
├── public/images/
│   ├── gdr-icon.png                # GDR 水印源图标
│   └── slides/                     # 后期处理完成的 1920×1080 成品图解页
├── scripts/
│   ├── generate_slide.py           # 一键流水线：API 出图 → 统一水印 → 可选 OCR/真字体重绘
│   ├── postprocess_slide.py        # 独立后期脚本：2K 下采样锐化、统一水印、OCR 与真字体重绘
│   ├── check_layout.mjs            # Playwright DOM 排版几何校验（溢出、留白、分栏对齐）
│   └── check_slides_png.py         # 离线 PNG 扫描：基于 Pillow 检查导出页底边溢出与留白率
├── docs/banana-prompt-spec.md      # 核心图解页 Prompt 编写与后期处理规范
├── pyproject.toml                  # uv 管理的 Python 依赖声明（含可选 ocr 分组）
├── package.json                    # Slidev 预览与导出脚本
├── AGENTS.md                       # 面向 AI Agent 协作的排版预算、事实核验与制图规范
├── LICENSE                         # 代码与脚本许可证（MIT License）
└── LICENSE-CONTENT                 # 幻灯片与图解内容许可证（CC BY-SA 4.0）
```

## 快速开始

### 1. Slidev 幻灯片预览与导出

需要 Node.js 18+ 与 `pnpm`：

```bash
pnpm install        # 安装前端依赖
pnpm dev            # 启动本地预览（支持热更新与演讲者视图）
pnpm build          # 构建静态站点
pnpm export         # 导出 PDF 到 dist/gdr-osdt-slides.pdf
pnpm export:clicks  # 导出包含分步动画的 PDF
pnpm export:png     # 逐页导出 PNG 到 dist/slides-png/（便于视觉走查）
pnpm check:layout   # Playwright DOM 几何校验（需先启动 pnpm dev）
pnpm check:png      # 离线扫描 dist/slides-png/*.png 的溢出与留白（需先 uv sync + pnpm export:png）
```

### 2. 核心图解页自动生成流水线（Python + `uv`）

需要 Python 3.10+ 与 [`uv`](https://docs.astral.sh/uv/)：

```bash
# 安装基础依赖（google-genai、pillow、pyyaml）
uv sync

# （可选）如需使用 --ocr 术语校验或 --retype-fonts 真字体重绘
uv sync --extra ocr
```

配置 Gemini API Key 后即可一键出图并自动合成水印到 `public/images/slides/`：

```bash
export GEMINI_API_KEY="your-api-key"

# 生成并后处理 assets/slide-prompts.yaml 中的全部核心图解页（默认 2K）
uv run scripts/generate_slide.py --all

# 仅重抽单页（可选 --image-size 1K|2K|4K、--model 等）
uv run scripts/generate_slide.py --id backtrace-fail-closed --image-size 2K

# 开启 PaddleOCR 术语校验，未命中必含词时自动重试 1 次
uv run scripts/generate_slide.py --id arch-multi-rtos --ocr --retries 1

# 开启实验性真字体重绘（可用 --font 指定本地 TrueType 字体文件）
uv run scripts/generate_slide.py --id backtrace-fail-closed --retype-fonts
```

如果已有手工生成的无水印底图放入 `assets/slides-raw/<id>.png`，也可以单独运行后期脚本：

```bash
uv run scripts/postprocess_slide.py --all
uv run scripts/postprocess_slide.py --id backtrace-fail-closed --retype-fonts
```

更多 Prompt 约束与参数细节请参见 [docs/banana-prompt-spec.md](docs/banana-prompt-spec.md)。

## 开源协议

本仓库按内容类型采用双许可：

- **幻灯片正文、演讲备注、文档与图解素材**（`slides.md`、`pages/`、`docs/`、`assets/`、`public/images/`）：采用 [CC BY-SA 4.0（署名-相同方式共享 4.0 国际许可协议）](LICENSE-CONTENT)
- **源码、Vue 交互组件、样式与自动化脚本**（`components/`、`scripts/`、`setup/`、`style.css` 等）：采用 [MIT License](LICENSE)
