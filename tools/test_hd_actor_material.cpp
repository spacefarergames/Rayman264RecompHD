#include "common/rt64_hd_actor_material.h"
#include <cassert>
#include <cstdio>
int main() {
    using C=interop::ColorCombiner;
    for(float amount:{0.0f,.3f,1.0f})assert(RT64::HD::actorDeformationOffset(17.0f,17.0f,amount)==17.0f);
    assert(RT64::HD::actorDeformationOffset(21.0f,17.0f,0)==17.0f);
    assert(RT64::HD::actorDeformationOffset(21.0f,17.0f,1)==21.0f);
    const auto iris=RT64::HD::actorEyeUV(12.4060612f,18.4372177f,32,32);
    assert(iris[0]>15 && iris[0]<17 && iris[1]>15 && iris[1]<17);
    const auto upper=RT64::HD::actorEyeUV(16,31,32,32),lower=RT64::HD::actorEyeUV(16,0,32,32);
    assert(upper[1]>lower[1] && upper[1]<26 && lower[1]>=2);
    assert(RT64::HD::actorPngSampler()==NATIVE_SAMPLER_WRAP_WRAP);
    const auto material=RT64::HD::actorMaterialCombiner();
    for(bool second:{false}) {
        assert(material.decodeColorInput(0,second)==C::C_TEXEL0);
        assert(material.decodeColorInput(2,second)==C::C_SHADE);
        assert(material.decodeAlphaInput(0,second)==C::A_TEXEL0);
        assert(material.decodeAlphaInput(2,second)==C::A_PRIMITIVE);
        for(unsigned i=0;i<4;++i)assert(material.decodeAlphaInput(i,second)!=C::A_SHADE);
    }
    assert(material.decodeColorInput(3,true)==C::C_COMBINED);
    assert(material.decodeAlphaInput(3,true)==C::A_COMBINED);
    interop::OtherMode mode{};mode.H=G_CYC_2CYCLE;
    assert(RT64::HD::actorUsesPrimitiveAlpha(material,mode));
    const C fogOpacityBug{0x00121824U,0xFF33FFFFU};
    assert(!RT64::HD::actorUsesPrimitiveAlpha(fogOpacityBug,mode));
    const auto single=RT64::HD::actorMaterialCombiner(false);
    assert(single.decodeColorInput(0,true)==C::C_TEXEL0);
    assert(single.decodeColorInput(2,true)==C::C_SHADE);
    assert(single.decodeAlphaInput(2,true)==C::A_PRIMITIVE);
    const std::vector<uint32_t> faces{0,1,2,3,4,5,0,3,6};
    const std::vector<uint16_t> worlds{1,1,1,2,2,2,3};
    const auto retained=RT64::HD::actorRetainedTriangles(faces,worlds,0,3,[](auto w){return w==1;});
    assert((retained==std::vector<uint32_t>{3,4,5,0,3,6}));
    const auto allNative=RT64::HD::actorRetainedTriangles(faces,worlds,0,3,[](auto){return false;});
    assert(allNative==faces);
    const auto supported=RT64::HD::actorRetainedTriangles(faces,worlds,0,2,[](auto){return true;});
    assert(supported.empty());
    std::array<uint8_t,4096> tmem{};
    std::fill(tmem.begin(),tmem.begin()+2048,0x11);
    const auto palette=[&](unsigned r,unsigned g,unsigned b,bool opaque=true){unsigned c=(r<<11)|(g<<6)|(b<<1)|opaque;tmem[2056]=uint8_t(c>>8);tmem[2057]=uint8_t(c);};
    palette(31,14,24);assert(RT64::HD::actorPinkPalette(tmem.data(),4,0,0,32,32));
    palette(3,14,29);assert(!RT64::HD::actorPinkPalette(tmem.data(),4,0,0,32,32));
    palette(31,31,31);assert(!RT64::HD::actorPinkPalette(tmem.data(),4,0,0,32,32));
    palette(31,14,24,false);assert(!RT64::HD::actorPinkPalette(tmem.data(),4,0,0,32,32));
    const std::vector<std::array<float,5>> jawReference{{-5,0,2,0,0},{5,0,2,0,0},{-5,0,4,0,0},{5,0,4,0,0},{0,0,3,0,0},{0,0,3,0,0}};
    const std::vector<uint32_t> jawActual{0,1,2,3,4,5};std::vector<float> positions;
    for(const auto& v:jawReference)positions.insert(positions.end(),v.begin(),v.begin()+3);
    assert(std::abs(RT64::HD::actorJawAngle(jawReference,jawActual,positions)-.09f)<1e-6f);
    positions[2]-=2;const float opening=RT64::HD::actorJawAngle(jawReference,jawActual,positions);assert(opening>.4f && opening<.5f);
    for(size_t i=2;i<positions.size();i+=3)positions[i]+=100;assert(std::abs(opening-RT64::HD::actorJawAngle(jawReference,jawActual,positions))<1e-6f);
    const auto jaw=RT64::HD::actorJawPosition({0,-3,1},{0,0,2},.4f);assert(jaw[2]<1);
    const auto shifted=RT64::HD::actorJawPosition({10,17,31},{10,20,32},.4f);for(int k=0;k<3;++k)assert(std::abs(shifted[k]-jaw[k]-(k==0?10:k==1?20:30))<1e-5f);
    palette(28,19,12);assert(RT64::HD::actorTextureMouthOpen(tmem.data(),G_IM_FMT_CI,G_IM_SIZ_4b,4,0,0,16,16)==0);
    palette(18,2,3);assert(RT64::HD::actorTextureMouthOpen(tmem.data(),G_IM_FMT_CI,G_IM_SIZ_4b,4,0,0,16,16)>.9f);
    palette(31,31,31);assert(RT64::HD::actorTextureMouthOpen(tmem.data(),G_IM_FMT_CI,G_IM_SIZ_4b,4,0,0,16,16)==0);
    puts("Actor material PASS: textured RGB and material alpha are independent of fog alpha");
}
