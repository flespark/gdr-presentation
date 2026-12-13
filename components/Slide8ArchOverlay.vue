<script setup lang="ts">
import anchorsData from '../data/slide-anchors.json'

interface AnchorEntry {
  left: number
  top: number
  mode?: string
}

const baseUrl = import.meta.env.BASE_URL
const SLIDE_ID = 'arch-multi-rtos'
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
      :src="`${baseUrl}images/slides/arch-multi-rtos.png`"
      alt="多 RTOS 兼容分层架构"
      class="wb-slide-img"
    />

    <!-- 定点 (?) 浮窗 1：src/core/ 框格右上角 — 3 项关键解耦与复用设计 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'core-decoupling'"
      :style="anchorStyle('core-decoupling', 60.57, 44.91)"
    >
      <WhyBtn title="多 RTOS 分层架构中的 3 项关键解耦与复用设计">
        <ol>
          <li><strong>协议隔离 + 单测校验</strong>：<code>src/core/</code> 全部通过 <code>RtosAdapter</code> 调度，不包含任何 RTOS 名称，由 <code>test_boundary.py</code> 静态门禁防止耦合回流。</li>
          <li><strong>纯 Python 计算层剥离 GDB</strong>：表格排版、堆位图、轻解码器与栈回溯状态机不依赖 <code>import gdb</code>，可在 Host 侧直接跑全量单测与变异测试。</li>
          <li><strong>单一采集器同源输出</strong>：适配器在 <code>views.py</code> 声明一次列契约，同一采集结果同时驱动终端表格与版本化 JSON API（VS Code 面板），CLI 与 GUI 永不漂移。</li>
        </ol>
      </WhyBtn>
    </div>

    <!-- 定点 (?) 浮窗 2：实现 RtosAdapter 右侧 — 无基类契约与独有对象动态扩展 -->
    <div
      class="absolute z-20 gdr-anchor-pin"
      :data-anchor-id="'rtos-adapter'"
      :style="anchorStyle('rtos-adapter', 60.73, 60.93)"
    >
      <WhyBtn title="RtosAdapter 扩展设计：无基类契约与独有对象动态接入">
        <p><code>src/core/</code> 没有定义通用内核对象基类（无 <code>BaseTask</code> / <code>BaseQueue</code>），防止某一 RTOS 的对象模型泄漏进核心层；而是提供「ABI 布局描述（<code>StructLayout</code> / <code>SupportsStructs</code>）」与「展示契约（<code>ObjectTable</code> / <code>ObjectDetail</code> / <code>RtosAdapter</code>）」两层纯协议基座。</p>
        <ul>
          <li><strong>适配器按需扩展基座</strong>：RT-Thread 复用 <code>KernelLayout</code> 并在内部自定义 <code>KernelObject</code> 私有继承树；FreeRTOS 独立定义 <code>FreeRtosLayout</code>，仅暴露 <code>structs</code> 满足 <code>SupportsStructs</code> 协议，即可直接复用 <code>core/</code> 的 pretty-printer 与字段读取原语。</li>
          <li><strong>独有对象零改动核心层</strong>：<code>RtosAdapter</code> 与 <code>core/api.py</code> 全部按字符串 <code>kind: str</code> 动态分发（无写死枚举）；新增 RTOS 独有对象（如 <code>mailbox</code>、<code>mempool</code>、<code>streambuffer</code>、<code>eventgroup</code>）无需修改 <code>src/core/</code>，只需在适配器内补齐布局声明、发现解析与列视图。</li>
          <li><strong>接入 5 个分发口贯通全链路</strong>：在适配器挂载 <code>object_counts</code>、<code>object_table(kind)</code>、<code>object_detail(kind, target)</code>、<code>find_object</code> 与 <code>capabilities()</code>（声明 <code>KindCapability</code>），CLI、JSON API 与 VS Code 面板即可自动识别并动态渲染。</li>
        </ul>
      </WhyBtn>
    </div>
  </div>
</template>
