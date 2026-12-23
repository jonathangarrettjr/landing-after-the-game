"""Detect dislocated eyeballs, missing eye layers and immobile skirt hems.
Read the actual deformed meshes in the actor's coordinates. A shared portrait
is a separate object. Its sclerae and pupils travel with its neck seam.
"""
import numpy as np

def landmarks(me,linked):
    uv=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',uv)
    slot=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('material_index',slot)
    sizes=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('loop_total',sizes)
    mats=np.repeat(slot,sizes)
    def part(match):
        idx=[i for i,m in enumerate(me.materials) if m and match in m.name]
        assert idx,(me.name,match)
        return np.unique(uv[np.isin(mats,idx)])
    white=part('Street • sclera' if linked else 'Eyes • ivory')
    pupil=part('Street • pupil' if linked else 'Eyes • pupil')
    a=white.reshape(2,7 if linked else 9,-1)
    b=pupil.reshape(2,4 if linked else 3,-1)
    assert a.shape[-1]==b.shape[-1] and a.shape[-1] in (12,24),(me.name,a.shape,b.shape)
    # The last ring lies at the front of the eyeball or pupil. Its
    # twelve or twenty-four samples approach the visual axis.
    return np.stack([a[:,-1],b[:,-1]])

class Alignment:
    def __init__(self,ob,head,group):
        self.name=ob.name
        self.labels=landmarks(head.data if head else ob.data,bool(head))
        self.eye=[]
        self.skirt=None
        self.hem=[]
        if ob.name.startswith("Fan "):
            ix=group(ob,"Select | Waist")
            if len(ix) in (50,112):
                self.skirt=ix.reshape(5 if len(ix)==50 else 7,-1)[0]
    def measure(self,body,portrait,local,features):
        # Features are face landmarks measured on a separate set of skin
        # vertices. They include both outer corners of the eyes.
        m=portrait[self.labels].mean(axis=2,dtype=np.float64)
        if local is not None:m=m@local[:3,:3].T+local[:3,3]
        white,pupil=m
        gap=np.linalg.norm(white-pupil,axis=1)*1000
        canthus=np.linalg.norm(white[:,None]-features[None,6:8],axis=2)*1000
        assert canthus[0].argmin()!=canthus[1].argmin(),self.name
        self.eye.append([*gap,*canthus.min(axis=1),np.linalg.norm(white[0]-white[1])*1000])
        if self.skirt is not None:
            self.hem.append(body[self.skirt].astype(float))
    def metrics(self):
        a=np.asarray(self.eye)
        ret=dict(pairs=len(a),pupil_offset_mm=round(float(a[:,:2].max()),5),
                 corner_mm=[round(float(f(a[:,2:4])),5) for f in (np.min,np.max)],
                 corner_change_mm=round(float(np.ptp(a[:,2:4],axis=0).max()),6),
                 centres_mm=[round(float(f(a[:,4])),5) for f in (np.min,np.max)])
        if self.hem:
            h=np.asarray(self.hem)
            ret["hem_excursion_mm"]=round(float(np.linalg.norm(h-h[0],axis=-1).max()*1000),5)
            ret["hem_wrap_mm"]=round(float(np.linalg.norm(h[-1]-h[0],axis=-1).max()*1000),6)
        return ret

def tally(stats):
    rows=[p["alignment"] for p in stats]
    skirts=[p for p in rows if "hem_excursion_mm" in p]
    result=dict(eye_pairs=sum(p['pairs'] for p in rows),
                max_pupil_offset_mm=max(p["pupil_offset_mm"] for p in rows),
                eye_to_corner_mm=[min(p['corner_mm'][0] for p in rows),max(p['corner_mm'][1] for p in rows)],
                max_eye_to_corner_variation_mm=max(p["corner_change_mm"] for p in rows),
                interocular_mm=[min(p["centres_mm"][0] for p in rows),max(p["centres_mm"][1] for p in rows)],
                skirts=len(skirts),skirt_poses=sum(p["pairs"] for p in skirts))
    if skirts:result.update(smallest_skirt_motion_mm=min(p['hem_excursion_mm'] for p in skirts),
                            max_skirt_wrap_mm=max(p['hem_wrap_mm'] for p in skirts))
    return result
