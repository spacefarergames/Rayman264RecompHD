"""Regenerate reviewed vegetation constants; no image libraries are needed at build time."""
import argparse,json
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=Path('lib/rt64/src/common/rt64_hd_vegetation_profiles.h'));args=parser.parse_args()
data=json.loads(Path('assets/hd-vegetation.json').read_text())
lines=['#pragma once\n#include <array>\n#include <cstdint>\nnamespace RT64 { namespace HD {\nenum class PlantKind : uint8_t {Grass,Broadleaf,Fern};\nstruct PlantProfile {uint64_t hash;PlantKind kind;uint16_t width,height;std::array<std::array<uint8_t,4>,256> colors;};\n']
items=sorted(data['materials'],key=lambda p:p['hash']);lines.append('inline constexpr std::array<PlantProfile,'+str(len(items))+'> PlantProfiles = {{\n')
for item in items:
 kind={'grass':'Grass','broadleaf':'Broadleaf','fern':'Fern'}[item['kind']]
 lines.append('{0x'+item['hash']+'ULL,PlantKind::'+kind+','+str(item['width'])+','+str(item['height'])+',{{\n')
 for row in range(16):lines.append(','.join('{'+','.join(map(str,c))+'}' for c in item['palette'][row*16:(row+1)*16])+(',' if row<15 else '')+'\n')
 lines.append('}}},\n')
lines.append('}};\n} }\n');args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(''.join(lines),encoding='utf-8',newline='\n');print('Generated',len(items),'reviewed material profiles')
