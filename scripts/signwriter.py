"""Final focus check on the sign shop before binding the cameras."""
import bpy
from mathutils import Vector
def refit_fascias(scene):
    # True extents after the OpenType curves have been evaluated. Preserve
    # the letter-centres and a little air inside the trim at projection scale.
    letters=[o for o in scene.objects if o.type=='FONT' and 'Ink height' in o]
    for ob in letters:
        face=ob.data.body
        if face=='AMERICAN':ob.data.space_character=1.108
        if face=='GRILL':ob.data.space_character=1.198
    bpy.context.view_layer.update()
    for ob in letters:
        face=ob.data.body
        if face in {'AMERICAN','GRILL','HOOTERS','CHICAGO  PIZZA','Fionn MacCool’s','IRISH   PUB'}:
            x={'AMERICAN':7.284,'GRILL':4.331,'HOOTERS':6.346,'CHICAGO  PIZZA':5.552,'Fionn MacCool’s':11.109,'IRISH   PUB':4.379}[face]
            h=ob['Ink height']
            bounds=[Vector(p) for p in ob.bound_box]
            ob.scale.x=x/(max(p.x for p in bounds)-min(p.x for p in bounds))
            ob.scale.y=h/(max(p.y for p in bounds)-min(p.y for p in bounds))
            if face in {'AMERICAN','GRILL','HOOTERS'}:
                center=Vector((-40.06,ob.location.y,{'AMERICAN':11.521,'GRILL':10.367,'HOOTERS':4.829}[face]))
                piv=sum(bounds,Vector((0,0,0)))/8
                ob.location=center-ob.rotation_euler.to_matrix()@Vector((piv.x*ob.scale.x,piv.y*ob.scale.y,0))
        if ob.location.x>36 and ob.location.x<44 and 11.<ob.location.z<11.59 and face in set('KOJA'):
            ob.location.x=40.06+(ob.location.x-40.06)*1.074
        if ob.location.x>36 and ob.location.x<44 and 12.<ob.location.z<13.3 and face in set('SUSHI'):
            ob.location.x=40.06+(ob.location.x-40.06)*1.061
            ob.location.z+=.067
    assert len(letters)>=45,len(letters)
    print('Letterpress',len(letters),'measured curves',flush=True)
    # Carry the curtain-wall mullions down to the outer awning strut. The
    # lower transom meets the side columns at both ends of each gable.
    lib=next(c for c in bpy.data.collections if 'River pavilions' in c.name)
    for x in [-40.06,40.06]:
        for y in [-25.49,-7.23]:
            P=[];Q=[];slots=[]
            def block(X,z,w,d,h,mat):
                a=len(P)
                P.extend([(X+i*w/2,j*d/2,z+k*h/2) for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
                Q.extend([tuple(a+p for p in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
                slots.extend([mat]*6)
            block(0,9.327,10.398,.208,.281,0)
            block(0,8.116,10.399,.238,.158,0)
            for k in range(-4,5):
                block(k*1.135,8.654,.121,.169,1.147,0)
            edges=[-5.181]+[1.135*k for k in range(-4,5)]+[5.181]
            for i,j in zip(edges,edges[1:]):
                block((i+j)*.5,8.692,j-i-.009,.039,1.06,1)
            me=bpy.data.meshes.new('Clerestory   |   return')
            me.from_pydata(P,[],Q)
            me.materials.append(bpy.data.materials['Peacock • steel'])
            me.materials.append(bpy.data.materials['Windows • pavilion green'])
            for poly,idx in zip(me.polygons,slots):poly.material_index=idx
            ob=bpy.data.objects.new(me.name,me)
            lib.objects.link(ob)
            ob.location=(x,y,0)
            me.update()
    bpy.context.view_layer.update()
refit_fascias(bpy.context.scene)
