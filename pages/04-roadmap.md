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
layout: center
class: text-center
---

# 感谢聆听 · Q & A

<div class="text-lg mt-4 opacity-85">
  实验驱动架构，门控守护质量，人类守住抽象
</div>

<div class="mt-8 space-y-2 text-sm opacity-80">
  <div>项目仓库：<a href="https://github.com/flespark/gdr" target="_blank">https://github.com/flespark/gdr</a></div>
  <div>欢迎提交 Issue、PR 与新 RTOS 适配讨论</div>
</div>

<!--
谢谢大家！欢迎就 GDR 的调试架构、栈回溯细节，或者 Agent 协作与测试门控实践一起交流提问。
-->
