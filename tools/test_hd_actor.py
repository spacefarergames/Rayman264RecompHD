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
        self.assertEqual(self.model['format'],1)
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
                    self.assertTrue(all(0<=i<len(p['reference']) for i in v['joints']))
                    self.assertTrue(all(math.isfinite(x) for x in v['position']+v['normal']+v['uv']))

    def test_native_translation_transfers_without_changing_hd_shape(self):
        delta = [32.5,-91.25,17.75]
        for p in self.model['profiles']:
            for s in p['sections']:
                for v in s['vertices'][::17]:
                    out = v['position'].copy()
                    for joint,weight in zip(v['joints'],v['weights']):
                        for k in range(3):
                            original = p['reference'][joint][k]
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

    def test_limb_axes_follow_native_joint_conventions(self):
        self.assertEqual(native_axes([1,0,0],'hand'),[0,0,1])
        self.assertEqual(native_axes([0,0,1],'foot'),[-1,0,0])


if __name__ == '__main__':
    unittest.main()
