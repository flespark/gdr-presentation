<script setup lang="ts">
withDefaults(
  defineProps<{
    title?: string
    size?: 'sm' | 'md'
  }>(),
  {
    title: '播放 CLI 演示',
    size: 'md',
  },
)

const emit = defineEmits<{
  (e: 'click', event: MouseEvent): void
}>()
</script>

<template>
  <button
    type="button"
    class="gdr-play-icon-btn"
    :class="`gdr-play-icon-btn--${size}`"
    :title="title"
    :aria-label="title"
    @click.stop="emit('click', $event)"
  >
    <svg viewBox="0 0 20 20" fill="currentColor" class="gdr-play-svg">
      <path d="M6.8 4.1A1.15 1.15 0 0 0 5 5.08v9.84a1.15 1.15 0 0 0 1.8.98l8.6-4.92a1.15 1.15 0 0 0 0-1.96L6.8 4.1z" />
    </svg>
  </button>
</template>

<style scoped>
.gdr-play-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border-radius: 999px;
  border: 1.4px solid #059669;
  background: #ecfdf5;
  color: #059669;
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.15s ease;
}

.gdr-play-icon-btn--md {
  width: 18px;
  height: 18px;
}

.gdr-play-icon-btn--sm {
  width: 17px;
  height: 17px;
}

.gdr-play-icon-btn:hover {
  background: #059669;
  color: #ffffff;
  transform: scale(1.1);
}

.gdr-play-svg {
  width: 58%;
  height: 58%;
  transform: translateX(0.5px);
}
</style>
