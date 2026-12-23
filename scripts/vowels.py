"""Compact articulation controls for the last close-up. Reuse the mouth
measurements and the singer's original spatial frame at every pose.
"""
import bpy,numpy as np,math
from math import pi,cos,sin,tau
from soundboard import smooth

def mouth_material(name,dye,glint,level,freckles=False):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*dye,1.);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*dye,1.)
    b.inputs['Roughness'].default_value=glint
    b.inputs['Specular IOR Level'].default_value=.28 if freckles else .192
    b.inputs['Subsurface Weight'].default_value=.098
    b.inputs['Subsurface Scale'].default_value=.00192
    b.inputs['Emission Color'].default_value=(*dye,1.)
    b.inputs['Emission Strength'].default_value=level
    if freckles:
        nt=m.node_tree
        coord=nt.nodes.new('ShaderNodeTexCoord');coord.location=(-933,-80)
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-712,-88)
        noise.inputs['Scale'].default_value=15.;noise.inputs['Detail'].default_value=2.1
        nt.links.new(coord.outputs['Generated'],noise.inputs['Vector'])
        bump=nt.nodes.new('ShaderNodeBump');bump.location=(-472,-62)
        bump.inputs['Distance'].default_value=.00032
        bump.inputs['Strength'].default_value=.35
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],b.inputs['Normal'])
    return m

class Resonance:
    def __init__(self,features):
        self.faces=[];self.slots=[]
        self.rows=[]
        self.actor=features.o
        self.start=features.start
        assert features.role=='vocal'
        assert features.part('oral cavity')[0]==self.start+4388
    def loft(self,Q,material):
        z,n,_=Q.shape
        ix=np.arange(z*n).reshape(z,n)+self.count
        self.xyz.append(Q.reshape(-1,3))
        if not self.rows:
            self.faces.append(tuple(ix[0][::-1]));self.slots.append(material)
            for i in range(1,z):
                for j in range(n):
                    k=(j+1)%n
                    self.faces.append((ix[i-1,j],ix[i-1,k],ix[i,k],ix[i,j]))
                    self.slots.append(material)
            self.faces.append(tuple(ix[-1]));self.slots.append(material)
        self.count+=n*z
    def measure(self,q,origin,R,u):
        self.xyz=[];self.count=0
        # Front centre of the moving mandibular arch. In this basis +Y
        # faces the room. The action moves by a little over 16 mm.
        lower=(q[self.start+4406]-origin)@np.linalg.inv(R)
        x0,y0,z0=lower
        vowel=np.clip((-z0-60.7)/17.3,0.,1.)
        # A restrained lower arc. Most of the crowns stay behind the
        # lip. Reduce the visible edge over the quick consonants.
        phi=np.linspace(0.,tau,12,endpoint=False)[None,:]
        rz=np.array([-6.,-4.2,-1.43,-.43,-.14,0.])[:,None]
        w=np.array([.741,.886,1.,.981,.942,.643])[:,None]
        a=np.cos(phi);b=np.sin(phi)
        for i in range(6):
            x=(i-2.5)*5.13
            z=z0-.378+.871*vowel-.0061*x*x+[.12,-.21,.04,-.09,.13,-.3][i]
            pts=np.empty((len(rz),12,3))
            pts[:,:,0]=x0+x+w*np.sign(a)*(np.abs(a)**.66)*2.523
            pts[:,:,1]=y0+1.018-.0245*pts[:,:,0]**2+1.61*w*b+rz*.186
            pts[:,:,2]=z+rz-.14*b
            self.loft(pts,0)
        # The tip rises with the vowel. Make a shallow median groove
        # and curl the sides up slightly. The base stays behind the lips.
        phi=np.linspace(0.,tau,36,endpoint=False)[None,:]
        h=np.linspace(0.,1.,19)[:,None]
        t=pi*h
        thick=.119+.884*np.sin(t)**.455
        yy=1.-h
        center=y0-2.37-38.4*yy+vowel*1.44*sin(4*u+.184)
        x=18.46*thick*np.cos(phi)
        z=z0-8.66+vowel*(2.605+1.52*sin(7*u-.483)+3.57*yy)
        z=z+np.sin(phi)*thick*7.81+np.power(.056*x,2)*.91
        z+=.89*thick*(1.-np.exp(-(x/3.12)**2))
        z+=thick*yy*4.18-.569
        X=x+.65*np.sin(2.*u+t)
        Y=center-.0114*x*x
        # +Y as longitudinal direction, so reverse the angular coordinate.
        tongue=np.stack([X,Y,z],axis=-1)[:,::-1]
        self.loft(tongue,1)
        self.rows.append((np.vstack(self.xyz)@R+origin).astype('f'))

    def add(self):
        o=self.actor;name='Band | vocal articulation'
        keys=o.data.shape_keys
        count=len(keys.key_blocks)
        assert len(self.rows)==count+1 and not keys.use_relative
        assert np.max(np.abs(self.rows[1]-self.rows[-1]))<.00001
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.rows[0].tolist(),[],self.faces)
        me.update()
        assert not me.validate(verbose=False)
        me.materials.append(mouth_material('Concert | lower enamel',(.272,.23,.193),.458,.11))
        me.materials.append(mouth_material('Concert | vowel',(.258,.046,.049),.363,.114,True))
        me.polygons.foreach_set('material_index',np.asarray(self.slots,'i'))
        for face in me.polygons:face.use_smooth=len(face.vertices)==4
        obj=bpy.data.objects.new(name,me)
        o.users_collection[0].objects.link(obj)
        obj.parent=o.parent
        group=obj.vertex_groups.new(name='Head')
        group.add(list(range(len(me.vertices))),1.,'REPLACE')
        for i,src in enumerate(keys.key_blocks):
            part=obj.shape_key_add(name=src.name,from_mix=False)
            part.data.foreach_set('co',self.rows[i+1].ravel())
            part.interpolation=src.interpolation
        new=me.shape_keys
        new.use_relative=False
        assert all(k.frame==j.frame for k,j in zip(keys.key_blocks,new.key_blocks))
        a=new.animation_data_create()
        a.action=bpy.data.actions.new('Stage | vowel changes')
        a.action_slot=a.action.slots.new(id_type='KEY',name=name)
        channel=a.action.fcurve_ensure_for_datablock(new,'eval_time',index=0)
        period=o['Performance period']
        channel.keyframe_points.add(2)
        channel.keyframe_points[0].co=(1.,keys.key_blocks[0].frame)
        channel.keyframe_points[1].co=(1.+period,keys.key_blocks[-1].frame)
        for k in channel.keyframe_points:k.interpolation='LINEAR'
        channel.modifiers.new('CYCLES');channel.update()
        mod=obj.modifiers.new('Match lead / head','ARMATURE')
        mod.object=o.parent
        obj['Lower arch']='Follows the head and the absolute shape sequence. Teeth recess behind the lip.'
        print('Vowels',count,len(me.vertices),'on',obj.parent.name,flush=True)

def inflect(part,R,u):
    # A short lift on one side and compression at the other. Never
    # displace the mouth by more than the original expression basis.
    q=part.p
    f=part.h
    sl=slice(part.start,part.start+4388)
    if not hasattr(part,'first_patch'):
        a=f['caucasian-female-young'][:4388]
        x,y,z=a.T
        rise=f['african-mouth-corner-puller'][:4388]
        smile=f['african-mouth-elevation'][:4388]
        left=np.tanh(x/14.)
        lip=np.exp(-((x/21.)**2+((z-10.5)/6.25)**2))*smooth((y-64.)/22.)
        philtrum=np.exp(-((x/4.7)**2+((z-27.)/8.7)**2))*smooth((y-63.)/27.)
        cheek=np.exp(-(((np.abs(x)-38.)/18.5)**2+((z-42.)/18.6)**2))*smooth((y-61.)/29.)
        part.first_patch=x,left,lip,philtrum,cheek,rise,smile
    x,left,lip,philtrum,cheek,rise,smile=part.first_patch
    # The leading corner switches naturally as the gaze travels.
    tension=.076+.068*cos(9.*u-.46)+.061*sin(3.*u+.83)
    vowel=.5+.231*sin(16.*u+.35)+.164*cos(9.*u+.71)+.099*sin(20.*u-.37)
    asym=.045+.127*sin(2*u-.52)
    v=(tension+left*asym)[:,None]*rise+.101*vowel*smile
    v[:,0]-=.076*lip*x*(1.-vowel)
    v[:,1]+=lip*(1.-vowel)*1.96+.584*cheek-.773*philtrum
    v[:,2]+=cheek*(.818+.881*vowel)
    q[sl]+=v@R
