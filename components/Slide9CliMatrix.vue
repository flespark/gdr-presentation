<script setup lang="ts">
import { ref } from 'vue'
import PlayBtn from './PlayBtn.vue'
import CliDemoModal, { type CliDemoStep } from './CliDemoModal.vue'
import TermTip from './TermTip.vue'
import WhyBtn from './WhyBtn.vue'

const showDemo = ref(false)
const startStep = ref(0)

const cliSteps: CliDemoStep[] = [
  {
    id: 0,
    label: '1. 全景与任务',
    badge: 'system / threads / thread',
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (armv7-m, SMP=off, heap=small_mem)',
    caption: '从系统全景、线程总表到单线程详情逐层下钻，快速定位当前运行态、高水位与保存态 PC',
    entries: [
      {
        cmd: 'rtt system',
        output: [
          'Kernel version: RT-Thread 4.0.5 (armv7-m, SMP=off)',
          'Current task:   worker1 (0x20001840)',
          'Tasks / Tick:   4 threads  |  tick=12840  |  Scheduler: Unlocked',
          'Objects:        sem=3, mutex=1, timer=3, msgqueue=1',
          'Heap:           small_mem  |  16120 / 49656 B  |  Status: good',
        ],
      },
      {
        cmd: 'rtt threads',
        output: [
          'Name      State    Prio  Stack  HighWater  Waiting     PC',
          '--------  -------  ----  -----  ---------  ----------  ----------------------',
          'worker1*  running  10    2048   784 B      -           worker_step+0x14',
          'worker2   suspend  12    2048   496 B      sem:rx_sem  rt_sem_take+0x68',
          'tshell    suspend  20    4096   1264 B     sem:shrx    rt_sem_take+0x68',
          'tidle0    ready    31    512    160 B      -           rt_thread_idle_entry',
        ],
      },
      {
        cmd: 'rtt thread worker1',
        output: [
          'Name:          worker1 (0x20001840)',
          'State / Prio:  running  |  Priority: 10 (Base: 10)',
          'SP / Stack:    0x200024d0  |  [0x20001e00, 0x20002600)  2048 B',
          'Used / Peak:   304 B used  |  HighWater: 784 B (38%)',
          'Entry / Tick:  worker1_entry (0x080011c0)  |  RemainingTick: 8',
        ],
      },
    ],
  },
  {
    id: 1,
    label: '2. 定时器与 IPC',
    badge: 'timers / queues',
    initLine: '[gdr] FreeRTOS V11.1.0 layout loaded (armv7-m, SMP=off, heap=heap_4)',
    caption: '统一按名称/C 符号/地址定位定时器与 IPC 对象，展示回绕安全剩余时间、等待者与 Src 证据',
    entries: [
      {
        cmd: 'frt timers',
        output: [
          'Name      State    Mode      Period  ExpiresIn  Callback      Src',
          '--------  -------  --------  ------  ---------  ------------  ----------',
          'hb_tmr    active   periodic  1000    240        heartbeat_cb  active',
          'wdt_tmr   active   oneshot   5000    3120       watchdog_cb   active+sym',
          'init_tmr  dormant  oneshot   200     N/A        init_done_cb  sym',
        ],
      },
      {
        cmd: 'frt queues',
        output: [
          'Name      Addr        Len  Used  ItemSz  WaitRx   Src',
          '--------  ----------  ---  ----  ------  -------  ------------',
          'cmd_q     0x20001420  8    2     16      worker1  registry+sym',
          'rx_sem    0x20001498  1    0     0       worker2  waiter+sym',
          'spi1_mtx  0x20001510  1    0     0       -        registry',
        ],
      },
    ],
  },
  {
    id: 2,
    label: '3. 堆诊断与可视化',
    badge: 'heap / dump',
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (armv7-m, heap=small_mem, MEMTRACE=on)',
    caption: '识别堆算法并做链表/线性交叉校验，按属主线程着色在终端内联渲染或导出 PNG 堆占用位图',
    entries: [
      {
        cmd: 'rtt heap',
        output: [
          'Algorithm: small_mem  |  Blocks: 13 used, 3 free, 16 total',
          'TotalSize: 49656 B    |  UsedSize: 16120 B  |  MaxUsed: 16120 B',
        ],
      },
      {
        cmd: 'rtt heap dump',
        output: [
          '[gdr] small_mem: 16 blocks, 16120 B used, 33536 B free, arena 49656 B',
          '[gdr]   #e15e3a owner: main, size: 12252 B  |  #3aa66c owner: NONE, size: 2844 B',
          '[gdr]   #9b59b6 owner: erx,  size: 628 B    |  #e8b11c owner: tcpi, size: 396 B',
          '[gdr]   folded: 1 regions, 31618 B in hatched bands',
        ],
        image: {
          src: '/images/demos/heap-map-demo.png',
          alt: 'GDR rtt heap dump 终端内联堆占用位图',
          caption: 'iTerm2 / Kitty 终端内联渲染输出（其他终端或 VS Code 自动保存为 PNG）',
        },
      },
    ],
  },
  {
    id: 3,
    label: '4. 一致性体检',
    badge: 'rtt check',
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (armv7-m, heap=small_mem)',
    caption: '逐项输出 ok / fail / skipped 结论与内存证据，缺符号显式跳过绝不静默伪造通过',
    entries: [
      {
        cmd: 'rtt check heap',
        output: [
          'Target      Check            Verdict  Evidence',
          '----------  ---------------  -------  --------------------------------',
          'small_mem   BlockChainWalk   ok       16 blocks walked, bounds valid',
          'small_mem   UsedBytesMatch   ok       walked=16120 == counter=16120',
          'small_mem   HeapCanary       skipped  macro RT_USING_MEMHEAP_AS_HEAP=0',
        ],
      },
    ],
  },
  {
    id: 4,
    label: '5. 停机自动显示',
    badge: 'watch',
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (armv7-m)',
    caption: '类 GDB display，不打硬件断点，每次停机自动刷新指定表格、对象详情或调用栈',
    entries: [
      {
        cmd: 'rtt watch threads',
        output: ['[gdr] added [watch 0] rtt threads'],
      },
      {
        cmd: 'rtt watch bt worker1 --max-depth 8',
        output: ['[gdr] added [watch 1] rtt bt worker1 --max-depth 8'],
      },
      {
        cmd: 'rtt watch',
        output: [
          '[gdr] [watch 0] rtt threads',
          '[gdr] [watch 1] rtt bt worker1 --max-depth 8',
        ],
      },
    ],
  },
  {
    id: 5,
    label: '6. 深度调用栈',
    badge: 'rtt bt',
    initLine: '[gdr] RT-Thread 4.0.5 layout loaded (armv7-m, unwind=ehabi+cfi)',
    caption: '逐帧标注证据来源（seed / ehabi / cfi / exception），末尾附结构化停机结论',
    entries: [
      {
        cmd: 'rtt bt worker1',
        output: [
          '#  PC          Function        Source                  Method',
          '-  ----------  --------------  ----------------------  ------',
          '0  0x08001244  worker_step+20  app/worker.c:48         seed',
          '1  0x0800129c  worker_loop+36  app/worker.c:72         ehabi',
          '2  0x08000910  rt_thread_exit  kernel/src/thread.c:64  cfi',
          'worker1: armv7-m, saved, ehabi+cfi, complete (task-exit)',
        ],
      },
    ],
  },
]

function openAt(idx: number) {
  startStep.value = idx
  showDemo.value = true
}
</script>

<template>
  <table class="gdr-cli-table">
    <thead>
      <tr>
        <th class="w-[18%]">场景</th>
        <th class="w-[31%]">代表命令</th>
        <th class="w-[51%]">核心价值</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>全景与任务</strong></td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>system</code> / <code>threads</code> / <code>thread</code></span>
            <PlayBtn size="sm" title="播放：全景与任务 CLI 演示" @click="openAt(0)" />
          </span>
        </td>
        <td>
          栈用量、历史<TermTip tip="Stack High Watermark：RTOS 初始化栈时填入固定魔数（如 0x23/0xa5），GDR 只读扫描未被覆写的尾部，精确测算任务历史最大栈占用。">高水位</TermTip>、等待对象、实时/保存态 <code>PC</code>、SMP 归属
        </td>
      </tr>
      <tr>
        <td><strong>定时器与 <TermTip tip="Inter-Process Communication（进程/任务间通信），在 RTOS 中涵盖信号量、互斥量、事件组与消息队列等同步原语。GDR 统一列表展示并反查等待者。">IPC</TermTip></strong></td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>timers</code> / <code>sem</code> / <code>mutex</code> / <code>queues</code></span>
            <PlayBtn size="sm" title="播放：定时器与 IPC CLI 演示" @click="openAt(1)" />
          </span>
        </td>
        <td>
          <code>Src</code> 来源证据标注<WhyBtn title="为什么需要 Src 来源证据标注？"><p>FreeRTOS 默认关闭全局对象注册表，GDR 需通过 5 路自动扫描（注册表、等待者链表、全局变量、定时器列表等）+ 手动指定合并发现对象。</p><p><code>Src</code> 列用 <code>+</code> 拼接所有佐证渠道（如 <code>registry+sym</code>），让开发者一眼判断对象可信度，避免遗漏或误认。</p></WhyBtn>、等待者列表、统一名称/符号/地址定位
        </td>
      </tr>
      <tr>
        <td><strong>堆诊断与可视化</strong></td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>heap</code> / <code>heap dump</code></span>
            <PlayBtn size="sm" title="播放：堆诊断与可视化 CLI 演示" @click="openAt(2)" />
          </span>
        </td>
        <td>算法识别、链表与线性交叉校验、终端内联 / PNG 按 Owner 着色位图</td>
      </tr>
      <tr>
        <td>
          <strong><TermTip tip="并非机械检查每字段值域，而是围绕内核实际维护的不变量做交叉校验——涵盖内核链表完整性检测（断链/野指针/成环），以及状态标志与链表归属、计数器与实际遍历数、指针与缓冲区边界的交叉比对；不适用或读不到符号显式报 skipped，绝不乱报 ok/fail。">一致性体检</TermTip></strong>
        </td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>check [scope] [target]</code></span>
            <PlayBtn size="sm" title="播放：一致性体检 CLI 演示" @click="openAt(3)" />
          </span>
        </td>
        <td>
          显式 <code>ok</code> / <code>fail</code> / <code>skipped</code> 结论<WhyBtn title="为什么必须区分 skipped 与 ok/fail？"><p>嵌入式固件常按宏裁剪特性（如关闭 <code>RT_USING_MEMHEAP_AS_HEAP</code> 或 <code>configENABLE_HEAP_PROTECTOR</code>）。</p><p>缺少对应符号或宏时，GDR 显式标为 <code>skipped</code> 并列出缺失证据，绝不静默伪造 <code>ok</code> 掩盖未检盲区。</p></WhyBtn>，缺符号直接报原因不猜测
        </td>
      </tr>
      <tr>
        <td><strong>停机自动显示</strong></td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>watch</code> / <code>unwatch</code></span>
            <PlayBtn size="sm" title="播放：停机自动显示 CLI 演示" @click="openAt(4)" />
          </span>
        </td>
        <td>类 GDB <code>display</code>，每次停机自动刷新任务表或调用栈</td>
      </tr>
      <tr>
        <td><strong>深度调用栈</strong></td>
        <td>
          <span class="gdr-cmd-cell">
            <span><code>&lt;rtos&gt; backtrace</code> / <code>gdr bt</code></span>
            <PlayBtn size="sm" title="播放：深度调用栈 CLI 演示" @click="openAt(5)" />
          </span>
        </td>
        <td>支持保存态、当前态、跨中断/故障与无初始化裸机回溯</td>
      </tr>
    </tbody>
  </table>

  <CliDemoModal
    v-model="showDemo"
    title="arm-none-eabi-gdb firmware.elf — GDR 真实调试场景 CLI 演示"
    :steps="cliSteps"
    :initial-step="startStep"
  />
</template>

<style scoped>
.gdr-cli-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 10px;
}

.gdr-cli-table th,
.gdr-cli-table td {
  vertical-align: middle;
}

.gdr-cmd-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
</style>
