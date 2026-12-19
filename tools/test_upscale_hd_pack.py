"""Pack installation contracts, including resuming a partially completed AI pass."""
import json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import upscale_hd_pack

class UpscalePackTests(unittest.TestCase):
 def run_pass(self,resume):
  with tempfile.TemporaryDirectory() as directory:
   game=Path(directory);hd=game/'hd';pack=hd/'pack';(pack/'textures').mkdir(parents=True)
   original={};entries=[]
   for i,alpha in enumerate([0,128,255]):
    name=f'{i:016x}.png';p=pack/'textures'/name;Image.new('RGBA',(3,5),(60,100,140,alpha)).save(p);original[name]=p.read_bytes();entries.append(dict(path='textures/'+name,hashes={'rt64':f'{i:016x}'}))
   (pack/'rt64.json').write_text(json.dumps(dict(textures=entries)))
   argv=['upscale_hd_pack.py','--game',str(game)]
   if resume:
    import shutil
    backup=hd/'backup-before-2x-contract';shutil.copytree(pack,backup/'pack');stage=hd/'upscale-2x-contract';(stage/'output').mkdir(parents=True)
    Image.new('RGB',(6,10),(80,120,160)).save(stage/'output'/entries[0]['path'].split('/')[-1]);argv+=['--resume',str(stage)]
   def inference(command,**kwargs):
    inputs=Path(command[command.index('-i')+1]);outputs=Path(command[command.index('-o')+1])
    for source in inputs.glob('*.png'):
     with Image.open(source) as image:Image.new('RGBA',tuple(x*2 for x in image.size),(80,120,160,255)).save(outputs/source.name)
   with patch.object(sys,'argv',argv),patch.object(upscale_hd_pack.subprocess,'run',side_effect=inference):upscale_hd_pack.main()
   backups=list(hd.glob('backup-before-2x-*'));self.assertEqual(len(backups),1)
   for entry in entries:
    relative=entry['path'];self.assertEqual((backups[0]/'pack'/relative).read_bytes(),original[Path(relative).name])
    with Image.open(pack/relative) as image:self.assertEqual(image.size,(6,10))
   with zipfile.ZipFile(hd/'Rayman2-HD.rtz') as archive:
    for entry in entries:self.assertEqual(archive.read(entry['path']),(pack/entry['path']).read_bytes())
 def test_new_pass_installs_outputs_and_keeps_original_backup(self):self.run_pass(False)
 def test_resume_installs_into_live_pack_and_keeps_original_backup(self):self.run_pass(True)
if __name__=='__main__':unittest.main()
