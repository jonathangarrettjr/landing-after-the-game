def lanterns():
    global tangerine,red,azure,brass,litglass,cloth,teal,ad,amber,cream,ice
    tangerine=mat('Tiger canvas','#ff5a12',.6,0,.36)
    azure=mat('Navy • striped canvas','#103e9d',.5,0,.16)
    red=mat('Crimson canvas','#b21427',.58,0,.17)
    brass=mat('Handrail • brass','#c9964f',.24,.71)
    teal=mat('Teal • mullions','#10444b',.29,.35)
    ad=mat('Shop sign • gold','#ff991c',.38,0,4.7)
    cream=mat('Ivory • linen','#ffdfad',.48,0,.28)
    ice=mat('Blue neon','#47c7ff',.28,0,6)
    amber=mat('Filament amber','#ff973d',.3,0,8)
    litglass=[mat('Clubs | '+str(i),h,.19,.26,e) for i,(h,e) in enumerate([('#ff9332',1.15),('#ffc06a',1.75),('#f07c29',.63),('#512e21',.8),('#305879',.85),('#151928',0),('#ff9e49',.38),('#ad5b25',.76)])]
def railing(A,B,m=None,cap=None):
    A=Vector(A);B=Vector(B)
    def pos(t,z):return A.lerp(B,t)+Vector((0,0,z))
    m=m or green
    length=(B-A).length
    for z,r in [(.11,.029),(.87,.024),(1.06,.055)]:rod(pos(0,z),pos(1,z),r,m if z<1 else cap or metal,12)
    n=ceil(length/1.55)
    for j in range(n+1):rod(pos(j/n,0),pos(j/n,1.06),.044,m)
    n=ceil(length/.14)
    for j in range(1,n):rod(pos(j/n,.11),pos(j/n,.87),.015,m,5)
