#include "common/rt64_hd_normal_maps.h"
#include <cassert>
#include <cstdio>
int main() {
 using namespace RT64::HD;
 assert(normalMapHash(normalMapHash(0x12345678))==0x12345678);
 for(float sx:{120.0f,240.0f})for(float sy:{-60.0f,-120.0f}) {
  const auto p=normalProjection(1.3f,1.8f,.1f,-.04f,-1,sx,sy,160,120);assert(p.valid);
  for(float x:{-2.0f,1.0f})for(float y:{-1.0f,2.0f})for(float z:{-3.0f,-20.0f}) {
   const float w=-z,screenX=(1.3f*x+.1f*z)/w*sx+160,screenY=(1.8f*y-.04f*z)/w*sy+120;
   assert(std::abs((screenX-p.values[3])*w*p.values[0]-x)<1e-4f);
   assert(std::abs((screenY-p.values[4])*w*p.values[1]-y)<1e-4f);
   assert(std::abs(w*p.values[2]-z)<1e-4f);
  }
 }
 assert(!normalProjection(0,1,0,0,-1,160,-120,160,120).valid);
 assert(!normalProjection(1,1,0,0,0,160,-120,160,120).valid);
 puts("Normal mapping PASS: viewport-aware view reconstruction, namespaces and degenerate projection fallback");
}
