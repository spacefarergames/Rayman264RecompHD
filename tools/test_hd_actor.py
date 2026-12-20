"""Checks the shipped model's native deformation bindings without a ROM/GPU."""
import json
import math
import unittest
from pathlib import Path
from prepare_hd_rayman import native_axes

ROOT = Path(__file__).resolve().parents[1]


class NativeModelBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((ROOT/'assets/models/rayman/rayman.r2hd.json').read_text())

    def test_bindings_are_complete_and_normalized(self):
        self.assertEqual(self.model['format'],2)
        self.assertEqual({p['name'] for p in self.model['profiles']},
                         {'body','scarf','foot','hand','head','hair_left','hair_right'})
        for p in self.model['profiles']:
            self.assertEqual(len(p['reference']),len(p['uvMask']))
            self.assertGreaterEqual(sum(p['uvMask']),4)
            for s in p['sections']:
                self.assertEqual(len(s['indices'])%3,0)
                self.assertTrue(all(0<=i<len(s['vertices']) for i in s['indices']))
                for v in s['vertices']:
                    self.assertAlmostEqual(sum(v['weights']),1,places=6)
                    self.assertTrue(all(0<=i<len(s.get('nativeReference',p['reference'])) for i in v['joints']))
                    self.assertTrue(all(math.isfinite(x) for x in v['position']+v['normal']+v['uv']))

    def test_native_translation_transfers_without_changing_hd_shape(self):
        delta = [32.5,-91.25,17.75]
        for p in self.model['profiles']:
            for s in p['sections']:
                for v in s['vertices'][::17]:
                    out = v['position'].copy()
                    for joint,weight in zip(v['joints'],v['weights']):
                        for k in range(3):
                            original = s.get('nativeReference',p['reference'])[joint][k]
                            out[k] += weight*((original+delta[k])-original)
                    for k in range(3):
                        self.assertAlmostEqual(out[k],v['position'][k]+delta[k],places=4)

    def test_equal_sized_parts_have_distinct_uv_identity(self):
        profiles = self.model['profiles']
        for a in profiles:
            for b in profiles:
                if a is b or len(a['reference'])!=len(b['reference']):
                    continue
                self.assertTrue(any(mask and any(abs(x-y)>.015 for x,y in zip(av[3:],bv[3:]))
                                    for mask,av,bv in zip(a['uvMask'],a['reference'],b['reference'])))

    def test_model_images_are_local_pngs(self):
        for name in self.model['textures']:
            self.assertEqual(Path(name).name,name)
            raw = (ROOT/'assets/models/rayman'/name).read_bytes()
            self.assertEqual(raw[:8],b'\x89PNG\r\n\x1a\n')

    def test_bindings_use_stable_vertex_loads(self):
        for p in self.model['profiles']:
            for section in p['sections']:
                if section.get('nativeReference'):continue
                for vertex in section['vertices']:
                    for joint in vertex['joints']:
                        self.assertTrue(p['uvMask'][joint],
                                        p['name']+' uses a reordered material vertex')

    def test_part_bounds_match_native_quantization(self):
        for p in self.model['profiles']:
            points = [v['position'] for s in p['sections'] for v in s['vertices']]
            for axis in range(3):
                self.assertAlmostEqual(min(v[axis] for v in points),min(v[axis] for v in p['reference']),places=4)
                self.assertAlmostEqual(max(v[axis] for v in points),max(v[axis] for v in p['reference']),places=4)

    def test_native_face_surfaces_drive_eye_and_mouth_materials(self):
        head=next(p for p in self.model['profiles'] if p['name']=='head')
        faces={s['sourceMesh']:s for s in head['sections'] if s.get('nativeReference')}
        self.assertEqual(set(faces),{3,7,11})
        self.assertFalse(any(section.get("nativeMaterial",False) for section in head["sections"]))
        self.assertEqual([len(faces[i]['nativeReference']) for i in (3,7,11)],[6,9,9])
        self.assertEqual([faces[i]['nativeSide'] for i in (3,7,11)],[0,1,-1])
        self.assertFalse(any(head['uvMask'][60:]))
        for section in faces.values():
            reference=section['nativeReference']
            for vertex in section['vertices'][::23]:
                for channel in (3,4):
                    base=sum(w*reference[j][channel] for j,w in zip(vertex['joints'],vertex['weights']))
                    moved=sum(w*(reference[j][channel]+5.25) for j,w in zip(vertex['joints'],vertex['weights']))
                    self.assertAlmostEqual(moved-base,5.25,places=5)

    def test_face_expression_scale_preserves_translation_and_fits_feature(self):
        head=next(p for p in self.model['profiles'] if p['name']=='head')
        for section in head['sections']:
            if not section.get('nativeReference'):continue
            reference=section['nativeReference'];vertices=section['vertices']
            for k in (0,2):
                native_span=max(v[k] for v in reference)-min(v[k] for v in reference)
                hd_span=max(v['position'][k] for v in vertices)-min(v['position'][k] for v in vertices)
                scale=section['nativeDeformationScale'][k]
                if not section.get("nativeMaterial"):self.assertAlmostEqual(scale*native_span,hd_span,places=4)
                center=sum(v[k] for v in reference)/len(reference)
                deltas=[17+.35*(v[k]-center) for v in reference]
                translation=sum(deltas)/len(deltas)
                for vertex in vertices[::13]:
                    offset=sum(w*(translation+scale*(deltas[j]-translation)) for j,w in zip(vertex['joints'],vertex['weights']))
                    expected=17+.35*scale*sum(w*(reference[j][k]-center) for j,w in zip(vertex['joints'],vertex['weights']))
                    self.assertAlmostEqual(offset,expected,places=4)

    def test_mouth_interior_keeps_its_own_cavity_teeth_and_tongue_atlas(self):
        from hd_textures import read_png_rgba
        head=next(p for p in self.model['profiles'] if p['name']=='head')
        mouth=next(s for s in head['sections'] if s['sourceMesh']==3)
        self.assertEqual(mouth['sourceMeshes'],[3,4,5,6])
        self.assertFalse(any(s['sourceMesh'] in (4,5,6) for s in head['sections']))
        width,height,pixels=read_png_rgba(ROOT/'assets/models/rayman'/self.model['textures'][mouth['texture']])
        red=white=0
        for v in mouth['vertices']:
            x=int((v['uv'][0]%1)*width)%width;y=int((v['uv'][1]%1)*height)%height
            r,g,b,a=pixels[(y*width+x)*4:(y*width+x)*4+4]
            red+=r>35 and r>g*1.5 and r>b*1.3
            white+=min(r,g,b)>170
        self.assertGreater(red,10);self.assertGreater(white,10)

    def test_jaw_rig_and_red_interior_are_separate_from_face_skin(self):
        head=next(p for p in self.model['profiles'] if p['name']=='head')
        self.assertEqual(len(head['jawPivot']),3)
        self.assertTrue(all(math.isfinite(v) for v in head['jawPivot']))
        skin=next(s for s in head['sections'] if s['sourceMesh']==1)
        mouth=next(s for s in head['sections'] if s['sourceMesh']==3)
        self.assertNotEqual(skin['texture'],mouth['texture'])
        self.assertGreater(sum(v.get('jawWeight',0)>.5 for v in skin['vertices']),50)
        self.assertGreater(sum(v.get('jawWeight',0)>.5 for v in mouth['vertices']),50)
        self.assertFalse(any(s.get('nativeMaterial',False) for s in head['sections']))

    def test_repeating_hair_uvs_sample_matching_yellow(self):
        from hd_textures import read_png_rgba
        hair=[p for p in self.model['profiles'] if p['name'].startswith('hair_')]
        colors=[]
        for part in hair:
            values=[]
            for section in part['sections']:
                width,height,pixels=read_png_rgba(ROOT/'assets/models/rayman'/self.model['textures'][section['texture']])
                for vertex in section['vertices']:
                    u,v=vertex['uv'];x=int((u%1)*width)%width;y=int((v%1)*height)%height
                    values.append(pixels[(y*width+x)*4:(y*width+x)*4+3])
            color=[sum(v[k] for v in values)/len(values) for k in range(3)]
            self.assertGreater(color[0],200);self.assertLess(color[2],80)
            colors.append(color)
        for k in range(3):self.assertLess(abs(colors[0][k]-colors[1][k]),20)

    def test_limb_axes_follow_native_joint_conventions(self):
        self.assertEqual(native_axes([1,0,0],'hand'),[0,0,1])
        self.assertEqual(native_axes([0,0,1],'foot'),[-1,0,0])


class TalkingJawTests(unittest.TestCase):
 def test_outer_head_skin_is_bound_to_native_mouth_surface(self):
  model=json.loads((Path(__file__).resolve().parents[1]/'assets/models/rayman/rayman.r2hd.json').read_text());head=next(p for p in model['profiles'] if p['name']=='head');vertices=[v for s in head['sections'] if s['sourceMesh']==1 for v in s['vertices']];jaw=[v for v in vertices if v.get('mouthWeight',0)>.0001]
  self.assertGreater(len(jaw),100);self.assertTrue(any(v.get('mouthWeight',0)==0 for v in vertices))
  for vertex in jaw:
   self.assertTrue(all(0<=j<6 for j in vertex['mouthJoints']));self.assertAlmostEqual(sum(vertex['mouthWeights']),1,places=6)

if __name__ == '__main__':
    unittest.main()
