<script setup lang="ts">
import anchorsData from '../data/slide-anchors.json'

interface AnchorEntry {
  left: number
  top: number
  mode?: string
}

const baseUrl = import.meta.env.BASE_URL
const SLIDE_ID = 'tdd-ci-architecture'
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
</script>

<template>
  <div class="relative w-full h-full" :data-anchor-slide="SLIDE_ID">
    <img
      :src="`${baseUrl}images/slides/tdd-ci-architecture.png`"
      alt="TDD 主线分层门禁与专项旁路验证架构"
      class="wb-slide-img"
    />

    <!-- 定点 (?) 浮窗 1：纯逻辑变异测试与分级分支覆盖（Tier 1 / Tier 2） -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'mutation-tiers'"
      :style="anchorStyle('mutation-tiers', 65.2, 27.5)"
    >
      <WhyBtn title="分级分支覆盖与纯逻辑变异测试（Tier 1 / Tier 2）">
        <p>GDR 通过 <code>coverage_mutation_tiers.json</code> 对 <code>src/</code> 下每个生产模块独立设防，防止高覆盖率文件掩盖解析器死角：</p>
        <ul>
          <li><strong>Tier 1（纯 Python 逻辑层：解码器、回溯引擎、布局与格式化）</strong>：要求 <strong>100%</strong> 语句与纯分支覆盖、零 <code># pragma: no cover</code>，并强制 <code>mutmut</code> 变异杀伤率 <strong>≥ 95%</strong>。</li>
          <li><strong>Tier 2（GDB 胶水、命令与导航层）</strong>：要求 <strong>≥ 95%</strong> 语句与纯分支覆盖，每条 <code>pragma</code> 必须注明原因且受单文件上限约束。</li>
        </ul>
      </WhyBtn>
    </div>

    <!-- 定点 (?) 浮窗 2：为什么单独设置 snapshot 静态 ELF 负测 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'snapshot-negative'"
      :style="anchorStyle('snapshot-negative', 46.8, 74.5)"
    >
      <WhyBtn title="为什么单独设置 snapshot 静态 ELF 负测？">
        <p>正常的 QEMU 固件不能一条路径复现「调度器链表损坏、<code>ListIntegrityBytes</code> 校验失败、溢出定时器、堆空闲链表计数失配或空闲块误标已分配」等异常态。</p>
        <p><code>freertos-snapshot</code> 直接在 <code>.data</code> 段预置损坏结构，仅由 GDB <code>file</code> 静态加载（无需启动 QEMU），专门证伪 <code>frt check</code> 的异常检出能力。</p>
      </WhyBtn>
    </div>

    <!-- 定点 (?) 浮窗 3：为什么单独设置 bare-eh-frame 裸机测试项 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'bare-eh-frame'"
      :style="anchorStyle('bare-eh-frame', 74.2, 60.5)"
    >
      <WhyBtn title="为什么单独设置 bare-eh-frame 裸机测试项？">
        <p>常规编译器极少生成极端 DWARF CFI 编码。<code>bare-eh-frame</code> 用手写 RV64 汇编独立构造裸机镜像（剥离 <code>.debug_frame</code> 与 EHABI 并禁用帧指针回退），专门压测：</p>
        <ul>
          <li>扩展偏移、虚拟返回列 128 与全部 3 种 <code>DW_CFA_*expression</code> 表达式求值；</li>
          <li><code>.eh_frame_hdr</code> 二分索引损坏降级与 4 种重定位指针编码的 Fail-Closed 拒绝；</li>
          <li>未执行 <code>gdr init</code> 时的裸机 <code>gdr bt</code> 与 JSON API 契约。</li>
        </ul>
      </WhyBtn>
    </div>

    <!-- 右上角总览 (?)：本地与远程 CI 分工 -->
    <div class="absolute top-4 right-5 z-20">
      <WhyBtn title="本地快速验证与远程 CI 完整验证如何分工？">
        <p><strong>本地开发（秒级反馈）</strong>：<code>pre-commit</code> 跑静态与文档门禁；单测与 <code>capstone/pyelftools</code> 差分全量跑；耗时的 <code>mutmut</code> 仅跑单模块，<code>ci/fuzz</code> 仅跑 <code>Unicorn</code> 轻量 <code>smoke / init-slice / switch-step</code>，集成测试按需跑单 Lane。</p>
        <p><strong>远程 CI（完整兜底）</strong>：PR 修改运行时增量触发 <code>mutmut</code>、全矩阵分 Lane 集成、<code>compat-gdb</code> 与 <code>angr + AFL++ unicornafl</code> 完整差分模糊；周度全量变异扫查与月度上游最新 GDB 兜底长尾回归。</p>
      </WhyBtn>
    </div>
  </div>
</template>
