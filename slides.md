---
theme: default
colorSchema: light
title: 用 Agent 造一个多 RTOS GDB 调试框架：GDR 架构演进与实验驱动开发实践
info: |
  OSDT 开源开发工具大会演讲幻灯片
  项目仓库：https://cnb.cool/flespark-2026/gdr
class: text-center
highlighter: shiki
drawings:
  persist: false
transition: slide-left
mdc: true
aspectRatio: 16/9
---

# 用 Agent 造一个多 RTOS<br/>GDB 调试框架

## GDR 架构演进与实验驱动开发实践

<div class="pt-8 text-base opacity-80">
  OSDT 开源开发工具大会
</div>

<div class="pt-3 text-sm opacity-65">
  项目仓库：<a href="https://cnb.cool/flespark-2026/gdr" target="_blank">cnb.cool/flespark-2026/gdr</a>
</div>

<!--
大家好，今天分享的是我使用 AI Agent 独立开发并持续演进的开源项目 GDR（GDB RTOS helper framework）。
本次分享分为两部分主线：先看 GDR 的核心架构、多 RTOS 兼容设计与栈回溯攻坚；再深入复盘我在整个过程中总结出的「实验驱动的 Agent 架构演进策略」，以及接下来的开源路线图。
-->

---
src: ./pages/01-intro.md
---

---
src: ./pages/02-gdr-architecture.md
---

---
src: ./pages/03-agent-experience.md
---

---
src: ./pages/04-roadmap.md
---
