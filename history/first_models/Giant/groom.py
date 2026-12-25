"""Deterministic screen-fit groom. All geometry remains editable in Blender.
Roots are sampled from the anatomical surface, not billboards or alpha cards."""
import numpy as np
from math import pi
import sculpt as s
from sculpt import vec,g,ramp,unit,sat

def hairline(t):
    # t=0 is the sagittal line, +/- pi the nape.
    q=np.abs(np.arctan2(np.sin(t),np.cos(t)))
    h=s.arc(q,[(0,-31),(.13,-42),(.33,-54),(.56,-53),(.76,-27),(.88,-28),
        (.977,-13),(1.054,18),(1.17,44),(1.22,72),(1.285,113),(1.366,91),
        (1.425,44),(1.57,45),(1.73,54),(1.84,116),(1.98,176),(2.26,207),(2.7,232),(pi,238)])
    h+=5.9*np.sin(5.82*t+.32)+3*np.sin(13*t+1.6)+1.2*np.sin(33.2*t-1.7)
    return np.arccos(np.clip((72-h)/225,-1,1))

def direction(t,p):
    return vec(np.sin(p)*np.sin(t),-np.cos(p),np.sin(p)*np.cos(t))

def scalp(t,p,lift=0.):
    """Sample the actual forehead/back loft with a crown-raised, temple-tight groom shell."""
    n=direction(t,p)
    y=np.clip(72-225*np.cos(p),-153,290)
    l,r,f,b=s.profile(y)
    x=l+(r-l)*(.5+.5*np.sin(t))
    d=np.where(np.cos(t)>0,s.base(x,y),s.base(x,y,back=True))
    d+=np.maximum(np.cos(t),0)**2*11*g((y+37)/96)
    delta=hairline(t)-p
    fullness=22+39*ramp(y,76,-143)
    sculpt=5.7*np.sin(9.3*t+3.7*p)*np.sin(p)+3.44*np.sin(14*p+t*4.3)
    high=fullness+sculpt+13.8*g((p-.7)/.52)*g((t+.235)/.654)
    el=ramp(delta,-.039,.325)
    h=el*(high+5)-5+lift
    return vec(x,y,d)+n*h[...,None]

def tubes(paths,rad,sides=5,ell=.87,fixed=None):
    """Sweep angular strips; shared vertices along length but not between locks."""
    count,steps=paths.shape[:2]
    f=unit(np.gradient(paths,axis=1))
    if fixed is None:
        k=np.eye(3)[np.argmin(np.abs(f[:,steps//2,:]),axis=-1)]
    else:k=np.broadcast_to(fixed,(count,3))
    a=unit(np.cross(f,k[:,None]))
    # Parallel transport of the cross section suppresses self-twists at the tips.
    for j in range(1,steps):
        q=a[:,j-1]-(a[:,j-1]*f[:,j]).sum(-1,keepdims=True)*f[:,j]
        good=np.linalg.norm(q,axis=-1)>.025
        a[good,j]=unit(q[good])
    b=np.cross(f,a)
    t=np.linspace(0,2*pi,sides,endpoint=False)[None,None,:,None]
    circle=np.cos(t)*a[:,:,None,:]+np.sin(t)*b[:,:,None,:]*ell
    verts=paths[:,:,None]+circle*rad[...,None,None]
    ids=np.arange(count*steps*sides,dtype='i').reshape(count,steps,sides)[:,:-1]
    j=np.roll(ids,-1,axis=2)
    quad=np.stack((ids,ids+sides,j+sides,j),axis=-1)
    return verts,quad

def wisps(n,steps,kind,rng):
    """First-order radial guides plus a bending field into the occipital swirl."""
    def U(l,r):return rng.uniform(l,r,(n,1))
    def N(mean,sd):return rng.normal(mean,sd,(n,1))
    # Several seeds per guide for a convincing coarse-to-fine volume.
    t=U(-pi,pi)
    p=hairline(t)*np.sqrt(U(.005,1.025))
    if kind=='silvers':
        t=U(1.,1.95)*np.sign(U(-1.,1.))
        p=hairline(t)*np.sqrt(U(.388,1.04))
    t=np.arctan2(np.sin(t),np.cos(t))
    normal=direction(t,p)
    # lift at the fringe, swept off center above, down at temples
    wind=vec(-.58+.46*np.sin(3.9*p+1.3*t)+.65*np.sin(t),
             -.6*np.cos(t)+.47*np.sin(t)**2+.28-.51*np.sin(t),
            -1.21+.35*np.sin(t))
    d=unit(wind-normal*(normal*wind).sum(-1,keepdims=True))
    spin=unit(np.cross(normal,d))
    jitter=np.where(np.abs(t)<1,.27,.19)*N(0,1)
    d=unit(d+spin*jitter[...,None]);spin=unit(np.cross(normal,d))
    w=np.linspace(0,1,steps)[None,:]
    a=U(.215,.445)*w*np.where(np.abs(t)>1.4,.813,1.04)
    a*=1+.087*np.sin(3.4*t+1.3*p)
    g0=U(.034,.112)*np.sign(np.sin(7*t+9*p)+U(-.67,.67))
    curl=g0*(np.sin(w*4.44)*w+.46*w)+.03*w*np.sin(7.9*w+t*9.)
    step=unit(normal*np.cos(a)[...,None]+d*np.sin(a)[...,None]+spin*curl[...,None])
    t2=np.arctan2(step[...,0],step[...,2])
    p2=np.arccos(np.clip(-step[...,1],-1,1))
    amp=U(5,18)*np.sin(w*pi*.91)+w**3*U(-9,26)+U(-10,-4)*(1-w)**2
    amp*=.55+.45*ramp(p2,2.01,.93)
    lift={'main':0,'veils':3,'flyaway':6.3,'silvers':4}[kind]
    path=scalp(t2,p2,amp+lift*w+.5*np.sin(8*w+21*t))
    baseWidth={'main':U(3.6,8.4),'veils':U(1.1,3.1),'flyaway':U(.44,1.1),'silvers':U(.47,1.39)}[kind]
    width=baseWidth*((1-w**1.44)**.81*.992+.008)
    return path,width

def eyebrows(n,sign,rng):
    def U(a,b):return rng.uniform(a,b,(n,1))
    def N(a,b):return rng.normal(a,b,(n,1))
    w=np.linspace(0,1,6)[None,:]
    t=np.sqrt(U(0,1))
    if sign==-1:
        xc=448-150*t
        yc=s.arc(xc,[(284,117),(319,108),(344,104),(383,112),(414,116),(446,121)])
        span=8.8+3.5*t
    else:
        xc=543+116*t
        yc=s.arc(xc,[(533,125),(552,131),(585,123),(618,117),(649,118),(674,125)])
        span=6.3+4.9*t
    y0=yc+np.clip(N(0,1),-2.,2.)*span*.7
    L=U(8,26)
    x=xc+sign*L*(.87*w+N(.0,.09)*w)
    y=y0+L*(N(-.47,.24)*w+.41*w**2)+N(-1.3,1.7)*w*(1-w)*2.
    d=s.skin(x,y)+U(.9,3)*np.sin(pi*w*.68)-.45*(1-w)+.64*w
    r=U(.33,.77)*(1-w**1.38*.983)
    return vec(x,y,d),r

def beard(rng):
    # Deliberately short and sparse; exclude eyes, mouth slit and silhouette.
    x=rng.uniform(255,631,(12900,1))
    y=rng.uniform(182,518,(12900,1))
    u,l=s.mouth(x)
    a=np.abs(x-(465-.18*(y-367)))
    whisk=(y>274+.26*a)&(y<u-22)
    fat=(y>l+35)&(y<510)
    jowl=(a>126)&(y>204)&(y<453)
    density=.34+.51*g((x-486)/132)*g((y-327)/42)+.29*g((y-485)/51)
    keep=(whisk|fat|jowl)&(np.abs(s.outline(x,y))<.926)&(rng.random(x.shape)<density)
    x=x[keep,None];y=y[keep,None];n=len(x)
    w=np.array([0.,.49,1.])[None,:]
    dx=rng.normal(0,.6,(n,1))+.29*np.sign(x-473)
    dy=rng.uniform(1.39,3.9,(n,1))
    x=x+dx*w;y=y+dy*w
    d=s.skin(x,y)+rng.uniform(1.29,3.15,(n,1))*np.sqrt(w)-.55
    r=rng.uniform(.27,.59,(n,1))*(1-.954*w)
    return vec(x,y,d),r

def style(gridMesh,objectMesh,parent,col,coal,locks,pewter,speck):
    rng=np.random.default_rng(7245)
    a,w=np.meshgrid(np.linspace(-pi,pi,188,endpoint=False),np.linspace(.002,1.014,56))
    p=scalp(a,hairline(a)*w)
    # Embed the open rim into the cranium.
    p[-1]-=direction(a[-1],hairline(a[-1]))*11
    gridMesh('Groom   |   Crown',p,s.sheet(p[...,0],p[...,1]),coal,col,parent,caps=False)
    for kind,n,steps,side,mat,flatten in [
        ('main',1380,9,6,coal,.688),('veils',2150,8,4,locks,.74),
        ('flyaway',2240,7,3,locks,.91),('silvers',940,7,3,pewter,.88)]:
        p,r=wisps(n,steps,kind,rng)
        q,quad=tubes(p,r,side,flatten)
        objectMesh('Groom   |   '+kind.title(),q,quad,s.sheet(q[...,0],q[...,1]),mat,col,parent)
    p,r=fringe(rng)
    q,quad=tubes(p,r,5,.73)
    objectMesh('Groom   |   Forelocks',q,quad,s.sheet(q[...,0],q[...,1]),coal,col,parent)
    for side in [-1,1]:
        p,r=eyebrows(761,side,rng)
        q,quad=tubes(p,r,3,.89)
        objectMesh('Brow   |   '+('R' if side<0 else 'L'),q,quad,s.sheet(q[...,0],q[...,1]),speck,col,parent)
    p,r=beard(rng)
    q,quad=tubes(p,r,3,.89)
    objectMesh('Shadow   |   stubble',q,quad,s.sheet(q[...,0],q[...,1]),speck,col,parent)


def fringe(rng):
    """Disorder the forehead silhouette with grouped, swept curls."""
    # Cubic centers; tuples are in the same anatomical registration frame.
    guides=np.array([
        [[276,-11,89],[206,-66,174],[281,-91,196],[339,-16,180]],
        [[311,-52,104],[336,-118,201],[369,-101,244],[302,4,179]],
        [[358,-103,100],[429,-154,214],[364,-31,223],[335,9,188]],
        [[398,-87,115],[422,-169,215],[438,-40,247],[358,-16,215]],
        [[402,-98,134],[495,-88,258],[427,-4,262],[386,-26,222]],
        [[431,-87,132],[429,-94,261],[543,7,254],[462,-7,239]],
        [[466,-92,129],[505,-152,223],[515,-5,255],[461,11,238]],
        [[502,-108,102],[572,-114,194],[563,-46,226],[518,-31,226]],
        [[525,-81,101],[584,-101,218],[595,-41,215],[539,-20,212]],
        [[578,-64,110],[635,-110,162],[609,-64,184],[590,9,188]],
        [[611,-21,111],[664,-70,130],[666,4,131],[637,50,165]],
    ],float)
    a=np.tile(guides,(30,1,1))
    n=len(a)
    a+=rng.normal(0,1,a.shape)*np.array([14,13,7])[None,None]
    a[:,2:,1]-=18
    a[:,2:,2]+=2
    a+=rng.normal(0,1,(n,1,3))*np.array([8,6,3])[None,None]
    w=np.linspace(0,1,12)[None,:,None]
    path=a[:,0:1]*(1-w)**3+3*a[:,1:2]*(1-w)**2*w+3*a[:,2:3]*(1-w)*w*w+a[:,3:4]*w**3
    path+=np.sin(w*11.5+rng.uniform(-.6,.6,(n,1,1)))*np.array([2.85,1.28,2.07])[None,None,:]
    radius=rng.uniform(.69,5.8,(n,1))*np.sqrt(1-.999*w[...,0]**1.4)
    return path,radius

