#include "common/rt64_hd_actor_material.h"
#include <cassert>
#include <cstdio>
int main() {
    using C=interop::ColorCombiner;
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
    puts("Actor material PASS: textured RGB and material alpha are independent of fog alpha");
}
