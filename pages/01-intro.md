---
layout: default
---

# 需求背景：嵌入式 RTOS 在 GDB 里的调试痛点

- **内核态信息碎片化**：手敲 `p` / `x` 遍历双向链表、TCB、定时器和堆块，认知负担极高
- **版本与宏配置矩阵复杂**：同一 RTOS 在不同宏开关（SMP、MPU、FPU、Heap 算法）下结构体布局完全不同
- **调试不能破坏现场**：中断与定时器随时可能改写内存，无法依赖目标侧函数调用（Inferior Call）
- **最初的尝试**：从 RT-Thread 社区的一次轻量 GDB 脚本探索出发，逐步萌生通用 RTOS 调试框架的想法

<div class="callout">
  参考起点：RT-Thread 社区早期探索帖（club.rt-thread.org/ask/article/2cf595e797987985.html）
</div>

<!--
先从一线嵌入式开发者的痛点切入：用 GDB 调裸机还凑合，一旦上了 RTOS，看线程、查死锁、查堆碎片、看被切换出去的任务调用栈，全靠人肉翻结构体。
最早我在 RT-Thread 社区做过一次脚本级的尝试，但很快意识到：如果要真正跨版本、跨配置、跨 RTOS 稳定可用，需要一套完整的工程架构。
-->

---
layout: default
---

# 4 个月演进全貌：从个人脚本到 65 模块工程框架

| 阶段 | 时间 | 关键里程碑 |
| --- | --- | --- |
| `2026.01` | 2026-07 | RT-Thread 3.1/4.x 初版、Pretty-Printer 与 QEMU 闭环验证 |
| `2026.02` | 2026-08 | 统一 `$gdr_task` / `$gdr_object`、详情/Heap 诊断与弹性表格 |
| `2026.03` | 2026-09 | FreeRTOS 六通道对象发现、`HeapReport` 与 `HelpTree` 共享渲染 |
| `2026.04` | 2026-10 | 版本化 JSON API、VS Code 面板、`probe`、`heap dump`、`watch`、`check` |
| `2026.05` | 2026-11 | 跨 ARM / RISC-V 任务、中断、故障与调度切换栈回溯 + 裸机 `gdr backtrace` |
| `Unreleased` | 2026-12 | 共享引擎收敛、GCC `-Os/-O2/-O3` 兼容、65 模块双层覆盖 + 变异测试门控 |

<!--
这是 GDR 从 2026 年 7 月底到 12 月初的真实演进节奏。
目前已经成长为 65 个零第三方运行时依赖的 GDB Python 生产模块、配套 VS Code 扩展、9 条 CNB CI 流水线的完整项目。
-->

---
layout: center
class: text-center
---

# 今天想回答的核心问题

<div class="text-xl mt-6 leading-relaxed">
  过去需要深厚底层编译 / ABI 经验才能打磨的系统调试工具，<br/>
  在 <strong>Agent 协作</strong>下，如何靠<strong>实验驱动的架构演进</strong>做到高质量交付？
</div>

<div class="mt-10 grid grid-cols-3 gap-6 text-left text-sm">
  <div class="callout">
    <strong>一、GDR 架构</strong><br/>
    多 RTOS 解耦、真实调试 CLI 与栈回溯攻坚
  </div>
  <div class="callout">
    <strong>二、Agent 实战经验</strong><br/>
    实验驱动、文档门控、全局盲区与人类直觉底线
  </div>
  <div class="callout">
    <strong>三、待推进工作</strong><br/>
    硬门控下沉、测试重构、QMP/Renode 与 Zephyr
  </div>
</div>

<!--
整场分享围绕这个问题展开：先看 GDR 做对了哪些架构决策、踩了哪些底层硬骨头；再重点复盘和 Agent 协作开发这类系统软件的真实得失与方法论。
-->
