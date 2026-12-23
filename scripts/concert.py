# Generalised five-piece and backline. Retain the live performance animation in a river-facing rig.
loadfile('stage.py')
stage()
group('Riverside • riser service area')
flight=mat('Flight cases • laminate','#181d2d',.49,.16)
for d in (-1,1):
    # Running order cases, coiled cables and corner castors
    for j in range(3):
        x=d*(3.55+j*1.131)
        y=-18.067
        H=.86+j*.099
        box((x,y,.11+H/2),(1.038,.654,H),flight)
        for dx in [-.48,.48]:
            for dy in (-.29,.29):
                ball((x+dx,y+dy,.084),.089,dark)
                box((x+dx,y+dy,.109+H/2),(.048,.051,H),metal)
        for z in [.139,H-.094,.068+H]:
            box((x,y,z),(1.055,.687,.049),metal)
        box((x,y-.337,.525),(.217,.042,.117),metal)
        box((x,y-.359,.53),(.176,.033,.071),dark)
    for j in range(5):
        cable((d*6.5,-17.37,4.809-j*.04),(d*4.348,-17.328,4.949),.431+j*.147,.014,chain)
    for j in range(3):
        x=d*(5.842+j*.333)
        box((x,-17.041,3.747),(.135,.243,3.85),iron)
    for j in [-1,1]:
        beam((7.311*d,-17.444,5.87),(d*(4.1 if j==1 else 6.762),-17.542,1.08),.032,.066,metal)
    for z in [2.641,5.609]:beam((4.08*d,-17.401,z),(7.166*d,-17.412,z),.069,.117,iron)
    # heavy hoists at the rear of the canopy
    cable((d*7.211,-17.416,5.821),(d*4.251,-17.392,4.94),.423,.023,iron)
    light('Flag staff • rear',(d*3.191,-20.526,3.367),'#ffbc85',251,1.13,(d*2.6,-16.93,4.29),75)
box((0,-17.057,4.299),(8.68,.079,1.414),navy)
label('THE  JACKSONVILLE  LANDING',(0,-17.113,4.329),7.568,cream,0,'georgiab')
for dz in [3.792,4.806]:box((0,-17.112,dz),(8.38,.014,.029),ad)
for i in range(-11,12):
    x=i*.63
    for y in [-17.732,-10.405]:
        box((x,y,6.012),(.046,.049,.272),dark)
        rod((x,y,5.798),(x,y,5.891),.027,brass)
    # seams in the sloping red canvas
    beam((x,-17.678,6.168),(x,-14.07,6.545),.017,.026,velvet)
    beam((x,-14.07,6.545),(x,-10.473,6.16),.017,.026,velvet)
for i in range(-2,3):
    x=3.1*i
    box((x,-17.7,1.107),(.123,.118,.276),iron)
    # tie-off
    rod((x-.14,-17.777,1.185),(x+.14,-17.777,1.185),.028,brass)
area('Show • key',(-2,-9.95,4.75),(0,-13.4,2.26),'#ffca8b',319,4.6,1.3)
area('Show • fill',(4,-10.3,4.9),(2,-13.4,2.15),'#ffb6e1',133,2,1)
area('Balcony blue • counter',(-6,6,10),(3,1,0),'#677aff',1453,9,3)
area('Canvas • glow',(0,-13.6,9.457),(0,-13,6),'#f45c45',536,12.13,3.4)
area('Band • rim',(-1,-16.72,4.823),(-.9,-12.386,1.311),'#6faaff',384,4.61,.574)
for side in [-1,1]:
    area('Backline • magenta spill',(4.61*side,-10.914,4.73),(side*3.25,-14.674,1.07),'#e26eff' if side<0 else '#598aff',168,1.53,1.1)
# Rig axes and microphone drivers are periodic. Repeat the curves, including moving-light intensities.
loadfile('backline.py')
loadfile('night.py')
for ob in list(coll.objects):
    if ob.animation_data:timetrack(ob,None,'LINEAR',True)
    if ob.type=='LIGHT' and ob.data.animation_data:timetrack(ob.data,None,'BEZIER',True)
performerRoot=pivot('Sleiman Riverfront Stage   |   show centre',(0,-6.26,0))
