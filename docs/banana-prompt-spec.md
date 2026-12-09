# Banana 核心图解页 Prompt 与后期处理规范

本规范用于 GDR 演讲幻灯片的**混合方案**：普通文字/表格/代码页继续使用 Slidev 原生编写，核心架构图与复杂流程图由 Banana 生成**无水印 16:9 底图**，再经 `scripts/postprocess_slide.py` 统一尺寸与右下角单色水印后嵌入 Slidev。

## 1. 全局锁定风格前缀（所有核心图解页必须 verbatim 复用）

```text
A clean, airy, bright 16:9 technical conference presentation slide in a minimalist single-line ink-pen whiteboard style on a completely solid plain soft-white background (#FAFAF7) with NO dot grid, NO paper texture, and NO watermark or logo in any corner (leave the bottom-right corner completely blank and empty). Color palette: crisp dark-slate ink (#1E293B) for clean SINGLE-LINE strokes (1.5px, NO sketchy double lines or pencil scribbles), bright sky blue (#2563EB / soft sky fill #E0F2FE), soft highlighter yellow (#FEF08A), soft mint green (#DCFCE7), soft warm amber (#FEF3C7), and crisp coral red (#E11D48 / soft rose fill #FFF1F2) strictly for Fail-Closed / error guardrails. Ultra-legible crisp Chinese and English technical typography, flat 2D presentation slide view, zero watermark.
```

## 2. 强约束清单（生成前自检 + 后期门控）

1. **禁止底图自带水印或角标**：所有水印统一由 `scripts/postprocess_slide.py` 以完全一致的像素坐标与透明度叠加，避免跨页漂移。
2. **同类元素字体严格统一**：同一层级或同一行的对等节点（例如流程图的 5 个步骤、同级适配层、同组输出项）必须使用**完全一致的字重（如全部 SemiBold）、字号与对齐方式**，严禁个别节点加粗而同类节点未加粗。
3. **默认 2K 原生出图下采样**：`scripts/generate_slide.py` 默认使用 `--image-size 2K` 生成高分底图，再由 `postprocess_slide.py` 用 Lanczos 下采样至 `1920×1080`，显著缓解 1K 放大导致的汉字笔画发虚。
4. **禁止冗余文案**：中文标签下不加冗余英文翻译；同一警示框内不重复铺陈同义二次解释；仅保留必要标识符（如 `RtosAdapter`、`.ARM.exidx`、`.debug_frame`、`stop_reason`、`-flto`、`smp-no-context`）。
5. **语义化框格与箭头**：
   - 强关联实体用**实线框**，逻辑分组（如「统一输出」）用**虚线框**；
   - 强依赖/数据流用**实线箭头**，接口实现/弱依赖/异常跳转用**虚线箭头**；
   - 上层对分组容器只用**单箭头**收拢，避免杂乱平行连线。
6. **模块区分度**：侧边强调区保持带图钉、微倾角和柔和阴影的浅黄便签感，不要退化为生硬的直角矩形。

## 3. 依赖安装与一键全自动流水线（`uv`）

Python 依赖统一由根目录 `pyproject.toml` 管理，推荐使用 `uv`：

```bash
# 基础依赖（google-genai、pillow、pyyaml）
uv sync

# 可选依赖：启用 --ocr 术语校验或 --retype-fonts 真字体重绘时安装
uv sync --extra ocr
```

使用 `scripts/generate_slide.py` 直接调用 `google-genai` SDK，一步打通「2K 无水印底图生成 → `1920×1080` 下采样微锐化 + 统一单色 GDR 水印合成 → 可选 PaddleOCR 术语门控 / 真字体重绘」：

```bash
export GEMINI_API_KEY="your-api-key"

# 一键生成并后处理 assets/slide-prompts.yaml 中的全部核心图解页（默认 2K）
uv run scripts/generate_slide.py --all

# 仅重抽单页，并开启 PaddleOCR 术语校验（失败自动重试 1 次）
uv run scripts/generate_slide.py --id arch-multi-rtos --ocr --retries 1

# 开启实验性真字体重绘（自动识别文本框、背景色擦除并用系统 TrueType 字体重绘）
uv run scripts/generate_slide.py --id backtrace-fail-closed --retype-fonts

# 手动指定字体路径或切换分辨率/模型
uv run scripts/generate_slide.py --id backtrace-fail-closed --image-size 2K --retype-fonts --font /System/Library/Fonts/PingFang.ttc
uv run scripts/generate_slide.py --id arch-multi-rtos --model gemini-2.5-flash-image
```

### 手动放入原图后仅跑后期处理

```bash
uv run scripts/postprocess_slide.py --all
uv run scripts/postprocess_slide.py --id backtrace-fail-closed --retype-fonts
```

> **关于 `--retype-fonts` 的使用建议**：大多数场景下默认 `2K` 生成 + 下采样微锐化已经足够清晰。`--retype-fonts` 适合对局部文字锐度要求极高、且文字位于纯色色块内的图解；若文字紧贴复杂线稿或图标边缘，重绘后建议人工复核一次是否产生轻微遮挡。

在对应章节的 Slidev Markdown 中使用全幅图页布局（自动禁用 Slidev 的 `::after` 水印，避免双重水印）：

```markdown
---
layout: full
class: wb-full-image
---

<img :src="'/images/slides/arch-multi-rtos.png'" alt="多 RTOS 兼容分层架构" class="wb-slide-img" />
```
