"""Solace: secondary prosthetics and corneal light for the two close shots.
Use only with the Mercy 8.2 physical bust. XYZ deformations and point attrs.
A non-destructive layer above the captured lip/blink performance."""
from types import SimpleNamespace
from collections import Counter
import bpy, math, numpy as np
from mathutils.kdtree import KDTree
import anatomy_hulk as H, titan
from anatomy_hulk import sat,g,ellipse,gate,mix,mul,_volume,_anatomical,_field
from express import read,write
from keyring import scale,card
from pore import _mouth
from lab import SHOTS
def sculpt(p):
    x,y,z=_anatomical(p);surf=gate(z,95.,146.)
    L=p.take=='Snarl'
    def E(cx,cy,a,b,t=0.):return ellipse(x,y,cx,cy,a,b,t)
    n=_field(x,y,z,6.2,344);d=_field(x,y,z,18.,442)
    alar=E(443,223,30,23,.21)+E(544.,227.,24,25,-.21)
    tip=E(494,225,35,29);nose=E(496,205,63,59)
    dorsum=E(494,165,33,57)
    sill=E(490,245,44,17)
    sept=E(494,251,19,16)
    slot=E(456,236,18,6.4,.182)+E(536,237,13.,6.,-.216)
    radix=E(495,126,33,54)
    brows=E(408,104,72,38,.114)+E(570,113,69,37,-.141)
    flange=E(467,103,33,39,-.048)+E(530.,103.,35,42,.18)
    # Compression at the upper lip and the columella, broader, less angular cartilage.
    dx=.129*(x-493.)*nose+3.63*tip+1.9*dorsum-1.97*alar
    dy=-8.79*nose-6.49*sept-2.21*tip-1.53*alar+1.18*slot
    dz=-19.02*tip-4.72*sept+5.67*sill+3.55*alar+3.97*slot-3.81*radix+1.22*dorsum
    # Smooth irregularities of the alar junction in depth, keeping a low-relief nostril rim.
    face=titan._sample(p);u,h,v=_anatomical(SimpleNamespace(v=face))
    assert p.n==414*487
    def blur(values,rx,ry,weight):
        return titan._knit_grid(values.reshape(414,487),weight.reshape(414,487),rx,ry).ravel()
    texture=E(493,209,81,61)
    fair=np.clip(blur(v,8,8,surf)-v,-29.,29.)
    dz+=fair*sat(texture*1.31+.4*alar)+.35*n*nose
    # Create an actual mound across the bridge, rather than a ridge between flat panels.
    apex=E(493,212,42,30)
    dz+=11.64*apex+3.85*E(462,207,33,24)+3.14*E(529,219,27,24)
    dx+=2.64*apex
    # Upper and lower tarsal plates move in complementary directions.
    top=np.zeros_like(x);low=top.copy();fat=low.copy();cleft=low.copy();wet=low.copy()
    for a,b,q in [(389.,143.5,-1.),(582.,161.,1.)]:
        u=(x-a)*q;e=y-b-.108*(x-a)+.00238*u*u
        band=g(u,36.)
        top+=band*g(e+11.7,8.1);low+=band*g(e-9.7,7.4)
        fat+=g(u-1.3,43.)*g(e-18.,12.)
        cleft+=g(u-3.,51.)*g(e-28.-.073*u+.45*n,3.8)
        wet+=g(u-3.,47.)*g(e-11.8-.018*u,4.61)
    dx+=1.18*flange-.017*(x-476.)*brows
    dy-=2.37*brows+1.79*flange-1.04*radix
    dz+=-3.38*brows-2.23*flange+1.17*fat-2.7*cleft+1.59*wet
    move=mul(_volume(n*.27*wet,-6.41*top+2.016*low+.666*wet,-.344*top+.28*low),surf)
    # Release the eye slit only between blinks; the gaze and the tear lines follow the lids.
    keys=p.o.data.shape_keys
    tracks=[fc for fc in keys.animation_data.action.fcurves if 'Lids | screen' in fc.data_path]
    holds=[(f,float(np.clip((1.-max([fc.evaluate(f) for fc in tracks] or [0.]))*1.136,0,1))) for f in range(p.now,p.last+1)]
    # The original nasolabial groove was both too straight and too hard under the hot edge.
    lt=x-H._smooth_curve(y,[154,186,216,254,332,389],[473,429,402,361,310,294])
    rt=x-H._smooth_curve(y,[150,186,216,254,335,386],[517,548,561,585,615,623])
    zone=gate(y,177.,202.)*g(y-262,74.)
    valley=zone*(g(lt+.7*n,6.4)+.83*g(rt-.72*n,5.8))
    high=zone*(g(lt+9.+n,15.)+.89*g(rt-9.-.81*n,12.))
    apple=E(342.,221.,45,46,.1)+E(612.,233.,34,52,-.12)
    dz+=4.17*valley-3.21*high+7.4*apple+1.41*n*valley
    dz+=np.clip(blur(v,6,5,surf)-v,-16.,16.)*.64*sat(.71*zone+apple)*gate(abs(x-488.),47.,83.)
    dx+=.032*(x-470.)*apple
    dy+=2.13*apple+1.51*d*valley
    upper,lower=_mouth(x)
    wide=E(465,374,152,49)
    corners=E(365,365,40,32,-.12)+E(574,365,39,30,.21)
    enter=gate(x,332.,370.)*gate(x,605,564.)
    body=enter*g(y-lower-9.,15.3)
    cushion=enter*g(y-lower-15.,12.7)*g(x-468.,95.)
    red=enter*g(y-upper+7.1,11.9)
    jut=E(466,443,147,62)
    # A shorter oral aperture and a lower molar crease, visible bulb and labiomental sulcus.
    dx+=-.107*(x-466.)*wide+3.58*wide+2.31*cushion
    dy+=(-.03 if L else -1.85)*wide+5.39*corners+1.33*body-1.53*red-1.37*jut
    dz+=9.78*body+10.81*cushion+1.09*red+2.89*corners-3.51*jut-3.93*enter*g(y-lower-32,7.82)
    fold=g(y-lower-8.4,11.4)*g(x-467,89.)
    line=(np.sin(x*1.024+.081*y+1.158*n+.628*d)+.36*np.sin(.508*x-.073*y+.46*d))*fold
    dz+=.913*line
    chin=E(469,460,122,67)
    hinge=E(445,439,164,83)
    fulcrum=E(467,393,61,27)
    gum=E(468,355,74,19)
    pit=g(y-lower-31.7,8.)*g(x-458.,92.)
    dy-=6.36*chin+2.16*hinge-2.8*fulcrum+2.2*gum
    dz+=11.2*chin-3.6*hinge-6.83*pit+2.67*fulcrum
    dx+=.052*(x-465.)*hinge
    dz+=6.77*valley-6.96*high-5.24*apple-3.7*dorsum
    # Add tension around the nose towards the near cheek.
    dx+=4.4*nose+1.17*apex
    dy+=2.03*nose+.915*slot
    dz+=3.1*apex-4.19*alar+1.16*tip
    # Replace the frontal ridge by two medial crura plus a curved, round nasal tip.
    # Keep both nostril shadows inside the alae. Vertical diffusion of the central
    # plane restores the columella rather than a horizontal bar below the wings.
    centre=E(499,226,38.,31.)
    cup=E(491,245,27.,19.)
    left=E(451.,222.,25,26,.15);right=E(538.,224.,22,21,-.11)
    cav=E(455.,239.,16.,6.41,.246)+E(532.,239.,13.67,6.22,-.221)
    bowl=E(497.,246.,20,15)
    pillars=E(468.,290.,12.,38,.11)+E(493.,293.,13.,41,-.08)
    trough=E(480.,297.,8.1,38.)
    low=E(491,231,73,57)
    target=blur(v+dz,13,11,surf)
    softened=np.clip(target-v-dz,-34.,34.)
    dz+=1.093*low*softened+9.61*centre+10.52*cup+5.14*bowl-14.78*cav+4.44*(left+right)
    dz+=3.2*pillars-4.31*trough
    dx+=-.252*(x-496.)*low-4.53*centre+1.9*cup
    dy+=6.04*cup+6.46*bowl+1.22*left+3.13*right-2.42*centre
    # Curved fold underneath the tarsus with deflected shadows at the nasal side.
    bag=E(401.,175.,49.,13.,-.119)+E(592.,185.,44.,13.,.08)
    browroll=E(410.,109.,75,37,.123)+E(578.,117.,57.,32.,-.21)
    peak=E(514.,98.,15,57,-.209)+E(458.,90.,16.,53.,.19)
    dy+=2.78*browroll-1.31*bag
    dz+=2.49*bag+4.62*browroll+3.95*peak
    nest=E(369.,246.,86.,67.,-.219)+E(621.,256.,71.,73.,-.04)
    soften=blur(v+dz,10,8,surf)-(v+dz)
    dz+=np.clip(soften,-29.,29.)*sat(1.108*nest)+2.17*apple
    groove=E(366.,245.,7.5,68.,-1.13)
    tL=x-H._smooth_curve(y,[162,188,214,261,307,346,391],[448,421,403,370,339,324,306])
    tR=x-H._smooth_curve(y,[162,188,216,266,309,348,380],[528,544,549,576,597,608,611])
    stage=g(y-256.,86.)*gate(y,161.,182.)
    rail=(g(tL,7.8)+g(tR,7.1))*stage
    ridges=(g(tL+15.,16.)+g(tR-15.,18.))*stage
    dz+=-4.93*rail+3.16*ridges
    # The far oral commissure recedes in shadow; the upper crowns and the lower
    # lip sit at different depths and the gum rolls inward when gripping.
    token=E(464,382,81,24)
    lowerfold=g(y-lower-16.,11.74)*enter
    gutter=g(y-lower-33.,11.3)*enter
    cornerl=E(364,369,34,27,.42);cornerr=E(570,369,40,26,-.26)
    dx+=.003*(x-468.)*wide+.41*lowerfold
    dy+=-5.31*cornerl-7.83*cornerr+1.96*token+1.46*red-.71*body+2.94*lowerfold
    dz+=6.49*lowerfold+1.41*line-6.39*gutter+3.63*jut-2.83*cornerr
    # Convex paired alae, intervening sulci, gently squared low tip.
    profiles={
    150:[216,229,236,246,267,270,247,216,184,177],
    170:[225,228,236,251,270,271,254,236,211,197],
    190:[230,237,242,254,276,281,256,234,221,219],
    204:[239,258,270,281,304,307,279,274,243,237],
    216:[248,286,292,296,316,317,298,291,248,246],
    224:[249,285,295,303,319,319,306,295,247,244],
    230:[246,273,275,297,312,314,293,281,246,244],
    237:[245,254,247,284,307,308,277,254,240,242],
    243:[244,248,244,266,291,291,263,244,237,242],
    252:[241,245,244,250,265,264,250,241,238,243],
    266:[243,246,247,250,249,249,246,240,238,243],
    280:[248,249,253,255,253,251,248,244,242,243]}
    span=np.asarray([420,438,454,473,490,506,521,537,555,578])
    xp=(x-493.)*1.046+493.
    target=np.zeros_like(x)
    ranges=list(profiles)
    for j,k in enumerate(ranges):
        a=np.interp(y,ranges,np.eye(len(ranges))[j])
        target+=a*np.interp(xp,span,profiles[k])
    wt=gate(y,165.,193.)*gate(y,271.,249.)*gate(x,415.,437.)*gate(x,571.,546.)*surf
    value=v+dz
    goal=blur(value+(target-value)*wt,3,3,surf)
    dz+=np.clip(goal-value,-28.,28.)*sat(wt*1.47)+1.53*centre-4.19*cav
    dy-=3.31*bowl+1.64*cup
    dx+=1.02*bowl-1.43*alar-.057*(x-496.)*low
    shoulder=E(353.,155.,57,38)+E(622.,194.,42,29)
    dx+=.035*(x-484.)*shoulder
    dz+=4.26*shoulder+5.21*browroll-2.31*bag+2.12*peak
    # Loosen the lip seam at the midpoint without tearing the oral commissures.
    arch=g(y-upper+3.5,10.4)*enter
    labium=g(y-lower-8.2,11.5)*enter
    basepad=g(y-lower-22.,14.)*enter
    dy+=3.8*labium+2.96*basepad-4.21*corners+1.41*red
    dz+=2.91*basepad-.33*line-5.55*labium-2.8*arch
    # Broader edges and darker undercut on the far side. Simplify crowded folds.
    surface=v+dz
    fair=blur(surface,6,6,surf)
    dx+=-.042*(x-496.)*nose+5.37*nose-.065*(x-478.)*wide
    dz+=sat(.91*low+.86*trough+apple*.32)*np.clip(fair-surface,-18.,18.)
    dz+=2.4*trough-1.44*pillars-3.21*apex-2.11*bowl+3.04*sill-2.31*slot+2.76*basepad
    dz+=-5.73*high+1.16*ridges-.97*rail-6.23*brows-4.84*browroll
    dy+=-3.51*top-2.21*radix+.93*bag-1.64*low+1.34*apex
    dy+=-3.72*labium-1.77*body-1.23*basepad+4.12*corners+2.79*arch-1.54*cornerr
    dx+=1.6*shoulder
    # Calm cheek compression and define the soft lower lid and chin.
    dx+=.021*(x-492.)*nose
    dy+=-1.81*tip-1.19*centre+2.11*bag+2.11*browroll-1.78*top
    dz+=-3.79*top-1.89*fat+2.38*wet+2.84*bag-2.733*cleft
    dz+=2.73*basepad-2.97*body
    dz+=-3.21*bowl+4.52*centre-2.71*trough+1.61*high
    dx+=5.21*wide-.021*(x-473.)*wide
    dy+=-6.17*corners-2.18*wide+1.44*basepad-1.52*labium-1.34*bag
    # Shape a broader, asymmetric nasal tip and lift the upper tarsus.
    dy+=-4.73*top-1.31*browroll+1.47*bag+.94*wet-1.78*cup+1.61*nose+1.26*centre
    dz+=-4.16*browroll-2.43*top-2.16*bag+3.64*wet-1.78*cleft
    dx+=.13*(x-492.)*nose+3.23*centre-1.87*cup
    dz+=4.05*cup+2.23*centre+4.58*left+2.52*right-4.1*slot-1.77*trough
    dy+=2.35*wide+1.72*labium-.81*red+4.34*corners
    dx+=.073*(x-468.)*wide
    dz+=3.64*body-1.19*labium+1.57*line-2.41*pit
    # Seat each globe in the socket separately. Recess the inner orbital skin
    # under the pupil; preserve a continuous fold for the closed-lid poses.
    uy=y-160.-.113*(x-582.)+.0026*(x-582.)**2
    ly=y-143.-.093*(x-389.)+.00226*(x-389.)**2
    nearL=g(uy,7.7)*g(x-580.,19.9)
    nearR=g(ly,6.8)*g(x-389.,21.)
    pad=g(uy-16.,7.7)*g(x-574.,23.)
    up=g(uy+9.4,6.4)*g(x-583.,29.)
    basin=g(uy-3.1,16.)*g(x-578.,33.)
    if L:
        move+=mul(_volume(0.*x,4.38*pad-.44*up,-5.23*nearL-1.41*nearR-2.22*basin-2.68*pad),surf)
        dy+=3.11*pad
        dz+=-1.23*nearL
    else:
        move+=mul(_volume(0.*x,.88*pad+1.14*up,.91*nearR-.698*nearL-2.01*pad),surf)
    dz+=-1.49*line-1.48*labium+1.51*basepad+.55*fold*d
    dy+=2.31*corners-1.63*arch+1.6*labium
    dx+=-.018*(x-465.)*wide
    jowl=E(455.,384.,165.,136.)
    mass=E(462.,233.,208.,178.)
    dx+=.028*(x-494.)*jowl+.029*(x-480.)*mass+3.1*apex
    dy+=.033*(287.-y)*jowl+2.91*cornerl+1.94*cornerr+.94*arch+1.33*basepad
    dy+=-1.93*peak-1.21*brows
    dz+=4.49*basepad+3.41*lowerfold+4.17*gutter-2.89*pit-3.62*arch-4.26*valley+1.58*ridges
    dx+=.063*(x-455.)*wide+1.81*body
    # Almost closed inner aperture, held contact in the lower lid under tension
    thin=g(uy+3.,6.7)*g(x-581.,24.)
    underiris=g(uy-6.,6.4)*g(x-581.,19.8)
    inner=g(ly+5.,10.3)*g(x-388.,25.)
    move+=mul(_volume(0.*x,1.61*thin-.76*underiris+.71*inner,1.57*thin+.72*inner+.47*underiris),surf)
    # Variable furrows and an unpolished lip between the specular ridges.
    rind=gate(x,329.,387.)*gate(x,606.,553.)*g(y-lower-12.,9.1)
    dd=blur(v+dz,3,1,surf)-v-dz
    dz+=np.clip(dd,-3.,3.)*sat(1.41*rind)+rind*(.27*n+.15*d)
    dx+=1.5*n*rind-.037*(x-470.)*wide-1.92*body
    dy+=2.82*cornerr-.861*arch+1.45*basepad-.92*body
    dz+=2.56*body+3.61*basepad-1.39*arch-.83*line
    if L:
        # The upper lip retracts on impact and the right lower lid clears the iris in the squint.
        hold=[(k,np.interp(k,[3132,3151,3157,3165,3173,3183,3187],[.0,.0,.55,1.,.78,.05,.0])) for k in range(p.now,p.last+1)]
        lift=mul(_volume(-.89*nearL,5.12*pad+1.13*underiris+.98*body-1.19*red,-2.83*nearL-2.04*pad-1.47*basin),surf)
        titan._key(p,'98  Tension below the eye',lift,hold,.036)
    # Surface response separates oil, diffuse pigment and isotropic relief.
    c=read(p,H.COLOUR)
    avg=np.stack([blur(c[:,i],5,5,surf) for i in range(3)],axis=1)
    c+=mul(avg-c,.426*surf)
    c=mul(c,1.+surf*(.038*apple-.136*valley-.26*high+.078*tip+.051*nose+.113*sill-.161*slot
        -.086*brows-.123*cleft+.341*wet+.06*fat+.162*body+.37*cushion-.34*pit+.05*n+.024*d+.061*line-.119*corners))
    c=mix(c,(.102,.104,.06),.147*surf*sat(nose+apple+fat+.46*dorsum))
    c=mix(c,(.051,.053,.046),.216*surf*sat(red+body))
    c=mix(c,(.106,.128,.081),.034*surf)
    c=mul(c,1.+surf*(.128*bag-.049*trough+.119*centre-.48*cav-.16*cup+.069*pillars-.11*wide-.18*rail
          +.13*ridges-.136*red+.29*lowerfold-.159*gutter+.041*line-.21*peak-.14*browroll-.24*high))
    c=mix(c,(.047,.074,.036),.326*surf*sat(ridges+.69*nest+.33*apple))
    c=mix(c,(.011,.014,.012),.39*surf*sat(.38*trough+.98*cav+.31*rail+.179*high))
    c=mix(c,(.066,.064,.061),.19*surf*lowerfold)
    c=mul(c,1.-surf*(.127*wide+.12*apple+.054*tip+.157*brows+.121*cup-.27*gutter-.416*basepad-.09*cornerl+.138*peak))
    c=mix(c,(.071,.082,.055),sat(.17*bag+.173*cushion+.09*apple+.12*tip)*surf)
    c=mix(c,(.037,.051,.042),surf*sat(.477*trough+.231*wide+.191*high+.269*peak))
    c=mul(c,1.+surf*(.097*apex-.134*cup-.118*alar))
    c=mul(c,1.-surf*(.177*high+.19*zone*gate(x,435.,412.)-.26*bag-.13*fat+.162*cleft+.026*wide-.15*lowerfold-.12*wet-.082*apex+.041*brows+.11*arch))
    c=mul(c,1.+surf*(.139*tip+.135*dorsum-.123*arch-.1*labium+.154*bag+.116*wet-.176*cav+.139*peak-.112*red))
    c=mul(c,1.+surf*(-.273*basepad-.231*red-.114*corners+.056*apex-.171*bag-.15*wet-.085*high-.11*trough+.07*brows))
    c=mul(c,1.+surf*(-.206*thin-.079*arch+.113*body+.099*basepad-.068*red+.064*tip))
    salt=read(p,'Titan / saline edge')
    if salt is not None:write(p,'Titan / saline edge',salt*.72+surf*(.334*wet+.243*body+.092*red+.107*tip+.071*fat+.067*brows))
    oil=read(p,H.SHEEN);relief=read(p,H.RELIEF)
    titan._surface(p,c,oil*.811+surf*(.079*brows+.031*tip+.2*wet+.06*fat+.252*cushion+.054*fold),relief*.742+surf*(.121*apple+.15*body))
    shift=mul(_volume(dx,dy,dz),surf)
    p.audit['peak correction']=float(np.max(np.linalg.norm(shift,axis=-1)))
    titan._key(p,'94  Alar cartilage & lip cushions',shift,limit=.217)
    titan._key(p,'95  Relaxation of the orbicularis',move,holds,.048)
    return shift,move,holds
def apply(s,ctx):
    t=ctx['take']
    if t not in ['Snarl','Resolve'] or s.get('Solace'):return {}
    ret=dict(keys=Counter(),keyframes=0,errors=[],fixed=[])
    n=66 if t=='Snarl' else 68;shot=SHOTS[n-1]
    s.frame_set(shot['hero']);bpy.context.view_layer.update()
    known={}
    for o in H._objects(s):
        family,label=titan._identity(o) or (None,None)
        if family!='bust':continue
        v=H._basis(o.data)
        p=SimpleNamespace(o=o,v=v,n=len(v),audit=ret,now=ctx['start'],last=ctx['end'],take=t,label=label,family=family)
        known.setdefault(label,[]).append(p)
    face=known['portrait'][0]
    shift,move,track=sculpt(face)
    ret['open']=[round(track[k][1],2) for k in range(0,len(track),4)]
    x,y,z=_anatomical(face);ix=np.flatnonzero((z>71.)&(y>12.)&(y<519.))
    kd=KDTree(len(ix))
    for i in ix:kd.insert(face.v[i],int(i))
    kd.balance()
    for item,group in [('brow',3),('beard',9),('tear',1),('lashes',1)]:
        for h in known[item]:
            if h.n%group!=0:continue
            p=h.v.reshape((-1,group,3))[:,:3,:].mean(axis=1)
            idx=[];w=[]
            for v in p:
                _,j,r=kd.find(v);idx.append(j);w.append(float(np.clip(2.-r/.041,0,1)))
            def clone(delta):return np.repeat(mul(delta[np.array(idx)],np.asarray(w)),group,axis=0)
            titan._key(h,'94  Root binding • '+item,clone(shift),limit=.217)
            if item in ('tear','lashes'):titan._key(h,'95  Lid binding • '+item,clone(move),track,.048)
    for k in ('upper','lower'):
        for p in known[k]:
            u=p.v;med=u.mean(axis=0);side=(u[:,0]-med[0])/np.ptp(u[:,0]);L=k=='lower'
            h=(u[:,2]-min(u[:,2]))/np.ptp(u[:,2]);tip=(h if L else 1-h)
            m=math.sin(med[0]*42.1);q=math.sin(med[0]*73.281)
            delta=np.zeros_like(u)
            delta[:,0]=.0177-.047*(med[0]-.015)-.002*m+.00165*tip*q+.0011*side
            delta[:,1]=-.007*tip+.003*q
            delta[:,2]=-.0011+.0041*q+.0048*m*side+.0033*(2*side)**4*(1 if not L else -1)*tip
            if L:delta[:,2]+=.008*tip**1.1
            titan._key(p,'96  Offset gingival curve',delta,limit=.049)
    for k in ('white','iris','tear','pupil'):
        for p in known[k]:
            color=read(p,H.COLOUR)
            if k in ('pupil','iris'):
                med=p.v.mean(axis=0);q=p.v-med
                delta=q*np.asarray((.16 if k=='pupil' else .097,.007,.157 if k=='pupil' else .081))
                delta[:,2]+=.0031
                delta[:,1]-=.00066
                titan._key(p,'97  Adaptation to shadow',delta,limit=.019)
            if color is not None:write(p,H.COLOUR,color*dict(white=.32,iris=.518,tear=1.23,pupil=1.)[k])
    # Fit a tiny elliptical highlight at a real corneal location, parented to
    # each eye: the two eyelids occlude it, and it rolls out as the face turns.
    import bmesh
    gloss=bpy.data.materials.new('15   /   Condensed sun • cornea')
    gloss.use_nodes=True
    bs=gloss.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.2,.275,.3,1.)
    bs.inputs['Emission Color'].default_value=(.703,.935,1.,1.)
    bs.inputs['Emission Strength'].default_value=.72
    bs.inputs['Roughness'].default_value=.121
    for k in known['pupil']:
        v=titan._sample(k)
        center=v.mean(axis=0);near=float(v[:,1].min());right=k.o.name.endswith('L')
        for j,(dx,dz,w,q) in enumerate(((.0102,.0027,.0035,.0035),(.0168,.007,.00187,.00247))):
            data=bpy.data.meshes.new('15 / Interface')
            bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=9,radius=1.)
            bm.to_mesh(data);bm.free()
            o=bpy.data.objects.new('15 / Window reflection • '+str(j),data)
            s.collection.objects.link(o);o.parent=k.o
            o.location=(center[0]+dx,near-.00025,center[2]+dz)
            o.scale=(w if right else w*.633,.00087,q*1.314 if right else q)
            o.visible_shadow=False;o.visible_glossy=False;o.visible_diffuse=False
            data.materials.append(gloss)
            for poly in data.polygons:poly.use_smooth=True
    # A window low and to the right, passed through the lower edge of the brow.
    col=bpy.data.collections.new('15   /   Grey morning');s.collection.children.link(col)
    def gel(key,pos,to,w,size,a,ratio,hue,labels):
        o=card(s,col,n,key,pos,to,size,w,hue,a,ratio,.72)
        recv=bpy.data.collections.new('15   /   '+key)
        for tag in labels:
            for p in known[tag]:recv.objects.link(p.o)
        o.light_linking.receiver_collection=recv
    L=n==66
    X,Y,Z=(.0,.0,.0) if L else (-.024,.016,-.049)
    pt=lambda x,y,z:(X+x,Y+y,Z+z)
    gel('Eye / alley',pt(.082,.011,-3.076),pt(.022,.055,-3.277),.0033,.08,59,.238,(.698,.874,1.),('white','iris','tear','pupil'))
    gel('Tear meniscus',pt(.04,-.01,-3.098),pt(.046,.045,-3.282),.0256,.0087,41,1.3,(.869,.922,.89),('tear','white','iris','pupil'))
    gel('Wet lip',pt(.188,-.118,-3.087),pt(.012,-.092,-3.214),.0079,.11,28,.28,(.742,.924,1.),('portrait',))
    gel('Roof line',pt(.284,.243,-3.49),pt(.111,.11,-3.299),.032,.123,72,1.61,(.701,.866,1.),('portrait','pinna','brow','main','lock') if 'lock' in known else ('portrait','pinna','brow','main'))
    gel('Returning warmth',pt(.146,.025,-3.082),pt(.01,.013,-3.171),.0037,.061,32,.4,(1.,.914,.656),('portrait',))
    gel('Frayed cotton',(.571,.227,-3.569),(.221,.018,-3.447),.266,.233,67,1.36,(.706,.958,1.),('pectoral','filament','neck'))
    gel('Ear silhouette',(-.24,.122,-3.652),(-.19,.08,-3.39),.061,.099,47,1.45,(.621,.825,.96),('pinna','main','veils','flyaway','forelocks','silvers'))
    gel('Corneal return',pt(.054,.081,-3.099),pt(.011,.042,-3.26),.0118,.016,48,.598,(1.,.911,.848),('white','pupil','iris','tear'))
    gel('Diffuse morning',(.466,.037,-3.148),(.272,-.04,-3.49),.054,.248,64,1.24,(.835,.952,.873),('pectoral','neck'))
    for o in s.objects:
        if o.type=='LIGHT':
            for term,f in [('Sunlight | low gold',.724),('Cheek turnover',.697),('Dentine',1.29),('opening / Molar',1.06 if L else 1.66),('Meniscus',1.24),('Shoulder cyan',.749),('Jaw bounce',1.209),('Soft return from shoulder',1.12),('Day through dust',.639),('Stone fill',.565),('Bay | Through spill',.448),('Cold return',1.26),('Jaw bounce',1.37)]:
                if term.lower() in o.name.lower():scale(o.data,'energy',f);break
    for m in face.o.data.materials:
        if m.use_nodes:
            for q in m.node_tree.nodes:
                if q.type=='BUMP' and not q.inputs['Strength'].is_linked:q.inputs['Strength'].default_value*=.787
    parent=face.o.parent
    from mathutils import Euler
    def offset(ob,angles):
        q=Euler(angles).to_quaternion()
        if ob.rotation_mode=='QUATERNION':
            ob.delta_rotation_quaternion=q@ob.delta_rotation_quaternion
        else:
            ob.delta_rotation_euler=(q@ob.delta_rotation_euler.to_quaternion()).to_euler(ob.rotation_mode)
    offset(parent,(.014,.019,.142) if L else (.009,.012,.131))
    for k in known['pupil']:
        gaze=k.o.parent
        offset(gaze,(.034,.0,-.065 if L else -.052))
    traps=known['pectoral'][0].o.parent
    if traps and traps!=parent:
        traps.delta_location.z+=.025 if L else .017
        offset(traps,(-.077,.061,.004) if L else (-.025,.049,.008))
    scale(s.camera.data,'shift_x',1.,-.005 if L else .0009)
    scale(s.camera.data,'shift_y',1.,-.0031 if L else .0027)
    scale(s.camera.data,'lens',.964 if L else 1.027)
    s['Solace']='2.1 • Cartilage, lips and eye light.'
    s.frame_set(ctx['start']);bpy.context.view_layer.update();return ret
