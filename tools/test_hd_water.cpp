#include "common/rt64_hd_water.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main() {
 using namespace RT64::HD;
 std::array<WaterPosition,3> p{{{0,0,0},{4,0,0},{0,4,0}}};
 std::array<WaterUV,3> uv{{{0,0},{16,0},{0,8}}};
 auto contact=waterContact({1,1,.2f},p,uv);assert(contact.valid);
 assert(std::abs(contact.uv[0]-4)<1e-6f && std::abs(contact.uv[1]-2)<1e-6f);
 assert(std::abs(contact.metric[0]*16-1)<1e-6f && std::abs(contact.metric[2]*4-1)<1e-6f);
 auto moved=p;for(auto& point:moved){point[0]+=7;point[1]-=3;point[2]+=5;}
 auto translated=waterContact({8,-2,5.2f},moved,uv);assert(translated.valid);
 for(int i=0;i<2;++i)assert(std::abs(translated.uv[i]-contact.uv[i])<1e-6f);
 auto reversed=p;std::swap(reversed[1],reversed[2]);auto reverseUV=uv;std::swap(reverseUV[1],reverseUV[2]);
 auto other=waterContact({1,1,.2f},reversed,reverseUV);assert(other.valid);
 for(int i=0;i<3;++i)assert(std::abs(other.metric[i]-contact.metric[i])<1e-6f);
 assert(!waterContact({100,100,0},p,uv).valid);assert(!waterContact({1,1,3},p,uv).valid);
 auto degenerate=uv;degenerate[1]=degenerate[0];degenerate[2]=degenerate[0];assert(!waterContact({1,1,0},p,degenerate).valid);
 WaterMotion motion;assert(updateWaterMotion(motion,{0,0,0},0,1)==0);
 const float moving=updateWaterMotion(motion,{.3f,0,0},.1f,2);assert(moving>0);
 assert(updateWaterMotion(motion,{1,0,0},.15f,2)==moving);
 assert(updateWaterMotion(motion,{.3f,0,0},.2f,3)<moving);
 assert(updateWaterMotion(motion,{100,0,0},.3f,4)==0);
 puts("Water PASS: anchored UV contacts, physical ripple metric, range rejection and movement damping");
}
