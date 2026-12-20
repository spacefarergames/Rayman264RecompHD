"""Generate a normal map for every active colour replacement without AI inference."""
from pathlib import Path
import argparse,json,shutil,zipfile
from PIL import Image
from hd_textures import normal_map_pixels,normal_map_hash,write_png

def prepare(pack,output,rtz):
 if output.exists() or rtz.exists():raise ValueError('Use new output paths')
 source=json.loads((pack/'rt64.json').read_text());colours=[e for e in source['textures'] if not e['path'].startswith('normals/')];keys={e['hashes']['rt64'] for e in colours};output.mkdir(parents=True);(output/'normals').mkdir();entries=list(colours)
 for i,e in enumerate(colours):
  rel=Path(e['path']);key=e['hashes']['rt64'];normal_key=normal_map_hash(key)
  assert normal_key not in keys and normal_key!='0000000000000000'
  target=output/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(pack/rel,target)
  with Image.open(pack/rel) as im:
   rgba=im.convert('RGBA');w,h,pixels=normal_map_pixels(rgba.width,rgba.height,rgba.tobytes())
  normal_path='normals/'+key+'.png';write_png(output/normal_path,w,h,pixels);entries.append({'path':normal_path,'hashes':{'rt64':normal_key}})
  if (i+1)%250==0:print('Generated',i+1,'normal maps',flush=True)
 source['textures']=entries;(output/'rt64.json').write_text(json.dumps(source,indent=2)+'\n')
 with zipfile.ZipFile(rtz,'w',zipfile.ZIP_STORED) as z:
  z.write(output/'rt64.json','rt64.json')
  for e in entries:z.write(output/e['path'],e['path'])
 with zipfile.ZipFile(rtz) as z:assert z.testzip() is None
 report=dict(colour_textures=len(colours),normal_maps=len(colours),max_normal_dimension=256,pack=str(output),rtz=str(rtz));print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pack',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--rtz',type=Path,required=True);a=p.parse_args();prepare(a.pack,a.output,a.rtz)
