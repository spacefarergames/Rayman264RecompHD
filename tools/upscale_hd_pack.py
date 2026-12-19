"""Double an existing HD pack with Upscayl Lite, preserve alpha, and rebuild RTZ."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, time, zipfile
from PIL import Image

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--game',type=Path,required=True)
    ap.add_argument('--resume',type=Path,help='Resume an uninstalled staging directory')
    args=ap.parse_args(); game=args.game.resolve(); hd=game/'hd'; pack=hd/'pack'
    stamp=args.resume.name.removeprefix('upscale-2x-') if args.resume else time.strftime('%Y%m%d-%H%M%S')
    backup=hd/('backup-before-2x-'+stamp);stage=hd/('upscale-2x-'+stamp);output=stage/'output'
    if args.resume:
        if args.resume.resolve()!=stage.resolve() or not (backup/'pack/rt64.json').is_file():raise ValueError('Invalid resume directory')
        if (stage/'report.json').exists():raise ValueError('This pass is already installed')
    else:
        backup.mkdir();shutil.copytree(pack,backup/'pack')
        for name in ['Rayman2-HD.rtz','state.json']:
            if (hd/name).exists():shutil.copy2(hd/name,backup/name)
    output.mkdir(parents=True,exist_ok=True);files=sorted((backup/'pack/textures').glob('*.png'))
    original={};groups={}
    for p in files:
        with Image.open(p) as im:
            original[p.name]=im.size;key=(im.size,hashlib.sha256(im.convert('RGB').tobytes()).hexdigest())
        groups.setdefault(key,[]).append(p.name)
    inputs=stage/'unique-input';inputs.mkdir(exist_ok=True);representatives={};pending=0
    for key,names in groups.items():
        representative=None
        for name in names:
            try:
                with Image.open(output/name) as im:
                    if im.size==tuple(v*2 for v in original[name]):im.load();representative=name;break
            except (OSError,ValueError):pass
        if representative is None:
            representative=names[0];shutil.copy2(backup/'pack/textures'/representative,inputs/representative);pending+=1
        for name in names:representatives[name]=representative
    print(f'{len(files)} PNGs, {len(groups)} unique colour images, {pending} remaining inference jobs. Backup: {backup}',flush=True)
    command=[str(game/'upscayl/bin/upscayl-bin.exe'),'-i',str(inputs),'-o',str(output),'-m',str(game/'upscayl/models'),'-n','upscayl-lite-4x','-z','4','-s','2','-t','128','-j','1:1:2','-f','png']
    if pending:
        with (stage/'upscayl-resumed.log').open('w') as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    # Snapshot representatives: restoring each alpha variant must not alter the
    # colour source used for another variant with identical RGB data.
    shared=stage/'shared-results';shared.mkdir(exist_ok=True)
    for name in set(representatives.values()):shutil.copy2(output/name,shared/name)
    for i,p in enumerate(files):
        result=output/p.name
        with Image.open(shared/representatives[p.name]) as im:
            rgb=im.convert('RGBA'); expected=tuple(v*2 for v in original[p.name])
            if rgb.size!=expected: raise ValueError(f'Wrong dimensions: {p.name}: {rgb.size} vs {expected}')
        with Image.open(backup/'pack/textures'/p.name) as im:
            alpha=im.convert('RGBA').getchannel('A')
            binary=set(alpha.tobytes()).issubset({0,255})
            alpha=alpha.resize(expected,Image.Resampling.NEAREST if binary else Image.Resampling.BILINEAR)
        rgb.putalpha(alpha); rgb.save(result,compress_level=6)
        if (i+1)%200==0: print(f'Validated alpha and dimensions: {i+1}/{len(files)}',flush=True)
    manifest=json.loads((pack/'rt64.json').read_text())
    archive=stage/'Rayman2-HD.rtz'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
        z.write(pack/'rt64.json','rt64.json')
        for item in manifest['textures']:
            rel=Path(item['path']); replacement=output/rel.name if rel.parts[0]=='textures' else pack/rel
            z.write(replacement,item['path'])
    with zipfile.ZipFile(archive) as z:
        if z.testzip(): raise ValueError('RTZ CRC validation failed')
        if len(z.namelist())!=len(manifest['textures'])+1: raise ValueError('Incomplete RTZ')
    for p in files: (output/p.name).replace(pack/'textures'/p.name)
    state_path=hd/'state.json'; state=json.loads(state_path.read_text()) if state_path.exists() else {}
    for item in manifest['textures']:
        key=item['hashes']['rt64']; state.setdefault(key,{}).update(path=item['path'],prebuilt=True,alphaPolicy=2,hdPackScale=2)
    temp=hd/'state.2x.tmp'; temp.write_text(json.dumps(state,indent=2)); temp.replace(state_path)
    archive.replace(hd/'Rayman2-HD.rtz')
    report={'textures':len(files),'active_textures':len(manifest['textures']),'model':'upscayl-lite-4x','output_scale':2,'backup':str(backup),'rtz_bytes':(hd/'Rayman2-HD.rtz').stat().st_size,'completed':time.strftime('%Y-%m-%d %H:%M:%S')}
    (stage/'report.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__': main()
