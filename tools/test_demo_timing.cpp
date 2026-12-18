#include <chrono>
#include <cstdio>
#include <thread>
#include <vector>
#include "recomp.h"
extern "C" void r2_pace_demo(uint8_t*);
extern "C" void yield_self(uint8_t*) { std::this_thread::sleep_for(std::chrono::milliseconds(1)); }
int main() {
    std::vector<uint8_t> memory(0x100000); uint8_t* rdram=memory.data();
    MEM_B(0,(gpr)(int32_t)0x800E6A1F)=1;
    MEM_W(0,(gpr)(int32_t)0x800C94A0)=4;
    using clock=std::chrono::steady_clock;
    auto started=clock::now(); int total=0,record=0;
    for(int delta:{40,60,33,50,41,59,20,48,52,35}) {
        MEM_W(0,(gpr)(int32_t)0x800C94A4)=++record;
        MEM_W(0,(gpr)(int32_t)0x800C94A8)=delta;
        r2_pace_demo(rdram);total+=delta;
    }
    auto elapsed=std::chrono::duration_cast<std::chrono::milliseconds>(clock::now()-started).count();
    if(elapsed<total-2 || elapsed>total+300) return 1;
    MEM_B(0,(gpr)(int32_t)0x800E6A1F)=0;
    MEM_W(0,(gpr)(int32_t)0x800C94A8)=255;
    started=clock::now();r2_pace_demo(rdram);
    if(clock::now()-started>std::chrono::milliseconds(10)) return 2;
    MEM_B(0,(gpr)(int32_t)0x800E6A1F)=1;
    MEM_W(0,(gpr)(int32_t)0x800C94A4)=1;
    MEM_W(0,(gpr)(int32_t)0x800C94A8)=20;
    started=clock::now();r2_pace_demo(rdram);
    auto reset=std::chrono::duration_cast<std::chrono::milliseconds>(clock::now()-started).count();
    if(reset<18 || reset>100) return 3;
    printf("Demo timing passed: %d ms recorded, %lld ms wall; normal input unpaced; reset %lld ms\n",total,(long long)elapsed,(long long)reset);
}
