<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import TermTip from './TermTip.vue'
import PlayBtn from './PlayBtn.vue'
import CliDemoModal, { type CliDemoStep } from './CliDemoModal.vue'

interface CodeModalItem {
  id: string
  title: string
  subtitle: string
  filePath: string
  badge: string
  code: string
  takeaway: string
}

const demoSteps: CliDemoStep[] = [
  {
    id: 0,
    label: '1. Pretty-Printer',
    badge: '摘要美化',
    caption: '向 gdb.pretty_printers 注册结构体折叠器，p 直接输出单行关键状态（不干预 GDB 原生命令）',
    entries: [
      {
        cmd: 'p *rt_current_thread',
        output: [
          '$1 = rt_thread(name="worker1", stat=RUNNING, prio=10, sp=0x200018a0)',
        ],
      },
    ],
  },
  {
    id: 1,
    label: '2. Convenience Functions',
    badge: '对象定位',
    caption: '$gdr_thread() 沿内核链表找到对象并返回原生 gdb.Value，字段展开交还给 GDB 原生表达式',
    entries: [
      {
        cmd: 'p $gdr_thread("worker2")->current_priority',
        output: ["$2 = 12 '\\f'"],
      },
      {
        cmd: 'p $gdr_thread("worker2")->stack_size',
        output: ['$3 = 2048'],
      },
    ],
  },
  {
    id: 2,
    label: '3. Aggregate Commands',
    badge: '跨对象聚合',
    caption: '只做 GDB 表达式难以完成的跨对象全局聚合表格、一致性体检与诊断',
    entries: [
      {
        cmd: 'rtthread threads',
        output: [
          'Name       State     Prio  Stack   MaxUsed  SP',
          '---------  --------  ----  ------  -------  ----------',
          'worker1    running*  10    2048    38%      0x200018a0',
          'worker2    suspend   12    2048    24%      0x200021c0',
          'worker3    ready     15    1024    19%      0x20002940',
          'tidle0     ready     31    512     31%      0x20000de0',
        ],
      },
    ],
  },
]

const gefCodeMap: Record<string, CodeModalItem> = {
  entry: {
    id: 'entry',
    title: '单入口注入 + 零外部运行时依赖',
    subtitle: '确立 GDB 12 / Python 3.10 下界，运行时零第三方 pip 依赖，开发工具仅留在 dev 分组',
    filePath: 'gdr@16313182 / pyproject.toml',
    badge: 'GDR 首版',
    code: `[project]
name = "gdr"
version = "0.1.0"
requires-python = ">=3.10"

# Runtime: GDB Python API only, no external dependencies.
dependencies = []

[dependency-groups]
dev = [
    "ruff>=0.11",
    "pytest>=8",
    "pre-commit>=3.6",
    "pexpect>=4.9",
]`,
    takeaway: '单入口零外部依赖让工具可直接加载进任意交叉编译链自带的 gdb-multiarch / arm-none-eabi-gdb，无虚拟环境摩擦。',
  },
  guard: {
    id: 'guard',
    title: 'GDB 运行环境守卫 + 统一 API 安全封装',
    subtitle: '脱离 GDB 导入时自动降级为 gdb = None，调用期由 _ensure_gdb() 与 eval_safe() 统一兜底',
    filePath: 'gdr@16313182 / gdr/gdb_bridge.py',
    badge: 'GDR 首版',
    code: `try:
    import gdb
except ImportError:
    gdb = None  # 允许 Host 侧单测与静态检查导入

def _ensure_gdb() -> None:
    if gdb is None:
        raise RuntimeError("not running inside GDB")

def eval_safe(expr: str) -> gdb.Value | None:
    _ensure_gdb()
    try:
        return gdb.parse_and_eval(expr)
    except (gdb.error, gdb.MemoryError):
        return None`,
    takeaway: '沿用 GEF 的守卫与安全封装思路，并将 ImportError 改为 gdb = None，使核心逻辑可在 Host 侧直接跑单测。',
  },
  cmd_ci: {
    id: 'cmd_ci',
    title: '前缀子命令路由实现',
    subtitle: '继承 gdb.Command（COMMAND_USER）注册统一前缀命令，集中分发聚合子命令',
    filePath: 'gdr@16313182 / rtthread/commands.py',
    badge: 'GDR 首版',
    code: `class _RtThreadCmd(gdb.Command):
    def __init__(self):
        super().__init__(
            "rtthread",
            gdb.COMMAND_USER,
            gdb.COMPLETE_COMMAND,
        )

    def invoke(self, arg_str: str, from_tty: bool) -> None:
        args = arg_str.split()
        if not args:
            self._print_help()
            return
        sub = args[0].lower()
        if sub == "threads":
            _cmd_threads()
        elif sub == "semaphores":
            _cmd_semaphores()
        elif sub == "timers":
            _cmd_timers()
        elif sub == "objects":
            _cmd_objects(" ".join(args[1:]))
        elif sub == "system":
            _cmd_system()
        else:
            warn(f"unknown subcommand: {sub!r}")`,
    takeaway: '统一前缀命令路由避免污染 GDB 顶层命名空间，后续多 RTOS 扩展时可按相同模式平行挂载适配器命令树。',
  },
  boundary: {
    id: 'boundary',
    title: '关键功能边界划界：嵌入式停机快照严格只读',
    subtitle: '与 GEF 面向 Linux 用户态可写内存 / Inferior Call 不同，GDR 严禁驱动目标或修改状态',
    filePath: 'gdr@16313182 / gdr/gdb_bridge.py',
    badge: 'GDR 严格只读',
    code: `# 核心契约：绝不驱动目标（禁用 Inferior Call 与内存写入）
# 原因：嵌入式 RTOS 恢复运行会触发待决中断/定时器，破坏故障现场

def lookup_symbol(name: str) -> gdb.Value | None:
    _ensure_gdb()
    return gdb.parse_and_eval(name)  # 仅静态符号只读求值

# 所有采集仅走：
#   1. 静态符号查找 & gdb.Value 成员读取
#   2. gdb.selected_inferior().read_memory() 只读快照`,
    takeaway: '这是 GDR 与 GEF 最本质的契约分水岭：嵌入式调试必须保证零扰动，绝不在目标 MCU 上执行任何代码。',
  },
}

const showDemo = ref(false)
const activeCodeKey = ref<string | null>(null)

function openDemo() {
  activeCodeKey.value = null
  showDemo.value = true
}

function openCode(key: string) {
  showDemo.value = false
  activeCodeKey.value = key
}

function closeCode() {
  activeCodeKey.value = null
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && activeCodeKey.value) {
    e.stopPropagation()
    closeCode()
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown, true)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown, true)
})
</script>

<template>
  <div class="grid grid-cols-12 gap-x-6 mt-2 items-stretch">
    <!-- 左栏：参考星绽 OS -->
    <div class="col-span-6 wb-card-mint flex flex-col text-[0.83rem] leading-[1.48]">
      <div class="flex items-center justify-between gap-2 mb-1.5">
        <div class="wb-card-title text-[0.93rem] !mb-0">
          参考星绽 OS：对象定位归 GDR，字段展示归 GDB
        </div>
        <PlayBtn title="点击播放 CLI 三轴功能演示动画" @click="openDemo" />
      </div>
      <ul class="!my-0 pl-4 list-disc space-y-1.5">
        <li>
          <TermTip tone="mint" tip="GDB 的自定义类型美化打印接口（gdb.pretty_printers）。GDR 按 Layout 元数据将几十个字段的内核结构体折叠为单行摘要。">Pretty-Printer</TermTip>（摘要美化）：向 <code>gdb.pretty_printers</code> 注册结构体折叠器，让 <code>p</code> 打印内核对象呈现单行摘要（不干预 GDB 原生命令）
        </li>
        <li>
          <TermTip tone="mint" tip="GDB 的 $func() 自定义表达式函数接口（gdb.Function）。GDR 提供 $gdr_thread() 等函数沿链表定位内核对象。">Convenience Functions</TermTip>（对象定位）：<code>$gdr_thread("main")</code> 沿链表定位并返回原生 <TermTip tone="mint" tip="GDB Python 中承载目标内存值与完整 C 类型信息的对象。GDR 便利函数直接返回它，方便无缝衔接 p、强转与成员访问。"><code>gdb.Value</code></TermTip>，字段探查交还给 GDB 原生表达式
        </li>
        <li>
          <strong>Aggregate Commands（跨对象聚合）</strong>：只做 GDB 表达式难以完成的全局表格、一致性体检与诊断
        </li>
      </ul>
    </div>

    <!-- 右栏：借鉴 GEF 工程实现 -->
    <div class="col-span-6 wb-card-amber flex flex-col text-[0.83rem] leading-[1.48]">
      <div class="wb-card-title text-[0.93rem] mb-1.5">
        借鉴 <TermTip tone="amber" tip="GDB Enhanced Features，开源多架构 GDB 增强插件，以单入口 source 与零外部依赖著称。GDR 借鉴其 GDB Python 工程范式与预提交门禁。">GEF</TermTip> 工程实现（及关键契约划界）
      </div>
      <ul class="!my-0 pl-4 list-disc space-y-1.5">
        <li>
          <strong>单入口 + 零外部依赖</strong>：<code>source gdr.py</code> 入口，GDB 12 / Python 3.10 兼容下界，仅依赖标准库与 <code>gdb</code> API
          <button
            type="button"
            class="gdr-dots-btn"
            title="展开查看 GDR 实现代码"
            @click.stop="openCode('entry')"
          >
            <svg viewBox="0 0 20 20" fill="none" class="w-4 h-4">
              <circle cx="10" cy="10" r="8.5" stroke="currentColor" stroke-width="1.5" />
              <circle cx="6.2" cy="10" r="1.25" fill="currentColor" />
              <circle cx="10" cy="10" r="1.25" fill="currentColor" />
              <circle cx="13.8" cy="10" r="1.25" fill="currentColor" />
            </svg>
          </button>
        </li>
        <li>
          <strong>环境守卫与安全封装</strong>：<code>import gdb</code> 守卫 + <code>gdb_bridge.py</code> 统一收口求值、读内存与日志
          <button
            type="button"
            class="gdr-dots-btn"
            title="展开查看 GDR 实现代码"
            @click.stop="openCode('guard')"
          >
            <svg viewBox="0 0 20 20" fill="none" class="w-4 h-4">
              <circle cx="10" cy="10" r="8.5" stroke="currentColor" stroke-width="1.5" />
              <circle cx="6.2" cy="10" r="1.25" fill="currentColor" />
              <circle cx="10" cy="10" r="1.25" fill="currentColor" />
              <circle cx="13.8" cy="10" r="1.25" fill="currentColor" />
            </svg>
          </button>
        </li>
        <li>
          <strong>命令与工程门禁</strong>：<code>gdb.Command</code> 前缀子命令路由，复用同源 <code>ruff</code> + <code>pre-commit</code> + <code>markdownlint</code>
          <button
            type="button"
            class="gdr-dots-btn"
            title="展开查看 GDR 实现代码"
            @click.stop="openCode('cmd_ci')"
          >
            <svg viewBox="0 0 20 20" fill="none" class="w-4 h-4">
              <circle cx="10" cy="10" r="8.5" stroke="currentColor" stroke-width="1.5" />
              <circle cx="6.2" cy="10" r="1.25" fill="currentColor" />
              <circle cx="10" cy="10" r="1.25" fill="currentColor" />
              <circle cx="13.8" cy="10" r="1.25" fill="currentColor" />
            </svg>
          </button>
        </li>
        <li>
          <strong>功能边界划界</strong>：GEF 面向 Linux 用户态可写内存 / Inferior Call；GDR 面向嵌入式停机快照，<strong>严格只读</strong>
          <button
            type="button"
            class="gdr-dots-btn"
            title="展开查看 GDR 实现代码"
            @click.stop="openCode('boundary')"
          >
            <svg viewBox="0 0 20 20" fill="none" class="w-4 h-4">
              <circle cx="10" cy="10" r="8.5" stroke="currentColor" stroke-width="1.5" />
              <circle cx="6.2" cy="10" r="1.25" fill="currentColor" />
              <circle cx="10" cy="10" r="1.25" fill="currentColor" />
              <circle cx="13.8" cy="10" r="1.25" fill="currentColor" />
            </svg>
          </button>
        </li>
      </ul>
    </div>
  </div>

  <!-- CLI 三轴动图演示浮窗 -->
  <CliDemoModal
    v-model="showDemo"
    title="arm-none-eabi-gdb firmware.elf — GDR 三轴能力 CLI 演示"
    init-line="[gdr] RT-Thread 4.0 layout loaded (SMP=off, heap=small_mem)"
    :steps="demoSteps"
  />

  <!-- GDR 单文件源码浮窗 -->
  <Teleport to="body">
    <div
      v-if="activeCodeKey && gefCodeMap[activeCodeKey]"
      class="gdr-modal-backdrop"
      @mousedown.self.stop="closeCode"
    >
      <div class="gdr-code-modal" @click.stop>
        <div class="gdr-code-header">
          <div>
            <div class="text-base font-bold text-slate-900">
              {{ gefCodeMap[activeCodeKey].title }}
            </div>
            <div class="text-xs text-slate-600 mt-0.5">
              {{ gefCodeMap[activeCodeKey].subtitle }}
            </div>
          </div>
          <button type="button" class="gdr-close-btn-light" @click="closeCode">
            ✕
          </button>
        </div>

        <div class="p-4 bg-slate-50">
          <div class="gdr-code-pane">
            <div class="gdr-pane-bar">
              <span class="font-mono text-xs text-slate-200">{{ gefCodeMap[activeCodeKey].filePath }}</span>
              <span class="px-1.5 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/20 text-emerald-300">
                {{ gefCodeMap[activeCodeKey].badge }}
              </span>
            </div>
            <pre class="gdr-code-pre"><code>{{ gefCodeMap[activeCodeKey].code }}</code></pre>
          </div>
        </div>

        <div class="px-4 py-2.5 bg-white border-t border-slate-200 text-xs text-slate-700 flex items-center justify-between">
          <span><strong>要点：</strong>{{ gefCodeMap[activeCodeKey].takeaway }}</span>
          <span class="text-slate-400 shrink-0 ml-4">按 Esc 或点击空白处关闭</span>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.gdr-dots-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  vertical-align: -3px;
  margin-left: 5px;
  padding: 0;
  border: none;
  background: transparent;
  color: #b45309;
  cursor: pointer;
  border-radius: 999px;
  transition: all 0.16s ease;
}

.gdr-dots-btn:hover {
  color: #ffffff;
  background: #d97706;
  transform: scale(1.1);
}

.gdr-modal-backdrop {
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

.gdr-code-modal {
  width: min(720px, 92vw);
  border-radius: 12px;
  overflow: hidden;
  border: 1.5px solid #1e293b;
  background: #ffffff;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
}

.gdr-code-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 12px 16px;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
}

.gdr-close-btn-light {
  width: 28px;
  height: 28px;
  border-radius: 999px;
  border: 1px solid #cbd5e1;
  background: #f8fafc;
  color: #475569;
  font-size: 13px;
  cursor: pointer;
}

.gdr-close-btn-light:hover {
  background: #e2e8f0;
  color: #0f172a;
}

.gdr-code-pane {
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #334155;
  background: #0f172a;
  display: flex;
  flex-direction: column;
}

.gdr-pane-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 12px;
  background: #1e293b;
  border-bottom: 1px solid #334155;
}

.gdr-code-pre {
  margin: 0;
  padding: 14px;
  font-family: "JetBrains Mono", "Fira Code", Menlo, Monaco, Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.58;
  color: #e2e8f0;
  overflow-x: auto;
  white-space: pre;
}
</style>
