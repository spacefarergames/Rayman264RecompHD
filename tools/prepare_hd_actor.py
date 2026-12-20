"""Prepare attributed skinned glTF actors for the native, per-part deformation bridge.

Bindings identify native geometry by stable UV and shape probes.
The original game owns transforms, animation timing, visibility and collision.
"""
import argparse
import io
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from PIL import Image
from prepare_hd_rayman import read_glb, accessor


def node_matrices(doc):
    parents={child:i for i,n in enumerate(doc['nodes']) for child in n.get('children',[])}
    cache={}
    def world(i):
        if i in cache:return cache[i]
        n=doc['nodes'][i]
        if 'matrix' in n:local=np.array(n['matrix'],float).reshape(4,4).T
        else:
            x,y,z,w=n.get('rotation',[0,0,0,1]);local=np.eye(4)
            local[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',[1,1,1]))
            local[:3,3]=n.get('translation',[0,0,0])
        cache[i]=(world(parents[i])@local) if i in parents else local
        return cache[i]
    return [world(i) for i in range(len(doc['nodes']))],parents


def capture_groups(path):
    groups={};addresses={}
    for line in path.read_text().splitlines():
        a=line.split()
        if a[0]=='m':addresses[int(a[1])]=int(a[2])
        elif a[0]=='v':groups.setdefault(int(a[2]),[]).append(list(map(float,a[3:6]+a[-2:])))
    return groups,addresses


def fit_part(points,reference,axes=None):
    """Choose the part-local axes before matching native quantization per axis."""
    ref=np.asarray(reference)[:,:3];low=ref.min(0);span=ref.max(0)-low
    thickness=max(float(span.max())*.08,1.0);span=np.maximum(span,thickness);low=(ref.max(0)+ref.min(0)-span)*.5
    cloud=(ref-low)/span
    samples=points[np.linspace(0,len(points)-1,min(384,len(points)),dtype=int)]
    best=None
    options=[(tuple(axes[:3]),tuple(axes[3:]))] if axes else itertools.product(itertools.permutations(range(3)),itertools.product((-1,1),repeat=3))
    for permutation,sign in options:
        transformed=points[:,permutation]*sign;lo=transformed.min(0);extent=np.maximum(transformed.max(0)-lo,1e-8)
        sampled=(samples[:,permutation]*sign-lo)/extent
        distances=((sampled[:,None,:]-cloud[None,:,:])**2).sum(2)
        score=distances.min(1).mean()+distances.min(0).mean()*.35
        if best is None or score<best[0]:best=(float(score),permutation,sign,lo,extent)
    score,permutation,sign,lo,extent=best
    return permutation,np.array(sign),lo,span/extent,low,score


def native_surface_weights(point,reference,triangles):
    query=np.array(point);ref=np.array(reference)[:,:3];best=None
    for tri in triangles:
        a,b,c=ref[tri];ab=b-a;ac=c-a;aq=query-a
        aa=float(ab@ab);cc=float(ac@ac);bc=float(ab@ac);den=aa*cc-bc*bc;candidates=[]
        if abs(den)>1e-8:
            u=(float(aq@ab)*cc-float(aq@ac)*bc)/den;v=(float(aq@ac)*aa-float(aq@ab)*bc)/den
            if u>=0 and v>=0 and u+v<=1:candidates.append(np.array([1-u-v,u,v]))
        points=[a,b,c]
        for i in range(3):
            j=(i+1)%3;edge=points[j]-points[i];t=np.clip(float((query-points[i])@edge)/max(float(edge@edge),1e-8),0,1);weights=np.zeros(3);weights[i]=1-t;weights[j]=t;candidates.append(weights)
        for weights in candidates:
            delta=weights@ref[tri]-query;distance=float(delta@delta)
            if best is None or distance<best[0]:best=distance,list(tri),weights.tolist()
    return best[1]+[best[1][-1]],best[2]+[0.0]

def association_radius(binding,groups):
    # Quantized part origins differ. Measure in the shared native view frame,
    # then leave room for extended arms/tails rather than clipping to the torso.
    if 'capture' in binding:
        matrices={int(a[1]):np.array(list(map(float,a[3:]))).reshape(4,4) for line in Path(binding['capture']).read_text().splitlines() if (a:=line.split())[0]=='m'}
    else:matrices={p['world']:np.array(p['nativeMatrix']).reshape(4,4) for p in binding['parts']}
    def points(part):
        positions=np.array(groups[part['world']])[:,:3]
        return (np.column_stack((positions,np.ones(len(positions))))@matrices[part['world']])[:,:3]
    body=points(binding['parts'][0]);center=body.mean(0);radius=max(float(np.linalg.norm(body-center,axis=1).max()),1e-8)
    farthest=max(float(np.linalg.norm(points(part).mean(0)-center))/radius for part in binding['parts'])
    return min(16.0,max(3.5,farthest*1.35+.5))

def convert(glb,binding,output):
    doc,binary=read_glb(glb);worlds,parents=node_matrices(doc)
    if binding.get('sourceSHA256') and hashlib.sha256(glb.read_bytes()).hexdigest()!=binding['sourceSHA256']:raise ValueError('Source model differs from the recorded binding version')
    if 'capture' in binding:groups,addresses=capture_groups(Path(binding['capture']))
    else:
        groups={p['world']:p['reference'] for p in binding['parts']}
        addresses={p['world']:p['matrixOffset'] for p in binding['parts']}
    other_groups=[]
    for path in binding.get('otherCaptures',[]):other_groups.extend(capture_groups(Path(path))[0].values())
    parts=binding['parts'];joint_parts={int(j):i for i,p in enumerate(parts) for j in p['joints']}
    def part_for_joint(node):
        while node not in joint_parts and node in parents:node=parents[node]
        return joint_parts.get(node,0)
    def native_radius(part):
        matrix=np.array(part['nativeMatrix']).reshape(4,4)
        points=np.array(part['reference'])[:,:3]
        points=(np.column_stack((points,np.ones(len(points))))@matrix)[:,:3]
        return max(float(np.linalg.norm(points-points.mean(0),axis=1).max()),1e-8)
    native_body_radius=native_radius(parts[0]) if 'nativeMatrix' in parts[0] else 0
    native_part_triangles=0
    buckets=[{} for _ in parts];images=[];material_images={};pixel_images={};output.mkdir(parents=True,exist_ok=True)
    def image_for(material_id):
        if material_id in material_images:return material_images[material_id]
        pbr=doc['materials'][material_id].get('pbrMetallicRoughness',{});factor=pbr.get('baseColorFactor',[1,1,1,1])
        texture=pbr.get('baseColorTexture')
        if texture:
            source=doc['images'][doc['textures'][texture['index']]['source']];view=doc['bufferViews'][source['bufferView']];at=view.get('byteOffset',0)
            im=Image.open(io.BytesIO(binary[at:at+view['byteLength']])).convert('RGBA')
            if max(im.size)>2048:im.thumbnail((2048,2048))
        else:im=Image.new('RGBA',(1,1),(255,255,255,255))
        # glTF baseColorFactor is linear, whereas texture RGB is stored as sRGB.
        pixels=np.asarray(im).astype(np.float32)/255
        pixels[:,:,:3]=(np.maximum(pixels[:,:,:3],0)**2.2*np.array(factor[:3]))**(1/2.2)
        im=Image.fromarray(np.uint8(np.clip(pixels*255+.5,0,255)))
        digest=(im.size,hashlib.sha256(im.tobytes()).hexdigest())
        if digest in pixel_images:
            index=pixel_images[digest];material_images[material_id]=index;return index
        name='material-'+str(material_id)+'.png';im.save(output/name);index=len(images);images.append(name);material_images[material_id]=index;pixel_images[digest]=index
        return index
    def attribute(primitive,name):
        idx=primitive['attributes'][name];a=doc['accessors'][idx];values=np.array(accessor(doc,binary,idx))
        if a.get('normalized') and a['componentType']!=5126:
            maximum={5120:127,5121:255,5122:32767,5123:65535}[a['componentType']];values=np.maximum(-1,values/maximum)
        return values
    for node_index,node in enumerate(doc['nodes']):
        if 'mesh' not in node or node['mesh'] in binding.get('nativeFaceMeshes',[]):continue
        skin=doc['skins'][node['skin']] if 'skin' in node else None
        if skin:
            inverse=[np.array(m).reshape(4,4).T for m in accessor(doc,binary,skin['inverseBindMatrices'])]
            matrices=[worlds[j]@m for j,m in zip(skin['joints'],inverse)]
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            material_id=primitive.get('material',0);material=doc['materials'][material_id];factor=material.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])
            if factor[3]<=.001:continue
            positions=attribute(primitive,'POSITION');normals=attribute(primitive,'NORMAL');uvs=attribute(primitive,'TEXCOORD_0');joints=attribute(primitive,'JOINTS_0').astype(int) if skin else None;weights=attribute(primitive,'WEIGHTS_0') if skin else None
            transformed=[];transformed_normals=[];assignments=[];face_influences=[]
            for vi,(position,normal) in enumerate(zip(positions,normals)):
                if skin:
                    total=max(weights[vi].sum(),1e-8);matrix=sum((matrices[j]*w/total for j,w in zip(joints[vi],weights[vi])),np.zeros((4,4)))
                    influence={}
                    for j,w in zip(joints[vi],weights[vi]):
                        part=part_for_joint(skin['joints'][j]);influence[part]=influence.get(part,0)+float(w)
                else:matrix=worlds[node_index];influence={0:1}
                point=(matrix@np.append(position,1))[:3];n=np.linalg.inv(matrix[:3,:3]).T@normal;n/=max(np.linalg.norm(n),1e-8)
                transformed.append(point);transformed_normals.append(n);assignments.append(influence)
                facial=sum(float(weight) for joint,weight in zip(joints[vi],weights[vi]) if skin['joints'][joint] in set(binding.get('facialJoints',[]))) if skin else 0
                face_influences.append(min(1.0,facial))
            indices=[int(v[0]) for v in accessor(doc,binary,primitive['indices'])]
            texture=image_for(material_id)
            atlas=np.asarray(Image.open(output/images[texture]).convert('RGB'))
            outer_skin=[]
            for uv in uvs:
                rgb=atlas[int((uv[1]%1)*atlas.shape[0])%atlas.shape[0],int((uv[0]%1)*atlas.shape[1])%atlas.shape[1]].astype(float)
                outer_skin.append(rgb[2]>50 and rgb[2]>rgb[0]*1.1 and rgb[2]>rgb[1]*.9)
            for a in range(0,len(indices),3):
                tri=indices[a:a+3];influence={}
                for vi in tri:
                    for part,w in assignments[vi].items():influence[part]=influence.get(part,0)+w
                part=max(influence,key=influence.get)
                override=binding.get("meshParts",{}).get(str(node["mesh"]))
                if override is not None:part=next(i for i,p in enumerate(parts) if p["name"]==override)
                if parts[part]['name'] in binding.get('nativeParts',[]):
                    native_part_triangles+=1;continue
                native_material=bool(parts[part].get('nativeMouthDrawVertices') and max(face_influences[i] for i in tri)>.15 and sum(outer_skin[i] for i in tri)>=2) or node['mesh'] in parts[part].get('nativeEyeMeshes',[])
                bucket=buckets[part].setdefault((material_id,native_material),dict(texture=-1 if native_material else texture,sourceMesh=node['mesh'],nativeMaterial=native_material,nativeDrawVertices=parts[part].get('nativeMouthDrawVertices',0) if native_material else 0,color=[1,1,1,factor[3]],vertices=[],indices=[],lookup={}))
                for vi in tri:
                    key=(node_index,node['mesh'],primitive['attributes']['POSITION'],vi)
                    if key not in bucket['lookup']:
                        bucket['lookup'][key]=len(bucket['vertices']);bucket['vertices'].append(dict(position=transformed[vi].tolist(),normal=transformed_normals[vi].tolist(),uv=uvs[vi].tolist()))
                        if face_influences[vi]>.0001:bucket['vertices'][-1]['deformationWeight']=face_influences[vi]
                    bucket['indices'].append(bucket['lookup'][key])
    result=dict(format=2,sourceSHA256=hashlib.sha256(glb.read_bytes()).hexdigest(),actor=binding['id'],source='SAB64 / '+binding['label'],textures=images,profiles=[],retainedNativeTriangles=native_part_triangles,associationRadius=association_radius(binding,groups),anchorProfile=binding.get("anchorProfile","body"))
    body_address=addresses[parts[0]['world']]
    for part,materials in zip(parts,buckets):
        sections=list(materials.values())
        if not sections:
            if part['name']=='body':
                reference=groups[part['world']]
                result['profiles'].append(dict(name='body',matrixOffset=addresses[part['world']]-body_address,reference=reference,uvMask=part.get('uvMask',[True]*len(reference)),sections=[],rigid=False,maxVertices=part.get('maxVertices',len(reference))))
            continue
        reference=groups[part['world']];mask=list(part.get("uvMask",[True]*len(reference)))
        for candidate in other_groups:
            if len(candidate)<len(reference) or len(candidate)>len(reference)+64:continue
            equal=[sum(abs(x-y) for x,y in zip(a[3:],b[3:]))<.01 for a,b in zip(reference,candidate)]
            if sum(equal)>=len(reference)*.75:mask=[a and b for a,b in zip(mask,equal)]
        if sum(mask)<4:raise ValueError('Not enough stable native UV probes: '+part['name'])
        vertices=[v for s in sections for v in s['vertices']];points=np.array([v['position'] for v in vertices])
        permutation,sign,low,scale,native_low,score=fit_part(points,reference,part.get('axes'))
        canonical={}
        for i,v in enumerate(reference):
            if mask[i]:canonical.setdefault(tuple(v[:3]),i)
        candidates=np.array(list(canonical.values()));ref=np.array(reference)
        for section in sections:
            section.pop('lookup')
            for vertex in section['vertices']:
                point=(np.array(vertex['position'])[list(permutation)]*sign-low)*scale+native_low
                normal=np.array(vertex['normal'])[list(permutation)]*sign/scale
                normal/=max(np.linalg.norm(normal),1e-8)
                if section.get('nativeMaterial') and part.get('nativeMouthFaces'):
                    j,w=native_surface_weights(point,reference,part['nativeMouthFaces']);j=np.array(j);w=np.array(w)
                else:
                    distances=((ref[candidates,:3]-point)**2).sum(1);nearest=np.argsort(distances)[:4];j=candidates[nearest];inv=1/np.maximum(distances[nearest],1);w=inv/inv.sum()
                vertex.update(position=np.round(point,6).tolist(),normal=np.round(normal,7).tolist(),joints=j.tolist(),weights=np.round(w,8).tolist())
        profile=dict(name=part['name'],fitAxes=list(permutation)+sign.tolist(),matrixOffset=addresses[part['world']]-body_address,reference=reference,uvMask=mask,sections=sections,rigid=part.get("rigid",part["name"] not in ("body","head","chest")),deformationWeight=part.get("deformationWeight",1.0))
        if 'maxVertices' in part:profile['maxVertices']=part['maxVertices']
        if 'nativeRetainedDrawVertices' in part:profile['nativeRetainedDrawVertices']=part['nativeRetainedDrawVertices']
        if 'commonAnchorMaxZ' in part:profile['commonAnchorMaxZ']=part['commonAnchorMaxZ']
        if native_body_radius:profile['nativeRadiusRatio']=native_radius(part)/native_body_radius
        result['profiles'].append(profile)
        print(binding['id'],part['name'],len(reference),'native vertices',sum(len(s['indices'])//3 for s in sections),'HD triangles','fit',round(score,4),'axes',permutation,sign.tolist(),flush=True)
    if len(images)>32:raise ValueError('Model needs too many material images')
    # This directory is generated. Remove only obsolete images bearing this
    # exporter's numeric material names; leave other user files alone.
    for material_id in range(len(doc['materials'])):
        name='material-'+str(material_id)+'.png'
        if name not in images and (output/name).is_file():(output/name).unlink()
    (output/'model.r2hd.json').write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--glb',type=Path,required=True);parser.add_argument('--binding',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();convert(args.glb,json.loads(args.binding.read_text(encoding='utf-8')),args.output)
