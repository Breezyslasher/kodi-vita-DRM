/*
 *  Copyright (C) 2026 SPDW Factory Lab
 *  SPDX-License-Identifier: GPL-2.0-or-later
 */

// Says in boot.log where the interface is when it has not drawn anything for some seconds: what it waits for is
// not to be seen in Kodi's log. Its thread notes where it goes to sleep; another one looks at that now and then.

#include "BootLog.h"
#include "Standstill.h"

#include <psp2/kernel/processmgr.h>
#include <psp2/kernel/threadmgr.h>

#define LIMIT 5000000ull // microseconds

void* vita_main_tls;
void* volatile vita_main_sp;
const char* volatile vita_main_does;

static void* stack_end;
static volatile SceUInt64 last_frame;
static volatile int told;

void vita_stack_trace_from(void* from, void* stack_end);

void vita_frame_drawn(void)
{
  const SceUInt64 now = sceKernelGetProcessTimeWide(), before = last_frame;
  last_frame = now;
  if (told)
  {
    told = 0;
    vita_bootlog("the interface goes on, after %u s", (unsigned)((now - before) / 1000000));
  }
}

static int Watch(SceSize size, void* arguments)
{
  for (;;)
  {
    sceKernelDelayThread(1000000);
    if (told || !last_frame || sceKernelGetProcessTimeWide() - last_frame < LIMIT)
      continue;
    const char* does = vita_main_does;
    void* sp = vita_main_sp;
    told = 1;
    vita_bootlog("the interface stands still: %s", does ? does : "it is busy");
    if (does && sp)
      vita_stack_trace_from(sp, stack_end);
  }
  return 0;
}

void vita_watch_interface(void)
{
  SceKernelThreadInfo t;
  t.size = sizeof(t);
  if (sceKernelGetThreadInfo(sceKernelGetThreadId(), &t) >= 0)
    stack_end = (char*)t.stack + t.stackSize;
  vita_main_tls = sceKernelGetTLSAddr(0x89);
  const SceUID id = sceKernelCreateThread("standstill", Watch, 100, 0x4000, 0, 0, NULL);
  if (id >= 0)
    sceKernelStartThread(id, 0, NULL);
}
