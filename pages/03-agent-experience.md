---
layout: section
---

# 二、Agent 独立开发经验

实验驱动的架构演进策略与复盘

<!--
接下来进入分享的第二部分，也是我在整个 GDR 项目中收获最深的部分：和 Agent 深度协作开发底层系统工具的真实方法论、实验证据与踩坑复盘。
-->

---
layout: default
---

# 实验驱动的架构演进策略

- **破除经验壁垒**：过去高度依赖资广行业经验支撑的才能落地产品，在 Agent 辅助下，通过**实验驱动演进**交付高质量架构
- **双向怀疑精神**：既审慎对待 Agent 给出的方案，也对基于自己有限经验的下意识拍板保持怀疑——**为每个关键决策寻找可实验对比的落脚点**<WhyBtn title="真实反例：轻信固有印象，在 GDB 15 上重复造了轮子"><p>早期使用 <strong>GDB 12 之前版本</strong>调试 MCU 固件时，很多架构的跨中断/异常回溯并不支持，开启编译优化后异常回溯常落到错误 PC（当时上游 EHABI / CFI 解析能力很基础）。</p><p>凭着这个“老印象”，我在 GDR 里投入了大量精力从头补齐这些回溯能力；做完之后实测对比才发现，<strong>最新的 GDB 15 已经把相当一部分能力补齐了</strong>。</p><p>这个教训非常直观：<strong>双向怀疑不能只怀疑 Agent</strong>，开工前必须用最小实验核验上游现状，否则最容易白费精力造轮子。</p></WhyBtn>
- **四步工程闭环**：
  1. **锚定参考系**：对比关联开源项目确定基本架构路线
  2. **改造舒适区**：复盘质量与人力卡点，把模块、测试、文档改造成 Agent 易于执行的形态
  3. **引入新杠杆**：保持好奇心，持续引入自动化验证与 Agent 工具，拉高**算力对人力 ROI**
  4. **定期收敛做减法**：功能跑通后主动做横向抽离、删冗余特判、划清模块与能力边界，防止测试全绿却滑向不可维护的“补丁堆”

<!--
这是整个第二部分的总纲。核心不是“怎么写更好的 Prompt”，而是“怎么围绕 Agent 的能力画像重塑整个软件工程体系”：借参考系起步、改造舒适区、引入新杠杆、再定期收敛做减法。
特别强调一下“双向怀疑”——我自己在 GDB 15 上就栽过跟头，凭着老版本 GDB 12 之前的印象花大力气补齐了跨中断与优化回溯，结果做完发现 GDB 15 上游已经补得差不多了，这说明自己的固有经验同样需要实验校验。
-->

---
layout: default
---

# 最强资广工程师 Gemini

<div class="my-4">

```mermaid
flowchart LR
  Ref["开源参考系<br/>星绽OS · GEF · pytest-embedded"] --> Research["Agent 跨领域调研<br/>界定问题边界 · 检索最新文档与源码"]
  Research --> Review["上游基线核验<br/>筛查过期经验 · 匹配成熟方案"]
  Review --> Verify["工程验证落地<br/>单测 → QEMU → 仿真与 Fuzz"]
```

</div>

<div class="grid grid-cols-2 gap-6 mt-6 items-stretch">
  <div class="wb-card-blue !p-5 flex flex-col justify-center text-[0.94rem] leading-[1.65]">
    <div class="wb-card-title !text-[1.04rem] !mb-2.5">以开源参考系锚定启动架构</div>
    <div>架构借鉴<strong>星绽 OS</strong>（定位与展示解耦）与 <strong>GEF</strong>（GDB Python 工程规范），测试以 <code>pytest-embedded</code> 起步，压缩初期试错成本</div>
  </div>
  <div class="wb-card-amber !p-5 flex flex-col justify-center text-[0.94rem] leading-[1.65]">
    <div class="wb-card-title !text-[1.04rem] !mb-2.5">以公开知识库替代固有经验假设</div>
    <div>决策前主动清零过期经验，借 <strong>firecrawl</strong> 将最新文档沉淀为本地结构化语料，保证代码和文档双端对齐</div>
  </div>
</div>

<!--
【点题】
为什么说 AI 浪潮下资深工程师反而越金贵了？因为绝大多数资浅工程师的活，交给「资广工程师」Gemini 也都能干好。这里的「资广」不是错别字，强调的是横向知识广度——这个项目开发过程中我一直用 Gemini 做跨领域调研和方案规划，体感非常扎实。

【事实】
项目冷启动阶段，架构对标了星绽 OS 与 GEF，测试从 pytest-embedded 起步，很快收敛出第一版边界。
反例是我在 GDB 上踩过的坑：凭着早年用 GDB 12 之前版本的印象，认为上游对 MCU 异常与优化回溯很弱，便从头补齐了功能；完成后实测对比才发现，GDB 15 上游已基本补齐——不仅重复投入了研发精力，更遗憾的是没让 Agent 先调研并复用新版 GDB 的已有设计。
工具层面，非常推荐 firecrawl，它能把最新在线文档抓取为本地结构化文本，直接供 Agent 解析。

【观点】
过去在一个行业里积累大量公开领域知识是核心优势；但今天 Agent 的信息搜集与处理能力已大幅跃升，知识工作者下意识依赖固有经验做判断，反而容易变成坏习惯——尤其在 AI 加速落地的当下，各类开源与工业软件的迭代速度远超以往。
因此除了善用 firecrawl 这类信息获取工具，更关键的是调整决策习惯：动手前主动筛查自己的依据里是否夹杂了过期的公共领域知识，养成用 Agent 追踪关联前沿的习惯，持续拓宽认知边界。
-->

---
layout: default
---

# 最强资广工程师 Gemini（续）

- **从功能相似软件入手评估通用组件方案**：从 GEF 与 pwndbg 的应用生态切入，由 Agent 深度调研二进制安全领域的固件仿真与测试方案；由 `pwntools` 锁定 `Unicorn` 后，进一步向上延展出 4 项可直接落地的工业模式：

<div class="my-3 [&_table]:!text-[0.83rem] [&_table]:!leading-[1.48] [&_th]:!py-1.5 [&_td]:!py-1.5">

| 借鉴来源 | 借鉴思路 | 解决的底层痛点 |
| --- | --- | --- |
| **`angr` + `AFL++ unicornafl`** | 符号执行合成种子 + 持久化快照 Fuzz + 影子栈对拍<WhyBtn title="angr + AFL++ unicornafl：原项目做法与 GDR 落地"><p><strong>原项目做法</strong>：<code>angr</code> 通过符号执行与 SMT 求解反推能抵达深层分支的输入种子；<code>AFL++ unicornafl</code> 将 Unicorn 接入 AFL++ 持久化 Fork Server，只加载一次代码段并高频重置状态、变异输入做覆盖率引导模糊测试。</p><p><strong>GDR 落地实现</strong>：不直接变异 ELF 字节（避免破坏机器码与回溯表自洽）。<code>ci/fuzz/seeds/synthesize.py</code> 用 <code>angr</code> 离线求解抵达 <code>shrink_wrap</code> / <code>vfp_spill</code> / <code>cold_split</code> / <code>epilogue</code> 的种子；<code>ci/fuzz/harness/runner.py</code> 驱动 <code>unicornafl</code> 在回溯微基准（<code>ci/fuzz/corpus/targets/</code>）上变异输入缓冲区，通过 <code>UC_HOOK_CODE</code> 维护独立动态影子栈（<code>ShadowStackTracker</code>），采样寄存器与栈内存调用纯 Python <code>unwind_chain</code> 差分对拍。</p></WhyBtn> | 在 `-O0`～`-Ofast` 各优化等级下，逐指令校验函数入口/主体/尾声的栈回溯准确性 |
| **`BaseSAFE`（函数切片微执行）** | 选择性切片：跳过整机启动，从真实固件单拎初始化函数微执行<WhyBtn title="BaseSAFE（函数切片微执行）：原项目做法与 GDR 落地"><p><strong>原项目做法</strong>：BaseSAFE（WiSec '20）面向闭源基带固件提出<strong>选择性仿真（Selective Emulation）</strong>——跳过难以复现的整机启动与外设初始化，将固件映射到 Unicorn 后手工构造上下文，只执行目标函数（如协议解析入口）到返回点。</p><p><strong>GDR 落地实现</strong>：借用“单函数选择性切片”思路而非 Fuzz 变异。<code>ci/fuzz/slice_init.py</code>（<code>--mode init-slice</code>）直接从真实固件 ELF（<code>ci/.cache/fixtures/</code>）与多优化等级切片中定位 <code>rt_hw_stack_init</code> / <code>pxPortInitialiseStack</code>，仅映射代码段、任务栈、调用栈与返回哨兵，按 ABI 写入金丝雀参数并扫描 3 种栈顶对齐偏移（<code>0/4/8</code> 或 <code>0/8/16</code>）执行至返回，再校验 GDR 的 <code>stack_frame_profile</code> 与 <code>stackpc</code> 解码结果。</p></WhyBtn> | 以真实编译产出的初始栈内存校验布局，消除静态规则对 `-O0` 的过拟合 |
| **`Fuzzware`（硬件寄存器 Hook）** | MMIO/特权寄存器 Hook 拦截，逐指令单步追踪中断与任务切换<WhyBtn title="Fuzzware（硬件寄存器 Hook）：原项目做法与 GDR 落地"><p><strong>原项目做法</strong>：Fuzzware（USENIX Security '22）针对裸机固件缺乏完整外设仿真，在 Unicorn 上对 MMIO 地址区间注册原生内存读写 Hook，由动态 MMIO 模型响应外设寄存器访问，使固件脱离真实硬件也能持续运行。</p><p><strong>GDR 落地实现</strong>：<code>ci/fuzz/switch_step.py</code>（<code>--mode switch-step</code>）沿用 MMIO Hook 思路，用 <code>mmio_map</code> 拦截 Cortex-M SCB（<code>VTOR</code>/<code>ICSR</code>/<code>CCR</code>/<code>CPACR</code>/<code>FPCCR</code>）与 RISC-V <code>CLINT</code>/<code>PLIC</code>，并模拟异常入栈/出栈、<code>EXC_RETURN</code> 与 <code>MTVEC</code>/<code>MEPC</code>/<code>MCAUSE</code>；通过 <code>UC_HOOK_CODE</code> 逐指令捕获 <code>PendSV_Handler</code>、<code>rt_hw_context_switch</code>、<code>freertos_risc_v_trap_handler</code> 等切换路径的寄存器与脏页快照，校验阶段分类、任务归属切换与双任务调用栈一致性。</p></WhyBtn> | 突破整机仿真断点时序限制，穷举验证切换路径每条指令处的调用栈一致性 |
| **`pwndbg`（指令前瞻预看）** | 转化预执行思想，在生产代码中纯静态向后前瞻最多 8 条指令<WhyBtn title="pwndbg（指令前瞻预看）：原项目做法与 GDR 落地"><p><strong>原项目做法</strong>：<code>pwndbg</code> 在调试器每次停住时，利用 Unicorn 从当前 <code>PC</code> 向后预执行后续指令（<code>emulate</code> 机制），提前解析分支走向、寄存器与内存值，用于反汇编注释与跳转预测。</p><p><strong>GDR 落地实现</strong>：因运行时坚持零外部依赖，未引入 Unicorn，而是将其转化为<strong>纯静态有界模拟</strong>：<code>src/core/backtrace/unwind_epilogue.py</code>（<code>unwind_arm_epilogue</code>）复用自研 Thumb/ARM 解码器，在当前函数符号边界内最多向后前瞻 <strong>8 条指令（32 字节）</strong>，排除 <code>IT</code> 阴影与条件指令，静态推演 <code>add sp</code> / <code>pop</code> / <code>ldmia</code> / <code>vldmia</code> 直至无条件返回（<code>bx lr</code> / <code>pop {..., pc}</code>），在元数据缺口或已拆栈时安全恢复调用者栈帧。</p></WhyBtn> | 零外部依赖识别优化后函数尾声（Epilogue），弥补函数级元数据缺口 |

</div>

<!--
【事实】
这是跨界调研落地的一组正面案例。调研前我仅听说过模糊测试，并不熟悉符号执行、Unicorn 或 Qiling，整个方案通过三轮递进协作收敛出来：
1. 补完 pyelftools/capstone 差分测试后，先让 Agent 检查 pwntools 源码；Agent 指出其底层仍封装 pyelftools 且依赖过重，建议不引库，只提炼 3 项增量检查，并顺带指出了 Unicorn 微仿真思路。
2. 接着追问如何用 Unicorn 覆盖 -Os/-Ofast 而不破坏现有单测与 QEMU 矩阵；Agent 建议搭建独立 AFL++ 框架，并主动预警“随机变异 ELF 字节会破坏机器码与回溯表自洽、导致 100% 误报”的陷阱，将靶标拆为解析器字节变异与只读 ELF 状态变异两条线。
3. 最后将梳理的 Unicorn/Qiling 工业案例清单交给 Agent 对照裸机 RTOS 场景评估，Agent 排除了偏重 OS 系统调用与 UEFI 加载的 Qiling，按优先级收敛出表格中的 4 项落地模式。

【观点】
跨领域调研之所以能产出可落地的架构决策，关键不在个人预先掌握多少细分工具，而在于清晰的人机分工：人负责界定工程约束（零运行时依赖、不破坏现有测试矩阵、面向裸机 RTOS）并发起递进追问；Agent 负责跨生态检索、源码级核验、暴露隐藏陷阱并完成方案取舍。
-->

---
layout: default
---

# 以独立外部标尺刺破 AI 验证幻觉

<div class="mt-3 space-y-3 text-[0.98rem] leading-[1.62] [&_ul]:!my-0 [&_li]:!mb-2.5">

- **以开发态外部基准打破自证循环**：拒绝引入第三方运行时依赖，在开发态用 **`pyelftools` + `capstone`** 对自研 ELF/CFI/EHABI 解析器与三套 ISA 解码器逐字节差分对拍，并以 AST 门禁确保运行时零外部导入<WhyBtn title="差分测试在 GDR 中的落地方式"><p><strong>测试输入来自两层语料</strong>：① <strong>Layer 1 内存确定性语料</strong>（CI 无缓存必跑）：<code>oracle_support.py</code> 现场构建 ELF32/64 大小端 ARM/RISC-V 镜像字节流，<code>test_oracle_decoders.py</code> 内置 Thumb/A32/RISC-V 序言与尾声指令流，并用固定种子（<code>0x676472</code>）生成随机位模式；② <strong>Layer 2 真实固件缓存</strong>（本地存在时自动纳入）：通过 <code>cached_elfs()</code> 扫描 <code>ci/.cache/fixtures/</code> 下的真实 RT-Thread/FreeRTOS ELF，并按符号与 <code>$d</code> 锚点切出可执行代码段。</p><p><strong>输入如何喂给被测组件与外部基准</strong>：</p><ul><li><strong>ELF/CFI/EHABI 解析器</strong>（<code>test_oracle_elf_and_cpus.py</code>、<code>test_oracle_unwind_tables.py</code>）：同一份 <code>bytes</code> 同时送入 <code>ElfImage.from_bytes(blob)</code> 与 <code>ELFFile(io.BytesIO(blob))</code>，逐节区、符号、构建属性、CFI 行、DWARF 表达式与 <code>.ARM.exidx</code> 做等价断言。</li><li><strong>三套 ISA 解码器</strong>（<code>test_oracle_decoders.py</code>）：将机器码 <code>blob</code> 封装为轻量内存 <code>ElfImage</code> 或按宽切片，一边交 <code>capstone.Cs.disasm()</code> 反汇编，一边喂给 <code>decode_thumb</code> / <code>decode_arm</code> / <code>riscv_code_decoder</code>，逐条核对指令宽度、助记词与操作数。</li></ul></WhyBtn>
- **以变异击杀率刺破高覆盖假安全**：对已达 **100% 语句+分支覆盖**的 `unwind_ehabi.py` 运行 `mutmut`，在 672 个变异体中检出 **55 处缺失行为断言**（击杀率 `90.18% → 98.36%`），据此确立 65 模块双层门控<WhyBtn title="变异测试（mutmut）原理与仅限 Tier 1 的原因"><p><strong>核心原理</strong>：变异测试把<strong>单测本身当被测对象</strong>——<code>mutmut</code> 自动对源码做微小语法改动（变异体），再重跑映射单测：单测挂掉算<strong>击杀</strong>，单测仍绿算<strong>存活</strong>（暴露弱断言或边界漏测）：</p><pre style="margin:6px 0;padding:8px 10px;border-radius:6px;background:#0f172a;color:#e2e8f0;font-size:11.5px;line-height:1.45;overflow-x:auto;"><code># 原代码（边界检查与错误码）&#10;if offset &gt;= len(table):&#10;    return "ehabi-truncated"&#10;&#10;# 变异体 A：&gt;= 改为 &gt;（若单测只测越界 +4、未测刚好等于 len，仍全绿 → 存活）&#10;# 变异体 B：改为 "XXehabi-truncatedXX"（若单测只断言非 None、未校验原因码 → 存活）</code></pre><p><strong>为什么只应用到 Tier 1 纯逻辑核（31 模块）</strong>：① Tier 1 零 <code>import gdb</code>、契约纯确定，变异直接命中解析与回溯真缺口；Tier 2 含大量帮助文案、排版与 GDB 命令接线，变异字符串会产生高噪音低收益；② Tier 1 映射单测仅 <code>0.1–0.5s</code>，<code>ci/checks/mutation_gate.py</code> 可在临时目录高速隔离运行，不污染仓库；③ 95% 门限为不可击杀的数学等价变异体预留 5% 空间（如 <code>unwind_ehabi.py</code> 实测占 1.64%）。</p></WhyBtn>：

</div>

<div class="mt-5 [&_table]:!text-[0.9rem] [&_table]:!leading-[1.55] [&_th]:!py-3 [&_td]:!py-3">

| 分层 | 模块数 | 范围 | 强制门控 | `# pragma: no cover` |
| --- | --- | --- | --- | --- |
| **Tier 1 纯逻辑核** | 31 | ELF / 解码器 / 纯回溯 / 堆图 / 格式化 | **100% 语句 + 100% 分支 + ≥95% 变异击杀** | **严禁（0）** |
| **Tier 2 GDB 胶水层** | 34 | 入口 / Bridge / 导航 / 命令 / 视图 | **≥95% 语句 + ≥95% 分支**（语义交 QEMU）<WhyBtn title="为何将 Tier 2 GDB 胶水层覆盖率停在 ≥95%"><p><strong>1. 避免催生脆弱的深度 GDB Mock</strong>：Tier 2 直接依赖实时 <code>gdb.Value</code> / <code>gdb.Type</code> 与目标内存；若硬追 100% 分支覆盖，会倒逼单测去深度伪造 GDB 内部状态与异常路径，导致测试耦合实现细节、一重构就脆断。</p><p><strong>2. 宿主机单测有真实边界，语义交由 QEMU 闭环兜底</strong>：宿主机无真实 GDB 进程，部分仅在实时调试会话触发的分支（如版本兼容兜底、真实 <code>gdb.error</code> 路径）强造反而失真，留 5% 余量交由集成测试验证真实语义。</p><p><strong>3. 逐文件硬门槛 + 受控 pragma 上限</strong>：并非全局平均 95%，而是<strong>每个文件独立满足语句 ≥95% 且纯分支 ≥95%</strong>；允许的 <code># pragma: no cover</code> 必须带 <code>-- &lt;reason&gt;</code> 且受清单逐文件上限约束（多数模块为 0，仅 <code>gdr.py</code>/<code>commands.py</code> 上限 3、<code>unwind_riscv.py</code> 上限 1）。</p></WhyBtn> | 需显式理由与上限 |

</div>

<!--
【事实】
早期只看组合覆盖率（85.58%）时看似达标，但拆开后纯分支覆盖仅 78.54%（漏测 2,037 条分支），且有 6 个核心模块被静默排除。
随后对已经做到 100% 语句+分支覆盖的 unwind_ehabi.py 做了一次 mutmut 变异测试 PoC，直接揪出 55 个只走路径、未校验结果的弱断言。

【观点】
AI 写单测存在两种高频幻觉：一是“自己写解析器又自己写单测”的自证循环，二是为迎合覆盖率指标只跑通分支不写强断言。
要让测试真正兜底，不能指望 Agent 自觉把关，必须引入独立于被测实现的外部标尺——用权威库做差分对拍、用变异测试反向检验测试集本身。
-->

---
layout: default
---

# 把文档当代码治——低成本复刻 DeepSeek Harness

- **仅靠 `AGENTS.md` 软约束为何失效**：受生成态惯性（顺手写入 `used to throw...` / `no longer moves...` 等变更叙事）、长会话上下文稀释，以及缺少合法“过程泄洪渠”影响，文档与注释会持续熵增<WhyBtn title="真实注释修正示例（Vale 拦截）"><p>首次启用 Vale 门禁时，全仓一次清出 <strong>17 处</strong>历史思维链泄漏注释；开启 TypeScript 语法解析后又在源码与测试中直接拦下两处典型变更叙事：</p><p><strong>1. 历史回溯 → 反事实不变量</strong>（<code>vscode/src/extension.ts</code>）<br/>Before: <code>... used to throw out of activation, ...</code><br/>After: <code>without defensive API sampling, ... throws out of activation, ...</code></p><p><strong>2. 变更叙事 → 现状契约</strong>（<code>backtracePopover.test.ts</code>）<br/>Before: <code>// Scrolling no longer moves the detached popover.</code><br/>After: <code>// Scrolling does not move the detached popover.</code></p></WhyBtn>

<div class="my-2.5 [&_table]:!text-[0.82rem] [&_table]:!leading-[1.45] [&_th]:!py-1.5 [&_td]:!py-1.5">

| DeepSeek Harness 机制 | GDR 低成本平替落地 | 解决的 LLM 文档痛点 |
| --- | --- | --- |
| **现状与推导物理隔离**<br>（`docs/` vs `.agents/notes/`） | **OpenSpec 泄洪渠**<br>（提案与被否决方案归 `openspec/changes/`） | 消除代码注释与 `docs/` 里的变更叙事与自证辩护（思维链泄漏）<WhyBtn title="思维链泄漏与泄洪渠示例"><p><strong>LLM 痛点示例</strong>：缺少合法的推理存放处时，Agent 会把历史对比与审阅辩护塞进代码注释和现状文档：</p><ul><li>❌ 变更叙事：<code>Previously RtosAdapter skipped the ELF section check, which broke GDB attach.</code><br/>✅ 反事实不变量：<code>RtosAdapter validates the ELF section header before attaching; without this check, GDB raises a malformed-target error on stripped binaries.</code></li><li>❌ 自证辩护：<code>This is safe because GDR already holds the lock.</code><br/>✅ 前置条件：<code>Requires caller (GDR) to hold the session lock.</code></li></ul><p><strong>GDR 落地</strong>：提案、权衡与被否决方案统一归入 <code>openspec/changes/</code>（完结后归档至 <code>archive/</code>），并在 <code>.vale.ini</code> 中豁免该目录，让 <code>docs/</code> 与源码注释只描述当前 <code>HEAD</code> 契约。</p></WhyBtn> |
| **生成态与审计态分离**<br>（极简 `AGENTS.md` + 按需 Skill） | **根 `AGENTS.md` 路由 + 双 Skill**<br>（`gdr-doc` 归属定位 + `gdr-prose-audit` 重写） | 防上下文稀释；独立审计态压缩废话同时保留完整技术命题<WhyBtn title="双态分离与完整命题保留示例"><p><strong>为何必须分离</strong>：将长篇文风指南堆进根 <code>AGENTS.md</code> 会稀释写代码时的上下文；且模型在<strong>生成态</strong>刚推理完修复逻辑，顺手写历史对比是注意力惯性，需交由独立<strong>审计态</strong>按正反例精修。</p><p><strong>完整命题保留原则（防矫枉过正）</strong>：删减废话时只剔除铺垫形容词与推导流水账，<strong>必须保留 4 要素</strong>：主体与动作（Actor &amp; Action）、触发条件与时序（Condition &amp; Timing）、情态边界（<code>must</code>/<code>may</code>/<code>never</code>）与失败后果（Failure Consequence）。</p><p><strong>GDR 落地</strong>：根 <code>AGENTS.md</code> 仅留极简路由；写作前由 <code>gdr-doc</code> 判定唯一归属文档，收尾由 <code>gdr-prose-audit</code> 独立重写。</p></WhyBtn> |
| **字数预算与同源链接门禁**<br>（`verify-doc-budgets` / `links`） | **`docs_gate.py` + `docs/budgets.json`**<br>（字数上限、断链、HEAD 路径与双语 1:1） | 物理倒逼「一处事实，唯一归属」，超预算必须下沉并挂相对链接<WhyBtn title="字数预算与同源链接门禁示例"><p><strong>字数预算倒逼下沉（<code>budgets</code>）</strong>：<code>docs/budgets.json</code> 为 7 份枢纽文档设硬上限（如 <code>AGENTS.md</code> ≤2100 词、<code>docs/dev/architecture.md</code> ≤2750 词、<code>docs/dev/boundary.md</code> ≤1200 词）；一旦把下级实现细节复述进顶层文档即报错，逼迫下沉并改挂相对链接。</p><p><strong>同源链接与源码校验（<code>ci/checks/docs_gate.py</code>）</strong>：① <code>links</code> 校验所有相对链接与 <code>#heading</code> 锚点；② <code>paths</code> 校验反引号仓库路径（<code>src/...</code>、<code>ci/...</code>）在当前 <code>HEAD</code> 真实存在；③ <code>generated</code> 通过 <code>docs/generated.json</code> 调用 <code>gen_docs.py --check</code> 保证中英 6 份 CLI 文档与源码帮助树 1:1 同源；④ <code>adapters</code> AST 扫描 <code>src/gdr.py</code> 校验每个 RTOS 适配器的边界文档、导航与隔离单测齐备。</p></WhyBtn> |
| **具体术语与正则探针门禁**<br>（`verify-concrete-terms` / `rg` 探针） | **Vale 语法感知 Linter**<br>（同时扫描 Markdown 与 Python/C/TS 注释） | 零代码毫秒级拦截空泛 AI 隐喻词与历史对比叙事，挂入 CI 阻断<WhyBtn title="Vale 拦截空泛词与泄漏词示例"><p><strong>空泛 AI 隐喻词（<code>ControlledProse.yml</code>）</strong>：拦截 <code>seam</code>、<code>surface</code>、<code>shape</code>、<code>vocabulary</code>、<code>provenance</code>、<code>envelope</code>、<code>JSON/API 响应信封</code> 等模糊词：</p><ul><li>❌ 空泛表达：<code>The adapter exposes a clean boundary and validation gate across the protocol surface.</code></li><li>✅ 具体指代：<code>RtosAdapter validates JSON fields against the GDB RSP packet schema before forwarding CLI arguments.</code></li></ul><p><strong>思维链泄漏词（<code>CoTLeakage.yml</code>）</strong>：拦截 <code>used to</code>、<code>no longer</code>、<code>previously</code>、<code>this is safe because</code>、<code>for now</code>、<code>this PR</code> 等；Vale 具备语法感知，仅扫描 Markdown 与源码注释，不误伤代码标识符，并接入 CI 阻断。</p></WhyBtn> |

</div>

<!--
【事实】
哪怕在 AGENTS.md 里明确禁止写历史变更叙事，Agent 依然会在注释里顺手留下“used to throw...”或“no longer moves...”。
首次接入 Vale 语法感知门禁时，全仓一次清出 17 处思维链泄漏注释，并强制改写为现状契约或反事实不变量。

【观点】
绝大多数 LLM 经过强代码 RL 训练，但对文档结构归类、跨文件一致性和颗粒度把控天然偏弱。
治理文档熵增的正确思路不是往 Prompt 里堆更多禁令，而是把文档当代码一样引入物理隔离与确定性 CI 门控——OpenSpec 承接过程推导，docs_gate.py 与 Vale 守住 HEAD 契约。
-->

---
layout: default
---

# 以对称结构与跨轴审计补齐 Agent 全局盲区

- **Agent 的结构性短板**：局部代码执行力极强，但跨维度统筹与全局一致性意识偏弱，高频出现三类遗漏：
  1. **跨 RTOS 遗漏**：新增 FPU 固件支持后仅补全 FreeRTOS 测试，遗漏 RT-Thread 对等用例
  2. **跨 ISA 遗漏**：修复 ARM 栈回溯缺陷后，未主动核查 RISC-V 对等实现是否存在同类问题
  3. **重复造轮子与跨层耦合**：绕过 `src/core/` 既有原语在适配器内重复实现，甚至跨层私导 `_gdb_execute` 造成双端镜像膨胀
- **结构化工程防线**：
  - **对称目录与命名约束**：强制 `arm_*` ↔ `riscv_*` 对称归属，配合定期横向收敛将共享逻辑抽回 `src/core/` 并由 `test_boundary.py` 守住零耦合边界
  - **固化六项跨轴审计**：在 `AGENTS.md` 与 `gdr-arch-audit` 中强制核查跨轴对称、对称命名、核心复用与死符号清理、测试-模块对齐、目录同步与精确断言，并持续下沉为确定性 AST/脚本门控

<!--
【事实】
这三类遗漏全部来自 GDR 真实踩坑现场。连续功能冲刺后，曾出现 4 个核心模块齐顶 1,500 行上限、双端大量镜像代码与跨层私导的问题；后续通过专项三轮横向收敛，抽取共享引擎与统一 HelpTree，将核心回溯模块压回 500 行级，并用边界单测彻底杜绝耦合回流。

【观点】
Agent 的注意力天然聚焦在当前编辑的文件与局部任务上，难以自发把视角抬升到“多 RTOS × 多 ISA × 共享核”的整个矩阵。
补齐全局盲区不能靠事后人工肉眼巡检，必须前置对称结构、固化跨轴 Checklist，并把能静态判定的规则持续下沉成确定性硬门控。
-->

---
layout: default
---

# 测试全绿 ≠ 可维护，人类认知才是最终天花板

<div class="text-[0.94rem] font-semibold text-slate-600 mt-2 mb-3">栈回溯模块的“高熵稳态”复盘</div>

<div class="grid grid-cols-2 gap-6 items-stretch">
  <div class="wb-card-blue !p-5 flex flex-col justify-center text-[0.94rem] leading-[1.64]">
    <div class="wb-card-title !text-[1.04rem] !mb-2.5">高强度实验推进</div>
    <div>在缺乏资深指令集 / ABI / DWARF / CFI 底层积累的前提下，借助 Agent 与高频实验，栈回溯在 <strong>16 天内连续迭代 4 版规格（<code>v1 → v4</code>）</strong>，达成“功能可用且大量测试全绿”。</div>
  </div>
  <div class="wb-card-amber !p-5 flex flex-col justify-center text-[0.94rem] leading-[1.64]">
    <div class="wb-card-title !text-[1.04rem] !mb-2.5">可维护性代价显现</div>
    <div>各类边界特判与状态分支高度交织，<strong>人类评审者已难以直接接手维护</strong>；继续交由 Agent 迭代时，<strong>单点小改动极易触发连锁回归，演变为大范围返工</strong>。</div>
  </div>
</div>

<div class="callout-warn !mt-6 !p-4 !text-[0.95rem] !leading-[1.6]">
  核心启示：实验与门控只能证明“当前能跑”，无法自动沉淀出低耦合、可长期演进的领域抽象。AI 极大拓宽了实现半径，但系统的长期可维护性上限，依然取决于人类对问题域的建模深度与持续收敛能力。
</div>

<!--
【事实】
我对 ARM/RISC-V 指令集、ABI、DWARF 与 CFI 规范原本只停留在基础认知。依靠 Agent 和密集的仿真/模糊实验，栈回溯在 16 天内迭代了 4 版规格，最终跑通了所有场景、测试一片全绿；但代价已经暴露——现在连我自己也很难直接看懂所有特判分支，再让 Agent 改一个小需求也经常牵出一串回归。

【观点】
前面四条经验都在讲如何用工具、实验和门控把 Agent 的上限拉高，但压轴必须给出一个清醒的边界：测试全绿不等于可维护。当问题域深度超出人类评审者的抽象把控力时，系统就会滑向“只能靠测试兜着、谁都不敢轻易动”的高熵稳态。这也直接引出第三部分我们要推进的硬门控下沉与测试底座重构。
-->
