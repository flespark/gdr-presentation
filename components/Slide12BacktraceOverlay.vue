<script setup lang="ts">
import anchorsData from '../data/slide-anchors.json'

interface AnchorEntry {
  left: number
  top: number
  mode?: string
  ocr_box_px?: [number, number, number, number]
}

const baseUrl = import.meta.env.BASE_URL
const SLIDE_ID = 'backtrace-fail-closed'
const slideAnchors = (anchorsData as Record<string, Record<string, AnchorEntry>>)[SLIDE_ID] ?? {}

function anchorStyle(id: string, fallbackLeft: number, fallbackTop: number) {
  const entry = slideAnchors[id]
  const left = entry?.left ?? fallbackLeft
  const top = entry?.top ?? fallbackTop
  return {
    left: `${left}%`,
    top: `${top}%`,
    transform: 'translate(-50%, -50%)',
  }
}

function tokenBoxStyle(id: string, padX = 8, padY = 10) {
  const box = slideAnchors[id]?.ocr_box_px
  if (!box) {
    return { left: '69.1%', top: '78.5%', width: '7.7%', height: '4.9%' }
  }
  const [x1, y1, x2, y2] = box
  const lx = Math.max(0, x1 - padX)
  const ty = Math.max(0, y1 - padY)
  const rx = Math.min(1920, x2 + padX)
  const by = Math.min(1080, y2 + padY)
  return {
    left: `${(lx / 1920) * 100}%`,
    top: `${(ty / 1080) * 100}%`,
    width: `${((rx - lx) / 1920) * 100}%`,
    height: `${((by - ty) / 1080) * 100}%`,
  }
}
</script>

<template>
  <div class="relative w-full h-full" :data-anchor-slide="SLIDE_ID">
    <img
      :src="`${baseUrl}images/slides/backtrace-fail-closed.png`"
      alt="栈回溯决策：不可达即停止，绝不暴力扫栈"
      class="wb-slide-img"
    />

    <!-- Step 1: 栈界与轮廓 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'step1-bounds'"
      :style="anchorStyle('step1-bounds', 18.91, 36.02)"
    >
      <WhyBtn title="1. 栈界与轮廓：初始上下文校验与栈段门控">
        <p><strong>具体职责</strong>：提取当前停机核或目标任务的初始上下文（PC / SP / 寄存器），核验 ELF 可执行段与内核记录的向下生长栈界（缺栈界直接报 <code>stack-bounds-unavailable</code>）；若停在异常或调度入口，先完成跨栈与归属阶段校验再进入逐帧循环。</p>
        <p><strong>落地决策</strong>：上下文轮廓选型仅依赖 ELF CPU/ABI 属性、<code>-g3</code> 宏与纯汇编/裸函数切换入口（优先按唯一非零函数符号尺寸定界），绝不反汇编易被 <code>-Og/-Os</code> 重排的 C 初始化函数；每步强制检查可执行 PC、单调 SP 递增与 <code>(segment, pc, sp)</code> 防环。</p>
      </WhyBtn>
    </div>

    <!-- Step 2: ARM EHABI -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'step2-ehabi'"
      :style="anchorStyle('step2-ehabi', 37.55, 36.02)"
    >
      <WhyBtn title="2. ARM EHABI（.ARM.exidx / .ARM.extab）">
        <p><strong>具体职责</strong>：Arm 目标最优先查 <code>.ARM.exidx</code> / <code>.ARM.extab</code>，按指令码解码整型与架构 VFP 弹栈（<code>0xB3 / 0xB8..0xBF / 0xC8..0xC9 / 0xD0..0xD7</code>）恢复调用者帧，遇越界或截断程序即停机。</p>
        <p><strong>落地决策</strong>：条目必须与有尺寸函数符号配对，绝不跨未覆盖空洞继承；针对 <code>-Os</code> 将栈中性指令调度到函数序言 <code>push</code> 之前的停机点，识别有界直线前缀后转交逐 PC 的 DWARF CFI 或叶函数返回证明（否则报 <code>ehabi-prologue-unexecuted</code>），避免误移 SP。</p>
      </WhyBtn>
    </div>

    <!-- Step 3: DWARF CFI -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'step3-cfi'"
      :style="anchorStyle('step3-cfi', 56.25, 36.02)"
    >
      <WhyBtn title="3. DWARF CFI（.debug_frame / .eh_frame）">
        <p><strong>具体职责</strong>：解析 CIE v1/v3/v4 回溯表，按需二分检索 <code>.eh_frame_hdr</code>（索引损坏时降级线性扫描），支持有界整型 <code>DW_CFA_*expression</code> 求值并兼容 GCC 克隆后缀（<code>.constprop.* / .isra.* / .part.*</code>）。</p>
        <p><strong>落地决策</strong>：拒绝寄存器位置表达式与非核心 CFA / 返回列；忽略架构浮点被调用者保存规则以专注整型帧恢复；RISC-V 采集全部 31 个通用寄存器以支持 <code>-msave-restore</code>（<code>t0</code> 返回列）；当逐 PC CFI 与函数级 EHABI 冲突时以更精确的 CFI 为准。</p>
      </WhyBtn>
    </div>

    <!-- Step 4: 叶函数返回证明 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'step4-leaf'"
      :style="anchorStyle('step4-leaf', 74.90, 36.02)"
    >
      <WhyBtn title="4. 叶函数返回证明（指令级直线返回校验）">
        <p><strong>具体职责</strong>：仅在回溯表结构完好但存在干净覆盖空洞（或函数序言前停机转交）时介入，证明当前有尺寸函数内存在有界、无分支、不修改栈指针的直线返回路径，直接用返回寄存器还原调用者。</p>
        <p><strong>落地决策</strong>：同时清空可能被改写的调用者保存寄存器，防止陈旧值污染上层帧；只要前序 EHABI / CFI 元数据本身解析或求值报错，严禁降级到叶函数证明或帧指针回退（Armv7-A 无条件禁用帧指针回退）。</p>
      </WhyBtn>
    </div>

    <!-- Step 5: Epilogue 推演 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'step5-epilogue'"
      :style="anchorStyle('step5-epilogue', 93.59, 36.02)"
    >
      <WhyBtn title="5. Epilogue 推演（Arm 退栈尾部前向证明）">
        <p><strong>具体职责</strong>：仅在 Arm 精确停机 PC 落入 <code>.ARM.exidx</code> 覆盖函数的退栈尾声时运行：默认非异步 <code>.debug_frame</code> 与函数级 EHABI 在退栈中途已失真，GDR 用内置轻解码器做有界前向推演与受检读栈，精准还原调用者（<code>method="epilogue"</code>）。</p>
        <p><strong>落地决策</strong>：遇条件执行块（IT）、条件指令、分支、调用、未弹栈间接返回或未知指令立即不可达即停止，绝不捏造上层帧；RISC-V 天然具备逐 PC 的 DWARF CFI，永不触发此步。</p>
      </WhyBtn>
    </div>

    <!-- 底部左卡: 不依赖 GDB 已有栈回溯 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'no-gdb-unwind'"
      :style="anchorStyle('no-gdb-unwind', 32.80, 77.04)"
    >
      <WhyBtn title="为什么不依赖 GDB 已有栈回溯能力？">
        <ul>
          <li><strong>GDB 栈帧 API 仅面向当前实时线程</strong>：官方 Python API（<code>gdb.newest_frame()</code> / <code>selected_frame()</code> → <code>Frame.older()</code>）没有「传入任意寄存器快照（TCB 保存栈）发起无侵入回溯」的入口；若改写目标寄存器伪造上下文，直接违背 GDR 严格只读原则。</li>
          <li><strong>Unwinder 扩展受限且策略难控</strong>：<code>gdb.unwinder.Unwinder</code> 只是 GDB 遍历当前线程栈时的 <code>PendingFrame</code> 回调，无法主动驱动挂起任务或统一管控中断/调度切换窗；且不同 GDB 版本（12–16+）在缺表时可能触发启发式前序分析，违背「不可达即停止」。</li>
          <li><strong>内置轻解码器 + 离线可测</strong>：纯 Python 自研引擎（零外部依赖）既确保跨平台/跨 GDB 版本确定性一致，又能脱离 GDB 在 Host 侧直接执行 100% 分支覆盖、<code>mutmut</code> 变异与 <code>Unicorn/AFL++</code> 差分模糊验证。</li>
        </ul>
      </WhyBtn>
    </div>

    <!-- 底部中卡: 三层解耦与跨栈门控 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'design-layers'"
      :style="anchorStyle('design-layers', 63.12, 77.04)"
    >
      <WhyBtn title="三层解耦与跨栈门控设计要点">
        <ul>
          <li><strong>三层职责解耦抗编译优化</strong>：① <em>上下文轮廓选型层</em>锚定纯汇编入口与 ELF 属性；② <em>调度切换判定层</em>将纯汇编切换入口与编译生成的 C 调度器分离（如 <code>vTaskSwitchContext</code> 静态三路切分 + 运行态 MSP/CSR 归属兜底）；③ <em>纯元数据逐帧回溯层</em>专注表驱动恢复，彻底摆脱对 <code>-O0</code> 代码生成的脆弱依赖。</li>
          <li><strong>跨栈异常与调度窗门控</strong>：ARM M-profile 校验中断栈界、向量表容量与精确 <code>CFSR/HFSR</code>（拒绝不精确 Fault 与 <code>NMI/DebugMonitor</code>）；RISC-V 校验 <code>mtvec</code> 入口与保存态 <code>mstatus</code>，均受独立异常深度与字节预算约束。</li>
          <li><strong>双模式同源复用</strong>：同一核心引擎既服务 RTOS 任务回溯，也支持 <code>gdr init</code> 前的裸机 <code>gdr bt</code>。</li>
        </ul>
      </WhyBtn>
    </div>

    <!-- 底部右卡: 编译要求 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'build-reqs'"
      :style="anchorStyle('build-reqs', 94.06, 69.35)"
    >
      <WhyBtn title="为什么必须带 -g3 -gdwarf-4 -funwind-tables 且不支持 -flto？">
        <ul>
          <li><strong>必须 <code>-g3 -gdwarf-4 -funwind-tables</code></strong>：<code>-g</code> 输出 <code>.debug_frame</code> 与内核结构体类型；<code>-g3 -gdwarf-4</code> 将 CIE 版本锁定在支持的 <code>1/3/4</code> 内并生成 <code>.debug_macro</code>（<code>gdr init/probe</code>、Armv8-M FPU/TrustZone/MPU 与 RISC-V 对齐宏探测必需，不扫描旧 <code>.debug_macinfo</code>）；<code>-funwind-tables</code> 确保每个 C 函数输出确定性回溯表（开启 <code>--gc-sections</code> 时需 <code>KEEP</code> 回溯表段）。</li>
          <li><strong>为什么不支持 <code>-flto</code></strong>：LTO 会跨编译单元内联关键端口/堆函数、改写静态符号名、丢弃 <code>.debug_macro</code> 并抹平 DWARF <code>typedef</code> 别名（详见右侧 <code>-flto</code> 示例浮窗）。</li>
        </ul>
      </WhyBtn>
    </div>

    <!-- 底部右卡行内: 不支持 -flto 直接 hover 热区（带示例代码解释） -->
    <div
      class="absolute z-20"
      :data-anchor-id="'flto-detail'"
      :style="tokenBoxStyle('flto-detail', 8, 10)"
    >
      <TermTip
        tone="amber"
        :max-width="510"
        class="flto-hover-hotspot"
        style="display:block;width:100%;height:100%;padding:0;text-decoration:none;"
      >
        <span class="sr-only">不支持 -flto</span>
        <template #tip>
          <p>开启 <code>-flto</code>（链接时优化）后，编译器会跨 <code>.c</code> 单元内联函数、改写静态符号名并裁剪调试节区，破坏 GDR 的非侵入式证据链：</p>
          <pre style="background:rgba(0,0,0,0.34);padding:7px 9px;border-radius:6px;margin:6px 0;font-size:11.5px;line-height:1.45;white-space:pre-wrap;color:#e2e8f0">/* 源码（heap_5.c / tasks.c）*/
void vPortDefineHeapRegions(const HeapRegion_t *pxRegions);
static List_t pxReadyTasksLists[configMAX_PRIORITIES];

/* -fno-lto 编译后的 ELF 符号与节区 */
T vPortDefineHeapRegions        // 符号存在 → 准确识别 heap_5
b pxReadyTasksLists             // 原始静态符号名可查
.debug_macro                    // 保留编译宏（FPU/MPU/TrustZone）

/* -flto 编译后的 ELF 符号与节区 */
(vPortDefineHeapRegions 内联进 main → 符号消失，误判为 heap_4)
b pxReadyTasksLists.lto_priv.0  // 静态符号被改名，按原名查找失败
(无 .debug_macro；typedef 别名被抹平)</pre>
          <p>为坚持<strong>停机只读与不可达即停止</strong>，调试固件需使用 <code>-fno-lto</code> 构建。</p>
        </template>
      </TermTip>
    </div>
  </div>
</template>

<style scoped>
.flto-hover-hotspot {
  border-bottom: 2px dotted #d97706;
  border-radius: 4px;
}
</style>
