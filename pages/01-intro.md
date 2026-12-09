---
layout: default
---

# 需求背景：嵌入式 RTOS 在 GDB 里的调试痛点

<div class="text-[0.98rem] leading-[1.58] [&_ul]:!my-0 [&_li]:!mb-2.5">

- **RTOS 间内核对象语义不一致**：跨 RTOS 移植须厘清底层调度、定时与同步语义，偏差会在运行期演变为状态机异常

<div class="my-3 [&_table]:!text-[0.84rem] [&_table]:!leading-[1.45] [&_th]:!py-2 [&_td]:!py-2 [&_td:first-child]:whitespace-nowrap">

| 内核对象 | Zephyr | RT-Thread Nano |
| --- | --- | --- |
| **Task / 调度** | `k_sem_take` / `k_sleep` 挂起，`k_sem_give` 唤醒即抢占；回调转交 `k_work` 线程执行 | `rt_thread_mdelay` 休眠；外部唤醒须 `rt_thread_resume` 后**手动补 `rt_schedule()`** |
| **Timer** | `k_timer` 回调跑 ISR，再 `k_work_submit` 异步走 SPI；`k_timer_start` 一步重设启动 | 区分硬/软定时器（`lptimer` 定制）；改时长须 `rt_timer_control` + `start`，关 GPIO 不拦定时器 |
| **IPC / 同步** | `K_SEM_DEFINE(0,1)` 二值信号量直接实现 ISR→线程唤醒与可打断休眠 | 显式区分 `PRIO`/`FIFO` 队列；`rt_mutex` 仅限线程上下文，主循环退化为关中断 + 标志位 |

</div>

- **内核态信息碎片化**：GDB 原生只给指针，手敲 `p` / `x` 沿双向链表做 `container_of` 强转，查 TCB、定时器与堆块负担极高
- **调试不能破坏现场**：故障常只在短暂窗口复现，中断与定时器随时改写内存，无法依赖目标侧函数调用（Inferior Call）
- **性能与空间优化压缩可观测性**：为满足实时时序与受限 Flash/RAM（`-Ofast` / `-Os -flto`），编译优化会压缩符号与运行期上下文

</div>

<!--
项目的真实起点是两年前的一次移植经历：把 Semtech SWL2001（LoRa Basics Modem）从官方 Zephyr 移植版迁到国产 HC32L196 单片机的裁剪版 RT-Thread Nano 上。
移植本身就要逐条对齐 40+ 条 HAL 语义——比如 Zephyr 里定时器回调通过 k_work_submit 转交系统工作队列做 SPI，而 RT-Thread Nano 下没有 workqueue，外部唤醒线程在 rt_thread_resume 之后还必须手动补一次 rt_schedule() 才会立刻切回。
更致命的是调试阶段：挂上 FinSH shell 观测会直接扰动 SWL2001 对时序极度敏感的 Radio Planner，观测行为本身破坏了现场；而在资源受限芯片上又不得不开 -Os -flto 或 -Ofast，最后只剩 JTAG/SWD + GDB 冻结看裸内存，手敲链表遍历痛不欲生。
-->

---
layout: default
---

# 为什么如此刚需，却长期缺少好用的工具？

<div class="grid grid-cols-12 gap-x-9 gap-y-2 mt-2 items-stretch">
  <div class="col-span-5 text-sm font-semibold">长期缺位的结构性原因</div>
  <div class="col-span-7 text-sm font-semibold">已有开源方案对比：VS Code <code>RTOS Views</code> vs <code>GDR</code></div>

  <div class="col-span-5 flex flex-col justify-between gap-3 text-[0.82rem]">
    <div class="wb-card-amber flex-1 flex flex-col justify-center">
      <div class="wb-card-title">1. 版本与宏配置矩阵爆炸</div>
      同一 RTOS 在不同版本与宏开关（SMP、MPU、Heap 算法）下结构体偏移各异，手工硬编码极易静默读错。
    </div>
    <div class="wb-card-amber flex-1 flex flex-col justify-center">
      <div class="wb-card-title">2. 缺少自动化闭环验证基建</div>
      传统调试脚本改动后只能接真实开发板人工点测，维护成本远高于写初版，难以跨版本演进。
    </div>
    <div class="wb-card-amber flex-1 flex flex-col justify-center">
      <div class="wb-card-title">3. 商业绑定与社区投入失衡</div>
      Keil / IAR / Ozone 将内核感知锁在商业 IDE 内；开源社区缺少足够工程投入去打磨跨 RTOS 底座。
    </div>
  </div>

  <div class="col-span-7 flex flex-col [&_table]:h-full [&_table]:!text-[0.78rem] [&_th]:!py-2 [&_td]:!py-2 [&_td:first-child]:whitespace-nowrap">

| 维度 | `rtos-views`（现状） | `GDR`（设计目标） |
| --- | --- | --- |
| **能力范围** | 基础 Task / Timer / IPC 只读聚合列表 | 列表 + 详情 + Heap 诊断 + 跨架构栈回溯 |
| **RT-Thread 与版本矩阵** | 长期缺位（近期仅社区补入初版），无版本/宏配置区分与 CI 验证 | 显式版本 + 符号特征自动探测，QEMU 多版本矩阵闭环测试 |
| **底层协议与扩展性** | 走 DAP 细碎求值（刷新 ~1s）、强绑定 VS Code，社区低频维护 | 扎根 GDB Python，统一输出终端表格 / JSON API / VS Code 面板 |
| **自动化与 Agent** | 面向人工 GUI 点看，难以脚本化 | 参照 `pytest-embedded` 的 CI 与 Agent 自动化调试 |

  </div>
</div>

<!--
既然这么刚需，为什么开源社区长期没有一个真正顺手的工具？核心卡在三件事：一是 RTOS 版本和宏配置矩阵太复杂，偏移稍微错位就会静默输出假数据；二是缺乏 QEMU 级闭环回归基建，改一行就得上板子人肉测；三是商业 IDE 把这部分能力做成了护城河。
开源生态里最接近的是 VS Code 的 mcu-debug/rtos-views 插件，但它走的是 DAP 协议发细碎求值请求，刷新慢、强绑定 IDE、只做基础只读列表，社区也处于低频维护状态；更重要的是它不区分 RTOS 版本与宏配置，对 RT-Thread 也长期缺位（直到近期才由社区合入初版 PR），且没有自动化验证。
GDR 从第一天就瞄准反方向：扎根 GDB Python 底层，用显式版本 + 符号探测 + QEMU 闭环测试保证正确性，同时向上支撑 CLI、VS Code 面板、板级 CI 与 AI Agent。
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
    实验驱动、文档门控、全局盲区与可维护性边界
  </div>
  <div class="callout">
    <strong>三、待推进工作</strong><br/>
    硬门控下沉、测试重构、QMP/Renode 与 Zephyr
  </div>
</div>

<!--
整场分享围绕这个问题展开：先看 GDR 做对了哪些架构决策、踩了哪些底层硬骨头；再重点复盘和 Agent 协作开发这类系统软件的真实得失与方法论。
-->
