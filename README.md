# GDB extensions for easier debugging of Rust programs

WIP GDB extensions inspired by Go's `runtime-gdb.py`.

## Tokio tasks state inspection

Tested on rustc/tokio comibinations:
* rustc 1.91 + tokio 1.37
* rustc 1.91 + tokio 1.47

Note that debug info must be available for the debuggee binary in order for the script to work. Release builds with split debug information should work as well, as long as the debug files are accessible to GDB.

Usage is pretty rough currently. For example, task source-line information is not printed automatically and must be inspected manually. Task states are also not interpreted in any way and are not as readable as, e.g., Tokio’s `taskdump` output. This is something I want to improve.

Usage:

```
(gdb) source tokio.py

(gdb) tokio-tasks
■ id = 6 shard = 6
tracing::instrument::Instrumented<tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#0}>>
■ id = 9 shard = 9
tracing::instrument::Instrumented<tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#1}>>
■ id = 10 shard = 10
tracing::instrument::Instrumented<tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#2}>>
■ id = 12 shard = 12
tracing::instrument::Instrumented<tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#3}>>
■ id = 13 shard = 13
tracing::instrument::Instrumented<tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#4}>>

(gdb) tokio-tasks state 13
state of type struct tokio::runtime::task::trace::Root<stuck_task_example::main::{async_block#0}::{async_block_env#4}> at 0x55d6fe01ab70 :
{future = {__state = 5 '\005', 5 = {_guard2 = {resource_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 6}}}, subscriber = {subscriber = {0, Global = {__0 = {pointer = 0x55d6fe0219a0, vtable = 0x55d6f04e6b40}}}}}}}, meta = {94381643520600, Some = {__0 = 0x55d6f055da58 <tokio::sync::mutex::Mutex<T>::new::__CALLSITE::META>}}}, lock = 0x55d6fe021670}, __awaitee = {__state = 3 '\003', 3 = {self = 0x55d6fe02efe0, __awaitee = {inner = {__state = 3 '\003', 3 = {__awaitee = {__state = 4 '\004', 4 = {__awaitee = {node = {state = {inner = {value = {v = {value = 1}}}}, waker = {__0 = {value = {94381643531432, Some = {__0 = {waker = {data = 0x55d6fe01ab00, vtable = 0x55d6f05604a8 <tokio::runtime::task::waker::WAKER_VTABLE>}}}}}}, pointers = {inner = {value = {prev = {0, None = {<No data fields>}}, next = {0, None = {<No data fields>}}, _pin = {<No data fields>}}}}, ctx = {async_op_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 274877906959}}}, subscriber = {subscriber = {0, Global = {__0 = {...}}}}}}}, meta = {94381643507832, Some = {__0 = 0x55d6f055a878 <tokio::sync::batch_semaphore::Acquire::new::{{closure}}::__CALLSITE::META>}}}, async_op_poll_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 274877906960}}}, subscriber = {subscriber = {0, Global = {__0 = {...}}}}}}}, meta = {94381643508112, Some = {__0 = 0x55d6f055a990 <tokio::sync::batch_semaphore::Acquire::new::{{closure}}::{{closure}}::__CALLSITE::META>}}}, resource_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 5}}}, subscriber = {subscriber = {0, Global = {__0 = {...}}}}}}}, meta = {94381643509664, Some = {__0 = 0x55d6f055afa0 <tokio::sync::batch_semaphore::Semaphore::new::__CALLSITE::META>}}}}, _p = {<No data fields>}}, semaphore = 0x55d6fe02f008, num_permits = 1, queued = true}, self = 0x55d6fe02efe0}}, _ref__self = 0x55d6fe02efe0}}, tracing_ctx = {async_op_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 274877906957}}}, subscriber = {subscriber = {0, Global = {__0 = {pointer = 0x55d6fe0219a0, vtable = 0x55d6f04e6b40}}}}}}}, meta = {94381643523320, Some = {__0 = 0x55d6f055e4f8 <tokio::util::trace::async_op::{{closure}}::__CALLSITE::META>}}}, async_op_poll_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 274877906958}}}, subscriber = {subscriber = {0, Global = {__0 = {pointer = 0x55d6fe0219a0, vtable = 0x55d6f04e6b40}}}}}}}, meta = {94381643523168, Some = {__0 = 0x55d6f055e460 <tokio::util::trace::async_op::{{closure}}::__CALLSITE::META>}}}, resource_span = {inner = {0, Some = {__0 = {id = {__0 = {__0 = {__0 = 4}}}, subscriber = {subscriber = {0, Global = {__0 = {pointer = 0x55d6fe0219a0, vtable = 0x55d6f04e6b40}}}}}}}, meta = {94381643520600, Some = {__0 = 0x55d6f055da58 <tokio::sync::mutex::Mutex<T>::new::__CALLSITE::META>}}}}, poll_op_name = {data_ptr = 0x55d6f0299748 "polltrueExitDonenameWakeDropdataaddrUnixkindexitdateetagfromhostlinkvaryNoneSomeheadtailmononsecusecmsecsecsminshourdaysweekyearspanlog.IteridxsbitsBoolRoot => infoByte    Cut(litsExprQuitbytemodeCore"..., length = 4}}, self = 0x55d6fe02efe0}}, m2 = {ptr = {pointer = 0x55d6fe021660}, phantom = {<No data fields>}, alloc = {<No data fields>}}, m1 = {ptr = {pointer = 0x55d6fe02efd0}, phantom = {<No data fields>}, alloc = {<No data fields>}}}}}

(gdb)  info line 'stuck_task_example::main::{async_block#0}::{async_block#4}'
Line 66 of "src/main.rs" starts at address 0x56307dc029d0 <stuck_task_example::main::{async_block#0}::{async_block#4}>
   and ends at 0x56307dc029f1 <stuck_task_example::main::{async_block#0}::{async_block#4}+33>.
```

Options:
* `-p` -- pretty prints task state (can take a lot of screen space for large futures)
* `-h` -- add GDB history entry with the printed task state value
* `-v` -- set `$task_state` convenience variable to the printed task state value for further inspection from within GDB CLI

Run `tokio-tasks help` for built-in help.
