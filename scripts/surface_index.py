"""Labels for the final geometry after live hands and case bevels.
Only applied to the copy loaded into a validation process.
"""
import numpy as np
LABEL='Inspection / source'
DIGIT='Inspection / side'
# A short sleeve weld merges one original wrist vertex with one new
# vertex from the hand template. Blender averages integer attributes at
# the join. Even, offset identifiers preserve the entire original index
# after division by two and distinguish it from an ordinary vertex.
OFFSET=1048576
def field(me,name):
    x=np.empty(len(me.vertices),'i')
    me.attributes[name].data.foreach_get('value',x)
    return x
def mark(me,name,values):
    a=me.attributes.new(name,'INT','POINT')
    a.data.foreach_set('value',values)
    me.update()
def activate(o):
    taps=[m for m in o.modifiers if m.name.startswith(('Finish / fingers.','Finish / case radius'))]
    if not taps:return
    if not o.data.attributes.get(LABEL):
        assert len(o.data.vertices)<OFFSET
        mark(o.data,LABEL,2*(OFFSET+np.arange(len(o.data.vertices),dtype='i')))
    for m in taps:
        assert m.show_render
        if m.type=='NODES':
            v=next(i.identifier for i in m.node_group.interface.items_tree if i.name=='Gesture')
            template=m.properties.inputs[v]['value'].data
            val=1 if m.name.endswith('.R') else 2
            if template.attributes.get(DIGIT):assert field(template,DIGIT)[0]==val
            else:mark(template,DIGIT,np.full(len(template.vertices),val,'i'))
        m.show_viewport=True
    o.update_tag()
def labels(o,ev):
    me=ev.data
    if me.attributes.get(LABEL) is None:
        assert len(o.data.vertices)==len(me.vertices),o.name
        return np.arange(len(me.vertices)),np.zeros(len(me.vertices),'i')
    code=field(me,LABEL)
    fused=(code>=OFFSET)&(code<2*OFFSET)
    inherited=np.where(fused,code,code//2)-OFFSET
    inherited[code==0]=-1
    count=0
    digits=np.zeros(len(me.vertices),'i')
    if me.attributes.get('Palm reference'):
        marker=field(me,'Palm reference')
        z=field(me,DIGIT)
        for start in np.flatnonzero(marker==1):
            val=z[start]
            assert val in (1,2)
            width=len(z)-start
            assert width>=1649
            ends=start+1649
            while ends<len(z) and marker[ends]>1649:ends+=1
            # After a short sleeve weld the outer ring of the hand has
            # become the matching boundary of the forearm. A covered wrist
            # keeps both of the template's rings inside the long cuff.
            side='RL'[val-1]
            m=o.modifiers['Finish / fingers.'+side]
            slot=next(i.identifier for i in m.node_group.interface.items_tree if i.name=='Gesture')
            size=len(m.properties.inputs[slot]['value'].data.vertices)
            n={1673:12,1681:16}[size]
            length=size-(n if o.vertex_groups.get('Cuff seam.'+side) else 0)
            count+=size-length
            assert ends-start==length,(o.name,side,ends-start,length)
            assert np.array_equal(marker[start:ends],np.arange(1,length+1)),(o.name,side)
            digits[start:ends]=val
    ok=digits==0
    assert not np.any(fused&~ok) and np.count_nonzero(fused)==count,(o.name,int(fused.sum()),count)
    assert np.all((code[ok]>=OFFSET)&(code[ok]<4*OFFSET)),o.name
    assert np.all((inherited[ok]>=0)&(inherited[ok]<len(o.data.vertices))),o.name
    return inherited,digits
def zones(o,ev,original):
    idx,digit=labels(o,ev)
    kind=original[idx]
    for k,t in enumerate('RL',1):kind[digit==k]='Fingers.'+t
    return kind
