---
layout: section
---

# 三、待推进工作项与路线图

把软经验沉淀为硬门控，把框架推向更真实的固件世界

<!--
最后用几分钟分享 GDR 接下来最想推进的六个工程方向，也欢迎 OSDT 社区的朋友一起来共建。
-->

---
layout: default
---

# 下一步工程演进（1/2）：P0 测试底座统一与硬门控下沉

### 1. 测试框架统一化与边界清理 <span class="inline-block ml-1.5 px-1.5 py-0.5 text-[0.72rem] font-semibold rounded bg-emerald-100 text-emerald-800 align-middle">P0</span>
- **统一入口**：将 `unwind-fuzz` 与 `mutmut` 变异测试统一收编到 `ci/testing/cli.py`
- **正交配置**：在 QEMU 集成测试中把 GCC 优化级别与工具链独立为配置变量，为后续新 RTOS / 厂商象限铺路
- **划清边界**：将 `ci/` 中耦合 GDR 运行时的用例与清单迁回 `tests/`，明确 `tests/`（用例）与 `ci/`（框架）职责
- **本地与云端对齐**：CNB CI 直接复用 Python 测试框架，补齐本地 Podman 全量覆盖作为离线兜底

### 2. 审计规则从“软 Skill”迁移到“确定性命令门控” <span class="inline-block ml-1.5 px-1.5 py-0.5 text-[0.72rem] font-semibold rounded bg-emerald-100 text-emerald-800 align-middle">P0</span>
- **现状痛点**：过多 Skill 审计导致 Token 消耗高、执行变慢，且不同模型对 `AGENTS.md` 的遵循度不稳定
- **演进方向**：将可静态/动态分析的规则下沉为确定性 Python/AST 检查命令，进入本地与 CI 硬门控

<!--
这两项排在 P0，因为它们是后面所有扩展的杠杆与底座：先把测试框架的边界与正交配置统一，再把靠模型自觉遵守的软规则下沉为确定性脚本报错，既提升 Agent 日常迭代效率，也避免后续接入新 RTOS 和厂商象限时把 CI 债务放大。
-->

---
layout: default
---

# 下一步工程演进（2/2）：P1 能力释放与 P2 硬件/仿真深化

<div class="grid grid-cols-2 gap-x-8 gap-y-4 mt-3 text-[0.9rem] leading-[1.55] [&_h3]:!mt-0 [&_h3]:!mb-1.5 [&_ul]:!my-0 [&_li]:!mb-1">

<div>

### 3. 按场景区分的调试工作流 Agent Skill <span class="inline-block ml-1 px-1.5 py-0.5 text-[0.7rem] font-semibold rounded bg-sky-100 text-sky-800 align-middle">P1</span>
- 按典型故障场景（异常回溯、死锁与 IPC 阻塞、堆碎片/泄漏、栈溢出等）拆分调试工作流 Skill
- 结合 GDR 命令与 JSON 输出构建场景化诊断闭环，快速释放现有能力并反哺接口完善

</div>

<div>

### 4. Zephyr RTOS 支持 <span class="inline-block ml-1 px-1.5 py-0.5 text-[0.7rem] font-semibold rounded bg-sky-100 text-sky-800 align-middle">P1</span>
- 仓库已启动 `openspec/changes/add-zephyr/` 提案设计
- 目标：以第三个主流 RTOS 检验 `RtosAdapter` 协议与核心回溯引擎的抽象成色

</div>

<div>

### 5. 面向真实复杂固件的逐指令系统测试 <span class="inline-block ml-1 px-1.5 py-0.5 text-[0.7rem] font-semibold rounded bg-amber-100 text-amber-800 align-middle">P2</span>
- 探索引入 **QMP（QEMU Machine Protocol）** 作为高精度状态数据桥梁，弥补纯 GDB 视角盲区
- 评估引入 **Renode** 仿真平台，覆盖更贴近量产的 MCU 外设与复杂固件场景

</div>

<div>

### 6. RISC-V 厂商中断扩展与测试象限接入 <span class="inline-block ml-1 px-1.5 py-0.5 text-[0.7rem] font-semibold rounded bg-amber-100 text-amber-800 align-middle">P2</span>
- 适配厂商私有 RISC-V 中断扩展（如 CLIC / ECLIC / PFIC 等非标准向量中断与异常现场布局）
- 接入对应集成测试象限，按需配置厂商发布的定制 GCC / GDB 工具链版本完成闭环验证

</div>

</div>

<!--
P1 阶段优先放大对外价值与抽象验证：先通过分场景的调试工作流 Agent Skill 把 GDR 现有的命令与 JSON 能力转化为开箱即用的排障闭环，同时落地仓库中已立项的 Zephyr 适配，用第三个主流 RTOS 检验底座抽象。
P2 阶段再向复杂硬件生态深化：结合 QMP 与 Renode 覆盖更贴近量产外设的逐指令仿真测试，并基于统一好的测试象限，逐步补齐 RISC-V 厂商私有中断扩展与定制 GCC/GDB 工具链的闭环回归。
-->

---
layout: default
---

<div class="h-full grid grid-cols-[1fr_1.15fr] gap-8 items-center">

<div class="flex flex-col justify-center pr-4 border-r border-slate-200/80">
  <div class="flex items-center gap-3 mb-4">
    <img src="/images/gdr-icon.png" alt="GDR" class="w-11 h-11 rounded-lg shadow-sm" />
    <span class="text-xs font-semibold tracking-wider uppercase text-sky-700 bg-sky-50 border border-sky-200/70 px-2.5 py-1 rounded-full">OSDT 2026</span>
  </div>
  <h1 class="!text-[2.15rem] !leading-[1.2] !mb-3">感谢聆听 · Q &amp; A</h1>
  <div class="text-[1.05rem] text-slate-700 leading-[1.6] mt-1">
    实验驱动架构，门控守护质量，人类守住抽象
  </div>
  <div class="mt-7 space-y-2 text-[0.9rem] text-slate-600">
    <div>项目仓库：<a href="https://cnb.cool/flespark-2026/gdr" target="_blank" class="font-mono text-sky-700 hover:underline">https://cnb.cool/flespark-2026/gdr</a></div>
    <div>欢迎提交 Issue、PR 与新 RTOS 适配讨论</div>
  </div>
</div>

<div class="flex flex-col justify-between gap-4">
  <div class="wb-card-blue !p-5 text-[0.86rem] leading-[1.6]">
    <div class="wb-card-title !text-[1.02rem] !mb-3">致谢 · 参考与受益的开源项目</div>
    <div class="space-y-2 text-slate-700">
      <div><strong>架构与调试</strong>：星绽 OS（Asterinas）、GEF、pwndbg、RTOS-Views</div>
      <div><strong>仿真与模糊</strong>：Unicorn、angr、AFL++ unicornafl、BaseSAFE、Fuzzware、pytest-embedded</div>
      <div><strong>对拍与门禁</strong>：pyelftools、Capstone、mutmut、QEMU</div>
      <div><strong>文档与治理</strong>：DeepSeek Harness、OpenSpec、Vale</div>
      <div><strong>底层与 RTOS</strong>：GNU GDB、RT-Thread、FreeRTOS</div>
    </div>
  </div>

  <div class="wb-card-amber !px-5 !py-3.5 flex items-center justify-between">
    <div class="text-[0.92rem] font-semibold text-slate-800">CI 赞助</div>
    <a href="https://cnb.cool" target="_blank" class="flex items-center gap-2.5 no-underline hover:opacity-85 transition-opacity">
      <img src="/images/cnb-logo.svg" alt="CNB" class="w-8 h-8 object-contain" />
      <span class="text-[1rem] font-bold tracking-tight text-slate-900">CNB</span>
      <span class="text-[0.82rem] font-mono text-slate-500">cnb.cool</span>
    </a>
  </div>
</div>

</div>

<!--
谢谢大家！欢迎就 GDR 的调试架构、栈回溯细节，或者 Agent 协作与测试门控实践一起交流提问。
最后也特别感谢开源社区——正是站在星绽 OS、GEF、pwndbg、Unicorn、BaseSAFE、Fuzzware、DeepSeek Harness 等一众优秀开源项目的肩膀上，GDR 才能在有限人力下快速收敛成形；同时也感谢 CNB 为 GDR 的多矩阵 CI 提供算力赞助。
-->
