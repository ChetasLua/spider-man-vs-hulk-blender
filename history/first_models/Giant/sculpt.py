"""Anatomical lofts, in frame-3295 guide coordinates. Run via assemble.py in Blender."""
import numpy as np
from math import pi

S=250.
X0=466.
Y0=155.
D0=195.
TAU=2*pi
def vec(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def model(a):
    return ((a-np.array([X0,Y0,D0]))[..., [0,2,1]]*np.array([1,-1,-1])/S).astype(np.float32)
def point(x,y,d):
    return [(x-X0)/S,(D0-d)/S,(Y0-y)/S]
def length(a):
    return np.sqrt((a*a).sum(axis=-1,keepdims=True))
def unit(a):
    return a/np.maximum(1e-7,length(a))
def sat(x):
    return np.clip(x,0,1)
def ramp(x,l,h):
    a=sat((x-l)/(h-l))
    return a*a*(3-2*a)
def g(x):
    return np.exp(-np.minimum(37,x*x))
def pulse(x,l,h,m):
    return ramp(x,l-m,l+m)*ramp(x,h+m,h-m)
def G(x,y,X,Y,W,H,tilt=0):
    return g((x-X)/W)*g((y-Y-(x-X)*tilt)/H)
def herm(x,keys,vals):
    """Monotone Hermite through manually placed guide points."""
    xp,yp=np.asarray(keys),np.asarray(vals)
    m=np.diff(yp)/np.diff(xp)
    k=np.zeros_like(yp,dtype=float)
    k[0],k[-1]=m[0],m[-1]
    l,r=m[:-1],m[1:]
    sel=(l*r)>0
    k[1:-1][sel]=2*l[sel]*r[sel]/(l[sel]+r[sel])
    i=np.clip(np.searchsorted(xp,x)-1,0,len(xp)-2)
    span=xp[i+1]-xp[i]
    t=sat((x-xp[i])/span)
    return (1-t)**2*((1+2*t)*yp[i]+t*span*k[i])+t*t*((3-2*t)*yp[i+1]-(1-t)*span*k[i+1])
def arc(t,points):
    return herm(t,*zip(*points))

# y across the camera, left & right projected outline, anterior and posterior limits
PROFILE=np.asarray([
    [-153,439,453,-31,-48],
    [-151,418,480,2,-86],
    [-146,396,503,34,-117],
    [-138,371,529,61,-145],
    [-121,332,567,103,-179],
    [-95,292,607,142,-219],
    [-61,259,638,177,-254],
    [-13,238,664,201,-280],
    [30,229,680,210,-291],
    [65,226,687,216,-294],
    [92,224,691,220,-288],
    [122,222,688,218,-279],
    [148,222,681,205,-263],
    [165,223,675,201,-249],
    [180,225,671,204,-236],
    [215,228,669,210,-214],
    [242,231,665,211,-193],
    [286,234,651,209,-175],
    [320,237,638,208,-158],
    [350,243,626,211,-142],
    [381,252,614,209,-116],
    [400,263,604,202,-95],
    [423,281,591,195,-52],
    [453,315,577,193,6],
    [476,334,566,196,57],
    [496,349,554,192,96],
    [514,381,528,177,128],
    [521,416,498,162,141],
    [524,451,458,154,151],
],float)

def profile(y):
    yy,L,R,F,B=PROFILE.T
    return (herm(y,yy,v) for v in [L,R,F,B])
def outline(x,y):
    L,R,F,B=profile(y)
    q=(2*x-L-R)/(R-L)
    return q
def base(x,y,back=False):
    l,r,f,b=profile(y)
    q=np.clip((2*x-l-r)/(r-l),-1,1)
    taper=np.sqrt(np.maximum(0.,1-q*q))
    middle=(b+f)*.5
    depth=(f-b)*.5
    flatten=ramp(y,-118,14)*ramp(y,530,390)
    jaw=ramp(y,150,357)*ramp(y,520,422)
    if back:
        return middle-depth*taper
    # A broad frontal shelf, narrower mandible, slightly turned away on the left.
    pad=(.19+.035*jaw)*flatten
    return middle+depth*taper*(1+q*q*pad)+flatten*22.0*q*taper

def orbit(x,i):
    if i==0:
        lx=[318,342,357,375,390,410,421,435,451]
        up=[143,143,141,137,134.6,137.8,141,146,149]
        lo=[143,144,147,150.6,151.9,151,149.5,148,149]
    else:
        lx=[530,543,554,570,584,599,613,627,641]
        up=[160,159,157,154.5,154.8,158.1,162.5,168,172]
        lo=[160,161,163,166.1,168.6,170.4,170.7,170,172]
    u,l=herm(x,lx,up),herm(x,lx,lo)
    # Register the dark upper and lower wet lines, not just the visible white.
    gap=np.maximum(l-u,0.)
    return u-.087*gap,l+.041*gap

def mouth(x):
    px=[337,351,362,376,394,414,434,454,469,485,495,514,533,548,562,574,582,596,606]
    up=[364,365,365,363,360,358,358.5,360,362.4,364.1,364.7,364.4,363.6,363.2,362.9,362.7,363.3,366.7,371]
    lo=[364,365,368,373.3,380,383.5,387,390.5,393,393.1,391.6,388.6,384.4,379.5,373,366.8,363.9,366.7,371]
    return herm(x,px,up),herm(x,px,lo)
EYES=[(388.,143.6,138.,50.),(581.3,161.4,136.,46.)]

def terrain(x,y):
    x,y=np.broadcast_arrays(x,y)
    # Soft planar structure beneath the soft tissues.
    d=np.zeros_like(x)
    a=lambda X,Y,W,H,tilt=0.: G(x,y,X,Y,W,H,tilt)
    d+=14*a(464,6,160,141)+4.2*a(515,64,107,75)
    d-=17*a(269,115,66,80,-.24)+13*a(660,117,38,76,-.08)
    # Cheekbones, masseter, broad dentary mound and chin cleft.
    d+=24*a(305,221,81,53,-.15)+16*a(628,237,49,51,.095)
    d+=20*a(289,337,48,92,-.55)+15*a(599,334,33,97,.26)
    d-=12*a(322,302,48,62,-.64)+8.8*a(618,295,20,66,.6)
    d+=27*a(476,319,143,113)+7*a(403,298,68,60,-.1)
    d+=20*a(465,458,99,48)+5.9*a(445,466,116,40)
    d-=4.3*a(463,482,10,24)
    d+=4.6*a(425,471,26,25)+4.7*a(505,475,28,24)
    # Nasolabial furrows, with rolled-in upper lip and crease under cheek.
    for i,guide in enumerate([
        [(150,479),(173,445),(188,421),(218,391),(255,354),(302,316),(348,296),(378,293)],
        [(169,527),(188,546),(216,564),(260,584),(295,605),(326,614),(365,619),(389,620)]
    ]):
        sign=(-1 if i==0 else 1)
        cx=arc(y,guide)
        q=(x-cx)*sign
        amp=ramp(y,147+12*i,207)*ramp(y,376,289)
        d-=8.5*g(q/(6.4 if i==0 else 5.1))*amp
        d+=8.1*g((q-19)/(17 if i==0 else 13))*amp
        d+=8.5*g((q+18)/(18 if i==0 else 15))*amp
        d-=2.9*g((q-44)/6)*amp*g((y-241)/55)
    # Superciliary boss and eyelid folds.
    for i,(cx,cy,cz,r) in enumerate(EYES):
        ulo,llo=orbit(x,i)
        hx=x-cx
        d-=26*a(cx,cy+1,66,38,.07)
        d-=8.6*a(cx,cy+4,52,22,.09)
        d-=8.4*a(cx,cy-12,54,12.5,.04)
        if i==0:
            b=arc(x,[(251,91),(298,89),(340,89),(380,99),(420,111),(451,113),(469,99),(495,84)])
            extent=pulse(x,274,475,35)
            h=y-b
            d+=37*extent*g(h/np.where(h<0,66,36))
            d+=9.4*g((h-16)/20)*extent
            d-=7.8*g((h-43)/6.6)*extent*g((x-360)/88)
            d+=5.7*a(330,66,69,35)
            d+=13*a(454,104,31,31,-.4)
        else:
            b=arc(x,[(494,100),(534,109),(551,119),(585,120),(620,121),(653,128),(704,120)])
            extent=pulse(x,529,687,24)
            h=y-b
            d+=38.5*extent*g(h/np.where(h<0,63,38))
            d+=11*g((h-13)/20)*extent
            d-=6.3*g((h-38)/5.6)*extent*g((x-610)/70)
            d+=14.8*a(552,109,27,38,.3)
            d+=17*a(649,127,46,30)
        # Lower orbital fat pads compress, with nested curved crease.
        span=64. if not i else 51.
        w=g(hx/span)
        z0=llo+8.4-.004*hx**2
        d+=7.4*g((y-z0)/12)*w
        d-=4.1*g((y-z0-9.4)/3.2)*w
        d+=3.8*g((y-llo-3.6)/3.45)*g(hx/(span*.75))
        d-=3.56*g((y-llo-7.8)/2.2)*g(hx/(span*.72))
        d+=6.4*g((y-z0-18)/11)*w
        cool=y-llo-14.5+.00298*hx**2-.91*np.sin(hx/8.4+1.2*i)
        d-=2.4*g(cool/1.84)*g((hx-11)/31)
        d+=1.84*g((cool+4.3)/3.09)*g((hx+14)/40)
        d-=2.9*g((y-z0-26)/3.8)*w
        d+=3.7*g((y-z0-29)/12)*w
        # Crow's feet.
        edge=(cx+(54 if i else -68))
        sign=1 if i else -1
        for j,m in enumerate([-.245,-.044,.19]):
            d-=(1.6-.2*j)*g((y-(cy+6+j*2.7+m*(x-edge)*sign))/1.75)*g((x-edge)/24)
    # Vertical frown channels and frontal folds.
    glab=g((y-89)/57)
    for guide,amp,sw in [
        ([(4,430),(50,443),(91,456),(114,460),(139,465)],4.9,2.9),
        ([(7,450),(56,469),(95,481),(118,482),(142,475)],7.7,2.9),
        ([(9,476),(60,494),(95,500),(120,493),(147,480)],8.3,4.1),
        ([(6,521),(75,516),(110,518),(132,522),(147,536)],6.7,3.6),
        ([(2,555),(71,542),(116,545),(150,554)],5.3,2.75),
        ([(10,586),(68,568),(105,563),(141,567)],3.8,2.9)
    ]:
        dx=x-arc(y,guide)
        micro=1.39*np.sin(y/14+amp)+.42*np.sin(y/4.9+sw)
        dx+=micro
        d+=glab*(-.70*amp*g(dx/(sw*1.09))+.52*amp*g((dx+6.5)/7.9))
    d+=12.4*a(514,97,38,62)+6*a(485,112,22,27)
    for j in range(4):
        ridge=16-19*j+.00049*(x-467)**2+.05*(x-450)+1.4*np.sin((x-380)/29+j*.79)
        d+=(2.3*g((y-ridge+3)/5.9)-1.9*g((y-ridge)/1.9))*g((x-461)/144)
    # Nose bridge, lateral cartilages and wide, separated nostril apertures.
    axis=arc(y,[(50,509),(117,508),(146,513),(182,510),(208,505),(228,504),(258,496)])
    q=x-axis
    height=arc(y,[(65,3),(100,11),(129,22),(156,37),(185,56),(210,61),(225,59),(238,44),(249,24),(258,8),(267,0)])
    spread=arc(y,[(90,43),(135,33),(165,27),(189,33),(212,40),(229,38),(244,27),(267,15)])
    d+=height*g(q/spread)
    d+=17.5*a(504,219,30,26,.23)+9*a(493,236,19,17,.2)
    d+=21*a(465,213,41,24,-.33)+14*a(534,216,21,21,.34)
    d+=21*a(448,217,20.8,17.4,-.28)+12.7*a(547,225,14.9,14.8,.26)
    d-=20*a(454,233,18,5.9,.38)+14*a(542,238,10,4.9,-.32)
    d-=7*a(433,202,5.8,22,-1.6)+5.2*a(552,211,4.7,16,1.6)
    colY=255-.0078*(x-498)**2
    d-=6.6*g((y-colY)/3.05)*g((x-497)/42)
    # Upper lip, philtrum, lower lip, crease into chin.
    ph=489-.16*(y-282)
    d-=4.2*g((x-ph)/8.7)*g((y-301)/46)
    d+=2.9*g((x-ph+14)/11)*g((y-300)/47)
    d+=2.9*g((x-ph-13)/11)*g((y-300)/45)
    d+=1.42*a(427,353,25,11,.26)+1.23*a(520,357,36,8,-.31)
    d+=6.9*a(427,319,42,40)+4.9*a(535,321,41,42)
    up,lo=mouth(x)
    d+=3.7*g((y-up+24)/19)*g((x-472)/108)
    d+=13.4*g((y-up+8)/11.9)*g((x-473)/109)
    d+=16.8*g((y-lo-10)/20)*g((x-470)/107)
    d-=4.5*g((y-up+3)/3.3)*g((x-467)/99)
    d-=2.6*g((y-lo-30)/3.3)*g((x-473)/87)
    lipphi=x+.13*y+.87*np.sin(x*.67)+.37*np.sin(y*.41)
    d+=.59*(np.sin(lipphi/2.45)+.52*np.sin((x-.2*y)/1.33))*g((y-lo-12)/15)*g((x-464)/113)
    d+=5.2*a(441,405,77,16,.05)+4.8*a(497,405,43,14,-.07)
    d-=9.7*g((y-439+.0017*(x-465)**2)/7.4)*g((x-464)/90)
    d-=7.9*a(352,365,21,24)-1.2*a(356,356,9,13)
    d-=8.8*a(587,365,15,23)-1.6*a(591,355,9,12)
    # Shadow catches just inside the lips. Tooth and gingiva extend into this cavity.
    lipmask=pulse(x,349,591,13)
    cavity=ramp(y,up-2.9,up+4.2)*ramp(y,lo+3.9,lo-4.1)*lipmask
    d-=87*cavity
    return d

def skin(x,y):
    q=outline(x,y)
    d=base(x,y)+terrain(x,y)*ramp(1-np.abs(q),.0,.104)*ramp(y,524,488)
    for i,(cx,cy,cz,r) in enumerate(EYES):
        up,lo=orbit(x,i)
        w=pulse(x,cx-(50 if i==0 else 41),cx+(48 if i==0 else 44),7)
        socket=ramp(y,up-18,up-3)*ramp(y,lo+17,lo+3)*w
        z=cz+np.sqrt(np.maximum(0,r*r-(x-cx)**2-(y-cy)**2))
        opening=ramp(y,up-2.3,up+2.1)*ramp(y,lo+2.7,lo-1.9)*w
        lid=((x-cx)**2+(y-cy)**2)/r**2
        socket=np.maximum(socket,ramp(lid,1.27,.96))
        rounded=z+3.9
        d=d+(.5*(rounded-d+np.sqrt((d-rounded)**2+9.)))*socket
        d+=2.7*g((y-lo)/2.41)*w+4.9*g((y-up+4)/5.68)*w
        d-=(np.maximum(0,d-z)+5.8)*opening
    return d

def head():
    rows=np.r_[np.linspace(-153,53,60,endpoint=False),
               np.linspace(53,235,148,endpoint=False),
               np.linspace(235,313,47,endpoint=False),
               np.linspace(313,430,102,endpoint=False),
               np.linspace(430,524,57)]
    # A thinner angular step over the eyes and expression lines.
    u=np.r_[np.linspace(-pi/2,pi/2,393,endpoint=False),np.linspace(pi/2,pi*1.5,94,endpoint=False)]
    uv,y=np.meshgrid(u,rows)
    l,r,f,b=profile(y)
    x=l+(r-l)*(.5+.5*np.sin(uv))
    mask=uv<pi/2
    d=base(x,y,back=True)
    d[mask]=skin(x[mask],y[mask])
    # The registration falloff is independent of any camera projection after binding.
    blend=ramp(np.cos(uv),-.17,-.001)*ramp(y,27,62)*ramp(y,515,474)
    return vec(x,y,d),blend

def grid(m,n,wrap=True,reverse=False,caps=False):
    i=np.arange(m*n,dtype=np.int32).reshape(m,n)
    j=np.roll(i,-1,axis=1)
    fs=np.stack((i[:-1],i[1:],j[1:],j[:-1]),axis=-1)
    if not wrap: fs=fs[:,:-1]
    if reverse: fs=fs[:,:,::-1]
    f=fs.reshape(-1,4).tolist()
    if caps:
        f+=[i[0].tolist(),i[-1][::-1].tolist()] if not reverse else [i[0][::-1].tolist(),i[-1].tolist()]
    return f


def body():
    """Broad rising trapezius, collared sweep of the clavicle and major groups of
    shoulder and chest. Transverse sections: x, top, bottom, centre, front, back."""
    PROFILE_BODY=np.array([
        [-399,499,537,-206,-185,-224],
        [-390,422,608,-203,-145,-269],
        [-368,369,691,-202,-82,-309],
        [-331,298,758,-200,-31,-368],
        [-262,218,832,-193,20,-402],
        [-179,165,903,-186,42,-419],
        [-96,128,913,-169,54,-442],
        [-40,118,926,-160,73,-467],
        [0,127,944,-163,95,-472],
        [61,144,969,-170,124,-479],
        [116,130,966,-189,132,-486],
        [195,110,966,-190,127,-504],
        [286,104,966,-202,110,-521],
        [380,112,962,-214,88,-531],
        [460,112,960,-219,77,-526],
        [562,121,955,-213,93,-504],
        [632,147,957,-202,123,-496],
        [698,157,949,-201,135,-476],
        [775,161,923,-177,134,-457],
        [818,174,904,-166,129,-449],
        [878,199,898,-150,119,-434],
        [926,214,896,-143,114,-418],
        [984,263,883,-137,107,-409],
        [1036,303,846,-133,85,-387],
        [1114,391,800,-138,28,-336],
        [1170,477,722,-141,-32,-272],
        [1197,542,637,-147,-98,-197],
        [1201,574,605,-148,-131,-161]
    ]).T
    u,x=np.meshgrid(np.linspace(0,TAU,171,endpoint=False),np.linspace(-399,1201,314))
    top,bot,mean,F,B=[herm(x,PROFILE_BODY[0],d) for d in PROFILE_BODY[1:]]
    y=top+(bot-top)*(.5-.5*np.cos(u))
    d=mean+np.where(u<pi,(F-mean)*np.sin(u),(mean-B)*np.sin(u))
    q=(x-441+.065*(y-428))
    side=np.sign(q)
    ax=np.abs(q)
    chest=49*g((ax-199)/206)*g((y-612-.08*side*ax)/228)
    sternum=21*g(q/21.)*g((y-614)/260)
    breast_edge=y-(798-.00079*(ax-187)**2)
    chest-=19*g(breast_edge/16)*g((ax-202)/137)
    chest-=10*g((breast_edge+46)/27)*g((ax-202)/137)
    # Junction between pectoral and deltoid and clavicle.
    collar=y-(415-.355*ax+.091*q)
    armpit=ax-(298-.59*(y-703)+.00091*(y-548)**2)
    chest+=(28*g((collar+32)/66)-29*g(collar/25)+23*g((collar-45)/38))*g((ax-274)/225)
    chest+=(32*g((armpit-112)/94)-36*g(armpit/19)+19*g((armpit+55)/50))*g((y-470)/226)
    chest+=33*g((ax-575)/187)*g((y-444+.03*q)/198)
    chest-=17*g((y-648+.16*(ax-573))/19)*g((ax-589)/95)
    for j in range(6):
        sep=48+j*27
        h=collar-sep-.00042*(ax-203)**2
        chest+=2.2*g((h+9)/16)*g((ax-362)/170)-1.7*g(h/7)*g((ax-337)/153)
    # Deltoid connective-tissue striations.
    for j in range(5):
        z=ax-516-32*j+.57*(y-337)-.00115*(y-504)**2
        chest+=(4.4*g((z-9)/11)-3.2*g(z/6))*g((y-402-24*j)/142)
    # Developed pectoral shelves, a pronounced anterior deltoid and narrow, shallow subcutaneous veins.
    chest+=41*g((ax-233)/191)*g((y-590-.08*q)/165)
    chest+=36*g((ax-577)/123)*g((y-468+.21*q)/171)
    ridge=y-(452-.39*ax+.095*q+.00064*(ax-244)**2)
    chest+=(-16*g(ridge/13)+15*g((ridge+26)/31))*g((ax-347)/196)
    for yn,A,t,dx in [(332,4.1,.32,91.),(356,4.4,.37,72.),(502,4.2,.13,135.),(636,4.1,-.21,110.)]:
        r=ax-568+t*(y-yn)+9.8*np.sin(y/42+side*1.4)+3.7*np.sin(y/15+side*1.7)
        chest+=A*g(r/7.5)*g((y-yn)/dx)
    chest+=6.1*g((ax-590+58*np.sin(y/132+.22*side))/12)*g((y-531)/159)
    # Submental fascia bridges chin and lower throat before tapering into the sternum.
    chest+=52*g((x-454)/119)*g((y-497)/90)+5.6*g((x-470)/154)*g((y-520)/64)
    chest+=17.8*g((ax-154)/128)*g((y-381+.21*ax)/79)
    chest+=6.6*g((x-446)/102)*g((y-525)/32)
    tendon=ax-(107-.47*(y-480)+.00048*(y-480)**2)
    chest+=(12.4*g(tendon/23)-5.3*g((tendon-44)/14))*g((y-512)/92)
    d+=np.where(u<pi,chest*ramp(np.sin(u),0,.64)*ramp(ax,811,696),0)
    d-=145*g((y-176)/225)*g((q-14)/456)
    d-=np.where(u>pi,(22*g((ax-203)/146)*g((y-356)/236)-23*g(q/29))*ramp(-np.sin(u),0,.53),0)
    p=vec(x,y,d)
    w=ramp(np.sin(u),-.15,-.001)*sheet(x,y)
    # Section centers move left-to-right, the sequence of vertices moves down the face.
    return p,w

def sheet(x,y):
    return ramp(x,-46,-8)*ramp(x,1005,967)*ramp(y,30,62)*ramp(y,517,477)
def neck():
    a,y=np.meshgrid(np.linspace(-pi/2,pi*1.5,181,endpoint=False),np.linspace(4,665,127))
    cx=451-.079*y
    w=arc(y,[(4,118),(70,172),(146,196),(253,221),(313,233),(452,263),(575,311),(665,339)])
    b=arc(y,[(4,-209),(78,-287),(130,-348),(217,-391),(309,-391),(466,-386),(575,-354),(665,-315)])
    f=arc(y,[(4,-43),(91,-46),(159,-27),(245,9),(317,40),(430,68),(514,47),(665,22)])
    x=cx+w*np.sin(a)
    d=b+(f-b)*(.5+.5*np.cos(a))
    q=(x-cx)
    a0=np.abs(q)
    diag=a0-arc(y,[(4,170),(195,193),(282,159),(394,99),(494,59),(622,31)])
    stm=(29*g(diag/41)-9*g((diag+49)/12)+11*g((diag-42)/26))*g((y-308)/225)
    windpipe=13*g(q/44)*g((y-406)/54)
    submental=111*g((x-441)/136)*g((y-486)/93)
    d+=(stm+windpipe+submental)*ramp(np.cos(a),0,.51)
    return vec(x,y,d),ramp(np.cos(a),.02,.18)*sheet(x,y)

def ear(side):
    a,v=np.meshgrid(np.linspace(0,TAU,128,endpoint=False),np.linspace(.01,1,58))
    ss=side
    z0=124+14*ss
    ws=39.8+6.5*np.cos(a)-3.5*np.sin(a)+3.6*np.sin(2*a)
    dz=v*np.sin(a)*86
    s=v*np.cos(a)*ws-0.083*dz
    cy=z0+dz+12
    cx=449+ss*229
    b=-47+ss*2
    # Helical flange, cymba conchae, tail and Y-shaped bifurcation.
    raised=13-2.5*np.sin(a)-1.7*np.cos(a)
    pin=raised*g((v-.838)/.135)-15*ramp(v,.901,1)+2.6*g((v-.95)/.045)
    pin+=4*g((s-10)/19)*g((dz-60)/19)
    pin+=10*g((s-13+.005*(dz-3)**2)/7)*g((dz-6)/36)
    pin+=9*g((s-8-.64*(dz+23))/7)*g((dz+33)/14)
    pin+=5*g((s-3+.54*(dz+10))/8)*g((dz+37)/16)
    pin+=11*g((s+16)/9)*g((dz-18)/11)
    pin-=18*g((s+4)/11)*g((dz-2)/16)
    pin+=6*g((s-1)/13)*g((dz-39)/12)
    x=cx+ss*(.45*s+.79*pin)+.15*ss*dz
    d=b-.91*s+.63*pin+.1*dz
    # return surface pinched into skull
    vertex=vec(x,cy,d)
    back=vertex[-1:]+vec(-ss*30,1,-13)
    rows=vertex[-1:]+vec(-ss*9,-.5,-3)
    p=np.concatenate([vertex,rows,back])
    return p,sheet(p[...,0],p[...,1])

def ball(cx,cy,cz,r,span=64):
    u,v=np.meshgrid(np.linspace(-pi,pi,span,endpoint=False),np.linspace(-pi/2+.005,pi/2-.005,int(span*.68)))
    return vec(cx+r*np.sin(u)*np.cos(v),cy+r*np.sin(v),cz+r*np.cos(u)*np.cos(v))

def iris(cx,cy,cz,r,u0,v0,r0):
    a,w=np.meshgrid(np.linspace(0,TAU,136,endpoint=False),np.linspace(.001,r0,29))
    x=u0+w*np.cos(a)
    y=v0+w*np.sin(a)
    d=np.sqrt(np.maximum(0,r*r-x*x-y*y))+.32+1.49*g(w/14.)
    return vec(cx+x,cy+y,cz+d),w

def tooth(x,tip,width,height,thick,front,sgn,tilt,twist):
    def sup(x,power):
        return np.sign(x)*np.abs(x)**power
    a,b=np.meshgrid(np.linspace(-pi,pi,32,endpoint=False),np.linspace(-pi/2+.005,pi/2-.005,22))
    top=(sup(np.sin(b),.56)+1)*.5
    span=top if sgn==1 else 1-top
    u=sup(np.sin(a),.59)*sup(np.cos(b),.51)
    q=sup(np.cos(a),.62)*sup(np.cos(b),.56)
    dx=u*width*(1-.22*span)*.5
    dy=height*span*sgn +dx*tilt
    dz=(q-1)*thick*.5-3.6*span**2+twist*dx
    return vec(x+dx-.51*tilt*dy,tip+dy,front+dz)

def teeth():
    # Incisal margins picked from the full-size lower dental arcade.
    lower=[(367,365,13),(381,365.7,15),(396,365.1,15.5),(413.8,368.7,19.7),
           (434.7,371.1,21.7),(456.5,372.7,23.4),(478.4,373.3,21.7),
           (499,375,19.6),(517.1,374.8,17.3),(533.6,370.9,15.7),(549.5,364,14.7),
           (565,363.7,14.1)]
    upper=[(367,351,15),(383,350,16),(400,350,17.3),(418,351,18),(438.3,352,22.8),
           (462.3,353,25.7),(487.7,354,25.7),(511,354,21),(530,353,17.7),
           (548,352,17.4),(565,352,16.2)]
    rng=np.random.default_rng(7387)
    for sgn,coords in [(1,lower),(-1,upper)]:
        for j,(x,tip,width) in enumerate(coords):
            R=(x-465)/100
            z=(226 if sgn==1 else 229)-42*R*R-24*ramp(abs(R),.52,.94)
            height=rng.uniform(34,39) if sgn==1 else rng.uniform(32,36)
            if sgn<0:tip+=11.;z-=14.
            yield sgn,j,tooth(x,tip,width*1.038,height,17.9,z+rng.uniform(-.8,.8),sgn,
                               rng.uniform(-.115,.115)-.085*R,-.55*R+rng.uniform(-.04,.04))

def blendshapes(h):
    """Eye compression and symmetric oral poses. Keep closed arcs distinct from skin creases."""
    x,y,z=h.transpose(2,0,1)
    frontal=ramp(z,40,138)
    for i,(cx,cy,cz,r) in enumerate(EYES):
        up,lo=orbit(x,i)
        gap=np.maximum(lo-up,0.)
        t=sat((y-up)/np.maximum(.001,gap))
        below=np.maximum(y-lo,up-y)
        w=g(np.maximum(0,below)/np.where(y>lo,24,18))*pulse(x,cx-52,cx+48,9)*frontal
        y1=y+(gap*(.68-t))*w
        openMask=ramp(y,up-4,up+1.85)*ramp(y,lo+3.7,lo-1.4)
        zEye=cz+np.sqrt(np.maximum(0,r*r-(x-cx)**2-(y1-cy)**2))
        z1=z+(np.maximum(zEye+4.6,z)-z)*openMask*w
        z1+=3.6*g((y-up+3)/4.5)*w
        yield ('Lids | screen left' if i==0 else 'Lids | screen right'), vec(x,y1,z1)
    up,lo=mouth(x)
    gap=np.maximum(lo-up,0)
    t=sat((y-up)/np.maximum(.001,gap))
    a=np.maximum(np.maximum(y-lo,up-y),0)
    w=g(a/np.where(y<up,46,96))*pulse(x,349,590,11)*frontal
    y1=y+(gap*(.32-t))*w
    z1=z+w*(3.4*g((y-up+5)/6)-5.9*g((y-lo-14)/26))
    yield 'Lips | seal',vec(x,y1,z1)
    w=frontal*g((x-473)/156)*g((y-424)/134)
    w*=ramp(y,319,398)
    yield 'Chin | lead',vec(x-3.1*w,y-9.8*w,z+8*w)
    w=frontal*(G(x,y,428,88,72,44,.18)+G(x,y,574,104,63,52,-.2))
    yield 'Brow | glabella',vec(x-.065*(x-488)*w,y+5.5*w,z+7*w)



def complexion(h):
    """Handtone field for a relightable material. Independent of the exposure."""
    x,y,d=h.transpose(2,0,1)
    tint=vec(np.ones_like(x),np.ones_like(y),np.ones_like(d))
    up,lo=mouth(x)
    vis=ramp(d,18,165)
    def wash(c,mask):
        nonlocal tint
        w=(mask*vis)[...,None]
        tint=tint*(1-w)+np.asarray(c)*w
    wash((.77,.77,.86),g((y-430)/101)*g((x-474)/127))
    wash((.44,.50,.57),g((y-327)/47)*g((x-474)/103))
    wash((.55,.51,.48),g((y-455)/41)*g((x-463)/106))
    wash((.71,.64,.62),g((y-430)/101)*g((x-474)/127))
    wash((.53,.49,.56),g((y-451)/94)*ramp(np.abs(x-457),95,153))
    wash((.85,.54,.63),g((y-up+5)/12.5)*g((x-473)/113))
    wash((1.02,.68,.78),g((y-lo-12)/20)*g((x-474)/95))
    wash((.38,.31,.38),g((y-434+.00176*(x-465)**2)/9)*g((x-465)/97))
    wash((.35,.33,.34),g((y-365)/37)*(g((x-357)/23)+g((x-575)/24)))
    wash((1.05,.96,.786),g((x-505)/57)*g((y-215)/47))
    wash((.49,.54,.59),g((x-476)/94)*g((y-249)/19))
    for i,(cx,cy,cz,r) in enumerate(EYES):
        u,l=orbit(x,i)
        wash((.386,.434,.47),g((x-cx)/69)*g((y-cy)/39))
        wash((.76,.432,.44),g((x-cx)/43)*g((y-l)/2.48))
        wash((.56,.57,.51),g((x-cx)/77)*g((y-l-7)/18))
        wash((.315,.363,.404),g((x-cx)/54)*g((y-u)/4.83))
    wash((1.12,1.036,.912),g((x-515)/121)*g((y-58)/79))
    # Asymmetric cool, desaturated bruising against a warmer flush on the opposite malar.
    wash((.68,.775,.883),.67*G(x,y,298,216,64,93,-.49))
    wash((.66,.565,.765),.42*G(x,y,351,175,37,16,.24))
    wash((.602,.549,.691),.31*G(x,y,552,188,34,13,-.23))
    wash((1.327,1.013,.806),.62*G(x,y,608,222,52,47,.16))
    wash((1.22,.935,.826),.37*G(x,y,611,275,32,78,-.55))
    wash((1.24,.941,.754),.43*G(x,y,474,198,59,37,-.17))
    wash((1.09,.825,.755),.25*G(x,y,392,275,45,53,-.75))
    wash((.643,.739,.869),.43*G(x,y,344,383,49,84,-.14))
    wash((.963,1.059,.892),.36*G(x,y,574,26,91,74,-.53))
    wash((.744,.763,.856),.31*G(x,y,451,67,48,38,.29))
    wash((1.099,.832,.764),.41*G(x,y,532,326,39,29,-.11))
    return tint

def web():
    """Filaments over both trapezii, source view guide anchors plus depth against loft."""
    p,_=body()
    p=p[:,:86]
    def drape(x,y):
        i=np.clip(np.searchsorted(p[:,0,0],x)-1,0,len(p)-2)
        a=p[i,0,0];b=p[i+1,0,0]
        l=np.interp(y,p[i,:,1],p[i,:,2]);r=np.interp(y,p[i+1,:,1],p[i+1,:,2])
        return l+(r-l)*(x-a)/(b-a)
    guides=[
        ([(629,341),(658,310),(693,277),(729,241),(760,207),(786,184),(802,178),(814,177),(824,185)],1.38),
        ([(632,343),(670,310),(706,277),(746,244),(789,203),(810,180),(815,177),(820,190)],1.14),
        ([(630,346),(686,294),(732,253),(769,226),(817,205),(851,196),(863,197),(877,201),(881,207)],1.8),
        ([(621,361),(684,325),(750,284),(794,254),(836,232),(866,212),(889,202),(896,211)],1.46),
        ([(-151,390),(-12,282),(54,233),(119,180),(160,148),(193,126),(211,116),(229,113)],1.22),
        ([(-68,191),(-7,177),(28,166),(94,151),(181,119),(213,112)],.97)]
    paths=[];w=[]
    rng=np.random.default_rng(9203)
    t=np.linspace(0,1,72)
    for guide,size in guides:
        array=np.array(guide)
        length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(array,axis=0),axis=1))]
        length/=length[-1]
        x=sx=herm(t,length,array[:,0].astype(float))
        y=sy=herm(t,length,array[:,1].astype(float))
        d=np.array([drape(px,py) for px,py in zip(x,y)])
        d+=ramp(t,1.,.946)*(9+16*(1-t))*ramp(t,-.03,.063)-7
        for j in range(6):
            phase=rng.uniform(-1.2,1.2)
            spread=(.75+2.31*t)*rng.uniform(.3,1.4) if j else 0
            amp=spread*np.sin(22*t+j*.94+phase)+spread*.49*np.sin(37*t-2.5*j+.57)
            zoff=spread*np.cos(21*t+j*1.81+phase)
            paths.append(vec(x+.6*amp,y+amp,d+zoff))
            r=(size if j==0 else size*rng.uniform(.17,.37))*(.47+t*.86)
            w.append(r*(1+.18*np.sin(t*39+j)))
    return np.array(paths),np.array(w)


def grain_mask(h):
    x,y,d=h.transpose(2,0,1)
    upper,lower=mouth(x)
    m=ramp(y,69.7,97)*ramp(y,470,450)*ramp(np.abs(outline(x,y)),.997,.81)*ramp(d,83,161)
    m*=1-pulse(x,358,589,24)*ramp(y,upper-11,upper-2.4)*ramp(y,lower+12,lower+3)
    for i,(cx,cy,cz,r) in enumerate(EYES):
        a,b=orbit(x,i)
        m*=1-pulse(x,cx-46,cx+43,12)*ramp(y,a-8,a-1)*ramp(y,b+8,b+1)
    return m


def lower_tone(p,kind):
    x,y,d=p.transpose(2,0,1)
    tint=vec(np.ones_like(x),np.ones_like(y),np.ones_like(d))
    def wash(color,w):
        nonlocal tint
        w=w[...,None]
        tint=tint*(1-w)+np.asarray(color)*w
    if kind=='ear':
        wash((1.26,.816,.687),.42+.38*g((y-166)/74))
        wash((.51,.439,.526),.36*g((y-126)/34))
    else:
        q=x-442
        ax=np.abs(q)
        wash((.64,.709,.817),.75*g(q/165)*g((y-427)/190))
        wash((.706,.906,.984),.62*G(x,y,196,268,140,179,.15))
        wash((1.239,.98,.799),.58*G(x,y,815,400,149,170,.34))
        wash((.678,.623,.708),.47*g((ax-446+.41*(y-462))/62)*g((y-453)/200))
        wash((.706,.869,.831),.32*g((ax-565)/176)*g((y-600)/164))
        wash((.732,.717,.814),.39*g((y-571)/26)*g(q/159))
    return tint

