"""Prepare a separate edge-cleaned copy of every active replacement and its RTZ."""
import argparse,json,shutil,zipfile
from pathlib import Path
from PIL import Image
from hd_textures import clean_alpha_pixels

def prepare(pack,output,rtz):
 if output.exists() or rtz.exists():raise ValueError('Use new output paths; source pack is never overwritten')
 manifest=json.loads((pack/'rt64.json').read_text());output.mkdir(parents=True);changed=0
 for index,entry in enumerate(manifest['textures']):
  rel=Path(entry['path'])
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('Invalid manifest path')
  source=pack/rel;target=output/rel;target.parent.mkdir(parents=True,exist_ok=True)
  with Image.open(source) as image:
   rgba=image.convert('RGBA');a=rgba.getchannel('A');lo,hi=a.getextrema()
   if lo<255 and hi>0:
    pixels=bytearray(rgba.tobytes())
    if clean_alpha_pixels(rgba.width,rgba.height,pixels):
     Image.frombytes('RGBA',rgba.size,bytes(pixels)).save(target);changed+=1
    else:shutil.copy2(source,target)
   else:shutil.copy2(source,target)
  if (index+1)%200==0:print('Checked',index+1,'textures;',changed,'edge masks cleaned',flush=True)
 (output/'rt64.json').write_text(json.dumps(manifest,indent=2)+'\n')
 with zipfile.ZipFile(rtz,'w',zipfile.ZIP_STORED) as z:
  z.write(output/'rt64.json','rt64.json')
  for e in manifest['textures']:z.write(output/e['path'],e['path'])
 with zipfile.ZipFile(rtz) as verified:assert verified.testzip() is None
 report=dict(textures=len(manifest['textures']),edge_masks_cleaned=changed,dimensions='unchanged',pack=str(output),rtz=str(rtz))
 print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pack',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--rtz',type=Path,required=True);a=p.parse_args();prepare(a.pack,a.output,a.rtz)
