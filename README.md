# GDR OSDT 演讲幻灯片（Slidev）

OSDT 开源开发工具大会演讲《用 Agent 造一个多 RTOS GDB 调试框架：GDR 架构演进与实验驱动开发实战》的 Slidev 源码仓库。

## 目录结构

- `slides.md`：Slidev 入口、封面页与章节编排
- `pages/01-intro.md`：开场（需求背景、痛点与 GDR 演进全貌）
- `pages/02-gdr-architecture.md`：第一部分（GDR 架构、多 RTOS 设计、CLI 能力、SDD/TDD 与栈回溯）
- `pages/03-agent-experience.md`：第二部分（Agent 协作与实验驱动的架构演进）
- `pages/04-roadmap.md`：第三部分（待推进工作项与开源路线图）
- `AGENTS.md`：面向 Agent 辅助写作的排版预算、事实核验与编辑规范

## 本地运行与导出

需要 Node.js 18+（推荐配合 `pnpm` 或 `npm`）：

```bash
pnpm install        # 安装依赖
pnpm dev            # 启动本地预览（支持热更新与演讲者视图）
pnpm export         # 导出 PDF 到 dist/gdr-osdt-slides.pdf
pnpm export:clicks  # 导出包含分步动画的 PDF
pnpm export:png     # 逐页导出 PNG（便于 Agent/人工检查排版溢出）
```
