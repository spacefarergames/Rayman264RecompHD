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
    puts("Actor material PASS: textured RGB and material alpha are independent of fog alpha");
}
