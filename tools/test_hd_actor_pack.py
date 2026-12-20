import unittest,json,hashlib,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from prepare_hd_rayman import read_glb
class ActorPackTests(unittest.TestCase):
 def test_all_requested_actors_have_valid_animation_cages(self):
  for name in ['globox','henchman','razorbeard','ly']:
   folder=ROOT/'assets/models'/name;model=json.loads((folder/'model.r2hd.json').read_text());self.assertEqual(model['actor'],name);self.assertEqual(model['format'],2);self.assertTrue(any(p['name']=='body' for p in model['profiles']));self.assertLessEqual(len(model['textures']),32)
   for texture in model['textures']:self.assertEqual((folder/texture).read_bytes()[:8],b'\x89PNG\r\n\x1a\n')
   for profile in model['profiles']:
    self.assertGreaterEqual(sum(profile['uvMask']),4)
    for section in profile['sections']:
     self.assertTrue(all(0<=i<len(section['vertices']) for i in section['indices']))
     for vertex in section['vertices']:
      self.assertEqual(len(vertex['joints']),4);self.assertAlmostEqual(sum(vertex['weights']),1,places=6)
      self.assertTrue(all(0<=j<len(profile['reference']) for j in vertex['joints']))
      self.assertTrue(all(math.isfinite(x) for x in vertex['position']+vertex['normal']+vertex['uv']))
 def test_source_versions_are_recorded_for_reproducible_binding(self):
  for name in ['globox','henchman','razorbeard','ly']:
   binding=json.loads((ROOT/'assets/models'/(name+'-native-bindings.json')).read_text());source=ROOT/'assets/models'/(name+'-source.glb');self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),binding['sourceSHA256']);self.assertNotIn('capture',binding)
 def test_visible_source_geometry_is_retained_except_declared_facial_variants(self):
  for name in ['globox','henchman','razorbeard','ly']:
   model=json.loads((ROOT/'assets/models'/name/'model.r2hd.json').read_text());binding=json.loads((ROOT/'assets/models'/(name+'-native-bindings.json')).read_text());doc,binary=read_glb(ROOT/'assets/models'/(name+'-source.glb'));expected=0
   for i,mesh in enumerate(doc['meshes']):
    if i in binding.get('nativeFaceMeshes',[]):continue
    for p in mesh['primitives']:
     alpha=doc['materials'][p.get('material',0)].get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])[3]
     if alpha>.001:expected+=doc['accessors'][p['indices']]['count']//3
   actual=sum(len(s['indices'])//3 for p in model['profiles'] for s in p['sections']);self.assertEqual(expected,actual+model.get("retainedNativeTriangles",0),name)
 def test_razorbeard_face_stays_native_until_a_full_adapter_is_available(self):
  model=json.loads((ROOT/'assets/models/razorbeard/model.r2hd.json').read_text())
  self.assertEqual(model['anchorProfile'],'hat')
  self.assertEqual([p['name'] for p in model['profiles'] if p['sections']],['hat'])
  self.assertEqual(next(p for p in model['profiles'] if p['name']=='body')['sections'],[])
  self.assertGreater(model['retainedNativeTriangles'],0)
 def test_association_envelope_contains_native_extremities_with_margin(self):
  import numpy as np
  for name in ['globox','henchman','razorbeard','ly']:
   binding=json.loads((ROOT/'assets/models'/(name+'-native-bindings.json')).read_text());model=json.loads((ROOT/'assets/models'/name/'model.r2hd.json').read_text())
   def points(part):
    p=np.array(part['reference'])[:,:3];return (np.column_stack((p,np.ones(len(p))))@np.array(part['nativeMatrix']).reshape(4,4))[:,:3]
   body=points(binding['parts'][0]);center=body.mean(0);radius=np.linalg.norm(body-center,axis=1).max()
   for part in binding['parts']:self.assertLess(np.linalg.norm(points(part).mean(0)-center),radius*model['associationRadius']*.8,(name,part['name']))
 def test_native_part_translation_is_preserved_by_weights(self):
  for name in ['globox','henchman','razorbeard','ly']:
   model=json.loads((ROOT/'assets/models'/name/'model.r2hd.json').read_text())
   for p in model['profiles']:
    for s in p['sections']:
     for v in s['vertices'][::41]:self.assertAlmostEqual(sum(w*13.75 for w in v['weights']),13.75,places=5)
 def test_globox_facial_deformation_retains_eyes_and_torso_anchor(self):
  model=json.loads((ROOT/'assets/models/globox/model.r2hd.json').read_text());body=next(p for p in model['profiles'] if p['name']=='body');vertices=[v for section in body['sections'] for v in section['vertices']]
  self.assertEqual(set(body['nativeRetainedDrawVertices']),{14,24});self.assertTrue(all(body['uvMask'][:79]));self.assertFalse(any(body['uvMask'][79:]));self.assertEqual(body['commonAnchorMaxZ'],0)
  self.assertTrue(any(v.get('deformationWeight',0)>.9 for v in vertices));self.assertTrue(any(v.get('deformationWeight',0)==0 for v in vertices));self.assertFalse(any(section.get('nativeMaterial') for section in body['sections']))
 def test_guard_trousers_and_boots_are_upright_in_reference_pose(self):
  import numpy as np
  binding=json.loads((ROOT/'assets/models/henchman-native-bindings.json').read_text());parts={p['name']:p for p in binding['parts']};up=np.array(binding['nativeUp'])
  for name in ['hips','leg_left','leg_right','foot_left','foot_right']:
   part=parts[name];m=np.array(part['nativeMatrix']).reshape(4,4);axis=part['axes'][:3].index(1);direction=m[axis,:3]*part['axes'][axis+3];direction/=np.linalg.norm(direction);self.assertGreater(float(up@direction),.8,name)
  self.assertEqual(len(parts['hips']['reference']),18)
  self.assertEqual(len(parts['leg_left']['reference']),15)
  self.assertEqual(len(parts['foot_left']['reference']),38)
  self.assertEqual(len(parts['arm_left']['reference']),26)
  self.assertEqual(len(parts['hand_left']['reference']),24)
  model=json.loads((ROOT/'assets/models/henchman/model.r2hd.json').read_text());hips=next(p for p in model['profiles'] if p['name']=='hips');self.assertGreater(sum(len(s['indices'])//3 for s in hips['sections'] if s['sourceMesh']==7),500)
 def test_ly_eyes_follow_native_material_without_replacing_head_on_blinks(self):
  model=json.loads((ROOT/'assets/models/ly/model.r2hd.json').read_text());head=next(p for p in model['profiles'] if p['name']=='head')
  self.assertEqual([s['sourceMesh'] for s in head['sections'] if s.get('nativeMaterial')],[6,7])
  self.assertFalse(any(s['sourceMesh'] in [8,9] for s in head['sections']))
  self.assertTrue(all(head['uvMask'][:38]));self.assertFalse(any(head['uvMask'][38:]));self.assertEqual(head['maxVertices'],160)
if __name__=='__main__':unittest.main()
