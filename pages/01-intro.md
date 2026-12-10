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

- **内核态信息碎片化**：GDB 原生只给指针，手敲 `p` / `x` 沿双向链表做 <TermTip tip="C 与 RTOS 内核常用的侵入式链表宏，通过成员指针偏移反推宿主结构体首地址。GDR 在 core/layout.py 中将其封装为通用只读遍历原语。"><code>container_of</code></TermTip> 强转，查 <TermTip tip="任务/线程控制块（Task Control Block），保存任务状态、优先级、栈指针与阻塞原因。GDR 解析各 RTOS 的 TCB 渲染任务全景表与调用栈。">TCB</TermTip>、定时器与堆块负担极高<WhyBtn title="为什么内核态信息碎片化？以手查系统定时器为例"><p><strong>RT-Thread</strong> 将对象按类别挂在全局 <code>rt_object_container[]</code> 双向循环链表；<strong>FreeRTOS</strong> 则分散在 <code>pxReadyTasksLists</code>、<code>xActiveTimerList1/2</code> 等多个局部静态链表，且只存链表节点指针。</p><p>原生 GDB 手查一个 RT-Thread 系统定时器通常要 4 步：</p><ol><li>先找全局入口：<code>p rt_timer_list[0]</code> 拿到链表头指针；</li><li>用 <code>container_of</code> 按 <code>row</code> 字段偏移反推 <code>struct rt_timer *</code> 地址；</li><li>强转解引用 <code>p *(struct rt_timer *)0x2000xxxx</code>，从几十个字段里翻 <code>init_tick</code> / <code>timeout_tick</code> / <code>flag</code>；</li><li>再读 <code>rt_tick</code> 手算剩余超时时间，并沿 <code>next</code> 指针逐个重复。</li></ol></WhyBtn>
- **调试不能破坏现场**：故障常只在短暂窗口复现，中断与定时器随时改写内存，无法依赖目标侧函数调用（<TermTip tip="GDB 在调试期临时恢复目标 CPU 执行目标端函数的机制。GDR 严禁使用 Inferior Call，确保停机快照零扰动。">Inferior Call</TermTip>）<WhyBtn title="为什么嵌入式调试不能调用目标函数或靠串口 Shell？"><p>在 Linux 用户态可以放心用 GDB <code>call</code> 调目标函数，但在嵌入式 RTOS 下，一旦恢复 CPU 执行哪怕几微秒，挂起的 SysTick 与外设中断就会触发任务调度并改写内存，瞬间破坏偶发故障现场。</p><p>同样，打开串口 FinSH Shell 会抢占 CPU 与时序窗口，对射频或实时协议栈属于侵入式观测；GDR 因此坚持<strong>仅在 CPU 停机态只读内存与符号</strong>。</p></WhyBtn>
- **性能与空间优化压缩可观测性**：为满足实时时序与受限 Flash/RAM（`-Ofast` / `-Os` <TermTip tip="链接时优化（Link-Time Optimization），跨编译单元内联函数并丢弃 .debug_macro 调试宏。GDR 明确不支持 -flto 固件，要求构建保留符号与宏证据。"><code>-flto</code></TermTip>），编译优化会压缩符号与运行期上下文<WhyBtn title="编译优化如何影响 GDB 可观测性？"><p>开启 <code>-Os</code> / <code>-Ofast</code> / <code>-flto</code> 后，编译器会大量内联端口关键函数、裁剪未直接引用的静态符号（<code>--gc-sections</code>）、将局部变量优化为 <code>&lt;optimized out&gt;</code>，甚至丢弃 <code>.debug_macro</code>。</p><p>这导致原生 GDB 既读不到编译期配置宏，也容易在无帧指针时丢失调用栈；GDR 通过多路径符号探测、指令级证明与不可达即停止边界显式应对。</p></WhyBtn>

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
      <div>同一 RTOS 在不同版本与宏开关（<TermTip tone="amber" tip="对称多处理（多核调度），开启后 TCB 会新增核归属与亲和性字段。GDR 通过符号探测自动适配多核布局并报告跨核边界。">SMP</TermTip>、<TermTip tone="amber" tip="内存保护单元，FreeRTOS 开启后会将任务与内核对象放入受保护封装结构。GDR 内置 MPU 对象池发现通道以兼容此类固件。">MPU</TermTip>、Heap 算法）下结构体偏移各异，手工硬编码极易静默读错。<WhyBtn title="为什么手工硬编码结构体偏移会“静默读错”？"><p>例如 RT-Thread 开启 <code>RT_USING_SMP</code> 后，会在 <code>struct rt_thread</code> 中间插入 <code>oncpu</code> 字段；若脚本按单核偏移硬编码读取，后续所有字段都会错位，但内存里依然有数值，GDB 不会报错，而是默默输出一屏假数据。</p><p>GDR 通过探测 ELF 符号与 DWARF 宏动态组装 Dataclass Layout，并在缺乏证据时主动拒绝降级。</p></WhyBtn></div>
    </div>
    <div class="wb-card-amber flex-1 flex flex-col justify-center">
      <div class="wb-card-title">2. 缺少自动化闭环验证基建</div>
      <div>传统调试脚本改动后只能接真实开发板人工点测，维护成本远高于写初版，难以跨版本演进。</div>
    </div>
    <div class="wb-card-amber flex-1 flex flex-col justify-center">
      <div class="wb-card-title">3. 商业绑定与社区投入失衡</div>
      <div>Keil / IAR / Ozone 将内核感知锁在商业 IDE 内；开源社区缺少足够工程投入去打磨跨 RTOS 底座。</div>
    </div>
  </div>

  <div class="col-span-7 flex flex-col [&_table]:h-full [&_table]:!text-[0.78rem] [&_th]:!py-2 [&_td]:!py-2 [&_td:first-child]:whitespace-nowrap">

| 维度 | `rtos-views`（现状） | `GDR`（设计目标） |
| --- | --- | --- |
| **能力范围** | 基础 Task / Timer / IPC 只读聚合列表 | 列表 + 详情 + Heap 诊断 + 跨架构栈回溯 |
| **RT-Thread 与版本矩阵** | 长期缺位（近期仅社区补入初版），无版本/宏配置区分与 CI 验证 | 显式版本 + 符号特征自动探测，QEMU 多版本矩阵闭环测试 |
| **底层协议与扩展性** | 走 <TermTip tip="Debug Adapter Protocol，VS Code 与调试后端通信的标准协议。rtos-views 不自解析 ELF，仅在停机态通过 DAP 向底层调试器逐字段发 evaluate/variables/readMemory 请求，往返延迟高。">DAP</TermTip> 细碎求值（刷新 ~1s，仅停机态），不自解析 ELF、编译器支持受限于底层调试器，强绑定 VS Code | 扎根 <TermTip tip="GDB 内置的 Python 扩展 API，提供内存/类型/符号读取及命令、便利函数注册能力。GDR 基于它直接消费已加载 ELF 的 DWARF/符号/unwind 信息并实现零依赖解析。">GDB Python</TermTip>，直读内存与 ELF 调试信息，统一输出终端表格 / JSON API / VS Code 面板<WhyBtn title="为什么扎根 GDB Python 比走 DAP 协议更快且解耦？"><p><code>rtos-views</code> 本身<strong>不直接解析 ELF/DWARF</strong>，也仅在目标停机态工作：它通过 IDE 的标准 DAP（<code>evaluate</code> / <code>variables</code> / <code>readMemory</code>）向底层调试器（<code>cortex-debug</code> / <code>mcu-debug</code> / <code>cppdbg</code> / <code>cspy</code>）逐字段发 JSON-RPC 请求。</p><p>这带来三点限制：一是遍历几十个任务与队列会产生数百次跨进程往返，单次刷新常需约 1 秒且强绑定 VS Code；二是编译器支持（GCC / Clang / ArmClang / IAR）完全受限于底层 DAP 调试器的符号与协议兼容度；三是无法直接访问 <code>.ARM.exidx</code> / <code>.eh_frame</code> 等节区做深度栈回溯。</p><p>GDR 直接在 GDB 进程内批量读取目标内存，并直接消费已加载 ELF 的 DWARF 类型、符号表与 unwind 节区，毫秒级完成整表采集，通过同一套采集器输出终端表格与 JSON API，无缝支撑 CLI、VS Code 面板与 CI 自动化。</p></WhyBtn> |
| **自动化与 Agent** | 面向人工 GUI 点看，难以脚本化 | 参照 <TermTip tip="乐鑫开源的嵌入式自动化测试框架，支持用 Python 驱动开发板或仿真器跑用例。GDR 借鉴其模式构建了持久化 GDB + QEMU 闭环测试。"><code>pytest-embedded</code></TermTip> 的 CI 与 Agent 自动化调试 |

  </div>
</div>

<!--
既然这么刚需，为什么开源社区长期没有一个真正顺手的工具？核心卡在三件事：一是 RTOS 版本和宏配置矩阵太复杂，偏移稍微错位就会静默输出假数据；二是缺乏 QEMU 级闭环回归基建，改一行就得上板子人肉测；三是商业 IDE 把这部分能力做成了护城河。
开源生态里最接近的是 VS Code 的 mcu-debug/rtos-views 插件：它本身不自解析 ELF/DWARF，而是在停机态通过标准 DAP 协议向底层调试器发细碎的 evaluate/variables/readMemory 请求——所以编译器支持（GCC/Clang/ArmClang/IAR）完全受限于底层调试器后端，刷新慢、强绑定 IDE、只做基础只读列表，也触达不到 .ARM.exidx/.eh_frame 做深度回溯；更重要的是它不区分 RTOS 版本与宏配置，对 RT-Thread 也长期缺位（直到近期才由社区合入初版 PR），且没有自动化验证。
GDR 从第一天就瞄准反方向：扎根 GDB Python 底层，直读内存与已加载 ELF 的调试信息，用显式版本 + 符号探测 + QEMU 闭环测试保证正确性，同时向上支撑 CLI、VS Code 面板、板级 CI 与 AI Agent。
-->

---
layout: default
---

# 4 个月演进全貌：从个人脚本到 65 模块工程框架

<div class="mt-4 [&_table]:!text-[0.92rem] [&_table]:!leading-[1.52] [&_th]:!py-2.5 [&_td]:!py-2.5 [&_td:first-child]:whitespace-nowrap [&_td:nth-child(2)]:whitespace-nowrap">

| 阶段 | 时间 | 关键里程碑 |
| --- | --- | --- |
| **2026.01** | 2026-07 | **RT-Thread 基座跑通**：支持 3.1 / 4.x 内核查看与友好输出，打通 <TermTip tip="开源全系统硬件仿真器，可无开发板运行 ARM/RISC-V RTOS 固件并暴露 GDB Stub。GDR 用它构建了多版本多架构全自动回归闭环。">QEMU</TermTip> 仿真自动验证闭环 |
| **2026.02** | 2026-08 | **常用调试能力成形**：按名称或地址统一查任务与同步对象，补齐堆诊断与自适应终端表格 |
| **2026.03** | 2026-09 | **多 RTOS 与共享架构**：落地 FreeRTOS 六通道对象发现（5 路自动扫描 + 手动指定）<WhyBtn title="为什么 FreeRTOS 需要六通道对象发现？"><p>与 RT-Thread 维护全局 <code>rt_object_container[]</code> 不同，FreeRTOS 默认没有集中登记所有队列、信号量和定时器的全局表，部分句柄只存在用户静态变量或任务等待指针里。</p><p>因此 GDR 联合 <strong>5 路自动扫描</strong>（MPU 池、队列注册表、活跃链表、DWARF 全局符号、任务等待宿主）+ <strong>1 路用户手动指定地址</strong> 交叉去重，并在 <code>Src</code> 列标明发现来源证据。</p></WhyBtn>，抽离公共渲染与分层帮助 |
| **2026.04** | 2026-10 | **IDE 生态与主动巡检**：提供标准 JSON 接口与 VS Code 面板，支持目标自动识别、堆分布图与停机检查 |
| **2026.05** | 2026-11 | **跨架构全场景栈回溯**：覆盖 ARM 与 RISC-V 的任务、中断、故障、调度切换及裸机调用栈还原 |
| **最新进展** | 2026-12 | **工程化与质量门控**：兼容高阶编译优化，收敛为 65 个生产模块，建立双层覆盖率与<TermTip tip="通过自动向源码注入微小缺陷（如反转条件分支）检验测试集能否抓出 Bug。GDR 对核心模块启用 Tier 1 mutmut 门禁防止假覆盖。">变异测试</TermTip>门禁 |

</div>

<!--
这是 GDR 在 AI 驱动开发下从 2026 年 7 月底到 12 月初的真实演进节奏。
4 个月内从 RT-Thread + QEMU 闭环验证起步，依次补齐统一对象查询、FreeRTOS 六通道对象发现（5 路自动发现通道加 1 路用户手动指定）、VS Code 面板与主动巡检、跨 ARM/RISC-V 全场景栈回溯，最终成长为 65 个零第三方运行时依赖的生产模块、配套 VS Code 扩展与 9 条 CNB CI 流水线的完整项目。
-->

---
layout: center
class: text-center
---

# 今天想回答的核心问题

<div class="text-xl mt-6 leading-relaxed">
  过去需要深厚指令集 / <TermTip tip="应用二进制接口，规定函数调用约定、寄存器保存规则与栈帧布局。GDR 栈回溯必须严格对齐 ARM/RISC-V 的 ABI 才能准确还原调用链。">ABI</TermTip> / OS / 编译器理解才能打磨好的系统调试工具，<br/>
  在 <strong>Agent 协作</strong>下，如何靠<strong>实验驱动的架构演进</strong>做到高质量交付？
</div>

<div class="mt-10 grid grid-cols-3 gap-6 text-left text-sm">
  <div class="callout">
    <strong>一、GDR 架构</strong><br/>
    多 RTOS 解耦、真实调试 CLI 与栈回溯攻坚
  </div>
  <div class="callout">
    <strong>二、Agent 实践经验</strong><br/>
    实验驱动、文档门控、全局盲区与可维护性边界
  </div>
  <div class="callout">
    <strong>三、待推进工作</strong><br/>
    硬门控下沉、测试重构、<TermTip tip="QEMU 机器协议（QMP）与开源嵌入式仿真平台 Renode，可模拟更丰富的真实外设与多核板卡。GDR 计划引入它们扩展外设与多核回归场景。">QMP/Renode</TermTip> 与 Zephyr
  </div>
</div>

<!--
整场分享围绕这个问题展开：先看 GDR 做对了哪些架构决策、踩了哪些底层硬骨头；再重点复盘和 Agent 协作开发这类系统软件的真实得失与方法论。
-->
