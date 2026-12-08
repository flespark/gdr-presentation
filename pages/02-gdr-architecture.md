---
layout: section
---

# 一、GDR 架构设计

从参考系划界、多 RTOS 解耦到栈回溯攻坚

<!--
进入第一部分：GDR 的架构设计与核心能力落地。
-->

---
layout: default
---

# 初版架构理念：借鉴 GEF 与星绽 OS 划定功能边界

- **参考星绽 OS（Asterinas）Rust 调试框架**：确立三层职责边界——**导航归助手，展示归 GDB**
  - **Pretty-Printer**：折叠噪声内核对象为单行可读摘要，保持 `p` / `bt full` 清爽
  - **Convenience Functions**：`$gdr_task("main")` 返回原生 `gdb.Value`，把字段探查交还给 GDB 表达式
  - **Aggregate Commands**：专注跨对象聚合表格、一致性检查与可视化
- **借鉴 GEF 工程实现**：单入口 `source gdr.py` 注入 GDB Python 解释器，坚持**零外部运行时依赖**

<div class="callout">
  四条核心铁律：绝不驱动目标（禁 Inferior Call）· 显式初始化 + 证据门控 · Dataclass 驱动 Layout · 显式局部耦合
</div>

<!--
前期没有凭空拍脑袋，而是直接锚定了两个优秀参考系：星绽 OS 帮我们划清了“助手该做什么、不该做什么”的边界，GEF 提供了 GDB Python 运行时的最佳实践。
四条铁律贯穿至今，特别是“绝不驱动目标”——只在停机快照下只读检查，绝不调用目标端函数。
-->

---
layout: default
---

# 面向对象的多 RTOS 兼容分层架构

```mermaid
flowchart TB
  Entry["src/gdr.py（组合根：参数解析 / 适配器注册 / 会话生命周期）"]
  Core["src/core/（零 RTOS 标识：RtosAdapter 协议 · GDB 桥接 · Layout · CLI/API · ELF/指令解码 · 纯回溯引擎）"]
  RTT["src/rtthread/（3.1.x / 4.x 布局、导航、诊断、切换分析）"]
  FRT["src/freertos/（10.3–11.3 六通道发现、Heap、MPU/SMP、切换分析）"]
  Clients["统一输出：终端弹性表格 · 版本化 JSON API ($gdr_json) · VS Code 面板"]

  Entry --> Core
  Entry --> RTT
  Entry --> FRT
  RTT -. 实现 RtosAdapter .-> Core
  FRT -. 实现 RtosAdapter .-> Core
  Core --> Clients
```

- **配置探测优于版本硬编码**：从 ELF 符号与 `-g3` DWARF 宏动态探测 SMP / Heap / IPC 开关
- **单一采集器多端复用**：CLI、JSON API 与 VS Code 扩展共享同一 `ObjectTable` / `ColumnSpec` 契约

<!--
重点讲清楚两件事：
1. src/core/ 里完全不包含任何 RTOS 名称，并用单元测试 test_boundary.py 锁死。接入新 RTOS 只需实现 RtosAdapter 协议。
2. 终端命令和 VS Code 插件共用同一套采集器与带类型契约的中间表，不存在两套逻辑漂移。
-->

---
layout: default
---

# 面向真实调试场景的 CLI 能力矩阵

| 场景 | 代表命令 | 核心价值 |
| --- | --- | --- |
| **全景与任务** | `rtt threads` / `frt tasks` | 栈用量、历史高水位、等待对象、实时/保存态 `PC`、SMP 归属 |
| **定时与 IPC** | `timers` / `sem` / `mutex` / `queues` | `Src` 来源证据标注、等待者列表、统一名称/符号/地址定位 |
| **堆诊断与可视化** | `heap` / `heap dump` | 算法识别、链表与线性交叉校验、终端内联 / PNG 按 Owner 着色位图 |
| **一致性体检** | `check [scope] [target]` | 显式 `ok` / `fail` / `skipped` 结论，缺符号直接报原因不猜测 |
| **停机自动观察** | `watch` / `unwatch` | 类 GDB `display`，每次停机自动刷新任务表或调用栈 |
| **深度调用栈** | `<rtos> backtrace` / `gdr bt` | 支持保存态、当前态、跨中断/故障与无初始化裸机回溯 |

<!--
这里可以现场补充展示 1~2 张真实的终端表格或 heap dump 堆占用位图截图，让听众直观感受“把 GDB 变成 RTOS 透视镜”的效果。
-->

---
layout: two-cols
layoutClass: gap-6
---

# SDD + TDD 双轮开发框架

### SDD：OpenSpec 规格先行
- 新增核心模块、跨 RTOS 重构或新适配器前先写 `openspec/changes/<name>/`
- 四件套锁定边界：`proposal.md`、`design.md`、`specs/`（`WHEN/THEN`）、`tasks.md`
- 拒绝隐性漂移：把权衡与被否决方案留在归档区，代码与文档只保留 `HEAD` 契约

::right::

### TDD：四层递进验证金字塔
1. **静态与文档门控**：`ruff`、`pyright`、`Vale`、`docs_gate.py`
2. **Host 单元测试**：65 模块分级语句/纯分支覆盖 + Tier 1 `mutmut` 变异测试
3. **QEMU / GDB 闭环**：覆盖 ARMv6/7/8-M、ARMv7-A、RV32/RV64、GDB 12 到最新上游
4. **差分模糊测试**：`angr` + `AFL++ unicornafl` + 动态 Shadow Stack Oracle

<!--
GDR 之所以敢放手让 Agent 持续推进复杂功能，底层靠的是 SDD（先对齐规格）+ TDD（多层次自动证伪）的双轮护航。
-->

---
layout: default
---

# 栈回溯（Backtrace）落地决策：Fail-Closed 绝不暴力扫栈

```mermaid
flowchart LR
  Seed["1. 种子与栈段验证<br/>ELF属性 / 汇编轮廓 / 栈界"] --> EHABI["2. ARM EHABI<br/>.ARM.exidx/.extab"]
  EHABI --> CFI["3. DWARF CFI<br/>.debug_frame / .eh_frame"]
  CFI --> Leaf["4. 指令级 Leaf 证明<br/>直行无栈变叶子函数"]
  Leaf --> Epi["5. ARM Epilogue 证明<br/>内建解码器前向推演"]
  Epi --> FP["6. 空白区 FP 回退<br/>元数据报错时严禁回退"]
```

- **核心取舍**：宁可给出精确的 `stop_reason` 明确停机，也绝不扫描裸栈猜返回地址、误导排查方向
- **零外部反汇编依赖**：内置轻量 ARM / Thumb / RISC-V 指令解码器，纯 Python 在 GDB 内直接运行

<!--
栈回溯是整个项目最硬核的一块。我们明确拒绝“扫栈猜地址”的启发式做法，坚持 Fail-Closed：每一步必须有元数据或指令级证明，一旦元数据损坏或遇到未验证端口，立刻报出结构化停机原因。
-->

---
layout: two-cols
layoutClass: gap-6
---

# 栈回溯实现难点与明确的功能限制

### 三大实现难点
- **跨栈与调度窗口**：ARM 嵌套 IRQ / 精确 Fault、RISC-V M-mode Trap，以及停在 `PendSV` / `vTaskSwitchContext` 中间态的归属判定
- **编译优化对抗（`-Os`/`-O2`/`-O3`）**：内联、Shrink-Wrapping、EHABI Pre-Prologue 偏移误判、`--gc-sections` 与 GCC 克隆后缀
- **双架构/双 RTOS 对齐**：ARMv6/7/8-M + ARMv7-A + RV32/64 在 FPU、异常帧与保存布局上的细微差异

::right::

### 明确的功能边界（Fail-Closed）
- **不支持 `-flto`**：LTO 会丢弃 `.debug_macro`、重命名静态全局符号并内联端口/堆关键函数
- **ISA 硬件限制**：Armv6-M 缺精确故障寄存器（`CFSR`/`HFSR`）；Armv8-M Baseline（Cortex-M23）未验证
- **SMP 跨核限制**：不切换 GDB 核上下文，正在另一核心运行的任务返回 `smp-no-context`
- **依赖构建参数**：需保留未裁剪 `.elf` 及 `-fno-lto -g3 -gdwarf-4 -funwind-tables`

<!--
这一页体现开源工具的工程诚实度：不仅讲攻克了什么难点，更把文档里白纸黑字锁定的边界讲清楚，告诉用户什么情况下可以完全信任回溯结果、什么情况下会安全拒绝。
-->
