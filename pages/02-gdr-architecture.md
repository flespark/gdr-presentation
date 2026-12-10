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

# 初版架构理念：借鉴星绽 OS 与 GEF 划定功能边界

<Slide7ArchExplorer />

<div class="callout mt-3 !text-[0.81rem] !leading-[1.48]">
  <strong>四条 Agent 执行准则</strong>：① <strong>绝不驱动目标</strong>（仅停机只读，禁 Inferior Call） · ② <strong>显式初始化与 ELF 证据</strong>（不盲猜版本，缺证据即拒绝） · ③ <TermTip tip="Python 标准库的数据类装饰器，支持类型注解与声明式字段定义。GDR 用它实现按编译宏动态组装的 StructLayout 工厂，避免自写 YAML 解释器。">Dataclass</TermTip> <strong>驱动 Layout</strong>（按编译宏组装结构体布局） · ④ <strong>RTOS 耦合隔离在适配器内</strong>（内核结构体与符号细节收敛于各自适配器，<code>core/</code> 零 RTOS 耦合）<WhyBtn title="为什么坚持显式初始化 + ELF 证据门控，而不是自动猜测版本？"><p>在嵌入式远程 attach 或开启裁剪的固件中，仅凭少数符号自动猜测 RTOS 版本极易误判；一旦选错 Layout，脚本不会崩溃，而是按错误偏移<strong>静默输出假数据</strong>。</p><p>因此 GDR 强制通过 <code>gdr init &lt;rtos&gt; &lt;ver&gt;</code> 显式声明目标，再用 ELF 符号与 DWARF 宏做交叉证据校验，缺证据时直接拒绝注册而非冒险降级。</p></WhyBtn>
</div>

<!--
前期没有凭空拍脑袋，而是锚定了两个优秀参考系：
1. 星绽 OS（Asterinas）帮我们划清三层分工——“对象定位归 GDR，字段展示归 GDB”：GDR 的便利函数负责沿内核符号和链表找到目标对象并返回原生 gdb.Value，单个对象的字段展开直接交给 GDB 自己的 p 表达式，GDR 命令只做跨对象聚合表格和体检。
2. GEF 提供了 GDB Python 工程落地的范本：单入口零外部依赖、import gdb 环境守卫、统一的 GDB API 安全封装层、前缀子命令树，以及同源的 ruff + pre-commit 质量门禁；但两者契约边界完全不同——GEF 面向 Linux 用户态，允许修改内存和 Inferior Call，而 GDR 面向嵌入式 RTOS 停机快照，严格只读、绝不驱动目标。
-->

---
layout: full
class: wb-full-image
title: 多 RTOS 兼容分层架构
---

<img :src="'/images/slides/arch-multi-rtos.png'" alt="多 RTOS 兼容分层架构" class="wb-slide-img" />

<div class="absolute top-4 right-5 z-20">
  <WhyBtn title="多 RTOS 分层架构中的 3 项关键解耦与复用设计">
    <ol>
      <li><strong>协议隔离 + 单测锁死</strong>：<code>src/core/</code> 全部通过 <code>RtosAdapter</code> 调度，不包含任何 RTOS 名称，由 <code>test_boundary.py</code> 静态门禁防止耦合回流。</li>
      <li><strong>纯 Python 计算层剥离 GDB</strong>：表格排版、堆位图、轻解码器与栈回溯状态机不依赖 <code>import gdb</code>，可在 Host 侧直接跑全量单测与变异测试。</li>
      <li><strong>单一采集器同源输出</strong>：适配器在 <code>views.py</code> 声明一次列契约，同一采集结果同时驱动终端表格与版本化 JSON API（VS Code 面板），CLI 与 GUI 永不漂移。</li>
    </ol>
  </WhyBtn>
</div>

<!--
重点讲清楚两件事：
1. src/core/ 里完全不包含任何 RTOS 名称，并用单元测试 test_boundary.py 锁死。接入新 RTOS 只需实现 RtosAdapter 协议。
2. 统一输出层由 src/core/ 单一采集器驱动，同时产出终端表格与版本化 JSON API，再由 JSON API 向上支撑 VS Code 面板，确保 CLI 与 GUI 永不漂移。
-->

---
layout: default
---

# 面向真实调试场景的 CLI 能力矩阵

<Slide9CliMatrix />

<!--
这里可以现场补充展示 1~2 张真实的终端表格或 heap dump 堆占用位图截图，让听众直观感受“把 GDB 变成 RTOS 透视镜”的效果。
-->

---
layout: default
---

# SDD：<TermTip tip="Spec-Driven Development（规格驱动开发），通过 OpenSpec 的 proposal/design/specs/tasks 四件套在编码前锁定变更契约与验收场景，防止 Agent 隐性漂移。">OpenSpec</TermTip> 规格先行与 GDR 的契合点

<div class="grid grid-cols-12 gap-5 mt-3 items-stretch">
  <!-- 左列：OpenSpec 设计要点（保持单列） -->
  <div class="col-span-5 wb-card-blue flex flex-col text-[0.83rem] leading-[1.52]">
    <div class="wb-card-title text-[0.95rem] mb-2">OpenSpec 核心设计要点</div>
    <ul class="!my-0 pl-4 list-disc space-y-2 text-slate-700">
      <li>
        <strong>变更前置目录</strong>：新增核心模块、跨 RTOS 重构或新适配器前，先建 <code>openspec/changes/&lt;name&gt;/</code>
      </li>
      <li>
        <strong>四件套锁定边界</strong>：
        <ul class="!mt-1 !mb-0 pl-4 list-circle space-y-1 text-[0.8rem]">
          <li><code>proposal.md</code>：目标、范围与明确的非目标</li>
          <li><code>design.md</code>：方案权衡、接口契约与否决理由</li>
          <li><code>specs/</code>：<code>WHEN / THEN</code> 确定性验收场景</li>
          <li><code>tasks.md</code>：可追踪、可续做的分阶段实施清单</li>
        </ul>
      </li>
      <li>
        <strong>归档隔离防漂移</strong>：合入后整包移入 <code>archive/</code>，正文代码与文档只保留 <code>HEAD</code> 契约<WhyBtn title="为什么要把权衡和否决方案放进 archive/，而正文只留 HEAD 契约？"><p>若把历史争论、已废弃接口和旧方案堆在主文档里，Agent 每次读取上下文时极易被旧方案误导，写出与当前架构冲突的代码。</p><p>OpenSpec 将过程权衡收敛在 <code>openspec/changes/archive/</code>，同时让 <code>docs/</code> 与 <code>AGENTS.md</code> 只描述 <code>HEAD</code> 现状，既保留追溯证据，又避免污染 Agent 上下文。</p></WhyBtn>
      </li>
    </ul>
  </div>

  <!-- 右列：为什么 OpenSpec 适合 GDR -->
  <div class="col-span-7 wb-card-mint flex flex-col text-[0.83rem] leading-[1.52]">
    <div class="wb-card-title text-[0.95rem] mb-2">为什么 OpenSpec 特别适合 GDR</div>
    <ol class="!my-0 pl-4 list-decimal space-y-2 text-slate-700">
      <li>
        <strong>参考资料完备，规格有据可查</strong>：ARM/RISC-V ABI、DWARF CFI、EHABI 及 RTOS 源码公开可核验，动手前即可把偏移、宏矩阵与帧布局写实。
      </li>
      <li>
        <strong>落地规格明确，契约可精确锁死</strong>：CLI 输出字段、JSON Schema 与栈回溯停机边界高度确定，极适合 <code>WHEN / THEN</code> 规格化，防止实现漂移。
      </li>
      <li>
        <strong>跨会话长程演进，断点续做与上下文可控</strong>：大型重构与新 RTOS 适配常跨多轮会话；<code>tasks.md</code> 提供无损续做的阶段锚点，归档机制避免过程权衡污染 <code>HEAD</code> 上下文。
      </li>
      <li>
        <strong>广度发散与深度兜底互补</strong>：OpenSpec 补齐 Agent 直接动手缺乏的<strong>发散广度</strong>（跨 RTOS / 跨 ISA 对齐，以及功能、测试与文档同步对齐）；完整测试回归兜底<strong>特异化场景深度</strong>（特定 RTOS 配置与 ISA 组合才暴露的深层缺陷）。
      </li>
    </ol>
  </div>
</div>

<!--
这一页分两栏：左栏保留 OpenSpec 本身的四件套与归档设计；右栏回答为什么这套方法在 GDR 上特别奏效：
1. 底层参考规范与内核源码完备，写规格时有据可查，不是凭空想象；
2. 调试器的 CLI 输出字段、JSON Schema 与栈回溯停机边界高度确定，适合 WHEN/THEN 精确锁死；
3. 复杂特性（如编译优化兼容、差分模糊测试、新 RTOS 适配）往往跨多轮会话，tasks.md 让 Agent 可随时中断续做，归档机制保证主文档只留 HEAD 契约；
4. 最关键的是广度与深度互补：OpenSpec 强迫 Agent 在动手前发散对齐跨 RTOS、跨 ISA 以及代码/测试/文档的一致性，而特定配置与架构组合才会触发的深层缺陷，则交给下一页的完整测试回归去兜底。
-->

---
layout: full
class: wb-full-image
title: TDD：主线分层门禁与专项旁路验证架构
---

<Slide11TddOverlay />

<!--
这一页以「静态检查 → 单元测试 → 集成测试」为清晰水平主线，旁路挂接四类针对性专项测试，并明确区分本地快速验证与远程 CI 完整验证的分工：
1. 左侧 M1–M3 经多对一主干汇入静态检查，依次贯通单测与集成；M4 文档与规格仅指向静态检查；
2. M3 栈回溯与指令解码额外经旁路连接二进制差分 Oracle 与栈回溯差分模糊；M2 连接无 QEMU 静态负测；
3. 图上 3 个定点 (?) 按钮分别解释分级分支覆盖/变异门控、snapshot 静态负测与 bare-eh-frame 裸机 CFI 测试的设计动机。
-->

---
layout: full
class: wb-full-image
title: 栈回溯决策：不可达即停止，绝不暴力扫栈
---

<Slide12BacktraceOverlay />

<!--
栈回溯是整个项目最硬核的一块。我们明确拒绝“扫栈猜地址”的启发式做法，坚持 Fail-Closed：每一步必须有元数据或指令级证明，一旦元数据损坏或遇到未验证端口，立刻报出结构化停机原因。
-->

---
layout: default
---

# 栈回溯实现难点和明确的停止点

<div class="grid grid-cols-2 gap-6 mt-3 items-stretch">
  <!-- 左列：主要实现难点 -->
  <div class="wb-card-blue flex flex-col text-[0.84rem] leading-[1.54]">
    <div class="wb-card-title text-[0.96rem] mb-2.5">主要实现难点</div>
    <ul class="!my-0 pl-4 list-disc space-y-2.5 text-slate-700">
      <li>
        <strong>完整停机位置覆盖与新旧任务归属</strong>：覆盖 <code>main</code> 前引导（<code>boot-MSP</code> 裸机活栈）、启动调度前、任务主动/抢占切换，以及嵌套中断与精确异常的跨栈门控；停在 <code>PendSV</code> / <code>vTaskSwitchContext</code> 中间态时，结合静态控制流三分与运行态寄存器判定新旧任务归属。
      </li>
      <li>
        <strong>异构保存上下文布局证明</strong>：非当前任务的保存栈帧随 ISA、FPU 懒压栈（<code>EXC_RETURN[4]</code>）、Armv8-M <code>PSPLIM</code> / MPU 存 TCB 等配置动态变化；摒弃易碎的 C 模板匹配，改由 ELF ABI 属性、编译宏与纯汇编切换证据动态证明布局，未证明即拒停。
      </li>
      <li>
        <strong>编译优化对抗（<code>-Os</code>/<code>-O2</code>/<code>-O3</code>）</strong>：函数内联、<TermTip tip="编译器将压栈保存 callee-saved 寄存器的序言推迟到分支之后，使快路径免于压栈。若停在序言执行前，不能套用压栈后的栈布局，需依赖逐 PC 的 DWARF CFI 或叶函数证明。">序言延后（Shrink-Wrapping）</TermTip>、<TermTip tip=".ARM.exidx 整个函数仅存一条序言后的回溯程序；-Os 常在 push 前重排无栈副作用指令，停在入口偏移 +2/+4 处若直接套用 EHABI 会多弹出未压入寄存器导致 SP 错位。GDR 静态验证入口到停机 PC 无栈修改后转交 CFI 或叶函数证明。">EHABI 序言前偏移误判</TermTip>、<code>--gc-sections</code> 节裁剪与 GCC 克隆后缀<WhyBtn title="GCC 克隆后缀示例与对栈回溯的影响"><p>在 <code>-Os</code>/<code>-O2</code>/<code>-O3</code> 下，GCC 跨过程优化会为同一 C 函数生成带后缀的特化副本。例如：</p><pre style="background:rgba(0,0,0,0.34);padding:7px 9px;border-radius:6px;margin:6px 0;font-size:11.5px;line-height:1.45;white-space:pre-wrap;color:#e2e8f0">static void worker(int mode, int unused_tag) {
    if (mode == 1) fast_path();
    else slow_path(); // 极少执行
}</pre><ul><li><code>worker.constprop.0</code>：调用处恒传 <code>mode=1</code>，常量传播特化</li><li><code>worker.isra.0</code>：删除未使用的 <code>unused_tag</code> 参数</li><li><code>worker.part.0</code> / <code>.cold</code>：将冷路径拆分为独立子函数</li></ul><p style="margin-top:6px">静态任务退出哨兵（如 <code>prvTaskExitError.isra.0</code>）与源码定位会因后缀失配；GDR 在符号层统一剥离后缀后再归一化匹配。</p></WhyBtn>。
      </li>
    </ul>
  </div>

  <!-- 右列：明确的停止点 -->
  <div class="wb-card-amber flex flex-col text-[0.84rem] leading-[1.54]">
    <div class="wb-card-title text-[0.96rem] mb-2.5">明确的停止点（不可达即停止）</div>
    <ul class="!my-0 pl-4 list-disc space-y-2 text-slate-700">
      <li>
        <strong>元数据缺失或损坏即停</strong>：表项缺口或解析报错（<code>no-unwind-info</code> / <code>cfi-*</code> / <code>ehabi-*</code>）立刻停机，绝不回退帧指针或暴力扫栈。
      </li>
      <li>
        <strong>栈界与运行态异常拒停</strong>：缺内核栈界（<code>stack-bounds-unavailable</code>）、栈越界/成环（<code>stack-overflow</code> / <code>loop</code>），或调度切换归属歧义（<code>scheduler-stage-ambiguous</code>）。
      </li>
      <li>
        <strong>异常现场与端口证据不足拒停</strong>：非精确故障（<code>fault-frame-imprecise</code>）、<code>NMI</code>/超限异常号（<code>exception-number-unverified</code>）、嵌套陷阱覆盖 <code>mepc</code>，或未验证端口/缺架构宏（<code>unverified-port</code>）等。
      </li>
      <li>
        <strong>ISA 无关的未覆盖功能边界</strong>：SMP 非当前核运行中任务（<code>smp-no-context</code>）、开启 <code>-flto</code>、裁剪符号或宏表的 <code>.elf</code> 等。
      </li>
    </ul>
  </div>
</div>

<!--
这一页体现开源工具的工程诚实度：
1. 左栏梳理主要实现难点：首先是完整停机位置覆盖与调度中间态的新旧任务归属，其次是跨 ISA 与 FPU/MPU 配置的异构保存上下文布局证明，最后是 -Os/-O2/-O3 下的编译优化对抗；
2. 右栏把明确拒停条件与未覆盖功能边界分为四类全部透明列出，说明在元数据损坏、栈界异常、异常现场/端口证据不足或超出支持边界时会安全停机并给出结构化 stop_reason，绝不盲猜伪造调用栈。
-->
