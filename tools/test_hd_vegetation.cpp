#include "common/rt64_hd_vegetation.h"
#include "common/rt64_hd_compatibility.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main() {
 using namespace RT64::HD;
 const auto* grass=plantProfile(0x76659a4c79f8c12eULL);assert(grass&&grass->kind==PlantKind::Grass);
 const auto* fern=plantProfile(0x0df8ae1be790c700ULL);assert(fern&&fern->kind==PlantKind::Fern&&fern->width==128&&fern->height==32);
 assert(!plantProfile(0x058dcade1228f21ULL)); // Green carved stone is not vegetation.
 auto a=plantColor(*grass,7.25f,11.5f),b=plantColor(*grass,7.25f+grass->width,11.5f-grass->height);
 for(int c=0;c<4;++c)assert(std::abs(a[c]-b[c])<0.001f);
 assert(leafyPixel({50,100,40,255}));assert(!leafyPixel({50,100,40,0}));assert(!leafyPixel({95,100,98,255}));assert(!leafyPixel({90,60,30,255}));
 auto calm=curvedBlade(.3f,.02f,.12f,0,0,0),wind=curvedBlade(.3f,.02f,.12f,.8f,-.7f,0),bent=curvedBlade(.3f,.02f,.12f,.8f,-.7f,1);
 assert(calm[0].sideways==wind[0].sideways&&calm[0].forward==wind[0].forward&&calm[0].height==wind[0].height);
 assert(wind[2].sideways!=calm[2].sideways&&wind[2].forward!=calm[2].forward);
 assert(wind[2].halfWidth>0&&wind[2].halfWidth<wind[1].halfWidth);
 for(const auto& p:bent)assert(p.height>=0);
 DeviceProbe laptop;laptop.integrated=true;laptop.unifiedMemory=true;laptop.dedicatedBytes=512ULL<<20;
 DeviceProbe desktop;desktop.dedicatedBytes=8ULL<<30;
 assert(recommendCompatibility(laptop));assert(!recommendCompatibility(desktop));
 assert(chooseCompatibility(0,true));assert(!chooseCompatibility(2,true));assert(chooseCompatibility(1,false));assert(chooseCompatibility(2,false,false));
 puts("Vegetation/compatibility PASS: UV wrapping, cutout/stone masks, anchored curved blades and GPU fallback policy");
}
