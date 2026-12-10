<script setup lang="ts">
import { ref, watch, nextTick, onMounted, onBeforeUnmount, computed } from 'vue'

export interface CliDemoImage {
  src: string
  alt?: string
  caption?: string
}

export interface CliDemoStep {
  id: number
  label: string
  badge: string
  caption: string
  initLine?: string
  entries: Array<{ cmd: string; output: string[]; image?: CliDemoImage }>
}

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    initLine?: string
    steps: CliDemoStep[]
    initialStep?: number
  }>(),
  {
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (SMP=off, heap=small_mem)',
    initialStep: 0,
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
}>()

const currentStep = ref(0)
const isPlaying = ref(true)
const isFullscreen = ref(false)
const termBodyRef = ref<HTMLDivElement | null>(null)
const userScrolledUp = ref(false)
const renderedLines = ref<
  Array<
    | { type: 'cmd' | 'out'; text: string }
    | { type: 'img'; src: string; alt?: string; caption?: string }
  >
>([])
const typingCmd = ref('')
let timerId: number | null = null

const activeStep = computed(() => props.steps[currentStep.value] ?? props.steps[0])
const bannerLine = computed(() => activeStep.value?.initLine ?? props.initLine)

function scrollToBottom(force = false) {
  if (!force && userScrolledUp.value) return
  nextTick(() => {
    const el = termBodyRef.value
    if (el) {
      el.scrollTop = el.scrollHeight
    }
  })
}

function onTerminalScroll() {
  const el = termBodyRef.value
  if (!el) return
  const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  userScrolledUp.value = distFromBottom > 24
}

function clearDemoTimer() {
  if (timerId !== null) {
    window.clearTimeout(timerId)
    timerId = null
  }
}

function runStepAnimation(stepIdx: number) {
  clearDemoTimer()
  const safeIdx = Math.max(0, Math.min(stepIdx, props.steps.length - 1))
  currentStep.value = safeIdx
  renderedLines.value = []
  typingCmd.value = ''
  userScrolledUp.value = false
  nextTick(() => {
    if (termBodyRef.value) termBodyRef.value.scrollTop = 0
  })

  const step = props.steps[safeIdx]
  if (!step) return

  let entryIdx = 0
  let charIdx = 0
  let outIdx = 0
  let imageShown = false
  let phase: 'typing' | 'output' | 'pause' = 'typing'

  const tick = () => {
    if (!props.modelValue || !isPlaying.value) return
    const entry = step.entries[entryIdx]
    if (!entry) return

    if (phase === 'typing') {
      if (charIdx < entry.cmd.length) {
        charIdx += 1
        typingCmd.value = entry.cmd.slice(0, charIdx)
        scrollToBottom()
        timerId = window.setTimeout(tick, 32)
      } else {
        renderedLines.value.push({ type: 'cmd', text: entry.cmd })
        typingCmd.value = ''
        scrollToBottom()
        phase = 'output'
        outIdx = 0
        imageShown = false
        timerId = window.setTimeout(tick, 170)
      }
    } else if (phase === 'output') {
      if (outIdx < entry.output.length) {
        renderedLines.value.push({ type: 'out', text: entry.output[outIdx] })
        outIdx += 1
        scrollToBottom()
        timerId = window.setTimeout(tick, 85)
      } else if (entry.image && !imageShown) {
        imageShown = true
        renderedLines.value.push({
          type: 'img',
          src: entry.image.src,
          alt: entry.image.alt,
          caption: entry.image.caption,
        })
        scrollToBottom()
        timerId = window.setTimeout(tick, 220)
      } else if (entryIdx + 1 < step.entries.length) {
        entryIdx += 1
        charIdx = 0
        phase = 'typing'
        timerId = window.setTimeout(tick, 420)
      } else {
        phase = 'pause'
        const pauseMs = step.entries.some((e) => e.image) ? 4200 : 2600
        timerId = window.setTimeout(() => {
          if (!props.modelValue || !isPlaying.value) return
          runStepAnimation((safeIdx + 1) % props.steps.length)
        }, pauseMs)
      }
    }
  }

  timerId = window.setTimeout(tick, 160)
}

function close() {
  clearDemoTimer()
  isFullscreen.value = false
  emit('update:modelValue', false)
}

function toggleFullscreen() {
  isFullscreen.value = !isFullscreen.value
  scrollToBottom()
}

function togglePlay() {
  isPlaying.value = !isPlaying.value
  if (isPlaying.value) {
    runStepAnimation(currentStep.value)
  } else {
    clearDemoTimer()
  }
}

function selectStep(idx: number) {
  isPlaying.value = true
  runStepAnimation(idx)
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.modelValue) {
    e.stopPropagation()
    if (isFullscreen.value) {
      isFullscreen.value = false
    } else {
      close()
    }
  }
}

watch(
  () => props.modelValue,
  (val) => {
    if (val) {
      isPlaying.value = true
      isFullscreen.value = false
      runStepAnimation(props.initialStep)
    } else {
      clearDemoTimer()
      isFullscreen.value = false
    }
  },
)

onMounted(() => {
  window.addEventListener('keydown', onKeydown, true)
})

onBeforeUnmount(() => {
  clearDemoTimer()
  window.removeEventListener('keydown', onKeydown, true)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="modelValue"
      class="gdr-demo-backdrop"
      :class="{ 'is-fullscreen': isFullscreen }"
      @mousedown.self.stop="close"
    >
      <div
        class="gdr-demo-modal"
        :class="{ 'is-fullscreen': isFullscreen }"
        @click.stop
      >
        <div class="gdr-demo-header">
          <div class="flex items-center gap-2">
            <span class="w-3 h-3 rounded-full bg-[#ff5f56] inline-block cursor-pointer" title="关闭" @click="close" />
            <span class="w-3 h-3 rounded-full bg-[#ffbd2e] inline-block" />
            <span class="w-3 h-3 rounded-full bg-[#27c93f] inline-block cursor-pointer" :title="isFullscreen ? '退出全屏' : '全屏'" @click="toggleFullscreen" />
            <span class="ml-2 text-xs font-mono text-slate-300">
              {{ title }}
            </span>
          </div>
          <div class="flex items-center gap-2">
            <button type="button" class="gdr-ctrl-btn" @click="togglePlay">
              {{ isPlaying ? '暂停' : '继续' }}
            </button>
            <button type="button" class="gdr-ctrl-btn" @click="selectStep(currentStep)">
              重播
            </button>
            <button
              type="button"
              class="gdr-ctrl-btn"
              :title="isFullscreen ? '退出全屏 (Esc)' : '全屏显示'"
              @click="toggleFullscreen"
            >
              {{ isFullscreen ? '还原' : '全屏' }}
            </button>
            <button type="button" class="gdr-close-btn" aria-label="关闭" @click="close">
              ✕
            </button>
          </div>
        </div>

        <div v-if="steps.length > 1" class="gdr-step-tabs">
          <button
            v-for="s in steps"
            :key="s.id"
            type="button"
            class="gdr-step-tab"
            :class="{ active: currentStep === s.id }"
            @click="selectStep(s.id)"
          >
            <span class="font-semibold">{{ s.label }}</span>
            <span class="text-[11px] opacity-80 ml-1">{{ s.badge }}</span>
          </button>
        </div>

        <div
          ref="termBodyRef"
          class="gdr-terminal-body"
          @scroll="onTerminalScroll"
        >
          <div v-if="bannerLine" class="text-slate-400 text-xs mb-2 font-mono">
            {{ bannerLine }}
          </div>
          <div
            v-for="(line, i) in renderedLines"
            :key="i"
            :class="line.type === 'img' ? 'gdr-inline-img-wrap' : 'whitespace-pre font-mono text-[13px] leading-[1.58]'"
          >
            <template v-if="line.type === 'cmd'">
              <span class="text-emerald-400 font-semibold">(gdb) </span>
              <span class="text-amber-200">{{ line.text }}</span>
            </template>
            <template v-else-if="line.type === 'img'">
              <img
                :src="line.src"
                :alt="line.alt || 'CLI inline image'"
                class="gdr-inline-img"
                @load="scrollToBottom()"
              />
              <div v-if="line.caption" class="gdr-inline-img-caption">
                {{ line.caption }}
              </div>
            </template>
            <template v-else>
              <span class="text-slate-100">{{ line.text }}</span>
            </template>
          </div>
          <div
            v-if="typingCmd"
            class="whitespace-pre font-mono text-[13px] leading-[1.58]"
          >
            <span class="text-emerald-400 font-semibold">(gdb) </span>
            <span class="text-amber-200">{{ typingCmd }}</span>
            <span class="gdr-cursor">▋</span>
          </div>
        </div>

        <div v-if="activeStep" class="gdr-demo-footer">
          <span class="inline-block px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-xs font-semibold mr-2 shrink-0">
            {{ activeStep.badge }}
          </span>
          <span class="text-slate-200 text-xs">
            {{ activeStep.caption }}
          </span>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.gdr-demo-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: rgba(15, 23, 42, 0.58);
  backdrop-filter: blur(2px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.gdr-demo-backdrop.is-fullscreen {
  padding: 0;
}

.gdr-demo-modal {
  width: min(820px, 92vw);
  display: flex;
  flex-direction: column;
  border-radius: 12px;
  overflow: hidden;
  border: 1.5px solid #334155;
  background: #0f172a;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
  transition: width 0.18s ease, height 0.18s ease, border-radius 0.18s ease;
}

.gdr-demo-modal.is-fullscreen {
  width: 100vw;
  height: 100vh;
  border-radius: 0;
  border: none;
}

.gdr-demo-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: #1e293b;
  border-bottom: 1px solid #334155;
  flex-shrink: 0;
}

.gdr-ctrl-btn {
  padding: 2px 10px;
  border-radius: 6px;
  border: 1px solid #475569;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 12px;
  cursor: pointer;
}

.gdr-ctrl-btn:hover {
  background: #334155;
}

.gdr-close-btn {
  width: 26px;
  height: 26px;
  border-radius: 999px;
  border: 1px solid #475569;
  background: transparent;
  color: #94a3b8;
  font-size: 13px;
  line-height: 1;
  cursor: pointer;
}

.gdr-close-btn:hover {
  background: #334155;
  color: #ffffff;
}

.gdr-step-tabs {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
  padding: 8px 12px;
  background: #162033;
  border-bottom: 1px solid #334155;
  flex-shrink: 0;
}

.gdr-step-tab {
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid #334155;
  background: #0f172a;
  color: #94a3b8;
  font-size: 12px;
  cursor: pointer;
  text-align: left;
  transition: all 0.15s ease;
}

.gdr-step-tab.active {
  border-color: #10b981;
  background: rgba(16, 185, 129, 0.14);
  color: #ecfdf5;
}

.gdr-terminal-body {
  height: 300px;
  padding: 16px 18px;
  background: #0b1120;
  overflow-y: auto;
  overflow-x: auto;
  scroll-behavior: auto;
}

.gdr-demo-modal.is-fullscreen .gdr-terminal-body {
  height: auto;
  flex: 1 1 auto;
  min-height: 0;
}

.gdr-inline-img-wrap {
  margin: 10px 0 4px;
  display: inline-flex;
  flex-direction: column;
  gap: 5px;
}

.gdr-inline-img {
  display: block;
  max-width: min(640px, 100%);
  height: auto;
  border-radius: 6px;
  border: 1px solid #334155;
  background: #ffffff;
  padding: 6px;
  image-rendering: pixelated;
}

.gdr-inline-img-caption {
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", sans-serif;
  font-size: 11px;
  color: #94a3b8;
}

.gdr-cursor {
  color: #34d399;
  animation: gdr-blink 0.9s steps(1) infinite;
}

@keyframes gdr-blink {
  50% {
    opacity: 0;
  }
}

.gdr-demo-footer {
  padding: 10px 16px;
  background: #1e293b;
  border-top: 1px solid #334155;
  display: flex;
  align-items: center;
}
</style>
