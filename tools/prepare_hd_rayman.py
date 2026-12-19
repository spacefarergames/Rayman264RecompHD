"""Prepare the attributed promo model for the native actor deformation bridge.

No ROM is read here. The small native binding cage is captured from the supported
game renderer; runtime positions and transforms always come from the running game.
"""
import argparse
import json
import math
import struct
from pathlib import Path


def read_glb(path):
    raw = path.read_bytes()
    magic, version, size = struct.unpack_from('<3I', raw)
    if (magic, version, size) != (0x46546C67, 2, len(raw)):
        raise ValueError('Expected a complete GLB 2 file')
    at, doc, binary = 12, None, None
    while at < len(raw):
        length, kind = struct.unpack_from('<2I', raw, at)
        value = raw[at+8:at+8+length]
        if kind == 0x4E4F534A:
            doc = json.loads(value)
        elif kind == 0x004E4942:
            binary = value
        at += 8+length
    if doc is None or binary is None:
        raise ValueError('Missing GLB chunks')
    return doc, binary


def accessor(doc, binary, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    if 'sparse' in a or view.get('buffer', 0) != 0:
        raise ValueError('Unsupported sparse/external accessor')
    form = {5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    width = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    fmt = '<'+form*width
    step = view.get('byteStride', struct.calcsize(fmt))
    start = view.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from(fmt,binary,start+i*step) for i in range(a['count'])]


def native_axes(point, kind):
    if kind == 'hand':
        # Native fingers extend along joint +Z; the source hand extends +X.
        return [-point[1],-point[2],point[0]]
    if kind == 'foot':
        # Native shoe toes point down joint -X, not the head's -Y forward axis.
        return [-point[2],-point[0],point[1]]
    return [point[0],-point[2],point[1]]


def capture_bindings(capture, other_captures):
    # Rayman rigid parts, verified in native captures; left/right hands and shoes
    # share a native mesh. The game's matrices retain their own mirroring.
    kinds = [(30,'body',[17]),(31,'scarf',[18,19,20]),(32,'hand',[21]),
             (34,'foot',[23]),(36,'head',list(range(1,15))),
             (37,'hair_right',[16]),(38,'hair_left',[15])]
    def groups(path):
        result = {}
        for line in path.read_text().splitlines():
            a = line.split()
            if a[0] == 'v':
                result.setdefault(int(a[2]),[]).append(list(map(float,a[3:6]+a[-2:])))
        return result
    base = groups(capture)
    others = [g for p in other_captures for g in groups(p).values()]
    profiles = []
    for world, name, meshes in kinds:
        ref = base[world]
        mask = [True]*len(ref)
        # Eye UVs change with native expressions. Keep only the stable UV probes;
        # deformation still uses every original vertex, including the face.
        for candidate in others:
            if len(candidate) != len(ref):
                continue
            equal = [sum(abs(a-b) for a,b in zip(v[3:],r[3:])) < .01 for v,r in zip(candidate,ref)]
            if sum(equal) >= len(ref)*.65:
                mask = [a and b for a,b in zip(mask,equal)]
        if sum(mask) < 4:
            raise ValueError('Too few stable native UV probes: '+name)
        profiles.append(dict(name=name,meshes=meshes,reference=ref,uvMask=mask))
    return profiles


def convert_model(glb, bindings, destination):
    doc, binary = read_glb(glb)
    destination.mkdir(parents=True,exist_ok=True)
    textures = []
    for i, image in enumerate(doc['images']):
        view = doc['bufferViews'][image['bufferView']]
        data = binary[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
        if image['mimeType'] != 'image/png':
            raise ValueError('Expected PNG model textures')
        name = 'texture-'+str(i)+'.png'
        (destination/name).write_bytes(data)
        textures.append(name)
    result = dict(format=1,source='SAB64 / Rayman (Rayman 2 Promo Art)',textures=textures,profiles=[])
    for profile in bindings:
        ref = profile['reference']
        # glTF is Y-up, forward +Z; this game uses Z-up, forward -Y.
        sections, points = [], []
        for index in profile['meshes']:
            for prim in doc['meshes'][index]['primitives']:
                pos = accessor(doc,binary,prim['attributes']['POSITION'])
                normal = accessor(doc,binary,prim['attributes']['NORMAL'])
                uv = accessor(doc,binary,prim['attributes']['TEXCOORD_0'])
                indices = [i[0] for i in accessor(doc,binary,prim['indices'])]
                material = doc['materials'][prim.get('material',0)]
                pbr = material.get('pbrMetallicRoughness',{})
                tex = pbr.get('baseColorTexture',{}).get('index')
                image = doc['textures'][tex]['source'] if tex is not None else -1
                s = dict(sourceMesh=index,texture=image,color=pbr.get('baseColorFactor',[1,1,1,1]),vertices=[],indices=indices)
                for p,n,t in zip(pos,normal,uv):
                    point = native_axes(p,profile['name'])
                    points.append(point)
                    s['vertices'].append(dict(position=point,normal=native_axes(n,profile['name']),uv=list(t)))
                sections.append(s)
        native_min = [min(v[k] for v in ref) for k in range(3)]
        native_max = [max(v[k] for v in ref) for k in range(3)]
        hd_min = [min(v[k] for v in points) for k in range(3)]
        hd_max = [max(v[k] for v in points) for k in range(3)]
        # Native parts use independently quantized axes, compensated by their
        # animation matrices. Match that coordinate frame on every axis; a
        # uniform local scale becomes distorted after the native matrix.
        scale = [(native_max[k]-native_min[k])/max(hd_max[k]-hd_min[k],.000001) for k in range(3)]
        shift = [(native_min[k]+native_max[k]-scale[k]*(hd_min[k]+hd_max[k]))*.5 for k in range(3)]
        # A part can reload the same positions for another material. Those later
        # loads are reordered when the native texture cache changes. Bind to the
        # first stable occurrence, rather than its last material-specific copy.
        canonical = {}
        for i,v in enumerate(ref):
            if profile['uvMask'][i]:
                canonical.setdefault(tuple(v[:3]),i)
        unique = list(canonical.values())
        for section in sections:
            for v in section['vertices']:
                point = [v['position'][k]*scale[k]+shift[k] for k in range(3)]
                normal = [v['normal'][k]/max(scale[k],.000001) for k in range(3)]
                magnitude = math.sqrt(sum(x*x for x in normal))
                v['normal'] = [x/max(magnitude,.000001) for x in normal]
                nearest = sorted(((sum((point[k]-ref[i][k])**2 for k in range(3)),i) for i in unique))[:4]
                inv = [1/max(d,1.0) for d,i in nearest]
                total = sum(inv)
                v['position'] = [round(x,6) for x in point]
                v['joints'] = [i for d,i in nearest]
                v['weights'] = [round(w/total,8) for w in inv]
        result['profiles'].append(dict(name=profile['name'],reference=ref,uvMask=profile['uvMask'],sections=sections))
    (destination/'rayman.r2hd.json').write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',type=Path,required=True)
    parser.add_argument('--bindings',type=Path,default=Path('assets/models/rayman-native-bindings.json'))
    parser.add_argument('--capture',type=Path)
    parser.add_argument('--other-captures',type=Path,nargs='*',default=[])
    parser.add_argument('--output',type=Path,default=Path('assets/models/rayman'))
    args = parser.parse_args()
    if args.capture:
        bindings = capture_bindings(args.capture,args.other_captures)
        args.bindings.parent.mkdir(parents=True,exist_ok=True)
        args.bindings.write_text(json.dumps(bindings,separators=(',',':')),encoding='utf-8')
    else:
        bindings = json.loads(args.bindings.read_text())
    model = convert_model(args.glb,bindings,args.output)
    print('Prepared',len(model['profiles']),'native part profiles;',sum(len(s['indices'])//3 for p in model['profiles'] for s in p['sections']),'triangles')
