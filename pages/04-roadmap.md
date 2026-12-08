---
layout: section
---

# 三、待推进工作项与路线图

把软经验沉淀为硬门控，把框架推向更真实的固件世界

<!--
最后用几分钟分享 GDR 接下来最想解决的四个工程问题，也欢迎 OSDT 社区的朋友一起来共建。
-->

---
layout: default
---

# 下一步工程演进（1/2）：硬门控下沉与测试框架重构

### 1. 审计规则从“软 Skill”迁移到“确定性命令门控”
- **现状痛点**：过多 Skill 审计导致 Token 消耗高、执行变慢，且不同模型对 `AGENTS.md` 的遵循度不稳定
- **演进方向**：将可静态/动态分析的规则下沉为确定性 Python/AST 检查命令，进入本地与 CI 硬门控

### 2. 测试框架统一化与边界清理
- **统一入口**：将 `unwind-fuzz` 与 `mutmut` 变异测试统一收编到 `ci/testing/cli.py`
- **正交配置**：在 QEMU 集成测试中把 GCC 优化级别独立为配置变量
- **划清边界**：将 `ci/` 中耦合 GDR 运行时的用例与清单迁回 `tests/`，明确 `tests/`（用例）与 `ci/`（框架）职责
- **本地与云端对齐**：CNB CI 直接复用 Python 测试框架，补齐本地 Podman 全量覆盖作为离线兜底

<!--
这两项都是为了进一步改善“Agent 执行舒适区”：把靠模型自觉遵守的软规则变成确定性脚本报错，同时让本地和云端 CI 完全同构。
-->

---
layout: default
---

# 下一步工程演进（2/2）：更真实的仿真与更广的 RTOS 生态

### 3. 面向真实复杂固件的逐指令系统测试
- 探索引入 **QMP（QEMU Machine Protocol）** 作为高精度状态数据桥梁，弥补纯 GDB 视角盲区
- 评估引入 **Renode** 仿真平台，覆盖更贴近量产的 MCU 外设与复杂固件场景

### 4. Zephyr RTOS 支持
- 仓库已启动 `openspec/changes/add-zephyr/` 提案设计
- 目标：以第三个主流 RTOS 检验 `RtosAdapter` 协议与核心回溯引擎的抽象成色

<!--
目前 Zephyr 的 OpenSpec 提案已经在仓库里就位，后续也会结合 Renode 与 QMP 把测试从精简固件推向更接近真实量产的复杂固件。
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
