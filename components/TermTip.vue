<script setup lang="ts">
import { ref, nextTick } from 'vue'

defineOptions({ inheritAttrs: false })

const props = withDefaults(
  defineProps<{
    tip?: string
    tone?: 'default' | 'amber' | 'mint' | 'dark'
    maxWidth?: number
  }>(),
  {
    tip: '',
    tone: 'default',
    maxWidth: 310,
  },
)

const triggerRef = ref<HTMLElement | null>(null)
const visible = ref(false)
const posStyle = ref<Record<string, string>>({})

function updatePosition() {
  const el = triggerRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  const maxWidth = Math.min(props.maxWidth, window.innerWidth - 24)
  const margin = 12
  let left = rect.left + rect.width / 2 - maxWidth / 2
  left = Math.max(margin, Math.min(left, window.innerWidth - maxWidth - margin))

  const placeBelow = rect.top < 110
  if (placeBelow) {
    posStyle.value = {
      left: `${left}px`,
      top: `${rect.bottom + 8}px`,
      width: `${maxWidth}px`,
    }
  } else {
    posStyle.value = {
      left: `${left}px`,
      bottom: `${window.innerHeight - rect.top + 8}px`,
      width: `${maxWidth}px`,
    }
  }
}

async function show() {
  visible.value = true
  await nextTick()
  updatePosition()
}

function hide() {
  visible.value = false
}
</script>

<template>
  <span
    ref="triggerRef"
    class="gdr-term"
    :class="`gdr-term--${props.tone}`"
    v-bind="$attrs"
    tabindex="0"
    @mouseenter="show"
    @mouseleave="hide"
    @focus="show"
    @blur="hide"
    @click.stop="visible ? hide() : show()"
  >
    <slot />
  </span>

  <Teleport to="body">
    <div
      v-if="visible"
      class="gdr-term-popover"
      :style="posStyle"
      role="tooltip"
    >
      <div class="gdr-term-popover-body">
        <slot name="tip">{{ props.tip }}</slot>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.gdr-term {
  font-weight: 700;
  cursor: help;
  text-decoration: underline;
  text-decoration-style: dotted;
  text-underline-offset: 3px;
  text-decoration-thickness: 1.5px;
  border-radius: 3px;
  padding: 0 1px;
  transition: background-color 0.14s ease, color 0.14s ease;
}

.gdr-term--default {
  color: #c2410c;
  text-decoration-color: #f59e0b;
}

.gdr-term--default:hover,
.gdr-term--default:focus {
  background-color: rgba(251, 191, 36, 0.22);
}

.gdr-term--amber {
  color: #9a3412;
  text-decoration-color: #d97706;
}

.gdr-term--amber:hover,
.gdr-term--amber:focus {
  background-color: rgba(217, 119, 6, 0.18);
}

.gdr-term--mint {
  color: #b45309;
  text-decoration-color: #d97706;
}

.gdr-term--mint:hover,
.gdr-term--mint:focus {
  background-color: rgba(245, 158, 11, 0.18);
}

.gdr-term--dark {
  color: #fbbf24;
  text-decoration-color: #f59e0b;
}

.gdr-term--dark:hover,
.gdr-term--dark:focus {
  background-color: rgba(251, 191, 36, 0.18);
}

.gdr-term-popover {
  position: fixed;
  z-index: 10000;
  pointer-events: none;
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.74);
  border: 1.5px solid rgba(245, 158, 11, 0.85);
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.16);
  padding: 8px 11px;
  color: #ffffff;
  text-shadow: 0 1px 2px rgba(15, 23, 42, 0.45);
  font-size: 12.5px;
  line-height: 1.52;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

.gdr-term-popover-body {
  white-space: normal;
  word-break: break-word;
}

.gdr-term-popover-body :deep(strong) {
  color: #fde68a;
  font-weight: 700;
}

.gdr-term-popover-body :deep(p) {
  margin: 0 0 6px;
}

.gdr-term-popover-body :deep(p:last-child) {
  margin-bottom: 0;
}

.gdr-term-popover-body :deep(code) {
  font-family: "JetBrains Mono", "Fira Code", Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  background: rgba(255, 255, 255, 0.14);
  padding: 1px 5px;
  border-radius: 4px;
  color: #fde68a;
}
</style>
