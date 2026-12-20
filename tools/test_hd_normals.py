import json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from hd_textures import normal_map_pixels,normal_map_hash,read_png_rgba,write_png
from generate_hd_normals import prepare
class NormalMapTests(unittest.TestCase):
 def test_flat_opaque_surface_has_unit_up_normal(self):
  w,h,p=normal_map_pixels(8,4,bytes([80,90,100,255])*32)
  self.assertEqual((w,h),(8,4));self.assertEqual(set(tuple(p[i:i+4]) for i in range(0,len(p),4)),{(128,128,255,190)})
 def test_ramp_tilts_against_increasing_height(self):
  p=bytes(c for y in range(8) for x in range(64) for c in [x*4,x*4,x*4,255]);w,h,p=normal_map_pixels(64,8,p)
  r,g,b,a=p[(4*w+32)*4:(4*w+32)*4+4];self.assertLess(r,128);self.assertEqual(g,128);self.assertGreater(b,245)
 def test_resolution_is_bounded_and_aspect_is_preserved(self):
  w,h,p=normal_map_pixels(1024,256,bytes([120,100,80,255])*(1024*256));self.assertEqual((w,h),(256,64));self.assertEqual(len(p),w*h*4)
 def test_transparent_texel_is_flat_and_rough(self):
  _,_,p=normal_map_pixels(3,1,bytes([80,90,100,255,0,0,0,0,120,90,80,255]));self.assertEqual(tuple(p[4:8]),(128,128,255,255))
 def test_namespace_is_deterministic_and_reversible(self):
  key='0123456789abcdef';self.assertNotEqual(normal_map_hash(key),key);self.assertEqual(normal_map_hash(normal_map_hash(key)),key)
 def test_scalar_embedded_python_matches_vectorized_generator(self):
  image=bytes(c for y in range(8) for x in range(32) for c in [x*7,y*27,(x+y)*5%255,255]);fast=normal_map_pixels(32,8,image)
  with patch.dict('sys.modules',{'numpy':None}):slow=normal_map_pixels(32,8,image)
  self.assertEqual(fast[:2],slow[:2]);self.assertLessEqual(max(abs(a-b) for a,b in zip(fast[2],slow[2])),1)
 def test_pack_has_colour_and_normal_entries_and_valid_rtz(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);source=d/'source';source.mkdir();write_png(source/'colour.png',4,4,bytes([80,90,100,255])*16)
   manifest={'configuration':{'hashVersion':5},'textures':[{'path':'colour.png','hashes':{'rt64':'0123456789abcdef'}}]};(source/'rt64.json').write_text(json.dumps(manifest));original=(source/'colour.png').read_bytes()
   result=prepare(source,d/'out',d/'out.rtz');self.assertEqual(result['normal_maps'],1);self.assertEqual((d/'out/colour.png').read_bytes(),original);self.assertEqual((source/'colour.png').read_bytes(),original)
   db=json.loads((d/'out/rt64.json').read_text());self.assertEqual(len(db['textures']),2)
   with zipfile.ZipFile(d/'out.rtz') as z:
    self.assertIsNone(z.testzip())
    for e in db['textures']:self.assertEqual(z.read(e['path']),(d/'out'/e['path']).read_bytes())
if __name__=='__main__':unittest.main()
