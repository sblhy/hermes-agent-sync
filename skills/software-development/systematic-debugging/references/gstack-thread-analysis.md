# gstack Thread Dump Analysis

## What gstack is

`gstack <pid>` attaches GDB to a running process and prints a stack trace for every thread. Output format:

```
Thread N (Thread 0x... (LWP <tid>)):
#0  <function> () from <library>
#1  <function> ...
...
```

## Analysis workflow

### 1. Classify thread states

For each thread, check the top frame (`#0`):

| Top frame pattern | State | Meaning |
|---|---|---|
| `do_futex_wait`, `pthread_cond_wait`, `pthread_cond_timedwait` | **futex/cond wait** | Thread waiting on a lock or condition variable — idle |
| `nanosleep`, `usleep` | **sleep** | Thread sleeping — idle or periodic timer |
| `epoll_wait`, `poll`, `select` | **IO poll** | Waiting on file descriptors — idle IO |
| `sem_timedwait`, `semtimedop` | **semaphore** | Waiting on IPC semaphore — idle |
| `recv`, `read`, `recvfrom`, `recvmsg` | **socket read** | Blocked reading from socket/pipe — waiting for data |
| `sendto`, `write`, `sendmsg` | **socket write** | Blocked writing — possibly slow consumer |
| `accept`, `connect` | **connection** | Accepting or establishing connection |
| `vfprintf`, `vsnprintf`, `snprintf` | **formatting** | Formatting strings — possibly error logging |
| `gettimeofday`, `clock_gettime` | **timing** | Getting time — common in event loops |
| Other | **ACTIVE** | Potentially doing real work or stuck |

### 2. Focus on non-idle threads

Idle states (futex/epoll/nanosleep/poll/sem/cond) are **normal** for a server process. Focus on threads that are:
- Blocked on `recv`/`read`/`write` — what are they waiting for?
- In `vfprintf`/`snprintf` — are they stuck logging errors?
- In application code (not in `WaitEvent`/`Run` wrappers) — what are they actually doing?

### 3. Read the call chain (frame #1 → #N)

The stack tells the story:
- `#0-#2`: What syscall or libc function is executing NOW
- `#3-#5`: The application logic that led here
- `#6+`: Thread infrastructure (xsdk::CBaseThread::Run, start_thread, etc.)

Key layers to recognize in KCXP/KSMP systems:
- `KCXPRecvEx` / `KCXP_GetM` = receiving from KCXP message queue
- `CMsgQueueKcxp::Get` / `CMsgQueueShm::Get` = message queue read
- `CSvcFuncSmpAdp*::DoWork` = SMP adapter service worker
- `LoadParamFromKv` / `GetServiceParam` = loading config from KV store
- `hare_*` functions = hare messaging/HA framework

### 4. Compare snapshots

When you have 2+ gstack dumps from different times:

- **Same thread, same stack** = stuck or long-running operation (investigate!)
- **Same thread, different state** = thread completed previous work, moved to next
- **Thread appeared/disappeared** = dynamic thread creation/teardown
- **Thread count changing** = possible thread leak or pool resizing

### 5. Red flags

- Threads stuck in `GetServiceParam` / `LoadParamFromKv` with `errMsg` = **config missing**
- Threads in `recv` with non-zero timeout = waiting for data that may never arrive
- `vfprintf`/`snprintf` at top of stack = actively formatting error messages (possibly in a loop)
- `hare_ha_persistent_do_work` = hare persistence work (normal if brief, stuck if always there)

## Python analysis script pattern

```python
import re
from collections import Counter

def analyze_gstack(content):
    threads = {}
    current = None
    stack = []
    
    for line in content.splitlines():
        m = re.match(r'^Thread (\d+) \(Thread (0x[0-9a-f]+) \(LWP (\d+)\)\):', line)
        if m:
            if current is not None:
                threads[current] = stack
            current = int(m.group(1))
            stack = []
        elif current is not None and line.strip():
            stack.append(line.strip())
    
    if current is not None:
        threads[current] = stack
    
    # Classify
    for tid, frames in threads.items():
        top = frames[0] if frames else ""
        if 'do_futex_wait' in top: state = 'futex_wait'
        elif 'epoll_wait' in top: state = 'epoll_wait'
        elif 'nanosleep' in top: state = 'nanosleep'
        elif 'poll' in top: state = 'poll'
        elif 'recv' in top or 'read' in top: state = 'IO_recv'
        elif 'vfprintf' in top or 'vsnprintf' in top: state = 'formatting'
        else: state = f'ACTIVE: {top[:60]}'
        
        if 'idle' not in state and 'epoll' not in state and 'poll' not in state:
            print(f"Thread {tid}: {state}")
            for f in frames[:5]:
                print(f"  {f}")
    
    return threads
```
