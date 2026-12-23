"""Check an exported walk without using the Blender importer.

Only the layouts the two examples use are supported. Loads the glTF binary
chunk, sparse and dense targets, the node tree, skin and animation. In a
fresh build the reference positions captured at export are available too.
Support a local check of the two release files using --folder PATH.
"""
from pathlib import Path
import json, sys, argparse, struct, os, hashlib, io
for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image
root = Path(__file__).resolve().parents[1]

class Clip:
    types = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    widths = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT4':16}
    def __init__(self, file):
        self.file = file
        raw = file.read_bytes()
        self.digest = hashlib.sha256(raw).hexdigest()
        tag, version, size, n, chunk = struct.unpack_from('<4sIII4s', raw)
        assert (tag, version, size, chunk) == (b'glTF', 2, len(raw), b'JSON')
        d = self.doc = json.loads(raw[20:20+n])
        z, what = struct.unpack_from('<I4s', raw, 20+n)
        self.bin = memoryview(raw)[28+n:]
        assert what == b'BIN\0' and len(self.bin) == z
        assert len(d['buffers']) == 1 and 'uri' not in d['buffers'][0]
        assert 0 <= z-d['buffers'][0]['byteLength'] <= 3
        assert not d.get('extensionsRequired')
        for img in d['images']:
            assert 'uri' not in img and img['mimeType']=='image/png'
            with Image.open(io.BytesIO(self.view(img['bufferView']))) as im:
                assert im.format == 'PNG'
                im.verify()
        self.skin, = d['skins']
        self.animated()
        self.surfaces()

    def view(self,k):
        v = self.doc['bufferViews'][k]
        assert v['buffer'] == 0 and 'byteStride' not in v
        s = v.get('byteOffset',0)
        n = v['byteLength']
        assert 0 <= s < s+n <= len(self.bin)
        return self.bin[s:s+n]

    def read(self,k):
        acc = self.doc['accessors'][k]
        assert not acc.get('normalized',False)
        typ = self.types[acc['componentType']]
        n, dim = acc['count'], self.widths[acc['type']]
        def array(ref, dtype, count, size):
            return np.frombuffer(self.view(ref['bufferView']), dtype,
                                 count*size, ref.get('byteOffset',0)).reshape(count,size)
        if 'bufferView' in acc:
            value = array(acc,typ,n,dim)
        else:
            value = np.zeros((n,dim), dtype=typ)
        if 'sparse' in acc:
            info = acc['sparse']
            ids = info['indices']
            indices = array(ids,self.types[ids['componentType']],info['count'],1).ravel()
            assert np.all(indices[1:] > indices[:-1]) and indices[-1] < n
            if not value.flags.writeable:
                value = value.copy()
            value[indices] = array(info['values'],typ,info['count'],dim)
        assert np.isfinite(value).all()
        return value

    def animated(self):
        self.nodes = self.doc['nodes']
        self.walk = {}
        self.count = 0
        clip, = self.doc['animations']
        for c in clip['channels']:
            key = c['target']['node'], c['target']['path']
            s = clip['samplers'][c['sampler']]
            assert key not in self.walk and s['interpolation'] == 'LINEAR'
            t = self.read(s['input']).ravel()
            if not self.count:self.count = len(t)-1
            assert len(t) == self.count+1
            assert abs(t*24-np.arange(len(t))).max() < 1.e-4
            val = self.read(s['output']).reshape(len(t),-1).astype(float)
            if key[1] == 'rotation':
                assert abs(np.linalg.norm(val,axis=1)-1.).max() < 1.e-5
            self.walk[key] = val
        self.mesh, = [i for i,n in enumerate(self.nodes) if n.get('mesh') == 0]
        assert self.nodes[self.mesh]['skin'] == 0
        self.parents = {}
        for i, item in enumerate(self.nodes):
            assert 'matrix' not in item
            for j in item.get('children',[]):
                assert j not in self.parents and i != j
                self.parents[j] = i
        mats = self.read(self.skin['inverseBindMatrices'])
        self.inverse = mats.reshape(-1,4,4).swapaxes(1,2).astype(float)
        assert self.inverse.shape == (15,4,4)
        assert len(self.skin['joints']) == len(set(self.skin['joints'])) == 15

    def pose(self,key,alpha):
        a = key
        b = min(key+1,self.count)
        def part(i,label,default):
            data = self.walk.get((i,label))
            if data is None:
                return np.array(self.nodes[i].get(label,default),dtype=float)
            x,y = data[a],data[b]
            if label != 'rotation':
                return x+alpha*(y-x)
            # Unit quaternions, short arc, in glTF x y z w order.
            dot = x@y
            if dot < 0:
                y = -y
                dot = -dot
            if dot > .999995:
                return x+alpha*(y-x)
            angle = np.arccos(dot)
            return (np.sin((1-alpha)*angle)*x+np.sin(alpha*angle)*y)/np.sin(angle)
        cache = {}
        def matrix(i):
            if i not in cache:
                r = Rotation.from_quat(part(i,'rotation',[0,0,0,1])).as_matrix()
                m = np.eye(4)
                m[:3,:3] = r*part(i,'scale',[1,1,1])
                m[:3,3] = part(i,'translation',[0,0,0])
                if i in self.parents:m = matrix(self.parents[i]) @ m
                cache[i] = m
            return cache[i]
        palettes = np.stack([matrix(i) for i in self.skin['joints']]) @ self.inverse
        influence = self.palette_weights
        motions = (influence @ palettes.reshape(15,16)).reshape(-1,4,4)
        weights = part(self.mesh,'weights',[])
        assert len(weights)==self.count-1 and weights.min()>=-1.e-6 and weights.sum() <= 1.0001
        p = self.base.copy()
        for idx in np.flatnonzero(weights):
            p += self.targets[idx]*weights[idx]
        skin = motions[self.palette_index,:3,:]
        return np.einsum('ijk,ik->ij',skin[:,:,:3],p)+skin[:,:,3]

    def surfaces(self):
        pieces = self.doc['meshes'][0]['primitives']
        n = sum(self.doc['accessors'][q['attributes']['POSITION']]['count'] for q in pieces)
        self.base = np.empty((n,3),float)
        self.targets = np.empty((self.count-1,n,3),'f')
        skins = np.zeros((n,15),float)
        polygons = []
        start = 0
        for q in pieces:
            attrs = q['attributes']
            p = self.read(attrs['POSITION'])
            m = len(p)
            assert q.get('mode',4) == 4 and len(q['targets']) == self.count-1
            assert 'JOINTS_1' not in attrs and 'WEIGHTS_1' not in attrs
            span = slice(start,start+m)
            ix = self.read(q['indices']).astype(np.int32).reshape(-1,3)
            assert ix.min()>=0 and ix.max()<m
            assert len(self.read(attrs['TEXCOORD_0'])) == m
            norm = self.read(attrs['NORMAL'])
            assert len(norm) == m and np.max(abs(np.linalg.norm(norm,axis=1)-1))<1.e-4
            polygons.append(ix+start)
            joints = self.read(attrs['JOINTS_0'])
            weights = self.read(attrs['WEIGHTS_0'])
            assert joints.max() < 15 and weights.min()>=0.
            assert np.max(abs(weights.sum(1)-1))<1.e-5
            np.add.at(skins,(np.arange(start,start+m)[:,None],joints),weights)
            self.base[span] = p
            for k,target in enumerate(q['targets']):
                assert len(self.read(target['NORMAL'])) == m
                self.targets[k,span] = self.read(target['POSITION'])
            start += m
        assert start == n
        self.palette_weights, indices = np.unique(skins,axis=0,return_inverse=True)
        self.palette_index = indices.ravel()
        mesh = np.vstack(polygons)
        pairs = np.vstack([mesh[:,(0,1)],mesh[:,(1,2)],mesh[:,(0,2)]])
        self.a,self.b = np.unique(np.sort(pairs,axis=1),axis=0).T

class Landmarks:
    """Register designated points against the exported coordinates once.
    Track those indices as the head moves, including the gaps between keys.
    """
    def __init__(self, points, rest, glb):
        self.parts = points
        tree = cKDTree(glb)
        x = rest[:,[0,2,1]]*[1.,1.,-1.]
        def mapping(indices):
            gap, ids = tree.query(x[indices])
            assert gap.max() < 1.e-5
            return ids
        self.face = mapping(points['face'])
        self.hair = mapping(points['hair'])
        self.cap = mapping(points['cap']) if 'cap' in points else None
        self.radius = None
        self.drift = 0.
        self.studs = {}
        self.embed = {}
        for ear in 'LR':
            if 'ear'+ear not in points:continue
            point,start,count = points['ear'+ear]
            surface = points['shell'+ear]
            self.studs[ear] = mapping([point])[0],mapping(np.arange(start,start+count)),mapping(surface)
            self.embed[ear] = 1.
        self.records = []

    def measure(self,p):
        face = p[self.face]
        h,w,d,eyes = np.linalg.norm(face[::2]-face[1::2],axis=1)
        near = np.linalg.norm(p[self.hair]-face[0],axis=1).min()
        self.records.append([h,w,d,eyes,h/w,near])
        assert .147 < h < .31 and .1 < w < .19 and .06 < eyes < .15 and near < .075
        if self.cap is not None:
            hat = p[self.cap]
            r = np.linalg.norm(hat-hat.mean(0),axis=1)
            if self.radius is None:self.radius = r
            self.drift = max(self.drift,float(abs(r-self.radius).max()))
        for ear,(lobe,post,tri) in self.studs.items():
            a,b,c = p[tri].transpose(1,0,2)
            normal = np.cross(b-a,c-a)
            norm = np.linalg.norm(normal,axis=1)
            use = norm>1.e-10
            normal /= np.maximum(norm,1.e-12)[:,None]
            centre = p[post].mean(0)
            orient = np.sign(np.sum(normal*(a-centre),axis=1))
            gap = (np.sum(normal*(a-p[lobe]),axis=1)*orient)[use]
            self.embed[ear] = min(self.embed[ear],float(gap.min()))

    def summary(self):
        rows = np.asarray(self.records)
        assert not self.embed or min(self.embed.values())>.00022
        assert self.drift < .002
        names = ['crown_chin_m','cheek_width_m','nose_depth_m','outer_eye_m','aspect','scalp_gap_m']
        ranges = {name:[float(a.min()),float(a.max())] for name,a in zip(names,rows.T)}
        return dict(samples=len(rows),ranges=ranges,cap_drift_m=self.drift if self.cap is not None else None,
                    lobe_inside_stud_m=self.embed)

def check(file,reference=None,sub=4,parts=None):
    clip = Clip(file)
    peak = excursion = difference = lengthening = 0.
    eyes = None
    first = None
    previous = None
    maximum = 0.
    for index in range(clip.count+1):
        p = clip.pose(index,0.)
        assert np.isfinite(p).all()
        if first is None:
            first = p
            if parts is not None:eyes = Landmarks(parts,reference[0],p)
        if eyes is not None:eyes.measure(p)
        if reference is not None:
            original = reference[index][:,[0,2,1]]*np.array([1.,1.,-1.])
            for left,right in [(p,original),(original,p)]:
                difference = max(difference,float(cKDTree(left).query(right)[0].max()))
        edges = np.linalg.norm(p[clip.b]-p[clip.a],axis=1)
        maximum = max(maximum,float(edges.max()))
        if previous is not None:
            for i in range(1,sub):
                frac = i/sub
                q = clip.pose(index-1,frac)
                assert np.isfinite(q).all()
                if eyes is not None:eyes.measure(q)
                delta = np.linalg.norm(q-(previous+frac*(p-previous)),axis=1)
                excursion = max(excursion,float(delta.max()))
                span = np.linalg.norm(q[clip.b]-q[clip.a],axis=1)
                lengthening = max(lengthening,float((span-np.maximum(last,edges)).max()))
            peak = max(peak,float(np.linalg.norm(p-previous,axis=1).max()))
        last,previous = edges,p
    closure = float(np.max(np.abs(p-first)))
    report = dict(file=file.name,sha256=clip.digest,skin_joints=len(clip.inverse),
                  colors=len(clip.doc['images']),vertices=len(p),edges=len(clip.a),
                  count=clip.count,frames=clip.count+1,subdivisions=sub,
                  in_between=clip.count*(sub-1),maximum_edge_m=maximum,
                  maximum_motion_m=peak,closure_m=closure,
                  distance_from_linear_m=excursion,
                  excess_length_m=lengthening,source_distance_m=difference if reference is not None else None)
    if eyes is not None:report["landmarks"] = eyes.summary()
    print(json.dumps(report,indent=1),flush=True)
    assert closure<1.e-4 and difference<.0004
    # Flag a sudden excursion during a fraction of a frame. A point on
    # a rotating limb need not move in a straight line between poses.
    assert lengthening<.01 and excursion<.02 and peak<.22
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actor", choices=["Florida","Georgia"])
    parser.add_argument("--folder", type=Path)
    args = parser.parse_args()
    path = (args.folder or root/'Cast')/(args.actor+' Walk.glb')
    ref = None
    if args.folder is None:
        work = root/'work/exchange'
        ref = np.load(work/(args.actor+'.npy'),mmap_mode='r')
    points = np.load(work/(args.actor+"-points.npz")) if ref is not None else None
    result = check(path,ref,4,points)
    if args.folder is None:
        (work/(args.actor+'-skin.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
