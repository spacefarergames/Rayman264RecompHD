#include "common/rt64_hd_planar_shadow_math.h"
#include <cassert>
#include <cstdio>
int main() {
    using namespace RT64::HD;
    const std::array<ShadowPoint,3> floor{{{0,0,0},{4,0,0},{0,4,0}}};
    assert(shadowDistanceFade(true,35)==1);assert(shadowDistanceFade(false,35)==0);
    assert(shadowDistanceFade(false,0)==1);
    ShadowPoint p{};assert(projectShadow({1,1,2},floor,p));
    assert(std::abs(p.z)<1e-6f && std::abs(p.x-2.125f)<1e-6f && std::abs(p.y-.25f)<1e-6f);
    assert(!projectShadow({1,1,-1},floor,p));
    auto hull=shadowHull({{-1,-1,0},{2,-1,0},{2,2,0},{-1,2,0},{0,0,0},{2,2,0}});
    assert(hull.size()==4);
    auto clipped=clipShadow(hull,floor);assert(clipped.size()>=3);
    for(auto v:clipped)for(int k=0;k<3;++k)assert(shadowSide(floor[k],floor[(k+1)%3],v)>=-1e-6f);
    assert(clipShadow({{10,10,0},{11,10,0},{10,11,0}},floor).empty());
    auto ramp=clipShadow({{-1,0,0,0},{1,0,0,1},{1,1,0,1}},floor);
    bool feather=false;for(auto v:ramp)if(std::abs(v.x)<1e-6f && v.a>.1f && v.a<.9f)feather=true;
    assert(feather);
    auto reversed=floor;std::swap(reversed[1],reversed[2]);assert(clipShadow(hull,reversed).size()==clipped.size());
    assert(shadowHull({{0,0,0},{1,0,0},{2,0,0}}).empty());
    auto slope=floor;slope[1].z=1;slope[2].z=1;assert(projectShadow({1,1,2},slope,p));assert(std::abs(p.z-(p.x+p.y)/4)<1e-5f);
    puts("Planar shadows PASS: directional projection, slopes, ground clipping, feather coverage and degenerate rejection");
}
