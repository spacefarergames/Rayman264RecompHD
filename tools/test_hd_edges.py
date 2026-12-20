import unittest
from hd_textures import clean_alpha_pixels
class EdgeCleanupTests(unittest.TestCase):
 def test_opaque_interior_is_unchanged(self):
  p=bytearray([0,0,0,255,255,255,255,255]);before=bytes(p)
  self.assertFalse(clean_alpha_pixels(2,1,p));self.assertEqual(bytes(p),before)
 def test_black_transparent_matte_gets_surface_colour(self):
  p=bytearray([0,0,0,0,40,180,30,255,0,0,0,0]);clean_alpha_pixels(3,1,p)
  self.assertEqual(p[:3],bytes([40,180,30]));self.assertEqual(p[8:11],bytes([40,180,30]))
  self.assertGreater(p[3],0);self.assertLess(p[7],255);self.assertEqual(p[3],p[11]);self.assertLessEqual(abs(sum(p[3::4])-255),1)
 def test_existing_soft_particle_alpha_is_preserved(self):
  p=bytearray([0,0,0,0,80,90,100,128,80,90,100,255]);alpha=bytes(p[3::4]);clean_alpha_pixels(3,1,p)
  self.assertEqual(bytes(p[3::4]),alpha)
 def test_empty_image_does_not_invent_pixels(self):
  p=bytearray(16);self.assertFalse(clean_alpha_pixels(2,2,p));self.assertEqual(p,bytearray(16))
if __name__=='__main__':unittest.main()
