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
    initLine: '[gdr] RT-Thread v4.0.5 ready (QEMU mps2-an385, small_mem, memtrace=enable)',
    caption: '从系统全景、线程总表到单线程详情逐层下钻，快速定位当前运行态、高水位与保存态 PC',
    entries: [
      {
        cmd: 'rtt system',
        output: [
          '   Current task: tidle0',
          '    Task number: 17',
          '     Tick count: 13714',
          'Scheduler state: Unlocked',
          '        Suspend: 15',
          '           Init: 1',
          '        Running: 1',
          '          event: 2',
          '        mailbox: 3',
          '        mempool: 2',
          '       msgqueue: 3',
          '          mutex: 2',
          '      semaphore: 3',
          '           task: 17',
          '          timer: 18',
          ' Heap allocator: small_mem',
          '      Heap used: 0 B',
          '     Heap total: 65504 B',
          '    Heap status: good',
        ],
      },
      {
        cmd: 'rtt threads',
        output: [
          'Name           State    Prio  BasePrio  PC                          SP          Stack  Used  HighWater  Entry                     Addr',
          '-------------  -------  ----  --------  --------------------------  ----------  -----  ----  ---------  ------------------------  ----------',
          'gdr_fault      Suspend  20    20        <rt_hw_interrupt_enable+4>  0x20004e50  2048   172   172        <gdr_fault_entry+1>       0x20004664',
          'gdr_irq        Suspend  18    18        <rt_hw_interrupt_enable+4>  0x200056e8  2048   184   184        <gdr_irq_entry+1>         0x20004f08',
          'gdr_unstarted  Init     30    30        <gdr_unstarted_entry>       0x20004618  1024   64    64         <gdr_unstarted_entry+1>   0x200041c0',
          'worker11       Suspend  30    30        <rt_hw_interrupt_enable+4>  0x20004128  1024   152   152        <worker11_entry+1>        0x20003d28',
          'worker10       Suspend  29    29        <rt_hw_interrupt_enable+4>  0x20003c80  1024   168   168        <worker10_entry+1>        0x20003890',
          'worker9        Suspend  28    28        <rt_hw_interrupt_enable+4>  0x200037e0  1024   176   176        <worker9_entry+1>         0x200033f8',
          'worker8        Suspend  27    27        <rt_hw_interrupt_enable+4>  0x20003358  1024   160   160        <worker8_entry+1>         0x20002f60',
          'worker7        Suspend  26    26        <rt_hw_interrupt_enable+4>  0x20002eb8  1024   168   168        <worker7_entry+1>         0x20002ac8',
          'worker6        Suspend  25    25        <rt_hw_interrupt_enable+4>  0x20002a18  1024   176   176        <worker6_entry+1>         0x20002630',
          'worker5        Suspend  24    24        <rt_hw_interrupt_enable+4>  0x20002598  1024   152   152        <worker5_entry+1>         0x20002198',
          'worker4        Suspend  23    23        <rt_hw_interrupt_enable+4>  0x20002100  1024   152   152        <worker4_entry+1>         0x20001d00',
          'worker3        Suspend  22    22        <rt_hw_interrupt_enable+4>  0x20001c58  1024   168   168        <worker3_entry+1>         0x20001868',
          'worker2        Suspend  21    21        <rt_hw_interrupt_enable+4>  0x200017d0  1024   152   168        <worker2_entry+1>         0x200013d0',
          'worker1        Suspend  20    20        <rt_hw_interrupt_enable+4>  0x20001328  1024   168   168        <worker1_entry+1>         0x20000f38',
          'locker         Suspend  20    20        <rt_hw_interrupt_enable+4>  0x20000e90  1024   168   168        <locker_entry+1>          0x20000aa0',
          'tidle0 *       Running  31    31        <rt_hw_interrupt_enable+4>  0x20005bd0  1024   112   148        <rt_thread_idle_entry+1>  0x200057a4',
          'timer          Suspend  4     4         <rt_hw_interrupt_enable+4>  0x200066f0  2048   168   168        <_timer_thread_entry+1>   0x20005efc',
        ],
      },
      {
        cmd: 'rtt thread worker4',
        output: [
          '         Name: worker4',
          '      Address: 0x20001d00',
          '         Type: Thread',
          '        State: SUSPEND',
          '     Priority: 23',
          ' BasePriority: 23',
          '           SP: 0x20002100',
          '        Stack: 0x20001d98',
          '    StackSize: 1024 B',
          '         Used: 152 B',
          '    HighWater: 152 B',
          '        Entry: <worker4_entry+1>',
          '        Error: 0',
          'RemainingTick: 10',
        ],
      },
    ],
  },
  {
    id: 1,
    label: '2. 定时器与 IPC',
    badge: 'timers / queues',
    initLine: '[gdr] FreeRTOS v11.1.0 ready (QEMU mps2-an385, heap_4, queue-registry=8)',
    caption: '统一按名称/C 符号/地址定位定时器与 IPC 对象，展示回绕安全剩余时间、等待者与 Src 证据',
    entries: [
      {
        cmd: 'frt timers',
        output: [
          '[gdr] Kernel tick: 177437',
          '[gdr] provenance: active=1 symbol=4',
          '[gdr] stopped, expired one-shot and never-started timers are not referenced by any kernel global; they only appear when a static buffer or a global handle keeps them in the symbol table',
          'Name         State    Mode      Period  Expiry  ExpiresIn  Callback                ID  Src            Addr',
          '-----------  -------  --------  ------  ------  ---------  ----------------------  --  -------------  ----------',
          'gdr_active   active   auto      100     177500  63         <gdr_timer_callback+1>  -   active+symbol  0x20000590',
          'gdr_created  dormant  one-shot  100     N/A     N/A        <gdr_timer_callback+1>  -   symbol         0x20000730',
          'gdr_idle     dormant  one-shot  100     N/A     N/A        <gdr_timer_callback+1>  -   symbol         0x20000688',
          'gdr_oneshot  dormant  one-shot  1       N/A     N/A        <gdr_timer_callback+1>  -   symbol         0x200006f8',
          'gdr_stopped  dormant  auto      50      N/A     N/A        <gdr_timer_callback+1>  -   symbol         0x200006c0',
        ],
      },
      {
        cmd: 'frt queues',
        output: [
          'Name                    Type   Items  Length  ItemSize  Free  SendWait     RecvWait     Locks  Set         Src                     Addr',
          '----------------------  -----  -----  ------  --------  ----  -----------  -----------  -----  ----------  ----------------------  ----------',
          'TmrQ                    queue  0      8       12        8     0            1@Tmr Svc    -      -           registry+symbol+waiter  0x200005c8',
          'gdr_queue               queue  0      4       4         4     0            0            -      -           registry+symbol         0x20000270',
          'gdr_empty_queue         queue  0      2       4         2     0            1@gdr_qrecv  -      -           symbol+waiter           0x20000348',
          'gdr_full_queue          queue  1      1       4         0     1@gdr_qsend  0            -      -           symbol+waiter           0x200003b0',
          'gdr_maxdelay_queue      queue  0      1       4         1     0            1@gdr_maxd   -      -           symbol+waiter           0x20000410',
          'gdr_queue_set           queue  0      2       4         2     0            0            -      -           symbol                  0x20000898',
          'gdr_set_member_a        queue  0      1       4         1     0            0            -      0x20000898  symbol                  0x20000900',
          'gdr_set_member_b        queue  0      1       4         1     0            0            -      0x20000898  symbol                  0x20000960',
          'gdr_unregistered_queue  queue  0      2       4         2     0            0            -      -           symbol                  0x200002e0',
        ],
      },
    ],
  },
  {
    id: 2,
    label: '3. 堆诊断与可视化',
    badge: 'heap / dump',
    initLine: '[gdr] RT-Thread v4.0.5 ready (small_mem, memtrace=enable)',
    caption: '识别堆算法并做链表/线性交叉校验，按属主线程着色在终端内联渲染或导出 PNG 堆占用位图',
    entries: [
      {
        cmd: 'rtt heap',
        output: [
          'Algorithm: small_mem',
          'TotalSize: 49656 B',
          ' UsedSize: 16120 B',
          '  MaxUsed: 16120 B',
          ' MemTrace: enabled',
          '   Blocks: 13 used, 3 free, 16 total',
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
          src: `${import.meta.env.BASE_URL}images/demos/heap-map-demo.png`,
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
    initLine: '[gdr] RT-Thread v4.0.5 ready (QEMU mps2-an385, small_mem)',
    caption: '逐项输出 ok / fail / skipped 结论与内存证据，缺符号显式跳过绝不静默伪造通过',
    entries: [
      {
        cmd: 'rtt check heap',
        output: [
          '[gdr] check inspects one halted snapshot; an in-progress kernel update can be transient',
          'Object  Check           Verdict  Evidence',
          '------  --------------  -------  --------',
          'heap    HeapChain       ok       -',
          'heap    HeapAccounting  ok       -',
        ],
      },
    ],
  },
  {
    id: 4,
    label: '5. 停机自动显示',
    badge: 'watch',
    initLine: '[gdr] RT-Thread v4.0.5 ready (QEMU mps2-an385)',
    caption: '类 GDB display，不打硬件断点，每次停机自动刷新指定表格、对象详情或调用栈',
    entries: [
      {
        cmd: 'rtt watch threads',
        output: ['[gdr] watching threads'],
      },
      {
        cmd: 'rtt watch bt worker4 --max-depth 8',
        output: ['[gdr] watching bt worker4 --max-depth 8'],
      },
      {
        cmd: 'rtt watch',
        output: [
          '[gdr] [watch 0] rtt threads',
          '[gdr] [watch 1] rtt bt worker4 --max-depth 8',
        ],
      },
    ],
  },
  {
    id: 5,
    label: '6. 深度调用栈',
    badge: 'rtt bt',
    initLine: '[gdr] RT-Thread v4.0.5 ready (QEMU mps2-an385, armv7-m)',
    caption: '逐帧标注证据来源（seed / leaf / ehabi / cfi / exception），末尾附结构化停机结论',
    entries: [
      {
        cmd: 'rtt bt worker4',
        output: [
          '#  PC          Function                  Source                                     Method',
          '-  ----------  ------------------------  -----------------------------------------  ------',
          '0  0x00005a6c  rt_hw_interrupt_enable+4  .../libcpu/arm/cortex-m3/context_gcc.S:46  seed',
          '1  0x00004d3a  rt_schedule+297           .../source/src/scheduler.c:494             leaf',
          '2  0x00003526  rt_sem_take+277           .../source/src/ipc.c:537                   ehabi',
          '3  0x00000136  worker4_entry+17          .../bsp/gdr-mps2-an385/main.c:102          ehabi',
          '4  0x00001f2c  _thread_exit              .../source/src/thread.c:101                ehabi',
          'worker4: armv7-m, saved, leaf, complete (task-exit)',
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
    title="gdb-multiarch (QEMU mps2-an385) — GDR 真实输出 CLI 演示"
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
