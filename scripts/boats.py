"""Moored boats. All positions in the boat's own coordinates, +X to the bow."""
dacron=mat('Marine • dacron','#c6c2b0',.654,.031)
hawser=mat('Marine • hawser','#95896e',.726,.024)
twill=mat('Marine • sail bag','#22334b',.59,.083)
rubberbelt=mat('Marine • rub strip','#191f26',.467,.12)
brassPort=mat('Marine • oiled brass','#bb8452',.288,.527)
def lifebuoy(center,orient=0):
    hoop(center,.267,.267,.055,tangerine,orient,28)
    hoop(center,.332,.332,.0087,dacron,orient,25)
    for k in range(4):
        phi=k*pi/2+.72
        def p(t):return Vector(center)+Vector((.267*cos(t)*cos(orient),.267*cos(t)*sin(orient),.267*sin(t)))
        rod(p(phi-.127),p(phi+.127),.058,coatwhite,10)
def quarterdeck(cabin=True):
    # Transom ladder, boarding platform and two fairleads
    for d in (-1,1):
        for h in [1.564,1.843]:rod((-5.924,d*.714,h),(-5.924,d*1.578,h),.017,winch,7)
        for y in (.718,1.554):rod((-5.921,d*y,1.202),(-5.921,d*y,1.87),.024,winch,8)
        for dx in ([0,.297] if d==1 else []):
            y=.991+dx
            rod((-6.55,y,.338),(-6.55,y,.961),.021,winch,7)
            rod((-6.55,y,.972),(-6.069,y,1.321),.021,winch,7)
        for h in ([.427,.645,.843] if d==1 else []):
            rod((-6.55,.961,h),(-6.55,1.321,h),.028,winch,8)
        for x0,y0 in [(-5.41,1.75),(-1.02,1.84),(4.733,1.112)]:
            z=1.32+max(0.,x0-1.08)*.084
            box((x0,y0*d,z),(.266,.084,.046),winch)
            box((x0,.999*y0*d,z+.048),(.109,.078,.087),winch)
            rod((x0-.167,y0*d,z+.116),(x0+.167,y0*d,z+.116),.027,winch,7)
        if cabin:
            rod((-5.911,1.653*d,1.498),(-3.191,1.655*d,1.689),.036,coatwhite,8)
            rod((-5.911,1.653*d,1.78),(-3.191,1.639*d,1.921),.021,winch,7)
            for j in range(3):
                x=-5.883+j*.97
                beam((x,d*1.643,1.309),(x,d*1.642,1.835+.036*j),.033,.033,winch)
            for j in range(7):
                x=-4.198-.251*j
                box((x,.394*d,1.905),(.229,.745,.046),gunnel)
    lifebuoy((-6.149,-.723,.879),pi*.5)
def sloop():
    group('Auxiliary sloop • deck and rigging')
    # Landing weekend berth. Furled headsail and zippered cover on the boom.
    quarterdeck(False)
    box((-.41,0,1.481),(6.689,2.927,.427),coatwhite)
    for i in range(6):
        a=-3.771+i*1.138
        z=1.661+.176*sin(i*pi/6)
        Z=1.661+.176*sin((i+1)*pi/6)
        for d in [-1,1]:
            poly([(a,1.461*d,1.31),(a,1.321*d,z),(a+1.139,1.294*d,Z),(a+1.139,1.467*d,1.31)],coatwhite)
            poly([(a,1.324*d,z),(a+1.139,1.299*d,Z),(a+1.139,.056*d,Z+.075),(a,.056*d,z+.075)],coatwhite)
            if i<5:
                ball((a+.49,1.427*d,1.506+.086*sin((i+.48)*pi/6)),(.402,.048,.12),rubberbelt,14,5)
                ball((a+.49,1.443*d,1.516+.086*sin((i+.48)*pi/6)),(.35,.059,.073),litglass[4] if i%2 else chineBlack,14,5)
    for d in (-1,1):
        for j in range(5):
            x0=-5.746+j*.398
            box((x0,1.244*d,1.464),(.387,.537,.384),twill)
            box((x0,1.245*d,1.674),(.389,.551,.081),dacron)
        beam((-5.78,1.257*d,1.372),(-4.716,1.187*d,2.513),.053,.061,winch)
        beam((-3.735,1.357*d,1.636),(-3.916,1.158*d,2.469),.097,.119,twill)
        rod((-4.723,d*1.183,2.482),(-3.88,1.149*d,2.498),.079,twill,8)
        poly([(-4.705,d*1.182,2.513),(-3.89,1.173*d,2.512),(-3.89,0,2.649),(-4.708,0,2.666)],twill)
        poly([(-3.804,d*1.152,2.5),(-3.804,0,2.654),(-3.469,0,1.796),(-3.474,d*1.316,1.67)],chineBlack)
        ball((5.879,d*.581,2.079),.078,portlight if d>0 else stbd)
        for x0 in [-3.35,-1.531]:
            profile(x0,1.559*d,1.34,[(0,.123),(.026,.167),(.065,.127),(.236,.093),(.264,.131),(.309,.115)],winch)
            for y1 in range(4):
                rod((x0,d*1.581,1.42+y1*.026),(x0,d*1.581,1.448+y1*.026),.129,hawser,12)
            cable((x0,d*1.58,1.59),(2.723,d*1.391,1.563),.17,.021,hawser)
    hoop((-5.16,0,2.021),.379,.379,.026,winch,pi*.5)
    for i in range(6):
        a=tau*i/6
        rod((-5.169,0,2.021),(-5.169,.379*cos(a),2.021+.379*sin(a)),.022,winch,6)
    rod((-5.253,0,1.287),(-5.253,0,2.143),.109,coatwhite)
    for i in [-2.63,-1.616,1.982,3.121,4.693]:
        box((i,0,1.954 if i<2.65 else 1.589),(.794,.863,.089),winch)
        box((i,0,2.0 if i<2.65 else 1.635),(.682,.763,.041),chineBlack)
    rod((.549,0,1.712),(.301,0,15.019),.114,coatwhite,14,.069)
    rod((.384,0,14.814),(6.382,0,2.059),.05,twill,11,.126)
    rod((.351,0,14.844),(6.387,0,1.952),.018,hawser,6)
    rod((.449,0,3.072),(-5.02,0,3.137),.119,winch,12)
    for j in range(28):
        x=.433-j*.196
        rod((x,0,3.286),(x-.203,0,3.289),.241-j*.0032+.014*cos(2.53*j),twill,10,.238-j*.003)
        if j%6==1:rod((x,0,3.285),(x-.041,0,3.289),.253-j*.003,hawser,10)
    for d in [-1,1]:
        for h,w in [(6.585,1.893),(11.572,1.376)]:
            rod((.46,0,h),(.336,d*w,h+.185),.068,coatwhite,8,.035)
            for s0 in [-1,1]:
                rod((.33,d*w,h+.173),(.33+1.5*s0,d*1.74,1.381),.017,winch,6)
            rod((.33,d*w,h+.173),(.316,0,min(h+5.116,14.98)),.016,winch,6)
        cable((.348,d*.043,14.8),(-5.88,d*1.41,1.361),.179,.019,hawser,10)
        cable((.436,.081*d,7.34),(-4.784,d*.096,3.44),.166,.017,dacron)
        for k in range(3):
            rod((.415+.114*k,.064*d,2.132),(.317+.112*k,.065*d,10.645),.018,winch if k else dacron,6)
        rod((.517,d*.16,2.033),(-2.05,d*.169,3.118),.047,winch,7)
        rod((-2.46,d*.823,1.872),(-2.972,d*.046,3.097),.041,hawser,7)
    rod((.311,0,14.95),(.275,0,15.861),.027,winch)
    ball((.288,0,15.21),.081,bulb)
    box((.272,.0,15.742),(.757,.109,.092),rubberbelt)
    poly([(.21,.015,14.24),(.132,.023,13.33),(-1.296,.263,13.85)],tangerine)
    light('Mooring • warm canopy',(-4.286,0,2.331),'#ffae59',49,.143)
def rods_and_radar(z,j,fly):
    quarterdeck()
    if fly:
        rod((-.011,-.352,z-.521),(-.14,-.371,z+.072),.122,winch,10)
        profile(-.14,-.371,z,[(0,.216),(.09,.317),(.28,.293),(.353,.23),(.393,.11)],coatwhite)
        box((-.94,-.926,z-.021),(1.391,.423,.092),chineBlack)
        for d in [-1,1]:
            rod((.588,d*.753,z-.464),(.81,d*.861,z+.794),.031,winch)
            for q in [0,1]:
                rod((.829,d*.861,z+.771-.118*q),(.73,d*1.149,z+.748-.118*q),.031,coatwhite)
    if j==4:
        for d in (-1,1):
            p=Vector((-2.339,d*1.43,2.179))
            t=Vector((-5.778,d*2.037,6.771))
            rod(p,t,.054,winch,8,.021)
            rod(p,p.lerp(t,.26),.092,coatwhite,10,.078)
            for u in [-.187,0,.187]:rod(p.lerp(t,.197),p.lerp(t,.3)+Vector((u,d*.047,.064)),.019,winch)
            cable(p+up*.107,t+Vector((.14,0,0)),.374,.012,dacron)
            rod((-2.252,d*1.367,3.541),(-2.159,d*1.233,5.04),.047,coatwhite,8)
            for k in range(4):rod((-2.241,d*1.247,3.77+k*.374),(-2.214,d*1.394,3.775+k*.374),.031,winch)
        for h in [4.65,5.102]:
            rod((-2.168,-1.271,h),(-2.168,1.271,h),.048,winch,9)
        for k in range(7):
            y=-1.09+k*.363
            p=Vector((-2.261,y,4.62))
            d=Vector((-.681,y*.362,.94))
            rod(p,p+.38*d,.067,winch,8)
            if k==4:continue
            rod(p+.17*d,p+d*(1.89+.32*cos(2.2*k)),.023,rubberbelt,7,.0081)
            ball(p+.536*d,.11,brassPort,7,5)
    for d in (-1,1):
        # hatch handles, rub-strips, VHF whip and stern name trim
        for k in range(5):
            box((-3.21+k*1.117,1.56*d,1.738),(.629,.032,.017),winch)
        beam((-5.843,1.627*d,1.151),(-2.806,1.888*d,1.068),.043,.048,rubberbelt)
    beam((-.384,-.874,z-.369),(-.618,-.936,z+1.83),.027,.028,coatwhite)
    box((-6.11,.311,.893),(.041,1.217,.041),brassPort)
