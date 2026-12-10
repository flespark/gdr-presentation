<script setup lang="ts">
import { ref, nextTick, onMounted, onBeforeUnmount } from 'vue'

defineProps<{
  title?: string
  body?: string
}>()

const btnRef = ref<HTMLButtonElement | null>(null)
const modalRef = ref<HTMLDivElement | null>(null)
const open = ref(false)
const dragging = ref(false)
const pos = ref({ left: 0, top: 0 })

let dragOffsetX = 0
let dragOffsetY = 0

function clamp(val: number, min: number, max: number) {
  return Math.max(min, Math.min(val, max))
}

function positionModal() {
  const btn = btnRef.value
  const modal = modalRef.value
  if (!btn || !modal) return

  const btnRect = btn.getBoundingClientRect()
  const modalRect = modal.getBoundingClientRect()
  const margin = 12

  const defaultLeft = btnRect.right + 8
  const defaultTop = btnRect.bottom + 8
  const overflowsRight = defaultLeft + modalRect.width > window.innerWidth - margin
  const overflowsBottom = defaultTop + modalRect.height > window.innerHeight - margin

  let left = defaultLeft
  let top = defaultTop

  if (overflowsRight || overflowsBottom) {
    const slideEl =
      document.querySelector('#slide-content') ||
      document.querySelector('.slidev-page')
    if (slideEl) {
      const sRect = slideEl.getBoundingClientRect()
      left = sRect.left + (sRect.width - modalRect.width) / 2
      top = sRect.bottom - modalRect.height - 16
    } else {
      left = (window.innerWidth - modalRect.width) / 2
      top = window.innerHeight - modalRect.height - 20
    }
  }

  pos.value = {
    left: clamp(left, margin, Math.max(margin, window.innerWidth - modalRect.width - margin)),
    top: clamp(top, margin, Math.max(margin, window.innerHeight - modalRect.height - margin)),
  }
}

async function openModal() {
  open.value = true
  await nextTick()
  positionModal()
}

function close() {
  open.value = false
  dragging.value = false
}

function onModalMousedown(e: MouseEvent) {
  if (e.button !== 0) return
  const target = e.target as HTMLElement | null
  if (target?.closest('.gdr-why-close')) return

  dragging.value = true
  dragOffsetX = e.clientX - pos.value.left
  dragOffsetY = e.clientY - pos.value.top
  e.preventDefault()
}

function onMousemove(e: MouseEvent) {
  if (!dragging.value || !modalRef.value) return
  const modalRect = modalRef.value.getBoundingClientRect()
  const margin = 8
  pos.value = {
    left: clamp(
      e.clientX - dragOffsetX,
      margin,
      Math.max(margin, window.innerWidth - modalRect.width - margin),
    ),
    top: clamp(
      e.clientY - dragOffsetY,
      margin,
      Math.max(margin, window.innerHeight - modalRect.height - margin),
    ),
  }
}

function onMouseup() {
  if (dragging.value) {
    dragging.value = false
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && open.value) {
    e.stopPropagation()
    close()
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown, true)
  window.addEventListener('mousemove', onMousemove)
  window.addEventListener('mouseup', onMouseup)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown, true)
  window.removeEventListener('mousemove', onMousemove)
  window.removeEventListener('mouseup', onMouseup)
})
</script>

<template>
  <button
    ref="btnRef"
    type="button"
    class="gdr-why-btn"
    :title="title ? `点击查看解释：${title}` : '点击查看解释'"
    @click.stop="open ? close() : openModal()"
  >
    ?
  </button>

  <Teleport to="body">
    <div
      v-if="open"
      class="gdr-why-backdrop"
      @mousedown.self.stop="close"
    >
      <div
        ref="modalRef"
        class="gdr-why-modal"
        :class="{ 'is-dragging': dragging }"
        :style="{ left: `${pos.left}px`, top: `${pos.top}px` }"
        @mousedown="onModalMousedown"
        @click.stop
      >
        <button
          type="button"
          class="gdr-why-close"
          aria-label="关闭"
          @click.stop="close"
        >
          ✕
        </button>
        <div class="gdr-why-content">
          <slot>{{ body }}</slot>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.gdr-why-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 17px;
  height: 17px;
  margin-left: 4px;
  vertical-align: 1px;
  border-radius: 999px;
  border: 1.4px solid #d97706;
  background: #fffbeb;
  color: #b45309;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  padding: 0;
  transition: all 0.15s ease;
}

.gdr-why-btn:hover {
  background: #d97706;
  color: #ffffff;
  transform: scale(1.1);
}

.gdr-why-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: transparent;
}

.gdr-why-modal {
  position: fixed;
  width: min(500px, 84vw);
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.74);
  border: 1.5px solid rgba(245, 158, 11, 0.85);
  box-shadow: 0 10px 28px rgba(15, 23, 42, 0.22);
  padding: 13px 16px;
  color: #ffffff;
  text-shadow: 0 1px 2px rgba(15, 23, 42, 0.45);
  cursor: grab;
  user-select: none;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

.gdr-why-modal.is-dragging {
  cursor: grabbing;
}

.gdr-why-close {
  position: absolute;
  top: 7px;
  right: 7px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  border-radius: 999px;
  border: 1.4px solid rgba(245, 158, 11, 0.85);
  background: rgba(15, 23, 42, 0.82);
  color: #fde68a;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}

.gdr-why-modal:hover .gdr-why-close,
.gdr-why-close:focus-visible {
  opacity: 1;
}

.gdr-why-close:hover {
  background: #f59e0b;
  color: #0f172a;
}

.gdr-why-content {
  font-size: 13px;
  line-height: 1.62;
  color: #f8fafc;
}

.gdr-why-content :deep(strong) {
  color: #fde68a;
  font-weight: 700;
}

.gdr-why-content :deep(p) {
  margin: 0 0 8px;
}

.gdr-why-content :deep(p:last-child) {
  margin-bottom: 0;
}

.gdr-why-content :deep(ol),
.gdr-why-content :deep(ul) {
  margin: 6px 0 0;
  padding-left: 18px;
}

.gdr-why-content :deep(li) {
  margin-bottom: 4px;
}

.gdr-why-content :deep(code) {
  font-family: "JetBrains Mono", "Fira Code", Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  background: rgba(255, 255, 255, 0.14);
  padding: 1px 5px;
  border-radius: 4px;
  color: #fde68a;
}
</style>
