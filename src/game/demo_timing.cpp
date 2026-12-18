// Demo input records contain their original timestep in milliseconds (sixth byte).
// func_80041DC0 uses that timestep for simulation; fast native frames must also
// take that much real time, otherwise attract playback runs several times too fast.
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include "recomp.h"

extern "C" void yield_self(uint8_t* rdram);
extern "C" void r2_pace_demo(uint8_t* rdram) {
    if (MEM_BU(0, (gpr)(int32_t)0x800E6A1F) != 1 || MEM_W(0, (gpr)(int32_t)0x800C94A0) != 4) return;
    using clock = std::chrono::steady_clock;
    static clock::time_point deadline{}, started{};
    static uint32_t lastRecord=0, records=0;
    static uint64_t simulated=0;
    const uint32_t record=MEM_W(0, (gpr)(int32_t)0x800C94A4);
    const uint32_t milliseconds=uint32_t(MEM_W(0, (gpr)(int32_t)0x800C94A8)) & 255U;
    auto now=clock::now();
    if (record<=lastRecord || lastRecord==0) {
        deadline=started=now; simulated=0; records=0;
    }
    deadline+=std::chrono::milliseconds(milliseconds);
    // A slow load, pause or debugger stop must not cause a burst of fast catch-up frames.
    if (now-deadline>std::chrono::milliseconds(100)) deadline=now;
    while (clock::now()<deadline) yield_self(rdram);
    lastRecord=record; simulated+=milliseconds; ++records;
    if (records%60==0 && std::getenv("RAYMAN2_HD_DIAGNOSTICS")) {
        auto wall=std::chrono::duration_cast<std::chrono::milliseconds>(clock::now()-started).count();
        fprintf(stderr,"HD demo timing: %u records, simulated=%llu ms, wall=%lld ms\n",records,(unsigned long long)simulated,(long long)wall);
    }
}
