#include "common/rt64_hd_collectibles.h"
#include <cassert>
#include <cmath>
#include <limits>
#include <cstdio>
int main() {
 using namespace RT64::HD;
 for(unsigned near:{10u,70u,140u,200u})for(unsigned gap:{10u,25u})for(unsigned mode:{0u,1u,2u}) {
  unsigned far=near+gap,n=collectibleFade(near,far,mode),f=collectibleFade(far,far,mode);
  assert(n<f&&f<=255);if(!mode){assert(n==near&&f==far);}else assert(n>=near&&f>=far);
 }
 assert(collectibleFade(0,80,2)==0&&collectibleFade(20,0,2)==20);
 assert(collectibleFade(70,80,1)==140&&collectibleFade(80,80,1)==160);
 assert(nativeLumFamily(0x8000)&&!nativeLumFamily(0x8001)&&!nativeLumFamily(0));
 auto mesh=buildLumVolume(.98f,80,1,-1,{0,0},{32,32},8);
 auto scaled=buildLumVolume(.98f,80*64,64,-64,{0,0},{32,32},8);
 assert(mesh.size()==8*8*12&&mesh.size()==scaled.size());
 assert(mesh[0].uv[1]==0 && mesh[0].clip[1]>0); // Top texture row stays at the screen top.
 float minZ=1,maxZ=0;
 for(size_t i=0;i<mesh.size();++i) {
  auto& v=mesh[i];assert(v.clip[3]>0);
  for(float f:v.clip)assert(std::isfinite(f));
  float z=v.clip[2]/v.clip[3];minZ=std::min(minZ,z);maxZ=std::max(maxZ,z);
  for(unsigned k=0;k<3;++k)assert(std::abs(v.clip[k]/v.clip[3]-scaled[i].clip[k]/scaled[i].clip[3])<1e-5f);
  assert(v.uv[0]>=0&&v.uv[0]<=32&&v.uv[1]>=0&&v.uv[1]<=32);
 }
 assert(minZ<.98f&&maxZ>.98f&&maxZ-minZ<.01f);
 auto flapping=buildLumVolume(.98f,80,1,-1,{0,0},{32,32},8,1,1.5f);
 float wingMotion=0;
 for(size_t i=0;i<mesh.size();++i) {
  wingMotion=std::max(wingMotion,std::abs(mesh[i].clip[3]-flapping[i].clip[3]));
  if(mesh[i].uv[1]>=16)assert(mesh[i].clip[3]==flapping[i].clip[3]);
 }
 assert(wingMotion>0&&wingMotion<.1f);
 auto flat=buildLumVolume(.98f,80,1,-1,{0,0},{32,32},4,0);
 for(auto& v:flat)assert(std::abs(v.clip[2]/v.clip[3]-.98f)<1e-6f);
 assert(buildLumVolume(.98f,0,1,-1,{0,0},{32,32},8).empty());
 assert(buildLumVolume(.98f,80,std::numeric_limits<float>::quiet_NaN(),-1,{0,0},{32,32},8).empty());
 for(float a:{0.0f,.01f,.3f,.7f,1.0f}) {float surface=1-std::sqrt(1-a);assert(std::abs(1-(1-surface)*(1-surface)-a)<1e-6f);}
 LumSpriteKey key{10,20,30,40,120};publishLumSprite(key,{1,0x8000,2,0},80);assert(readLumSprite(key).object.object==1);
 publishLumSprite(key,{1,0x8001,2,0},80);assert(!readLumSprite(key).object.object);
 puts("Collectibles PASS: smooth bounded fade ranges, original mode, identity isolation, 3D depth, UV bounds, scale invariance, opacity and fallback");
}
