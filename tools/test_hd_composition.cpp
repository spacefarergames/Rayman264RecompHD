#include "common/rt64_hd_composition.h"
#include <vector>
#include <map>
#include <cassert>
#include <cstdio>
struct Pair {std::vector<int> projections;unsigned projectionCount;};
struct Sprite {unsigned fbPairIndex,projIndex;};
int main() {
    assert(RT64::HD::reviewedCPUBootImage(0x372e9c0748bcf20eULL));
    assert(RT64::HD::reviewedCPUBootImage(0x671924e15562b8c6ULL));
    assert(RT64::HD::reviewedCPUBootImage(0x8f2b5a5f57c09a81ULL));
    assert(RT64::HD::reviewedCPUBootImage(0xe91f404c8a5388a0ULL));
    assert(!RT64::HD::reviewedCPUBootImage(0));
    assert(!RT64::HD::reviewedCPUBootImage(0x114d8c81d89dbfb3ULL));

    uint64_t selectedBoot=0;
    assert(!RT64::HD::cpuScreenPresentationChanged(123,true,false,selectedBoot));
    assert(RT64::HD::cpuScreenPresentationChanged(123,true,true,selectedBoot));
    assert(!RT64::HD::cpuScreenPresentationChanged(123,true,true,selectedBoot));
    assert(!RT64::HD::cpuScreenPresentationChanged(123,true,false,selectedBoot));
    assert(RT64::HD::cpuScreenPresentationChanged(0,true,false,selectedBoot));
    assert(!RT64::HD::cpuScreenPresentationChanged(456,true,false,selectedBoot));
    assert(RT64::HD::cpuScreenPresentationChanged(456,true,true,selectedBoot));
    assert(RT64::HD::cpuScreenPresentationChanged(456,false,true,selectedBoot));

    // The later perspective UI must not push grass after an intervening 2D HUD.
    Pair p{{10,20,30,99},4};std::vector<Sprite> sprites{{0,1},{0,2},{1,1}};
    RT64::HD::placeTerrainLayer(p,sprites,0,1,3);
    assert((p.projections==std::vector<int>{10,99,20,30}));
    assert(sprites[0].projIndex==2 && sprites[1].projIndex==3 && sprites[2].projIndex==1);
    // Later native world redraws stay before terrain; all overlay passes follow it.
    p={{10,11,12,20,30,99,88},7};sprites={{0,3},{0,4},{1,3}};
    RT64::HD::placeTerrainLayer(p,sprites,0,3,5);
    assert((p.projections==std::vector<int>{10,11,12,99,88,20,30}));
    assert(sprites[0].projIndex==5 && sprites[1].projIndex==6 && sprites[2].projIndex==3);
    struct ActorSprite {unsigned fbPairIndex,projIndex,callIndex,callCount;};
    std::vector<ActorSprite> ranges{{0,1,3,3},{0,1,0,1},{1,1,3,3}};
    std::map<unsigned,std::vector<unsigned>> actorCalls{{1,{10,11}},{3,{12,13,14}},{6,{15}}};
    RT64::HD::remapInsertedActorSprites(ranges,0,1,actorCalls);
    assert(ranges[0].callIndex==5 && ranges[0].callCount==6);
    assert(ranges[1].callIndex==0 && ranges[1].callCount==1);
    assert(ranges[2].callIndex==3 && ranges[2].callCount==3);
    unsigned priority=0,selected=0;
    for(auto pass:std::vector<std::pair<unsigned,unsigned>>{{10,1200},{20,0},{30,24},{40,6}})
        if(RT64::HD::acceptsSceneDepth(pass.second,priority)){priority=pass.second;selected=pass.first;}
    assert(selected==10 && priority==1200);
    // A new frame resets selection, rather than retaining the previous camera.
    priority=0;assert(RT64::HD::acceptsSceneDepth(80,priority));
    assert(!RT64::HD::acceptsSceneDepth(0,0));
    assert(!RT64::HD::acceptsSceneDepth(1200,1200));
    struct Desc {unsigned callIndex=999;};struct Call {Desc callDesc;};
    struct Projection {unsigned gameCallCount;std::vector<Call> gameCalls;};
    struct Frame {unsigned projectionCount;std::vector<Projection> projections;};
    struct Work {unsigned fbPairCount,gameCallCount;std::vector<Frame> fbPairs;};
    Work work{1,2,{{2,{{2,std::vector<Call>(2)},{1,std::vector<Call>(1)}}}}};
    RT64::HD::renumberHDCalls(work);
    assert(work.gameCallCount==3);
    assert(work.fbPairs[0].projections[1].gameCalls[0].callDesc.callIndex==2);
    std::puts("Composition PASS: terrain before HUD/UI; sprite references preserved; primary scene depth retained");
}
