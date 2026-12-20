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


def closest_face_weights(query, reference, triangles):
    """Closest point on the native eye fan in its head-local X/Z plane."""
    best = None
    for tri in triangles:
        points = [(reference[i][0], reference[i][2]) for i in tri]
        a,b,c = points
        den = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        candidates = []
        if abs(den)>1e-8:
            u=((query[0]-a[0])*(c[1]-a[1])-(query[1]-a[1])*(c[0]-a[0]))/den
            v=((b[0]-a[0])*(query[1]-a[1])-(b[1]-a[1])*(query[0]-a[0]))/den
            if u>=0 and v>=0 and u+v<=1:candidates.append((0,[1-u-v,u,v]))
        for k in range(3):
            j=(k+1)%3;x,y=points[k];dx=points[j][0]-x;dy=points[j][1]-y
            t=max(0,min(1,((query[0]-x)*dx+(query[1]-y)*dy)/max(dx*dx+dy*dy,1e-12)))
            w=[0,0,0];w[k]=1-t;w[j]=t
            candidates.append(((query[0]-x-t*dx)**2+(query[1]-y-t*dy)**2,w))
        distance,weights=min(candidates,key=lambda x:x[0])
        if best is None or distance<best[0]:best=distance,list(tri),weights
    return best[1]+[best[1][-1]],best[2]+[0.0]


def bind_native_faces(sections, reference):
    """Original eye/mouth draws supply animated UVs, materials and deformation."""
    mouth=next(s for s in sections if s['sourceMesh']==3)
    mouth['sourceMeshes']=[3,4,5,6]
    for accessory in [s for s in sections if s['sourceMesh'] in (4,5,6)]:
        offset=len(mouth['vertices'])
        mouth['vertices'].extend(accessory['vertices'])
        mouth['indices'].extend(offset+i for i in accessory['indices'])
    sections[:]=[s for s in sections if s['sourceMesh'] not in (4,5,6)]
    for section in sections:
        mesh=section['sourceMesh']
        if mesh not in (3,7,11):continue
        center_mesh=next(s for s in sections if s['sourceMesh']==mesh+1) if mesh in (7,11) else section
        center=[sum(v['position'][k] for v in center_mesh['vertices'])/len(center_mesh['vertices']) for k in range(3)]
        if mesh==3:
            refs=[list(v) for v in reference[60:66]]
            native_center=[sum(v[k] for v in refs)/6 for k in range(5)]
            perimeter=sorted(range(6),key=lambda i:math.atan2(refs[i][2]-native_center[2],refs[i][0]-native_center[0]))
            triangles=[(perimeter[0],perimeter[i],perimeter[i+1]) for i in range(1,5)]
        else:
            refs=[list(v) for v in (reference[75:84] if center[0]>0 else reference[66:75])]
            middle=min(range(9),key=lambda i:(refs[i][3]-16)**2+(refs[i][4]-16)**2)
            native_center=refs[middle]
            perimeter=sorted((i for i in range(9) if i!=middle),key=lambda i:math.atan2(refs[i][2]-native_center[2],refs[i][0]-native_center[0]))
            triangles=[(middle,perimeter[i],perimeter[(i+1)%8]) for i in range(8)]
        low=[min(v['position'][k] for v in section['vertices']) for k in range(3)]
        high=[max(v['position'][k] for v in section['vertices']) for k in range(3)]
        native_low=[min(v[k] for v in refs) for k in range(3)]
        native_high=[max(v[k] for v in refs) for k in range(3)]
        # Scale expression deformation to the HD feature, while retaining the
        # native feature's common translation unchanged at runtime.
        feature_scale=[(high[k]-low[k])/max(native_high[k]-native_low[k],1e-5) for k in range(3)]
        feature_scale[1]=(feature_scale[0]+feature_scale[2])*.5
        section['nativeDeformationScale']=feature_scale
        for v in section['vertices']:
            query=[]
            for k in (0,2):
                delta=v['position'][k]-center[k]
                extent=(high[k]-center[k]) if delta>=0 else (center[k]-low[k])
                native_extent=(native_high[k]-native_center[k]) if delta>=0 else (native_center[k]-native_low[k])
                query.append(native_center[k]+delta*native_extent/max(extent,1e-5))
            joints,weights=closest_face_weights(query,refs,triangles)
            v['joints']=joints;v['weights']=[round(w,8) for w in weights]
        section['nativeReference']=refs
        section['nativeSide']=0 if mesh==3 else (1 if center[0]>0 else -1)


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
    result = dict(format=2,source='SAB64 / Rayman (Rayman 2 Promo Art)',textures=textures,profiles=[])
    from prepare_hd_actor import node_matrices
    worlds,parents=node_matrices(doc)
    jaw_node=next(i for i,n in enumerate(doc['nodes']) if n.get('name')=='Jaw_09')
    def jaw_descendant(node):
        while node in parents and node!=jaw_node:node=parents[node]
        return node==jaw_node

    for profile in bindings:
        ref = profile['reference']
        mask = list(profile['uvMask'])
        if profile['name']=='head':mask[60:]=[False]*(len(mask)-60)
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
                node=next(n for n in doc['nodes'] if n.get('mesh')==index)
                skin=doc['skins'][node['skin']]
                bone_ids=accessor(doc,binary,prim['attributes']['JOINTS_0'])
                bone_weights=accessor(doc,binary,prim['attributes']['WEIGHTS_0'])
                mouth_bones={i for i,n in enumerate(doc['nodes']) if 'lip' in n.get('name','').lower() or 'jaw' in n.get('name','').lower()}
                for vi,(p,n,t) in enumerate(zip(pos,normal,uv)):
                    point = native_axes(p,profile['name'])
                    points.append(point)
                    vertex=dict(position=point,normal=native_axes(n,profile['name']),uv=list(t))
                    if profile['name']=='head':
                        vertex['jawWeight']=min(1.0,sum(float(w) for j,w in zip(bone_ids[vi],bone_weights[vi]) if jaw_descendant(skin['joints'][int(j)])))
                    if index==1:
                        vertex['mouthWeight']=min(1.0,sum(float(w) for j,w in zip(bone_ids[vi],bone_weights[vi]) if skin['joints'][int(j)] in mouth_bones))
                    s['vertices'].append(vertex)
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
            if mask[i]:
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
        if profile['name']=='head':
            bind_native_faces(sections,ref)
            mouth=next(section for section in sections if section['sourceMesh']==3)
            # A dedicated interior atlas keeps the red cavity off the skin material.
            from PIL import Image
            interior=Image.open(destination/textures[mouth['texture']]).convert('RGBA')
            pixels=list(interior.get_flattened_data()) if hasattr(interior,'get_flattened_data') else list(interior.getdata())
            pixels=[(round(r*.72),round(g*.28),round(b*.40),a) if 65<r<190 and r>g*1.5 and b<g*1.4 else (r,g,b,a) for r,g,b,a in pixels]
            interior.putdata(pixels);interior.save(destination/'mouth-interior.png')
            mouth['texture']=len(textures);textures.append('mouth-interior.png')

            refs=mouth['nativeReference'];center=[sum(v[k] for v in refs)/len(refs) for k in range(3)]
            low=[min(v['position'][k] for v in mouth['vertices']) for k in range(3)]
            high=[max(v['position'][k] for v in mouth['vertices']) for k in range(3)]
            perimeter=sorted(range(6),key=lambda i:math.atan2(refs[i][2]-center[2],refs[i][0]-center[0]))
            triangles=[(perimeter[0],perimeter[i],perimeter[i+1]) for i in range(1,5)]
            for section in sections:
                if section['sourceMesh']!=1:continue
                for vertex in section['vertices']:
                    if vertex['mouthWeight']<=.0001:continue
                    query=[center[k]+(vertex['position'][k]-(low[k]+high[k])*.5)/mouth['nativeDeformationScale'][k] for k in (0,2)]
                    joints,weights=closest_face_weights(query,refs,triangles)
                    vertex['mouthJoints']=joints;vertex['mouthWeights']=[round(w,8) for w in weights]
            # Keep the outer face on its source skin atlas. Projecting the native
            # mouth texture over jaw-weighted skin paints a dark chin patch.
            # The separate cavity retains its interior atlas and mouth driver.
        exported=dict(name=profile['name'],reference=ref,uvMask=mask,sections=sections)
        if profile['name']=='head':
            pivot=native_axes(worlds[jaw_node][:3,3],'head')
            exported['jawPivot']=[round(pivot[k]*scale[k]+shift[k],6) for k in range(3)]
        result['profiles'].append(exported)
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
