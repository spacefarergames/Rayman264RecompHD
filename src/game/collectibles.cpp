// Collectible rendering probes and visual-distance adapters for the USA engine.
// All hooks run on the game thread; object pointers are validated before reads.
#include "recomp.h"
#include "common/rt64_hd_collectibles.h"
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <set>
#include <tuple>
static bool valid(uint32_t p,uint32_t size=0x80) {return p>=0x80000000u && p<=0x80800000u-size && !(p&3);}
static uint32_t word(uint8_t* rdram,uint32_t p,int off=0){return uint32_t(MEM_W(off,(gpr)(int32_t)p));}
static thread_local uint32_t renderedObject=0;
struct SpriteScope {uint32_t start=0;RT64::HD::CollectibleObject object;};
static thread_local SpriteScope spriteScope;
static float loadFloat(uint8_t* rdram,uint32_t p){auto bits=word(rdram,p);float f;std::memcpy(&f,&bits,4);return f;}
static FILE* research() {static FILE* f=[]()->FILE* {const char* p=std::getenv("RAYMAN2_COLLECTIBLE_RESEARCH");return p?std::fopen(p,"w"):nullptr;}();return f;}
static uint32_t standard(uint8_t* r,uint32_t so) {
 for(unsigned i=0;i<12 && valid(so);++i) {
  if(word(r,so)==2) {uint32_t engine=word(r,so,4);if(!valid(engine))return 0;uint32_t s=word(r,engine,4);return valid(s)?s:0;}
  so=word(r,so,0x1c);
 }
 return 0;
}
struct ObjectScope {uint32_t object,start[2];};
static thread_local std::vector<ObjectScope> objectScopes;
static RT64::HD::CollectibleObject identity(uint8_t* rdram,uint32_t so) {
 auto stdgame=standard(rdram,so);if(!stdgame)return {};
 auto owner=word(rdram,stdgame,8);if(!valid(owner))return {};
 auto engine=word(rdram,owner,4);if(!valid(engine))return {};
 return {owner,word(rdram,stdgame),word(rdram,stdgame,4),0};
}
extern "C" void r2_collectible_object(uint8_t* rdram,gpr object) {
 if(!RT64::HD::lumModels.load()&&!research()){renderedObject=0;return;}
 renderedObject=uint32_t(object);objectScopes.push_back({renderedObject,{word(rdram,0x800c8c28),word(rdram,0x800c8c2c)}});
}
extern "C" void r2_collectible_object_end(uint8_t* rdram) {
 if(objectScopes.empty())return;auto scope=objectScopes.back();objectScopes.pop_back();auto id=identity(rdram,scope.object);
 if(research())for(unsigned list=0;list<2;++list) {
  uint32_t start=scope.start[list],end=word(rdram,0x800c8c28+list*4);
  if(!valid(start,8)||!valid(end,0)||end<start||end-start>0x10000)continue;
  for(uint32_t p=start;p+8<=end;p+=8) {
   auto a=word(rdram,p),b=word(rdram,p,4);
   if((a&0xffff0000u)==0x01020000u && valid(b,64))RT64::HD::publishCollectibleMatrix(b,id);
  }
 }
 renderedObject=objectScopes.empty()?0:objectScopes.back().object;
}
extern "C" void r2_collectible_sprite(uint8_t* rdram,recomp_context* ctx) {
 if(!RT64::HD::lumModels.load()&&!research()){spriteScope={};return;}
 if(MEM_BU(0,(gpr)(int32_t)0x800e5d43)!=9){spriteScope={};return;}
 spriteScope={uint32_t(ctx->r4),identity(rdram,renderedObject)};
 auto* f=research();if(!f)return;
 const auto so=renderedObject,desc=uint32_t(ctx->r5),stdgame=standard(rdram,so);
 if(!valid(desc))return;const auto material=word(rdram,desc);
 static std::set<std::tuple<uint32_t,uint32_t,uint32_t>> seen;
 if(seen.size()>1024||!seen.emplace(so,material,stdgame).second)return;
 fprintf(f,"sprite so=%08x std=%08x desc=%08x mat=%08x ra=%08x",so,stdgame,desc,material,uint32_t(ctx->r31));
 if(stdgame)for(unsigned i=0;i<0x30;i+=4)fprintf(f," s%02x=%08x",i,word(rdram,stdgame,i));
 if(valid(so))for(unsigned i=0;i<0x3c;i+=4)fprintf(f," o%02x=%08x",i,word(rdram,so,i));
 if(valid(material))for(unsigned i=0;i<0x30;i+=4)fprintf(f," m%02x=%08x",i,word(rdram,material,i));
 fprintf(f,"\n");fflush(f);
}
extern "C" void r2_collectible_sprite_end(uint8_t* rdram,recomp_context* ctx) {
 const uint32_t start=spriteScope.start,end=uint32_t(ctx->r2);
 if(!valid(start,8)||!valid(end,0)||end<start||end-start>0x10000)return;
 int depth=-1;float w=loadFloat(rdram,uint32_t(ctx->r29)+0x54);
 auto stdgame=standard(rdram,spriteScope.object.object);
 // The native per-object frame counter stops with its simulation and resets on
 // respawn. It drives shallow wing articulation alongside the original frames.
 const float pose=stdgame?float(word(rdram,stdgame,0x14)%900)*(.2094395102f)+float(spriteScope.object.instance%17)*.37f:0;
 for(uint32_t p=start;p+8<=end;p+=8) {
  auto a=word(rdram,p),b=word(rdram,p,4);
  if((a>>24)==0xee)depth=(b>>16)&0x7fff;
  if(depth<0)continue;
  if((a>>24)==0xe4) {
   RT64::HD::LumSpriteKey key{int32_t((b>>12)&4095),int32_t(b&4095),int32_t((a>>12)&4095),int32_t(a&4095),depth};
   RT64::HD::publishLumSprite(key,spriteScope.object,w,pose);
  }else if(a==0x64000002 && p+24<=end) {
   auto c=word(rdram,p,8),d=word(rdram,p,12);
   RT64::HD::LumSpriteKey key{int16_t(c>>16),int16_t(c&65535),int16_t(d>>16),int16_t(d&65535),depth};
   RT64::HD::publishLumSprite(key,spriteScope.object,w,pose);
  }
 }
}
extern "C" gpr r2_collectible_fade(uint8_t* rdram,gpr object,gpr value,int far) {
 if(auto* f=research()) {
  static std::set<std::pair<uint32_t,int>> seen;auto so=uint32_t(object),s=standard(rdram,so);
  if(s && seen.size()<1024 && seen.emplace(so,far).second) {fprintf(f,"fade so=%08x std=%08x far=%d value=%u",so,s,far,unsigned(value));for(unsigned i=0;i<0x30;i+=4)fprintf(f," s%02x=%08x",i,word(rdram,s,i));auto owner=word(rdram,s,8);auto engine=valid(owner)?word(rdram,owner,4):0;
  if(valid(engine))for(unsigned i=0;i<0x2c;i+=4)fprintf(f," e%02x=%08x",i,word(rdram,engine,i));
  auto fam=valid(engine)?word(rdram,engine,0x20):0;
  if(valid(fam))for(unsigned i=0;i<0x18;i+=4)fprintf(f," a%02x=%08x",i,word(rdram,fam,i));
  fprintf(f,"\n");fflush(f);}
 }
 // These are render-only actor/prop fade limits; simulation and sector
 // activation keep their native distances. Zero retains native special cases.
 auto s=standard(rdram,uint32_t(object));unsigned limit=s?MEM_BU(0x27,(gpr)(int32_t)s):80;
 return RT64::HD::collectibleFade(uint32_t(value)&255,limit,RT64::HD::collectibleRange.load());
}
