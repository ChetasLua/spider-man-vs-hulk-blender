"""Trellis / Lattice • S29–37  |  native Blender 4.5.
Second-unit exterior. Skin and hair are displaced on the animated double,
not duplicated. Weights, keys, exposed wire knots and ballistic paths
remain native; no output dependency on a script, frame or texture.
"""
from math import pi,sin,cos,radians,sqrt
from random import Random
from collections import Counter,defaultdict
import bpy
import numpy as np
from mathutils import Vector,Quaternion,Matrix
from mathutils.kdtree import KDTree
import anatomy_hulk as H
from anatomy_hulk import gate,g,mul,xyz,sat,mix
import movement as M
import expression3 as E
import titan as T
import ballistic as B
import roll as R
from keyring import curves,appearance,card,scale
from borough import Blocks

V=Vector
STAMP='Trellis / load and release 1'
TAG='Trellis   /   '
CUTS={29:(1601,1616,1601),30:(1617,1660,1634),31:(1661,1695,1667),
      32:(1696,1718,1714),33:(1719,1790,1753),34:(1791,1816,1806),
      35:(1817,1844,1838),36:(1845,1873,1860),37:(1874,1894,1882)}
CHECK=(1601,1605,1609,1610,1611,1634,1667,1701,1714,1753,1806,1819,1832,1838,1860,1875,1877,1879,1880,1882,1883,1885,1887,1888,1890,1892,1893)
def pulse(shot,curve=None):
    a,b,f=CUTS[shot]
    if not curve:curve=[(a,1.),(b,1.)]
    return [(a-.55,0.),(a-.45,curve[0][1])]+curve+[(b+.45,curve[-1][1]),(b+.55,0.)]

def keys(target,name,rows):
    for frame,val in rows:
        setattr(target,name,val)
        target.keyframe_insert(data_path=name,frame=frame,group='Trellis / trims')
    for fc in curves(target.id_data,target.path_from_id(name)):
        for pt in fc.keyframe_points:
            if name not in ('hide_render','hide_viewport'):pt.interpolation='LINEAR'

def shape(p,shot,title,delta,curve=None,limit=.051):
    E.correction(p,'T%d • '%shot+title,delta,pulse(shot,curve),limit)

def surface(name,c,r=.38,metal=.0,coat=.0):
    m=bpy.data.materials.new(TAG+name);m.use_nodes=True
    m.diffuse_color=(*c,1.)
    n=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    for label,v in [('Base Color',(*c,1.)),('Roughness',r),('Metallic',metal),
                    ('Coat Weight',coat),('Coat Roughness',.157)]:
        n.inputs[label].default_value=v
    return m,n

def shade(m,shot,colour=None,spec=None,wet=None,attr=None):
    # A direct bypass when the unit isn't shooting. Dampen the diffuse
    # response independently of the layer of perspiration on the clear coat.
    if not m or not m.use_nodes:return
    nt=m.node_tree
    bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    y=min(q.location.y for q in nt.nodes)-410.
    def node(t,x,dy,l):
        n=nt.nodes.new('ShaderNode'+t);n.location=x,y+dy;n.label='Trellis • '+l
        return n
    def feed(pin,dest):
        if pin.is_linked:nt.links.new(pin.links[0].from_socket,dest)
        else:dest.default_value=pin.default_value
    q=node('Value',-1360,0,'cut guard').outputs[0];keys(q,'default_value',pulse(shot))
    if colour is not None:
        n=node('MixRGB',-198,200,'diffuse response');n.blend_type='MULTIPLY'
        feed(bs.inputs['Base Color'],n.inputs[1]);nt.links.new(q,n.inputs[0])
        if isinstance(colour,str):
            a=node('Attribute',-517,262,'tissue');a.attribute_name=colour
            nt.links.new(a.outputs['Color'],n.inputs[2])
        else:n.inputs[2].default_value=(*colour,1.)
        nt.links.new(n.outputs[0],bs.inputs['Base Color'])
    if spec:
        for i,(label,fac) in enumerate(spec.items()):
            pin=bs.inputs.get(label)
            if not pin or (not pin.is_linked and curves(nt,pin.path_from_id('default_value'))):continue
            k=node('Math',-950,-208*i-120,label);k.operation='MULTIPLY_ADD'
            nt.links.new(q,k.inputs[0]);k.inputs[1].default_value=fac-1.;k.inputs[2].default_value=1.
            n=node('Math',-699,-208*i-118,'weighted '+label);n.operation='MULTIPLY'
            nt.links.new(k.outputs[0],n.inputs[0]);feed(pin,n.inputs[1]);nt.links.new(n.outputs[0],pin)
    if wet:
        a=node('Attribute',-1246,314,'beads');a.attribute_name=attr
        k=node('Math',-915,280,'saline');k.operation='MULTIPLY'
        nt.links.new(q,k.inputs[0]);nt.links.new(a.outputs['Fac'],k.inputs[1])
        for i,(label,amount) in enumerate(zip(('Roughness','Coat Weight','Coat Roughness','Specular IOR Level'),wet)):
            pin=bs.inputs[label]
            n=node('Math',-245,-137-i*207,label);n.operation='MULTIPLY_ADD';n.use_clamp=True
            nt.links.new(k.outputs[0],n.inputs[0]);n.inputs[1].default_value=amount
            feed(pin,n.inputs[2]);nt.links.new(n.outputs[0],pin)


def tint(p,shot,name,color,alpha=.5,mask=None):
    # Tint masks live on the deforming dermis; interpolate prior colour
    # without losing pore normals, subdermal translucency or base variation.
    mat=p.o.active_material
    if not mat or not mat.use_nodes:return
    nt=mat.node_tree
    bs=next((q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    attr=TAG+name
    E.point(p,attr,color)
    y=min(q.location.y for q in nt.nodes)-250.
    a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name=attr;a.location=(-965,y)
    m=nt.nodes.new('ShaderNodeMixRGB');m.label=attr;m.location=(-690,y)
    nt.links.new(a.outputs['Color'],m.inputs[2])
    keys(m.inputs[0],'default_value',[(f,w*alpha) for f,w in pulse(shot)])
    if mask is not None:
        E.point(p,attr+' weight',mask)
        w=nt.nodes.new('ShaderNodeAttribute');w.attribute_name=attr+' weight';w.location=(-1390,y-230)
        v=nt.nodes.new('ShaderNodeValue');v.location=(-1420,y-83)
        keys(v.outputs[0],'default_value',[(f,t*alpha) for f,t in pulse(shot)])
        mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.location=(-1045,y-190)
        nt.links.new(w.outputs['Fac'],mul.inputs[0]);nt.links.new(v.outputs[0],mul.inputs[1]);nt.links.new(mul.outputs[0],m.inputs[0])
    b=bs.inputs['Base Color']
    if b.is_linked:nt.links.new(b.links[0].from_socket,m.inputs[1])
    else:m.inputs[1].default_value=b.default_value
    nt.links.new(m.outputs[0],b)

def bright(mat,e,c):
    n=next((q for q in mat.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
    if n:
        n.inputs['Emission Color'].default_value=(*c,1.)
        n.inputs['Emission Strength'].default_value=e
    if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'

def sections(s,audit):
    groups=defaultdict(list)
    seen=set()
    for ob in H._objects(s):
        idn=T._identity(ob)
        part=idn[1] if idn and idn[0]=='live' else None
        for token,key in [('Barycentric follicle','whisker'),('Corneoscleral cup','globe'),
            ('Orbicularis & punctum','cuff'),('bilateral auricular cartilage','ear')]:
            if token in ob.name:part=key
        if part is None and 'Titan' in ob.name and any(w in ob.name.lower() for w in ('lock','hair','comb','temple','curl')):part='fibres'
        if not part or not ob.data.vertices or ob.data in seen:continue
        groups[part].append(ob);seen.add(ob.data)
    audit['tissue']={k:len(v) for k,v in groups.items()}
    return groups

def eq(p,f):
    return T._sample(p,f)

def droop(p,q,wall):
    # Shared trigonum, alar pad and oral commissure deformation. Smooth
    # falloff at both eye corners and under the upper lip. The entire mouth
    # including hidden cheek and gums is solved in articulated space.
    x,y,z=q.T
    front=gate(y,-.105,-.219)
    near=gate(x,.037,-.079)
    a=abs(x);side=np.sign(x)
    def E2(u,v,w,h,k=.0):return H.ellipse(a,z,u,v,w,h,k)
    malar=E2(.113,2.522,.057,.059,.351)
    pouch=E2(.128,2.477,.056,.063,.282)
    crest=E2(.108,2.547,.055,.022,.268)
    nasion=E2(.02,2.554,.031,.026,.043)
    nose=E2(.037,2.543,.027,.019,-.211)
    fan=E2(.044,2.537,.022,.016,-.19)
    r=(a-.029)/.0113
    bore=g(r,1.)*g(z-2.531+.003*r,.00369)
    opening=gate(z,2.568,2.536)
    slip=gate(a,.185,.12)*gate(a,.061,.098)*gate(z,2.576,2.535)*gate(z,2.357,2.439)
    cheek=slip*(.97*near+.05)*gate(y,-.094,-.183)
    lift=gate(z,2.594,2.562)*gate(z,2.483,2.523)*front
    v=(.0044*pouch+.0021*malar-.0016*crest)
    d=mul(xyz(-side*v,.0035*pouch+.0029*malar,-.0018*malar+.0015*pouch),cheek)
    d+=mul(xyz(side*(.00449*fan+.00089*nose)-.0048*nasion,
               .0067*nasion-.0064*fan-.00547*nose+.0018*bore,
               -.00217*nasion-.00581*nose-.00215*fan),lift)
    plane=g(a-.049+.481*(z-2.528),.0054)*g(z-2.515,.046)
    d[:,1]+=(.00183*plane*opening*front)
    if not wall:d*=.716
    u=x-(.0126 if wall else -.002)
    axis=gate(abs(u),.142,.062)*gate(z,2.529,2.484)*gate(z,2.274,2.357)*gate(y,-.102,-.211)
    lip=g(z-2.466,.025)
    chin=g(z-(2.37 if wall else 2.395),.046)
    corner=g(u+.066,.032)*g(z-2.431,.065)
    bottom=gate(z,2.454,2.406)
    if wall:
        # The near corner retracts to the cheek. Slight opening of the
        # front lip, with the chin coming up into the key at the end.
        d+=mul(xyz(-.103*u+.0007+.0018*lip+.0016*corner,
                    -.00587*chin-.00367*bottom+.00054*corner,
                    .00088*lip-.0011*corner+.00108*chin),axis)
    else:
        # Contract the clenched jaw and draw the lip clear of the bite.
        line=2.455-.009*(u/.081)**2
        high=gate(z,line-.003,line+.003)
        f=g(z-line,.032)*g(u,.091)
        if p.label in ('teeth','oral','cavity'):f*=.1
        d+=mul(xyz(.064*u-.0018*bottom,-.00329*chin+.0013*lip,
              (2.*high-1.)*.0052*f+.0026*corner+.0021*chin),axis)
    if wall:
        roll=g(x-.001,.039)*g(z-2.547,.024)*gate(y,-.236,-.289)
        wing=g(x+.037,.017)*g(z-2.531,.013)*gate(y,-.209,-.238)
        d+=xyz(-.0058*roll-.0003*wing,.0131*roll-.0018*wing,.0041*roll-.0026*wing)
    return d

def fair(p,P,wall):
    # Relax the connected malar plane. Several short diffusion radii avoid
    # crossing an opening or collapsing a nostril to a hard groove.
    x,y,z=P.T
    u,v,w=p.v.T
    line=2.459-.0125*(u/.081)**2+.001*np.sin(u*95.)
    gap=gate((abs(u)/.089)**2.41+((w-line)/.0176)**2,1.22,2.66)
    active=gate(y,-.089,-.172)*gate(z,2.331,2.416)*gate(z,2.591,2.56)*gap
    cheek=gate(x,-.046,-.088)*g(x+.126,.079)*g(z-2.491,.086)
    nose=g(x+.016,.047)*g(z-2.549,.033)
    small,big=T._smooth_live(p,P,active)
    dst=P+big
    for j in range(4):
        a,step=T._smooth_live(p,dst,active)
        dst+=step
    base=.39*big+.41*small
    out=mul(.73*(dst-P)+.32*big,sat(cheek*1.342)*active)
    out+=mul(.472*(dst-P)+.79*base,active*sat(1.31*nose))
    # Rebuild the uninterrupted sweep just below the zygoma. A local
    # quadratic fitted to a ring of supported outer tissue displaces the
    # centre along its oblique anatomical normal, never across the lip.
    U=.731*(x+.117)-.682*(y+.207)
    V=z-2.493
    D=-.682*(x+.117)-.731*(y+.207)
    u1=U/.083;v1=V/.092
    rad=np.hypot(u1,v1)
    basis=np.stack((np.ones_like(u1),u1,v1,u1*v1,u1*u1,v1*v1),axis=-1)
    inside=gate(x,-.044,-.087)*gate(x,-.198,-.167)*gate(y,-.087,-.166)
    inside*=gate(z,2.595,2.559)*gate(z,2.362,2.435)*gate(y,-.312,-.266)*gap
    fit=inside*g(rad-.969,.432)*gate(D,-.034,-.006)
    if np.sum(fit)>.1:
        weights=np.sqrt(fit)
        coeff=np.linalg.lstsq(basis*weights[:,None],D*weights,rcond=1.e-6)[0]
        goal=basis@coeff-.0137*g(rad,.941)
        drag=.031*np.tanh((goal-D)/.031)
        profile=gate(rad,1.41,.469)*inside
        delta=mul(xyz(-.682*drag,-.731*drag,.00119*drag),profile)
        out+=delta*(1.029 if wall else .67)
    # The gonial corner moves under the ear as the bite opens. Round
    # its underside but leave the leading edge of the chin undisturbed.
    rear=gate(y,-.211,-.109)*gate(y,.079,.014)
    ramus=gate(x,-.061,-.124)*rear*gate(z,2.532,2.465)*gate(z,2.284,2.354)
    mass=g(z-2.429,.079)*g(y+.071,.114)
    under=ramus*(.684+.312*mass)
    d=mul(xyz(.0193+.0113*mass,-.0176-.0195*mass,.0047+.0085*mass),under)
    tmp=P+d
    for j in range(6):
        _,smooth=T._smooth_live(p,tmp,ramus)
        tmp+=mul(smooth,ramus)
    out+=d+mul(tmp-P-d,.89*ramus)
    return out*(1. if wall else .812)

def contour(P,wall):
    # The bind sculpt has a raised cheek plate with a rim at the temple, the
    # ear and the nasolabial fold, and a brow that ends in a step. Resample
    # the side of the head as a radius over angle and height, low-pass that
    # field, and carry only the difference back. Pores and roots ride along.
    x,y,z=P.T
    Y0=-.045
    th=np.arctan2(np.abs(x),-(y-Y0));r=np.hypot(x,y-Y0)
    out=np.zeros_like(P)
    dt,dz=.022,.0034
    for side in (-1,1):
        pick=(x*side>-.004)&(z>2.27)&(z<2.79)&(y<.10)&(r>.085)
        if pick.sum()<100:continue
        T0,Z0,R0=th[pick],z[pick],r[pick]
        nt,nz=int(2.5/dt)+1,int(.54/dz)+1
        a=np.clip(T0/dt,0,nt-1.001);b=np.clip((Z0-2.26)/dz,0,nz-1.001)
        i=a.astype(int);j=b.astype(int);fa=a-i;fb=b-j
        S=np.zeros(nt*nz);W=np.zeros(nt*nz)
        for di,dj,w in ((0,0,(1-fa)*(1-fb)),(1,0,fa*(1-fb)),(0,1,(1-fa)*fb),(1,1,fa*fb)):
            np.add.at(S,(i+di)*nz+j+dj,w*R0);np.add.at(W,(i+di)*nz+j+dj,w)
        S=S.reshape(nt,nz);W=np.minimum(W.reshape(nt,nz),3.);S*=np.divide(W,np.maximum(W,1e-9))*0+1.
        full=np.zeros(nt*nz)
        for di,dj,w in ((0,0,(1-fa)*(1-fb)),(1,0,fa*(1-fb)),(0,1,(1-fa)*fb),(1,1,fa*fb)):np.add.at(full,(i+di)*nz+j+dj,w)
        M0=np.divide(S,np.maximum(full.reshape(nt,nz),1e-9))
        def blur(A,s,ax):
            n=int(3*s)+1;k=np.exp(-.5*(np.arange(-n,n+1)/s)**2);k/=k.sum()
            return np.apply_along_axis(lambda q:np.convolve(np.pad(q,n,mode='reflect'),k,'valid'),ax,A)
        def smooth(A,sa,sz):
            return blur(blur(A*W,sa,0),sz,1)/np.maximum(blur(blur(W,sa,0),sz,1),1e-6)
        low=smooth(M0,.150/dt,.027/dz)
        # Upper envelope: a second pass keeps the zygoma from sinking.
        low=smooth(np.maximum(M0-.004,low),.105/dt,.019/dz)
        L=(low[i,j]*(1-fa)*(1-fb)+low[i+1,j]*fa*(1-fb)+low[i,j+1]*(1-fa)*fb+low[i+1,j+1]*fa*fb)
        d=L-R0
        d=np.where(d>0.,d,.88*d)
        ax=np.abs(x[pick])
        eye=g(ax-.071,.047)*g(Z0-2.592,.026)
        mouth=gate(ax,.104,.078)*gate(Z0,2.500,2.474)*gate(Z0,2.325,2.35)
        nose=gate(ax,.064,.044)*gate(Z0,2.64,2.60)
        w=gate(ax,.030,.076)*gate(Z0,2.325,2.375)*gate(Z0,2.755,2.70)*gate(y[pick],.055,-.015)
        # Over the lip the plate may only come in, never out across the bite.
        shave=np.where(d<0.,1.-.85*gate(Z0,2.478,2.448),0.)*gate(ax,.052,.076)
        ear=g(T0-1.40,.24)*g(Z0-2.56,.062)
        w=w*(1.-sat(1.35*eye))*(1.-mouth*(1.-shave))*(1.-nose)*np.where(d>0.,1.-.80*ear,1.)
        # Lean the gonial corner in; the jaw runs from ear to chin.
        jaw=g(T0-1.62,.50)*gate(Z0,2.462,2.398)*gate(ax,.07,.115)
        d=np.clip(d,-.030,.030)*w-(.0105 if wall else .0035)*jaw
        rx,ry=x[pick]/R0,(y[pick]-Y0)/R0
        out[pick]+=mul(xyz(rx,ry,.10*jaw*0.),d)
    return out

def follicles(p,P,head,F,d):
    # Transport the actual follicle bases using deformed vertex neighbours.
    n={'brow':5,'beard':6,'whisker':6}.get(p.label,0)
    if not n or p.n%n:return d
    center=P.reshape(-1,n,3)[:,:3].mean(axis=1)
    kd=KDTree(len(F))
    for k,v in enumerate(F):kd.insert(v.tolist(),k)
    kd.balance()
    data=[kd.find_n(z.tolist(),5) for z in center]
    ids=np.asarray([[q[1] for q in rows] for rows in data],'i')
    dist=np.asarray([[q[2] for q in rows] for rows in data],'f')
    w=1./(.00092**2+dist**2);w/=w.sum(axis=1,keepdims=True)
    displacement=(head[ids]*w[:,:,None]).sum(axis=1)
    fade=gate(dist[:,0],.012,.0032)
    return d+mul(np.repeat(displacement,n,axis=0)-d,np.repeat(fade,n))

def dentition(p,P,wall):
    if p.n!=3200:return np.zeros_like(P)
    y=P[:,1].reshape(16,200)
    v=p.v.reshape(16,200,3)
    x,z=v[:,:,0],v[:,:,2]
    i=np.arange(16)[:,None]
    lower=i%2==0
    width=x-x.mean(axis=1,keepdims=True)
    side=width/np.maximum(.0001,np.ptp(x,axis=1,keepdims=True))
    mid=g(i//2-3.61,2.59)
    edge=(z-z.min(axis=1,keepdims=True))/np.maximum(.0001,np.ptp(z,axis=1,keepdims=True))
    edge=np.where(lower,edge,1.-edge)
    nick=(.00043*np.sin(i*13.4+1.2)+.00039*np.cos(i*9.24+2.6*side)+.00088*gate(abs(side),.324,.501))*edge
    if wall:
        # Ease down the row of individually too-deep grooves.
        dy=np.where(lower,-.00167,.0002)+.00072*(1.-mid)
        dz=np.where(lower,-.00095-.0016*edge,.0038+.00192*edge)+nick
        scl=.081
    else:
        dy=np.where(lower,-.0051,-.0016)+.00142*(1.-mid)
        dz=np.where(lower,.00164+.00138*edge,-.00151-.00061*edge)+(1.-2.*lower)*nick
        scl=.096
    return xyz(width*scl,dy,dz).reshape(-1,3)

def lens_eye(p):
    x,y,z=p.v.T
    s=-1 if np.mean(x)<0 else 1;orb=E.Orbit('Lattice',s)
    a=s*x-orb.cx;h=z-orb.cz
    if s>0:return
    if p.label=='globe':
        # Saccade around the existing spherical section, not through a lid.
        lat=.00138;rise=.00353
        d=xyz(s*lat,orb.cornea(a+lat,h+rise,lat,rise)-orb.cornea(a,h),rise)
        shape(p,35,'recoil • gaze',d,[(1817,.09),(1821,.36),(1824,.16),
            (1827,.43),(1831,.94),(1835,.76),(1838,.918),(1842,.82),(1844,.94)])
        r=np.hypot(a-orb.iris,h-orb.up);white=gate(r,.0095,.014)
        shade_mask=.869+white*(.034+.107*gate(a,-.002,-.012))
        E.point(p,TAG+'tapetum',mul(H.col(p.n,(1.07,1.017,.961)),shade_mask))
        # The two eyes share this shader. Copy only the active side.
        m=E.guarded_material(p)
        shade(m,35,TAG+'tapetum')
    else:
        shade(E.guarded_material(p),35,(.62,.65,.56),{'Specular IOR Level':.8})
        v=h-orb.slope*a
        top=gate(v,.0003,.004)
        under=gate(v,-.0015,-.0054)
        mask=g(a,.022)*g(v,.0151)
        d=mul(xyz(-.059*s*a,-.00074,.00265*under-.00181*top+.00011),mask)
        shape(p,35,'constrict and squint',d,[(1817,.32),(1819,.08),(1825,.04),
             (1828,.45),(1833,.719),(1838,.92),(1840,.75),(1844,.81)])


def auricle(p):
    # Curl the outside helix back against the hair and turn the inferior
    # crus outward, without flattening the canal or shifting its attachment.
    x,y,z=p.v.T
    u=(-.581*(abs(x)-.1579)-.814*(y+.0839)-.0031)/.0417
    h=(z-2.5608+.0019*u)/.06071
    attach=gate(x,-.12,-.16)
    lobe=g(u-.169,.441)*g(h+.71,.231)
    outer=gate(u,.37,-.64)
    concha=g(u-.059,.37)*g(h+.086,.484)
    inner=g(u-.409,.171)*g(h+.19,.241)
    canal=g(u-.238,.213)*g(h+.192,.197)
    for shot,w in [(32,.66),(35,1.)]:
        Q=eq(p,CUTS[shot][2]);qx,qy,qz=Q.T
        up=gate(h,-.58,.91)
        move=xyz(.0025+.0041*outer+.0031*concha-.0032*inner-.0022*lobe,
             .00278-.0064*outer-.0022*up+.0011*lobe+.0034*gate(u,.167,.573),
             -.0047-.0046*up+.0008*outer-.0024*lobe)
        shape(p,shot,'helix into sideburn',mul(move,attach*w))
        dye=TAG+'earcup'+str(shot)
        dark=sat(.204*outer+.456*concha+.317*canal-.257*inner+.043*up)
        E.point(p,dye,mul(H.col(p.n,(.961,1.008,.942)),(1.-.93*dark)*(.844 if shot==35 else .95)))
        shade(p.o.active_material,shot,dye,{'Specular IOR Level':.825,'Coat Weight':.666})

def dryfinish(p,n,mask):
    mat=p.o.active_material
    if not mat or not mat.use_nodes:return
    tag=TAG+'jaw diffusion '+str(n)
    E.point(p,tag,mask)
    nt=mat.node_tree
    bs=next((q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    y=min(q.location.y for q in nt.nodes)-317
    def node(t,x,k=0.):
        q=nt.nodes.new('ShaderNode'+t);q.location=(x,y+k);q.label=tag
        return q
    attr=node('Attribute',-1650);attr.attribute_name=tag
    shot=node('Value',-1650,-231)
    keys(shot.outputs[0],'default_value',pulse(n))
    f=node('Math',-1321);f.operation='MULTIPLY'
    nt.links.new(shot.outputs[0],f.inputs[0]);nt.links.new(attr.outputs['Fac'],f.inputs[1])
    for j,(label,b) in enumerate([('Specular IOR Level',.101),('Coat Weight',.018),
                                     ('Roughness',.634),('Coat Roughness',.353)]):
        socket=bs.inputs[label]
        factor=node('Math',-971,-j*213);factor.operation='SUBTRACT'
        factor.inputs[0].default_value=1.;nt.links.new(f.outputs[0],factor.inputs[1])
        left=node('Math',-738,-j*213);left.operation='MULTIPLY'
        nt.links.new(factor.outputs[0],left.inputs[0])
        if socket.is_linked:nt.links.new(socket.links[0].from_socket,left.inputs[1])
        else:left.inputs[1].default_value=socket.default_value
        add=node('Math',-529,-j*213);add.operation='MULTIPLY_ADD'
        nt.links.new(f.outputs[0],add.inputs[0]);add.inputs[1].default_value=b
        nt.links.new(left.outputs[0],add.inputs[2]);nt.links.new(add.outputs[0],socket)
    normal=bs.inputs['Normal']
    if normal.is_linked:
        raw=node('NewGeometry',-1354,-751)
        fac=node('Math',-1021,-871);fac.operation='MULTIPLY';fac.inputs[1].default_value=.713
        nt.links.new(f.outputs[0],fac.inputs[0])
        lean=node('MixRGB',-738,-1011)
        nt.links.new(fac.outputs[0],lean.inputs[0]);nt.links.new(normal.links[0].from_socket,lean.inputs[1])
        nt.links.new(raw.outputs['Normal'],lean.inputs[2])
        norm=node('VectorMath',-459,-981);norm.operation='NORMALIZE'
        nt.links.new(lean.outputs[0],norm.inputs[0]);nt.links.new(norm.outputs[0],normal)

def skin(p,shot):
    # Dry mineral streaks across small fields in the compressed skin; a few
    # wet pores catch cold high windows. No material variation is view-locked.
    n=shot;wall=n==35;tag=TAG+'Tissue %d'%n
    x,y,z=p.v.T
    a=np.abs(x);face=p.label=='head'
    coarse=H._field(x,y,z,.042 if face else .086,6107)
    grain=H._field(x,y,z,.0072 if face else .0184,816)
    salt=H._field(x,y,z,.00363 if face else .00727,583)
    body=gate(z,1.16,2.146)
    wet=sat(.19+1.16*salt+.58*grain-.22*coarse)
    if face:
        cheek=g(a-.111,.086)*g(z-2.494,.089)
        brow=g(a-.079,.059)*g(z-2.621,.029)
        eye=g(a-.074,.068)*g(z-2.586,.027)
        forehead=g(a-.066,.089)*g(z-2.649,.037)
        jaw=g(a-.076,.088)*g(z-2.404,.05)
        crease=g(a-.072+.49*(z-2.489),.0079)*g(z-2.511,.049)
        f=gate(y,-.132,-.245)
        nose=g(a-.012,.043)*g(z-2.547,.029)
        naris=g(a-.032,.0143)*g(z-2.531,.00477)
        moustache=g(a-.037,.047)*g(z-2.487,.026)
        lift=(.917+.077*cheek+.098*jaw+.187*forehead-.241*brow-.251*eye-.31*crease
          +(.018 if wall else .14)*nose-.221*naris-.101*moustache)
        tone=H.col(p.n,(.031,.040,.0205) if wall else (.034,.043,.020))
        area=gate(a,.030,.088)*gate(z,2.345,2.425)*gate(z,2.61,2.555)*gate(y,.0,-.12)
        tint(p,n,'even malar • %d'%n,mul(tone,np.clip(1.+.20*coarse+.15*salt+.12*grain,.45,1.7)),.90 if wall else .62,area)
        gain=(.80,.80,.74) if wall else (.93,.94,.88)
        lift*=1.+.061*grain+.053*salt+.033*coarse
        gleam=wet*sat(.179+.471*cheek+.498*jaw+.512*forehead+.089*nose-.139*eye)
        weight=(-.068,.087,-.072,.032)
    else:
        shoulder=g(a-.412,.276)*g(z-2.188,.274)
        hand=gate(a,.771,1.083);tense=gate(z,1.879,2.322)
        stain=H._field(x+.19*y,y+.36*z,z*1.49,.0452,9981)
        dust=gate(grain+.631*salt+.74*stain,.121,.63)*shoulder
        shine=gate(-stain+1.51*salt,.395,.937)*shoulder
        streak=g(z-2.13+.388*(a-.458)+.128*y+.017*stain,.024)*shoulder
        lift=(.811+.089*hand+.031*tense+.037*shoulder if wall else
             1.12+.074*hand+.10*shoulder+.018*tense)
        lift*=1.+.13*grain+.146*salt+.069*coarse+.121*stain-.352*dust+.083*shine+.092*streak
        gain=(1.078,.988,.854) if wall else (.94,.955,.90)
        gleam=sat(.044+.217*wet+.34*shoulder*wet+.489*shine+.34*streak+.144*hand)
        weight=(-.101,.104,-.117,.084)
    E.point(p,tag,mul(H.col(p.n,gain),np.clip(lift,.28,1.769)))
    E.point(p,tag+' wet',gleam)
    shade(p.o.active_material,n,tag,None,weight,tag+' wet')
    if face:
        # The grey bruise was oil and salt sheen, not pigment: matte it there.
        E.point(p,tag+' matte',area*gate(z,2.36,2.44))
        shade(p.o.active_material,n,None,None,(.09,-.21,.10,-.115) if wall else (.02,-.04,.02,-.03),tag+' matte')

def portrait(s,cast,report):
    tissue={'head','teeth','oral','cavity','lip','fold','brow','whisker','beard','ear','globe','cuff','body'}
    contacted=set()
    for k in ['head','globe','cuff','ear','body','teeth','oral','cavity','lip','brow','fold','whisker','beard']:
        for ob in cast[k]:
            p=E.at(k,ob,'Lattice',1838,report)
            if k=='ear':auricle(p);continue
            if k in ('globe','cuff'):lens_eye(p);continue
            if k in ('head','body'):
                E.guarded_material(p)
                for shot in (32,35):skin(p,shot)
                if k=='body':continue
            if k=='head':head=p
            for shot,f in ((32,1714),(35,1838)):
                if shot==32 and k=='whisker':continue
                wall=shot==35
                P=eq(p,f)
                # The performance sculpt already holds the bone and pores.
                # Only a trace of the lip and nostril turn is kept.
                d=droop(p,P,wall)*(.25 if wall else .3)
                if k=='head':
                    d+=contour(P,wall)
                    if not hasattr(p,'surfaces'):p.surfaces={}
                    p.surfaces[f]=(d,P)
                if k in ('beard','whisker','brow'):
                    d=follicles(p,P,*head.surfaces[f],d)
                if k=='teeth':
                    d+=dentition(p,P,wall)
                    # Pale, flat lower row in the jaw close; cooler, brighter
                    # enamel in the first impact where the bite is clenched.
                    if wall:base=(.979,1.016,1.046)
                    else:base=(.774,.832,.883)
                    shade(ob.active_material,shot,base,{'Roughness':1.121,'Coat Weight':.73})
                if k=='oral' and 'tongue' in ob.name.lower():
                    x,y,z=P.T
                    center=g(x-.009,.055)*gate(y,-.177,-.235)
                    d+=mul(xyz(-.0031+.208*x,-.01159,.00361-.00378*g(x,.019)),center*(1. if wall else .149))
                if k=='lip':
                    shade(ob.active_material,shot,(1.07,1.121,1.113) if wall else (1.12,1.144,1.089),
                         {'Coat Weight':.872,'Roughness':.972})
                if k in ('oral','cavity') and (shot,ob.active_material) not in contacted:
                    contacted.add((shot,ob.active_material))
                    shade(ob.active_material,shot,(.782,.928,.915) if wall else (.978,.918,1.081))
                if k in ('head','beard','whisker','brow','fold','lip','cavity','oral','teeth'):
                    shape(p,shot,'alar plane • malar turn • dentition',d)
    # Let the original open lids of the first shot emerge from deep shadow;
    # keep the larger, fine ocular unit limited to 35.
    for k in ('iris','pupil','limbus','white','lash','lower_lid'):
        for ob in cast[k]:
            q=E.at(k,ob,'Lattice',1838,report)
            x,y,z=eq(q,1714).T
            near=gate(x,.0,-.039)
            delta=(.00158 if k in ('iris','pupil','limbus') else .00068 if k=='lower_lid' else .00021)
            nudge=xyz(-.00121*near,-.00066*near,delta*near+.00078*near*(x+.071)/.022)
            shape(q,32,'scleral roll into the light',nudge,[(1696,.042),(1704,.119),(1709,.762),(1714,.935),(1718,.66)])
            if k not in ('iris','white','limbus'):continue
            m=ob.active_material
            if m in contacted:continue
            contacted.add(m)
            shade(m,32,(1.07,1.139,1.16) if k=='iris' else (.664,.649,.654))
    for k in ('curl','scalp','wisp','grey','fibres'):
        for ob in cast[k]:
            for m in ob.data.materials:
                if not m or m in contacted:continue
                contacted.add(m)
                shade(m,32,(1.216,1.181,1.116),{'Roughness':.886,'Coat Weight':1.33})
                shade(m,35,(1.119,1.103,1.082),{'Roughness':1.033,'Specular IOR Level':1.091})


def headpoint(h,point):
    rest=V(point)-h.r.rest['Head'].translation
    return h.at('Head')+h.rot('Head')@(rest*h.world.to_scale().x)

def posed(s,o):
    current=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=np.empty((len(current.data.vertices),3),'f')
    current.data.vertices.foreach_get('co',q.ravel())
    M=np.asarray(current.matrix_world)
    return q@M[:3,:3].T+M[:3,3]

def shoulder(s,groups,actor,report):
    # Take the weight out of the raised trapezius at the wall. Derive the
    # offset on the existing bent rig, then map it back through the fitted
    # skinning rotation. The fibres and radial vein have their own matching
    # rest-space keys rather than an independent, drifting cache.
    rows=[]
    for k in ('body','vasculature'):
        for ob in groups[k]:
            md=next((m for m in ob.modifiers if m.type=='ARMATURE' and m.object),None)
            if not md:continue
            p=E.at(k,ob,'Lattice',1838,report)
            x,y,z=p.v.T
            mask=gate(x,.93,.62)*gate(x,-1.141,-.819)*gate(z,1.618,2.072)
            ids=np.flatnonzero(mask>.00003)
            arm=md.object
            names={g.index:g.name for g in ob.vertex_groups if arm.pose.bones.get(g.name)}
            verts=defaultdict(list)
            for j,i in enumerate(ids):
                for item in ob.data.vertices[int(i)].groups:
                    if item.group in names and item.weight>.00001:verts[names[item.group]].append((j,item.weight))
            if len(ids) and verts:
                rows.append((p,ids,mask[ids],arm,verts))
    report['shoulder']={}
    for frame,shot,profile in [
       (1714,32,[(1696,.06),(1701,.134),(1705,.408),(1709,.88),(1714,1.),(1718,.936)]),
       (1838,35,[(1817,.021),(1819,.081),(1821,.281),(1825,.69),(1831,.956),(1838,1.),(1844,.963)]),
       (1701,32,[(1696,.58),(1699,.923),(1701,1.),(1703,.883),(1705,.537),(1708,.096),(1711,0.),(1718,0.)])]:
        s.frame_set(frame);bpy.context.view_layer.update()
        h=actor.pose(frame)
        eye=np.array(headpoint(h,(-.07,-.264,2.588)))
        root=np.asarray(h.at('UpperArm.R'))
        report['shoulder'][str(frame)]={'eye':eye.round(3).tolist(),'root':root.round(3).tolist()}
        for p,ids,mask,arm,verts in rows:
            q=posed(s,p.o)
            if len(q)!=p.n:
                report['preserved'].append('Shoulder, non-rest topology: '+p.o.name);continue
            x,y,z=p.v[ids].T
            A=q[ids]
            if frame==1701:mask=mask*gate(x,.356,.112)
            X,Y,Z=A.T
            rx,ry,rz=eye
            v=ry-Y;u=X-rx;hgt=rz-Z
            rise=gate(-x,.116,.267)
            neck=gate(-x,.397,.207)
            if shot==32:
                # Crest below the ear; distal silhouette curves back down
                # and away from the wrist loaded hard against the limestone.
                top=gate(hgt,.574,.107)
                lobe=g(x+.506,.193)*g(z-2.19,.213)
                axilla=g(x+.37,.204)*g(z-2.063,.156)
                cap=g(x+.414,.201)*gate(z,1.956,2.285)
                angle=gate(v,-.15,.317)
                fall=.074*top+.043*lobe+.022*cap+.025*rise*top
                fall*=.16+.484*rise
                fall+=.076*gate(v,.041,.312)*gate(hgt,.376,.068)*gate(z,1.931,2.273)
                fall+=.05*gate(hgt,.355,.132)*gate(z,2.222,2.407)*gate(v,.044,.204)
                align=g(hgt-.387,.238)*rise
                turn=g(x+.73,.29)*gate(hgt,.831,.389)
                D=xyz(-.054*cap-.019*align+.015*axilla-.027*turn,
                      .033*top*angle-.021*turn-.005*align+.047*gate(hgt,.51,.126)*angle,-fall)
            else:
                # Pull down the widest part, protect the mastoid and
                # retain the rear shoulder's rounded base at the hairline.
                far=gate(v,.045,.379)
                upper=gate(hgt,.398,.118)
                cap=gate(z,1.97,2.252)*rise
                away=gate(u,-.088,.132)
                valley=g(-x-.242,.098)*g(z-2.303,.122)
                down=(.027*upper+.033*cap+.021*away+.021*far+.008*valley)
                down*=(.271+.623*far)*gate(hgt,.513,.178)
                down+=.049*gate(v,.036,.292)*gate(hgt,.422,.083)*gate(z,1.947,2.305)
                down+=.028*gate(hgt,.294,.072)*gate(v,.021,.133)
                D=xyz(-.0264*away*upper-.011*cap,.009*far*upper+.026*cap,-down)
            D=mul(D,mask)
            # Lower the compressed nape where the two deltoid envelopes
            # meet. Work in world metric space with an anatomical slope,
            # not an arbitrary constant vertical scale on a bone.
            Q=A+D
            u=Q[:,0]-rx;v=ry-Q[:,1]
            if shot==32:
                target=rz-.093-.174*gate(v,.084,.586)-.069*gate(v,.081,.311)
                target-=.162*gate(u,-.13,.117)*gate(v,.333,.126)
                clear=gate(v,-.16,.101)*gate(z,1.772,2.133)
                target+=.029*g(v-.418,.124)
                # Flatten the second, deeper lobe of the trapezius into
                # the scapula without removing its rise beneath the ear.
                target-=.048*g(v-.279,.133)*gate(u,.201,-.034)
                buy=gate(u,-.144,.141)*gate(v,.33,.153)*gate(hgt,.43,.156)*mask
                Q[:,0]-=.074*buy
                Q[:,1]-=.053*buy
            else:
                target=rz-.066-.046*gate(v,.047,.17)-.046*gate(v,.119,.346)
                target-=.126*np.maximum(0.,v-.318)
                clear=gate(v,-.083,.089)*gate(z,1.84,2.138)
            if frame==1701:
                # Remove the raised edge in the FIRST, extended shoulder
                # pose. Before contact, the clavicle rolls forward into the
                # chin, so its movement needs a separate corrective shape.
                radius=np.hypot(X-root[0],Y-root[1])
                close=gate(radius,.719,.339)
                chest=gate(hgt,.566,.191)*close
                flank=gate(-x,.059,.239)
                exposed=gate(u,-.193,.063)
                field=sat(.19+.55*flank+.427*exposed)*chest
                Q=A+mul(xyz(-.071-.063*flank,.018,-.027*flank),field*mask)
                target=rz-.164-.066*flank-.057*exposed-.041*gate(radius,.212,.5)
                clear=field*gate(z,1.691,2.006)
            excess=.024*np.logaddexp(0.,(Q[:,2]-target)/.024)
            Q[:,2]-=clear*mask*np.minimum(.231 if frame==1701 else .315 if shot==32 else .235,excess)
            if p.label=='body':
                ix=np.full(p.n,-1,'i');ix[ids]=np.arange(len(ids))
                edge=np.empty((len(p.o.data.edges),2),'i')
                p.o.data.edges.foreach_get('vertices',edge.ravel())
                ids2=ix[edge]
                a1,b1=ids2[(ids2>=0).all(1)].T
                src,dst=np.r_[a1,b1],np.r_[b1,a1]
                num=np.bincount(src,minlength=len(ids))
                weight=gate(hgt,.54,.166)*gate(v,-.127,.098)*mask
                weight*=gate(v,.719,.367)*(num>0)
                if frame==1701:weight=gate(hgt,.48,.13)*close*mask*(num>0)
                num=np.maximum(1,num)
                # Diffuse POSITION, not the differential: a high crease
                # already present in the bind must not be reintroduced.
                R=Q.copy()
                for j in range(147 if shot==32 else 89):
                    for z1 in range(3):
                        avg=np.bincount(src,weights=R[dst,z1],minlength=len(ids))/num
                        R[:,z1]+=.721*weight*(avg-R[:,z1])
                Q+=(R-Q)*weight[:,None]
            D=Q-A
            # Inverse-rotate the desired world offsets through the same
            # antipodally aligned blend that preserves volume on the actor.
            rot=np.zeros((len(ids),4))
            armrot=arm.matrix_world.to_quaternion()
            bind=armrot.inverted()@p.o.matrix_world.to_quaternion()
            ref=arm.pose.bones['Chest']
            main=(ref.matrix@ref.bone.matrix_local.inverted_safe()).to_quaternion()
            for k,items in verts.items():
                pb=arm.pose.bones[k]
                qb=(pb.matrix@pb.bone.matrix_local.inverted_safe()).to_quaternion()
                if qb.dot(main)<0:qb.negate()
                ii=np.array([i for i,w in items],'i')
                influence=np.array([w for i,w in items])
                rot[ii]+=mul(np.array(tuple(armrot@qb@bind)),influence)
            rot/=np.maximum(1.e-8,np.linalg.norm(rot,axis=1,keepdims=True))
            a=-rot[:,1:]
            back=(D+2.*np.cross(a,np.cross(a,D)+rot[:,:1]*D))/p.o.matrix_world.to_scale().x
            out=np.zeros_like(p.v);out[ids]=back
            shape(p,shot,'advance • under the jaw' if frame==1701 else 'fall from the neck to outer biceps',out,profile,.331)
            report['shoulder'][str(frame)][p.label]=[len(ids),round(float(np.max(np.linalg.norm(back,axis=1)))*1000.,1)]


def stamp(h,f,n):
    # Raise the crushing-side foot and cross the camera-side heel in front
    # of it. The other instep still uses the original masonry plane. The
    # knee on each side is separately limited before the skin hits stone.
    if n==34:
        steady=.58+.41*M.beat(f,1792,1802,1811,1818)
        kick=M.beat(f,1792,1796,1799,1805)
        tucked=M.ease(f,1804,1816)
    else:
        steady=.947
        kick=M.beat(f,1877,1881,1884,1889)
        tucked=M.ease(f,1887,1894)
    for side in (-1,1):
        b,k,p=M.chain(side,True)
        foot=h.at(p);rot=h.rot(p);root=h.at(b)
        if side<0:
            if n==34:
                target=V((foot.x-.071,foot.y-.009,foot.z+.068+.082*kick))
                toe=M.R(172.-9.*kick,66.+8.*kick,1.+5.*tucked)
            else:
                target=V((root.x+.03-.079*kick,-1.073-.185*kick+.128*tucked,
                            root.z-.969+.039*kick+.071*tucked))
                toe=M.R(157.-11.*kick,78.+11.*kick,21.+6.*tucked)
        else:
            if n==34:
                target=V((foot.x+.181,foot.y-.028,foot.z+.172+.052*tucked))
                toe=M.R(190.,27.-2.*kick,-14.)
            else:
                target=V((root.x-.16+.047*kick,-.699-.264*kick+.142*tucked,
                            root.z-1.021+.013*kick+.039*tucked))
                toe=M.R(211.+13.*kick,59.+9.*kick,-18.)
        pin=foot.lerp(target,steady)
        # Choose the most forward viable bend, without changing leg lengths.
        lo,hi=-.055,1.46
        for j in range(7):
            ang=.5*(lo+hi)
            pole=root+V((-side*cos(ang),sin(ang),-.087-.077*kick))
            h.ik(side,True,pin,pole,1.,rebuild=True)
            if h.at(k).y>-.304:hi=ang
            else:lo=ang
        h.rotate(p,rot.slerp(toe,steady*(.596 if n==34 and side>0 else .852)))

def backturn(s,c,f):
    # Preserve a genuine throw through each arc. The two legs turn on
    # different planes before either boot comes free over the camera.
    load=M.beat(f,1876,1881,1884,1887)
    turn=M.beat(f,1884,1887,1889,1892)
    lift=M.beat(f,1890,1892,1893,1895)
    low=M.beat(f,1873,1875,1876,1879)
    def tipto(axis,w):
        d=s.skull()-s.at('Pelvis')
        align=M.align(d,c.q@V(axis))
        turn=Quaternion((1.,0.,0.,0.)).slerp(align,w)
        s.rotate('Pelvis',turn@s.rot('Pelvis'))
    if low:
        tipto((-.098,.063,.619),.722*low)
        B.backbone(s,c,4.*low,-9.*low,14.*low,7.*low)
        B.leg(s,c,1,(.206,.067,-.203),(.413,.183,-.176),.879*low,19.)
        B.leg(s,c,-1,(.169,-.113,.219),(.391,.15,.095),.871*low,21.)
    if load:
        B.pivot(s,c,-14.6*load,-22.4*load)
        B.backbone(s,c,-3.*load,13.7*load,-8.*load,-4.*load)
        B.swing(s,c,-1,(.648,.028,-.021),(.311,-.077,.212),.977*load,
              (.036,.891,.843,.052,.125),(.012,.621,.833))
        s.wrist(-1,c.q@V((.953,.067,-.041)),c.q@V((-.211,.516,.84)),.906*load)
        s.fingers(-1,(.096,.813,.843,.053,.168),20.5,.957*load)
        B.swing(s,c,1,(.225,.242,.108),(-.17,.291,.052),.857*load,
             (.021,.654,.648,.088,.189))
        s.wrist(1,c.q@V((.804,.351,-.268)),c.q@V((.132,.083,-.911)),.69*load)
        B.leg(s,c,-1,(.269,-.196,.112),(.562,-.139,.048),.924*load,14.)
        B.leg(s,c,1,(.237,.043,-.334),(.366,.307,-.296),.908*load,19.)
        s.rotate('Head',s.rot('Head')@M.R(-11.,-3.,-6.),load)
    if turn:
        B.pivot(s,c,8.*turn,13.*turn)
        B.backbone(s,c,-4.*turn,-4.2*turn,13.1*turn,-3.*turn)
        tipto((-.377,-.107,.449),.909*turn)
        B.swing(s,c,1,(-.498,.102,-.042),(-.281,-.152,.163),.927*turn,
                  (.116,.319,.409,.387,.232))
        B.leg(s,c,-1,(.477,-.023,.108),(.378,-.144,.145),.913*turn,23.)
        B.leg(s,c,1,(.269,.297,-.254),(.336,.213,-.292),.901*turn,21.)
        R.steer(s,'Chest',-M.Y,c.p-s.at('Chest'),.62*turn,11.)
        R.steer(s,'Head',-M.Y,c.p-s.skull(),.878*turn,23.)
    wind=M.beat(f,1883,1885,1885.42,1887.36)
    if wind:
        # Catch in the hip just before the back roll. The far leg goes
        # over the belt first, clearing the leading forearm and wrist.
        tipto((-.196,.355,.397),.543*wind)
        B.swing(s,c,-1,(.674,-.104,-.041),(.317,-.136,.173),.731*wind,
               (.061,.681,.736,.097,.134),(.031,.627,.722))
        B.swing(s,c,1,(.134,.31,-.186),(-.164,.179,.111),.684*wind,
               (.101,.561,.597,.143,.204))
        B.leg(s,c,-1,(.207,-.288,-.054),(.413,-.061,.203),.791*wind,17.)
        B.leg(s,c,1,(.261,.179,-.497),(-.022,.34,-.09),.729*wind,16.)
    if lift:
        B.swing(s,c,1,(-.529,-.154,-.161),(-.229,.031,-.117),.898*lift,
                 (.196,.333,.278,.197,.282))
        B.leg(s,c,1,(.38,.117,-.287),(.339,.138,-.317),.867*lift,25.)

def follow_pair(s,h,c,f):
    # Framing with two genuine performers, both at their original stage
    # separation. Set virtual focal length, then solve the near mark's
    # distance from the camera sphere swept by the fixed distant mark.
    x,y,roll,dx,dy,z=B.spline(f,[
        (1874,5.,4.,-.93,10.,-1.,1.017),
        (1876,4.,4.,-.83,11.,-2.,1.027),
        (1880,-4.,9.,-1.46,1.,-3.,1.082),
        (1882,-9.,15.,-2.92,-5.,0.,1.064),
        (1884,-3.,9.,-2.89,-3.,5.,1.096),
        (1885,1.,6.,-3.5,4.,11.,1.077),
        (1886,4.,4.,-4.8,13.,-4.,1.044),
        (1887,6.,3.,-6.4,18.,-22.,.982),
        (1888,6.,3.,-7.8,7.,-11.,.948),
        (1890,4.,1.,-4.83,5.,3.,1.043),
        (1893,-2.,-1.,-5.92,17.,-17.,1.028),
        (1894,-1.,-.71,-3.81,4.,.33,1.043)])
    A=h.at('Chest')
    Bp=s.at('Pelvis').lerp(s.skull(),.48)
    prior=s.r.pose(f)
    prev=prior.at('Pelvis').lerp(prior.skull(),.48)
    a=c.uv(A);b=c.uv(prev)
    if a is None or b is None:return
    lens=c.l*z*(1.17-.12*M.ease(f,1882,1887));k=c.width/(lens*960.)
    def axis(uv,du,dv):
        return V(((uv.x+2.*du-480.+960.*c.sx)*k,
                  (200.5-uv.y-2.*dv+960.*c.sy)*k,-1.))
    ray=axis(b,dx,dy)
    far=axis(a,x,y)*a.z
    span=Bp-A
    D=ray.dot(far)
    disc=D*D-ray.length_squared*(far.length_squared-span.length_squared)
    if disc<.021:return
    d=(D-sqrt(disc))/ray.length_squared
    if not .6<d<a.z:return
    base=c.q@Quaternion(M.Z,radians(roll))
    turn=M.align(base@(ray*d-far),span)
    q=turn@base
    c.write(A-q@far,q,lens)

def run(s,h,c,n):
    f=c.f
    if n==29:
        w=1.-M.ease(f,1602,1608)
        if w:
            B.backbone(s,c,-4.1*w,3.1*w,3.4*w,1.4*w)
            B.swing(s,c,-1,(-.122,.021,.226),(-.209,-.113,-.142),w*.439,
                      (.139,.531,.63,.633,.419),(-.229,.76,.641))
            B.swing(s,c,1,(-.227,-.483,.121),(.019,-.172,-.08),w*.828,
                      (.216,.487,.632,.691,.403))
            s.rotate('Head',s.rot('Head')@M.R(16.,-3.,-16.),.698*w)
        leap=M.beat(f,1605,1609,1611,1615)
        if leap:
            B.leg(s,c,-1,(-.531,-.613,.157),(-.387,-.286,-.229),.774*leap,24.)
            B.leg(s,c,1,(-.241,-.48,-.029),(-.108,-.277,-.373),.81*leap,31.)
            s.move(c.q@V((.053,-.071,.163))*leap)
        R.orbit(c,s.skull(),-3.7*w,-3.3*w,-2.79*w,.047*w,-.282*w,1.+.039*w)
    elif n==30:
        lean=M.beat(f,1626,1633,1636,1642)
        if lean:
            B.backbone(s,c,2.*lean,-2.7*lean,8.3*lean,6.2*lean,keep_both=True)
            B.leg(s,c,1,(.73,.154,-.118),(.387,.201,.172),.649*lean,29.)
            B.leg(s,c,-1,(.529,-.411,-.074),(.303,-.188,.217),.811*lean,33.)
            R.orbit(c,s.at('Chest'),15.2*lean,1.99*lean,-1.25*lean,0.,0.,1.+.018*lean)
    elif n==31:
        w=M.beat(f,1660,1665,1669,1676)
        if w:
            B.backbone(s,c,-8.*w,8.*w,-5.1*w,3.1*w)
            B.swing(s,c,-1,(-.482,-.058,-.083),(-.267,-.126,.102),.828*w,
                     (.196,.524,.621,.644,.277),(-.611,.377,.893))
            B.swing(s,c,1,(-.216,.416,-.138),(.07,.226,.121),w*.847,
                     (.123,.173,.23,.239,.278))
            B.leg(s,c,-1,(.683,-.33,.099),(.349,-.123,.183),.673*w,25.)
            B.leg(s,c,1,(.465,.087,-.206),(.218,-.142,-.181),.683*w,24.)
            R.orbit(c,s.skull(),.389*w,-2.83*w,4.83*w,-.46*w,2.539*w,1.+.033*w)
    elif n==32:
        early=M.beat(f,1695,1700,1702,1706)
        wall=M.ease(f,1703,1709)
        eye=headpoint(h,(-.072,-.269,2.588))
        if early:
            h.rotate('Head',h.rot('Head')@M.R(0.,2.7,-1.4),early)
        R.orbit(c,eye,4.92*wall+13.67*early,-2.71*wall+1.28*early,
                3.222*wall+.53*early,2.334*wall-.044*early,-2.89*wall-1.34*early,1.+.095*wall+.021*early)
    elif n==33:
        # Widen the gloved fingers under the countdown. The existing
        # extruded timer, lens, characters and every cue remain untouched.
        w=M.beat(f,1741,1750,1756,1766)
        if w:
            s.fingers(-1,(.057,.107,.204,.368,.129),18.,w*.818)
    elif n==34:
        stamp(h,f,34)
        w=.81+.167*M.beat(f,1795,1801,1809,1816)
        # Throw the leading elbow forward and let the fingers clear the
        # edge of the broken light while its wrist stays on that very pier.
        R.rocker(h,1,h.at('Forearm.L')+V((.079,.115,-.229)),.67*w,31.)
        R.rocker(h,-1,h.at('Forearm.R')+V((.183,-.064,.071)),.56*w,27.)
        R.orbit(c,h.at('Chest'),5.8*w,-.18*w,-.545*w,-.63*w,-.82*w,.998)
    elif n==35:
        eye=headpoint(h,(-.073,-.269,2.588))
        w=M.ease(f,1819,1824)
        R.orbit(c,eye,-4.8-.13*w,4.11-1.69*w,.112*w,-.21-.71*w,.14+.31*w,.997+.008*w)
    elif n==36:
        w=M.beat(f,1853,1858,1861,1867)
        if w:
            B.backbone(s,c,2.1*w,2.3*w,6.1*w,3.*w)
            B.swing(s,c,-1,(-.491,-.044,-.207),(-.392,.045,.124),w*.794,
                      (.053,.276,.321,.218,.14))
            B.leg(s,c,-1,(.612,-.169,.087),(.421,-.111,.241),.854*w,21.)
            B.leg(s,c,1,(.641,.018,-.286),(.369,-.086,-.16),.813*w,27.)
            hold=s.at('Chest')
            s.rotate('Pelvis',Quaternion(c.q@M.Z,radians(-9.*w))@s.rot('Pelvis'))
            s.move(hold-s.at('Chest'))
            R.orbit(c,s.at('Chest'),-4.*w,9.*w,0.,0.,0.,1.)
    elif n==37:
        stamp(h,f,37)
        backturn(s,c,f)
        follow_pair(s,h,c,f)

def passes(s,bank,cast,cameras,report):
    retarget={}
    lamps={}
    for n,(a,b,test) in CUTS.items():
        ob=cameras[n]
        if not ob:continue
        for f in range(a,b+1):
            c=M.Camera(ob,bank(ob),bank(ob.data),f)
            spider=cast[0].pose(f);giant=cast[1].pose(f)
            if not c.usable:
                report['preserved'].append(ob.name);break
            old=spider.end('Hand.R')
            run(spider,giant,c,n)
            if n in (31,37):retarget[f]=(old,spider.end('Hand.R'))
            if spider.dirty:spider.write()
            if giant.dirty:giant.write()
            if f in CHECK:
                witness=B.measure(c,spider,giant)
                for mark,pt in [('HfR',giant.at('Foot.R')),('HfL',giant.at('Foot.L')),
                       ('Heye',headpoint(giant,(-.071,-.268,2.588))),('ear',headpoint(giant,(-.169,-.087,2.567))),
                       ('nose',headpoint(giant,(0.,-.322,2.547))),('shoulderH',giant.at('UpperArm.R'))]:
                    v=c.uv(pt)
                    if v:witness[mark]=[round(v.x*.5,1),round(v.y*.5,1),round(v.z,3)]
                report['marks'][str(f)]=witness
            if f==test:
                lamps[n]=(c,spider,giant)
    return retarget,lamps


def strand(col,name,bank,material,radius,profile,data):
    # A new finite-length, tapered fibre. Only the changing coordinates
    # receive F-curves; gauge and topology are constant between shutter samples.
    cu=bpy.data.curves.new(TAG+name,'CURVE')
    cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=1;cu.use_fill_caps=True
    cu.materials.append(material)
    spl=cu.splines.new('POLY');spl.points.add(len(profile)-1)
    ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob)
    a,b=min(data),max(data);appearance(ob,a,b)
    track=bank(cu)
    for i,pt in enumerate(spl.points):
        pt.radius=float(profile[i]);pt.co=(*data[a][i],1.)
        path=pt.path_from_id('co')
        for f,vertices in data.items():track.push(path,f,(*vertices[i],1.),tuple(pt.co))
    return ob

def draw(s,col,cast,bank,move,report):
    lines=[o for o in s.objects if o.type=='CURVE' and o.data.splines and o.data.splines[0].points]
    rng=Random(593821)
    matt,_=surface('Milk under tension',(.443,.521,.572),.373,.107,.212)
    pearl,_=surface('Damp speck',(.66,.717,.758),.268,.158,.358)
    core,_=surface('Grey by the temple',(.166,.209,.237),.39,.133,.279)
    bright(core,.128,(.169,.212,.281))
    bright(pearl,.577,(.731,.736,.709))
    bright(matt,.223,(.232,.311,.366))
    load={31:0,37:0}
    def visible(o,f):
        fc=curves(o,'hide_render')
        return fc[0].evaluate(f)<.5 if fc else not o.hide_render
    def read(o,f):
        tr=bank(o.data)
        return [V(tr.read(t.path_from_id('co'),f,t.co)[:3]) for t in o.data.splines[0].points]
    def push(o,f,P):
        tr=bank(o.data)
        for pt,p in zip(o.data.splines[0].points,P):
            tr.push(pt.path_from_id('co'),f,(*p,1.),tuple(pt.co))
    temple=None;bands=[];bay=[]
    for o in lines:
        cu=o.data;name=o.name
        if name.startswith('Lines   /   Braid'):
            for n in (31,37):
                a,b,peak=CUTS[n]
                if not visible(o,peak):continue
                P=read(o,peak)
                dist=(P[0]-move[peak][0]).length
                if dist>.061:
                    report['preserved'].append([name,round(dist,4)])
                    continue
                load[n]+=1
                cu.bevel_depth*=.297 if n==37 else .463
                for f in range(a,b+1):
                    start,goal=move[f];P=read(o,f)
                    change=goal-start
                    for j,q in enumerate(P):
                        w=j/(len(P)-1.)
                        P[j]+=change*(1.-w)
                    P[0]=goal
                    push(o,f,P)
        elif name.startswith('Lines   /   Whip through glass'):
            cu.bevel_depth*=.711
        elif name.startswith('Knot / Temple purchase'):
            ix=int(name.split(' / ')[-1].split('.')[0])
            if ix==1:temple=o
            cu.materials[0]=core if ix<3 else matt
            cu.bevel_depth*=(.461,.352,.287)[min(2,ix-1)]
            for j,p in enumerate(cu.splines[0].points):
                p.radius=(.426+.37*rng.random()+1.36*rng.random()**6)*(.74+.62*j/50.)
        elif name.startswith('Knot / Deltoid'):
            bands.append(o)
            cu.materials[0]=matt
            cu.bevel_depth*=.738 if 'Deltoid 0' in name else .476
            for j,p in enumerate(cu.splines[0].points):
                p.radius*=.72+.592*rng.random()
        elif name.startswith('Knot / Bay'):
            bay.append(o);cu.materials[0]=matt
            cu.bevel_depth*=.911
            for j,p in enumerate(cu.splines[0].points):p.radius*=.753+.454*rng.random()
        elif name.startswith('Lines   /   Restraint') and visible(o,1882):
            cu.bevel_depth*=1.23
            cu.materials[0]=matt
    report['braids']=load
    def fray(P,nm,count,size):
        m=len(next(iter(P.values())))
        for j in range(count):
            lo=rng.uniform(.023,.779)
            end=min(.949,lo+rng.uniform(.037,.152))
            twist=rng.uniform(.0,6.28)
            wide=rng.uniform(.58,1.36)
            slope=rng.uniform(-1.,1.)
            steps=7 if j%4 else 5
            loose=j%4==1
            profile=[(.766-.61*k/(steps-1.) if loose else .63+.44*abs(sin(pi*k/(steps-1.)))) for k in range(steps)]
            path={}
            for f,line in P.items():
                q=[]
                for k in range(steps):
                    t=k/(steps-1.)
                    ratio=(lo+(end-lo)*t)*(m-1)
                    v=int(ratio);a=ratio-v
                    p=line[v].lerp(line[v+1],a)
                    ht=t if loose else sin(t*pi)
                    wave=twist+.137*(f-1821.)+.939*slope*t
                    motion=1.+.12*sin(.22*f+2.62*k+twist)+.062*sin(k*7.13-.37*f)
                    amp=size*wide*motion*ht*(1.763 if loose else 1.)
                    p+=amp*V((.43+.263*sin(wave),cos(wave)+.362*sin(4.63*t),sin(wave)+.26*cos(5.83*t)))
                    q.append(p)
                path[f]=q
            strand(col,nm+' / fray %02d'%j,bank,pearl if j%4==0 else matt,
                   size*rng.uniform(.025,.083),profile,path)
    if temple:
        strip={f:read(temple,f) for f in range(1821,1845)}
        fray(strip,'Temple',22,.00407)
        # Gather small, uneven beads along the tensioned thread.
        for j in range(9):
            i=rng.randrange(5,39);a=rng.uniform(.07,.741)
            radius=rng.uniform(.00039,.00109)
            track={f:[q[i].lerp(q[i+1],a+u)+V((.0003,.00027,-.00028)) for u in (0.,.083,.16,.247)]
                      for f,q in strip.items()}
            strand(col,'Brow / moisture %02d'%j,bank,pearl,radius,[.32,.973,.87,.224],track)
    # Re-seat both deltoid wraps on the ACTUAL new arm after pressure has
    # changed its shape. The same support surface is used for all plies.
    if bands and cast['body']:
        body=cast['body'][0]
        paths={o:{} for o in bands}
        for f in range(1696,1719):
            s.frame_set(f);bpy.context.view_layer.update()
            live=posed(s,body)
            x,y,z=live.T
            yo=float(y.min());zo=float(z.min())
            step=104.
            u=np.rint((y-yo)*step).astype('i');v=np.rint((z-zo)*step).astype('i')
            hull=np.full((int(u.max())+2,int(v.max())+2),-99.,'f')
            np.maximum.at(hull,(u,v),x.astype('f'))
            for r in (.0005,.00151,.00334,.009):
                old=hull.copy()
                hull[1:]=np.maximum(hull[1:],old[:-1]-r)
                hull[:-1]=np.maximum(hull[:-1],old[1:]-r)
                hull[:,1:]=np.maximum(hull[:,1:],old[:,:-1]-r)
                hull[:,:-1]=np.maximum(hull[:,:-1],old[:,1:]-r)
            wall=M.ease(f,1703,1710)
            for o in bands:
                Q=read(o,f)
                core0='Deltoid 0' in o.name
                first=1 if o.name.endswith('/ 01') else 0
                for j,q in enumerate(Q):
                    if j>22:break
                    t=min(1.,j/22.)
                    q.y-=(.035 if core0 else .064)*wall*(1.-t)
                    q.z+=(-.008 if core0 else .0061)*wall*(1.-t)
                    i=round((q.y-yo)*step);k=round((q.z-zo)*step)
                    if 0<=i<hull.shape[0] and 0<=k<hull.shape[1] and hull[i,k]>-40.:
                        skin=float(hull[i,k])+.0045+.0013*sin(j*1.17+.49*f)*(1.-first)
                        q.x=max(skin,q.x-.042-.016*wall)
                # Bury the very first millimetres of each wrap so that
                # the silk actually enters the deltoid, never a visible
                # cut end in midair when the biceps rotates away.
                Q[0].x-=.042*wall
                Q[1].x-=.012*wall
                for _ in range(16):
                    data=[q.x for q in Q]
                    for j in range(1,len(Q)-1):
                        Q[j].x=max(data[j],.5*(data[j-1]+data[j+1])-.00018)
                push(o,f,Q);paths[o][f]=Q
        for o in bands:
            if o.name.endswith('/ 01'):fray(paths[o],o.name,8,.00554)
    report['wire']={'temple':bool(temple),'shoulder':len(bands),'rear':len(bay)}


def alloy(name,r,m,c,em=.0):
    mat,bs=surface(name,(.2,.24,.27),r,m,c)
    nt=mat.node_tree
    node=nt.nodes.new('ShaderNodeAttribute');node.attribute_name='Facade tint'
    node.location=(-527,261)
    nt.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    if em>0:
        nt.links.new(node.outputs['Color'],bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value=em
        if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'
    return mat

def show(b,shot,name):
    if not b.rows:return
    b.finish(name);ob=b.objects[-1];ob.name=TAG+name
    ob.data.polygons.foreach_set('use_smooth',np.zeros(len(ob.data.polygons),dtype=bool))
    ob.data.update()
    appearance(ob,*CUTS[shot][:2])
    return ob

def facade(mat,amount):
    # Real floor elevations in object metres. Flat masonry returns are
    # interleaved with vertical bays and glass strips on each elevation.
    # Break the repetition by grouping rooms into floors before assigning
    # warm occupied bays, cold windows and mechanical floors.
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    col=bs.inputs['Base Color'].links[0].from_socket
    slots={}
    def node(t,x):
        n=nt.nodes.new('ShaderNode'+t)
        z=slots.get(x,0);slots[x]=z+1
        n.location=(x*213-811,511-229*z)
        return n
    def join(a,b):
        if isinstance(a,bpy.types.NodeSocket):nt.links.new(a,b)
        else:b.default_value=a
    def calc(op,x,a,b=0.):
        n=node('Math',x);n.operation=op;join(a,n.inputs[0]);join(b,n.inputs[1])
        return n.outputs[0]
    def blend(x,F,base,tint):
        n=node('MixRGB',x)
        for a,k in zip((F,base,tint),n.inputs):join(a,k)
        return n.outputs[0]
    geo=node('NewGeometry',-15)
    npin=geo.outputs['True Normal'];nt.links.new(npin,bs.inputs['Normal'])
    transform=node('VectorTransform',-14)
    transform.vector_type='POINT';transform.convert_from='WORLD';transform.convert_to='OBJECT'
    join(geo.outputs['Position'],transform.inputs[0])
    coords=node('SeparateXYZ',-13);join(transform.outputs[0],coords.inputs[0])
    normal=node('SeparateXYZ',-13);join(npin,normal.inputs[0])
    x,y,z=coords.outputs
    u=calc('ADD',-12,x,y)
    u=calc('MULTIPLY',-11,u,.93)
    v=calc('MULTIPLY',-11,z,.47)
    room=calc('FLOOR',-10,u)
    level=calc('FLOOR',-10,v)
    strips=calc('LESS_THAN',-9,calc('FRACT',-10,u),.646)
    storeys=calc('LESS_THAN',-9,calc('FRACT',-10,v),.76)
    side=calc('LESS_THAN',-9,calc('ABSOLUTE',-10,normal.outputs[2]),.36)
    grid=calc('MULTIPLY',-8,strips,storeys)
    frac=calc('MULTIPLY',-7,grid,side)
    phase=calc('ADD',-8,calc('MULTIPLY',-9,room,18.257),calc('MULTIPLY',-9,level,71.839))
    rand=calc('FRACT',-5,calc('MULTIPLY',-6,calc('SINE',-7,phase),2317.231))
    val=calc('POWER',-4,rand,2.84)
    wrap=blend(-3,val,(.016,.022,.030,1.),(.20,.235,.255,1.))
    warm=calc('GREATER_THAN',-3,rand,.994)
    glaze=blend(-2,warm,wrap,(.947,.691,.387,1.))
    finish=blend(-1,calc('MULTIPLY',-3,frac,amount),col,glaze)
    join(finish,bs.inputs['Base Color'])
    if bs.inputs['Emission Color'].is_linked:join(finish,bs.inputs['Emission Color'])
    gloss=calc('MULTIPLY',-2,frac,-.291)
    join(calc('ADD',-1,gloss,.748),bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value=.121

def aerial(mat,name,near,far,reach,floor,crown):
    # Distance air on camera rays, and street canyons that fall into shade.
    # One shared exponential replaces the per-block haze painted before, so
    # roofs, water and ground all dissolve into the same horizon colour.
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    def node(t,x,y,op=None,*v):
        n=nt.nodes.new('ShaderNode'+t);n.location=(x,y);n.label='aerial'
        if op:n.operation=op
        for q,w in zip(n.inputs,v):
            if isinstance(w,bpy.types.NodeSocket):nt.links.new(w,q)
            elif w is not None:q.default_value=w
        return n
    geo=node('NewGeometry',300,-600)
    z=node('SeparateXYZ',470,-600,None,geo.outputs['Position']).outputs[2]
    deep=node('MapRange',640,-600);deep.clamp=True
    for q,w in zip(deep.inputs,(z,floor,crown,.10,1.)):
        if isinstance(w,bpy.types.NodeSocket):nt.links.new(w,q)
        else:q.default_value=w
    for label in ('Base Color','Emission Color'):
        pin=bs.inputs[label]
        if not pin.is_linked:continue
        m=node('MixRGB',820,-420 if label=='Base Color' else -680);m.blend_type='MULTIPLY'
        m.inputs[0].default_value=1.
        nt.links.new(pin.links[0].from_socket,m.inputs[1]);nt.links.new(deep.outputs[0],m.inputs[2])
        nt.links.new(m.outputs[0],pin)
    path=node('LightPath',300,-900).outputs['Ray Length']
    r=node('Math',470,-900,'DIVIDE',path,reach).outputs[0]
    r=node('Math',640,-900,'POWER',r,1.25).outputs[0]
    k=node('Math',810,-900,'MULTIPLY',r,-1.).outputs[0]
    k=node('Math',980,-900,'EXPONENT',k).outputs[0]
    f=node('Math',1150,-900,'SUBTRACT',1.,k).outputs[0]
    hue=node('MixRGB',1150,-1100)
    q=node('Math',980,-1100,'POWER',f,2.6).outputs[0]
    nt.links.new(q,hue.inputs[0]);hue.inputs[1].default_value=(*near,1.);hue.inputs[2].default_value=(*far,1.)
    em=node('Emission',1320,-1000);nt.links.new(hue.outputs[0],em.inputs[0]);em.inputs[1].default_value=1.
    mix=node('MixShader',1490,-500)
    nt.links.new(f,mix.inputs[0]);nt.links.new(bs.outputs[0],mix.inputs[1]);nt.links.new(em.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs['Surface'])
    if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'

DISTRICT={
 29:dict(ground=-196.,base=120.,river=(1130.,1720.),near=(.075,.14,.195),far=(.27,.385,.455),reach=2900.,crown=-105.,left=.95,right=.95),
 31:dict(ground=-196.,base=112.,river=(760.,1250.),near=(.05,.105,.145),far=(.32,.44,.50),reach=2700.,crown=-70.,left=.8,right=.9),
 32:dict(ground=-172.,base=560.,river=(3300.,3560.),near=(.065,.13,.215),far=(.17,.275,.37),reach=2500.,crown=-160.,left=.62,right=.30)}

def skyline(s,col,marks,report):
    # Real blocks on a street grid. Heights come from a few tower clusters
    # over a low brick carpet, then fall away before the river, so the
    # water, the far bank and the hills are all visible between them.
    retired=[]
    for ob in list(s.objects):
        if ob.type!='MESH' or 'North River' not in ob.name:continue
        if not any(k in ob.name for k in ['Across the water','West Side','The avenue','Hudson crossings']):continue
        if curves(ob,'hide_render'):continue
        for name in ('hide_render','hide_viewport'):
            keys(ob,name,[(1601,True),(1616,True),(1617,False),(1660,False),
                         (1661,True),(1718,True),(1719,False)])
            for fc in curves(ob,name):
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
        retired.append(ob.name)
    report['districts']={'retired':retired}
    for m in s.timeline_markers:
        if m.camera and int(m.camera.name[:2]) in DISTRICT:m.camera.data.clip_end=42000.
    brick=[(.30,.225,.165),(.36,.29,.215),(.24,.135,.095),(.42,.37,.30),(.19,.14,.115),(.33,.31,.285),(.27,.20,.16)]
    stone=[(.47,.43,.36),(.40,.35,.28),(.55,.52,.47),(.31,.285,.25),(.36,.36,.355)]
    dark=[(.045,.055,.065),(.06,.075,.085),(.10,.115,.12),(.075,.065,.06),(.05,.075,.085)]
    roofs=[(.13,.13,.13),(.21,.21,.205),(.33,.33,.32),(.09,.095,.10),(.27,.23,.19)]
    for shot,D in DISTRICT.items():
        G=D['ground'];lower=shot==32
        em={29:(.26,.17,.42,.10,.5),31:(.27,.18,.36,.10,.45),32:(.12,.10,.40,.06,.4)}[shot]
        mats=[alloy('block %d • masonry'%shot,.72,.02,.02,em[0]),
              alloy('block %d • curtain wall'%shot,.36,.12,.05,em[1]),
              alloy('block %d • in the sun'%shot,.70,.02,.02,em[2]),
              alloy('block %d • street and roof'%shot,.85,.0,.0,em[3]),
              alloy('block %d • water'%shot,.55,.05,.05,em[4])]
        facade(mats[0],.60);facade(mats[1],.82);facade(mats[2],.52)
        for m in mats[3:]:
            q=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            q.inputs['Specular IOR Level'].default_value=0.;q.inputs['Coat Weight'].default_value=0.
            q.inputs['Metallic'].default_value=0.;q.inputs['Roughness'].default_value=1.
        for i,m in enumerate(mats):
            aerial(m,m.name,D['near'],D['far'],D['reach'],G,G+.5 if i>=3 else D['crown'])
        c=marks[shot][0];b=Blocks(col,mats)
        rnd=Random(4177+shot*61);u=rnd.uniform;pick=rnd.choice
        toward=-(c.q@M.Z);toward.z=0.;toward.normalize()
        angle=float(np.arctan2(toward.x,-toward.y))
        eye=float(c.p.z);r0,r1=D['river']
        # Ground runs past the geometric horizon; nothing ends in mid-frame.
        b.box(0.,-19000.,G-2.,46000.,39000.,3.8,(.05,.052,.05),3)
        b.box(0.,-.5*(r0+r1),G+.3,9000.,r1-r0+700.,.6,(.040,.062,.076),4)
        def bank(x):
            return (r0+90.*sin(x/310.+.6)+38.*sin(x/97.),r1+130.*sin(x/520.+2.1)+55.*sin(x/151.+.4))
        for i in range(-150,150):
            x=(i+.5)*30.;e0,e1=bank(x)
            b.box(x,-.5*(e0+r0-360.),G+.75,30.1,e0-r0+360.,1.,(.075,.075,.062),3)
            b.box(x,-.5*(e1+r1+360.),G+.75,30.1,r1+360.-e1,1.,(.07,.075,.055),3)
        # Wooded island and a low point of land in the channel.
        for i in range(26):
            q=(i+.5)/26.;x=-1010.+680.*q
            b.box(x,-(r0+.52*(r1-r0)+40.*sin(q*5.)),G+1.8,28.,95.*sin(pi*q)+6.,2.6,(.055,.066,.038),3)
        b.box(-900.,-r1-1500.,G+.62,3600.,420.,1.,(.042,.066,.082),4)
        b.box(1900.,-r1-3300.,G+.62,7600.,900.,1.,(.046,.072,.09),4)
        for x in ((-430.,310.) if shot!=32 else (-700.,)):
            b.box(x,-.5*(r0+r1),G+15.,8.,r1-r0+90.,2.,(.25,.26,.26),3)
            for y in (r0+90.,r1-90.):b.box(x,-y,G+27.,12.,6.,54.,(.30,.31,.31),0)
        # Clusters: lateral, depth, width, height.
        spots=[]
        for i in range(15 if not lower else 6):
            d=u(250.,.86*r0);spots.append((u(-.75,.75)*d,d,u(30.,105.),u(14.,56.) if not lower else u(4.,12.)))
        def relief(x,d):
            return sum(h*np.exp(-((x-a)**2+(d-e)**2)/(w*w)) for a,e,w,h in spots)
        def patch(x,d):
            return .5+.5*sin(x*.011+1.7*sin(d*.0067))*cos(d*.0091+1.3*sin(x*.0053))
        def tower(x,d,w,l,z,detail,hero=False):
            y=-d;H=z-G
            tall=H>78.
            glassy=hero or rnd.random()<(.30 if tall else .07)
            tint=pick(dark) if glassy else pick(stone if tall or rnd.random()<.32 else brick)
            sun=not glassy and ((patch(x,d)>.70 and not lower) or (shot==29 and x<-.12*d and d<760. and rnd.random()<.7) or (lower and 1150.<d<1750. and rnd.random()<.6))
            j=u(.72,1.18)*(.82 if shot==31 else 1.)*(1.38 if sun else .80)
            grey=sum(tint)/3.
            chroma=.75 if lower else 1.12
            cool=(1.,1.,1.) if sun else (.80,.93,1.10)
            tint=tuple(max(.01,min(.85,j*k*(.50 if lower and not sun else .78 if lower else .95)*(grey+chroma*(v-grey)))) for v,k in zip(tint,cool))
            idx=1 if glassy else 2 if sun else 0
            roof=tuple(u(.75,1.2)*v for v in pick(roofs))
            if not detail:
                b.box(x,y,G+.5*H,w,l,H,tint,idx)
                b.box(x,y,z+.3,.9*w,.9*l,.6,roof,3);return
            # Podium, shaft and one to three genuine setbacks.
            steps=rnd.randint(1,3) if H>42. else 0
            top=z;low=G
            if steps:
                cuts=sorted(u(.52,.93) for _ in range(steps))
                for q in cuts:
                    hi=G+q*H
                    b.box(x,y,.5*(low+hi),w,l,hi-low,tint,idx)
                    b.box(x,y,hi+.2,w*.97,l*.97,.5,roof,3)
                    low=hi;w*=u(.80,.95);l*=u(.80,.95)
                    x+=u(-.05,.05)*w;y+=u(-.05,.05)*l
            b.box(x,y,.5*(low+top),w,l,top-low,tint,idx)
            b.box(x,y,top+.3,w*1.03,l*1.03,.7,tuple(.8*v for v in tint),3)
            b.box(x,y,top+.75,w*.92,l*.92,.3,roof,3)
            for r in range(rnd.randint(1,3)):
                rh=u(1.2,5.)
                b.box(x+u(-.28,.28)*w,y+u(-.28,.28)*l,top+.6+.5*rh,u(.15,.38)*w,u(.15,.38)*l,rh,tuple(.9*v for v in tint),3)
            if tall and rnd.random()<.45:
                rh=u(9.,24.);b.box(x,y,top+.5*rh,.32*w,.32*l,.34*rh,tint,idx);b.box(x,y,top+.7*rh,.5,.5,rh,(.2,.2,.2),3)
        d=D['base']
        while d<8200.:
            pitch=(8.2 if d<1500. else 13. if d<3300. else 42.) if lower else (9.4 if shot==29 else 13.) if d<620. else (11.5 if shot==29 else 16.) if d<r0 else 17. if d<2900. else 30. if d<4200. else 82.
            row=pitch*u(.95,1.25)
            shore=d>.5*(r0+r1)
            x=-D['left']*d-1.5*pitch;n=0
            while x<D['right']*d+1.5*pitch:
                w=u(.62,.98)*pitch*(1.45 if rnd.random()<.12 else 1.);n+=1
                # An avenue every sixth lot and an empty lot now and then.
                if n%6==0:x+=.55*pitch
                xx=x+.5*pitch;x+=pitch
                if rnd.random()<.05:continue
                dist=d+u(-.10,.10)*pitch;l=u(.6,.95)*pitch
                e0,e1=bank(xx)
                if e0-14.<dist<e1+14.:continue
                if shore:
                    if abs(xx+900.)<1810. and r1+1280.<d<r1+1720.:continue
                    if d>r1+2840. and abs(xx-1900.)<3810. and d<r1+3760.:continue
                    if rnd.random()<.22+.35*(patch(1.7*xx,1.3*d)<.3):continue
                    z=G+u(4.,13.)
                    if d<r1+620. and rnd.random()<.05:z+=u(14.,48.)
                    w*=.85;detail=False
                else:
                    if lower:z=G+u(3.5,10.)+relief(xx,dist)*u(.2,1.)
                    else:z=G+u(12.,36.)+relief(xx,dist)*u(.25,1.12)
                    if rnd.random()<(.022 if lower else .075):z+=u(8.,24.) if lower else u(16.,60.)
                    # Sight line: the roofs sink below the near bank.
                    cap=eye-(eye-G)*dist/(1.02*r0) if dist>.34*r0 else 1.e4
                    over=z-max(cap,G+9.)
                    if over>0. and rnd.random()<.86:z-=over*u(.7,1.05)
                    z=min(z,-38. if lower else -26. if shot==29 else -34.)
                    if not lower and dist<230.:z=min(z,eye-.47*dist-22.)
                    if z<G+5.:z=G+u(5.,9.)
                    detail=dist<(900. if lower else 700.)
                tower(xx,dist,w,l,z,detail)
            d+=row*1.12
        if shot==31:
            # Close dark risers and the fluted corner tower on the right.
            for x,y,w,l,h in [(12.,150.,15.,20.,-22.),(66.,205.,17.,18.,-20.),
                    (-14.,165.,13.,17.,-34.),(-34.,212.,16.,22.,-22.),(24.,260.,19.,22.,-18.),(-6.,290.,18.,18.,-26.)]:
                tower(x,y,w,l,h,True,True)
            b.box(34.,-94.,.5*(26.+G),9.,9.,26.-G,(.05,.058,.06),3)
            for j in range(13):
                b.box(34.-4.3+.717*j,-89.2,.5*(26.+G),.30,.8,26.-G,(.27,.285,.28),3)
                b.box(29.2,-94.+4.3-.717*j,.5*(26.+G),.8,.30,26.-G,(.17,.185,.185),3)
        if lower:
            for i in range(5):
                x=-150.+i*17.;dd=800.+(i%2)*22.;ht=30.+7.*(i%3)
                for j in range(7):
                    b.box(x,-dd,G+22.+(j+.5)*ht/7.,2.6,2.6,ht/7.+.03,(.55,.56,.53) if j%2==0 else (.36,.10,.08),2)
        b.rows=[(-q[0],)+tuple(q[1:]) for q in b.rows]
        ob=show(b,shot,'Boroughs • '+str(shot));ob.rotation_euler.z=angle
        ob.visible_shadow=True;ob.visible_diffuse=False
        report['districts'][str(shot)]=[b.total,round(angle,3)]

def chip(col,name,mat,verts,faces):
    me=bpy.data.meshes.new(TAG+name)
    me.from_pydata(verts,[],faces);me.update()
    for m in mat:me.materials.append(m)
    for i,p in enumerate(me.polygons):p.material_index=i%len(mat)
    ob=bpy.data.objects.new(me.name,me);col.objects.link(ob)
    return ob

def seam(col,name,mat,stops,radius,a,b):
    cu=bpy.data.curves.new(TAG+name,'CURVE')
    cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=0;cu.use_fill_caps=True
    cu.materials.append(mat)
    spl=cu.splines.new('POLY');spl.points.add(len(stops)-1)
    for j,(t,pt) in enumerate(zip(stops,spl.points)):
        pt.co=(*t,1.);pt.radius=.13+.86*sin(pi*(j+.56)/len(stops))
    ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob);appearance(ob,a,b)
    return ob

def breach(col,n,x,base,mats):
    # Bent rails only at the torn bay; a deep reveal behind it and
    # staggered broken teeth form the silhouette, with no decal.
    hull=Blocks(col,mats)
    a,b,hero=CUTS[n]
    rng=Random(211608);u=rng.uniform
    outer=(.123,.171,.182);edge=(.357,.438,.447)
    inner=(.053,.077,.081);ice=(.593,.631,.663)
    pitch=.36
    for side in (-1,1):
        hull.box(x+.612*side,-.182,base+1.187,.071,.13,2.431,outer)
        hull.box(x+.569*side,-.229,base+1.183,.019,.039,2.374,edge,2)
        hull.box(x+.581*side,-.207,base+1.196,.027,.084,2.398,inner,1)
    hull.box(x,-.151,base+1.194,1.174,.068,2.342,(.006,.008,.011),1)
    for h in (0.,2.38):
        hull.box(x,-.177,base+h,1.264,.172,.072,outer)
        hull.box(x,-.266,base+h+.039,1.269,.011,.012,ice,2)
    for i in range(1,7):
        h=base+i*pitch
        if i==6 or i==1:
            hull.box(x,-.231,h,1.129,.046,.031,edge)
            hull.box(x+.02,-.196,h+.096,1.06,.018,.113,outer,1)
            continue
        for side in (-1,1):
            width=u(.033,.256)
            hull.box(x+side*(.567-.5*width),-.214,h,width,.068,.021,edge)
            hull.box(x+side*(.565-.5*width),-.248,h+.016,width,.008,.008,ice,2)
    ob=show(hull,n,'Interior of impact • '+str(n))
    lit,_=surface('Snapped return in sunlight',(.351,.413,.441),.285,.444,.179)
    cut,_=surface('Snap against the void',(.091,.111,.131),.243,.551,.261)
    for j in range(29):
        side=rng.choice([-1.,1.]);height=u(.488,2.193)
        pos=x+.559*side
        oo=chip(col,'Angular fracture',[lit if j%3==0 else cut],
             [(pos,-.214,base+height),(pos-side*u(.059,.178),-.231,base+height+u(-.168,.139)),
              (pos,-.227,base+height+.092)],[(0,1,2)])
        appearance(oo,a,b)
    for i in range(4):
        side=(-1)**i
        pt=V((x+side*.544,-.251,base+.642+i*.36))
        stop=pt+V((-side*u(.217,.483),u(-.17,-.058),u(-.276,.183)))
        bend=pt.lerp(stop,.278)+V((-.017,-.044,.048))
        seam(col,'Slumped blind',lit,[pt,bend,stop],.017,a,b)

def breakage(s,col,report):
    # Displaced casement parts, short radial cracks and ballistic chips.
    # The large sash remains a metal frame, with the glass actually absent
    # at the breach. A cold edge on one face keeps the fracture legible.
    rng=Random(4183891);u=rng.uniform
    mat=[alloy('weathered return',.439,.456,.038,.113),
         alloy('window in shade',.413,.356,.116,.122),
         alloy('sunlit bevel',.257,.531,.231,.377),
         alloy('office practical',.413,.107,.046,1.71)]
    chrome=(.303,.365,.381);dark=(.031,.051,.073);rim=(.452,.526,.536)
    pewter=(.159,.195,.197);seal=(.016,.021,.028);lit=(.76,.779,.647)
    hole,_=surface('Interior of spall',(.018,.022,.025),.76)
    lead,_=surface('Broken safety • edge',(.136,.237,.262),.193,.682,.314)
    glint,_=surface('Broken safety • glint',(.641,.694,.712),.154,.664,.382)
    bright(glint,.324,(.648,.761,.781))
    cement,_=surface('Light on a fallen chip',(.284,.28,.271),.647)
    iron,_=surface('Black on a fallen chip',(.054,.075,.082),.591)
    b=Blocks(col,mat)
    for n in (34,37):
        a,b1,test=CUTS[n]
        for j in range(-1,3):
            x=2.716*j
            for row in (0,-1):
                z=1.283+3.532*row
                for sg in (-1,1):
                    # Inner frame and light-catching bevel sit 14 mm proud
                    # of the original storm sash. Keep broad pieces clear
                    # of the centerline of the resting palm.
                    if n==37 and j==2 and row==0:
                        b.box(x+.59*sg,-.199,z+1.236,.058,.125,2.43,chrome)
                    b.box(x+.562*sg,-.237,z+1.271,.011,.041,2.53,pewter)
                    b.box(x+.554*sg,-.258,z+1.239,.008,.009,2.441,rim,2)
                    for i in range(6):
                        if rng.random()>.58:continue
                        b.box(x+.558*sg,-.253,z+.086+i*.43,.023,.023,.037,chrome,0)
                b.box(x,-.242,z-.029,1.291,.079,.051,pewter)
                b.box(x,-.286,z-.008,1.302,.013,.012,rim,2)
                if j==2 and row==0:
                    for sg in (-1,1):
                        for k in range(17):
                            tip=x+.55*sg;v=z+u(.094,2.459);d=u(.041,.205)
                            pts=[(tip,-.228,v),(tip,-.249,v+u(.041,.154)),(tip-sg*d,-.26,v+u(-.026,.125))]
                            o=chip(col,'Shard locked in sash',[glint if k%3 else lead],pts,[(0,1,2)])
                            appearance(o,a,b1)
                    continue
                # Unequal blind packs and a few practical reflections.
                if row==0 and j in (0,1):
                    for k in range(6):
                        height=z+.491+.0531*k
                        if n==34 and j==0:height+=.142
                        b.box(x,-.213,height,1.091,.015,.019,pewter if k%3 else chrome,0)
                if row==-1 and j in (-1,0,1):
                    count=4 if n==37 else 1
                    for k in range(count):
                        i=rng.choice([-1.,1.])
                        v=z+u(.191,2.266)
                        b.box(x+i*u(.034,.33),-.212,v,u(.097,.283),.015,u(.017,.061),lit,3)
                if j==1 and row==0:
                    b.box(x+.15,-.221,z+.55,.177,.024,.022,(.802,.711,.593),3)
                if j==0 and row==0:
                    for k in range(5):
                        px=x-.399+.171*k;pz=z+1.187+.041*sin(k*2.34)
                        seam(col,'Splinter in the blind',lead,[(px,-.245,pz),(px-.023,-.258,pz-.037),
                             (px-.046,-.249,pz-.051),(px-.075,-.262,pz-.077)],.0047,a,b1)
            if j in (-1,0,1,2):
                # Round arrises, reveal strips and intermittent pinheads.
                for side in (-1,1):
                    xedge=x+.664*side
                    for k in range(-2,4):
                        v=.88*k+.44
                        if j in (0,1) and side*xedge<0 and v>1.:continue
                        b.box(xedge,-.128,v,.016,.016,.861,chrome if k%3 else pewter,0)
                        b.box(xedge+.011*side,-.123,v,.009,.01,.879,seal,1)
        if n==37:
            # A full fluted return on the western corner, not a matte.
            for i in range(6):
                b.box(-3.341+.067*i,-.265-.042*i,1.26,.051,.246,9.76,
                     (pewter,seal,dark,chrome,seal,pewter)[i])
        ob=show(b,n,'Hinges and reveals • '+str(n))
        if ob:ob.visible_diffuse=True
    breach(col,37,4.16,-.024,mat)
    breach(col,34,4.241,.638,mat)
    # On the near side of the portrait squeeze a thin flange and broken
    # latch occupy the actual stone reveal, not the face or web.
    a,b1,test=CUTS[32]
    for j in range(4):
        z=.88*(j+.5)
        b.box(2.371,-.101,z,.014,.018,.873,dark)
        b.box(2.443,-.115,z,.01,.007,.851,chrome)
        b.box(2.514,-.089,z,.024,.023,.864,pewter)
        b.box(2.532,-.092,z,.011,.016,.878,rim,2)
    for k in range(4):
        b.box(2.71,-.019,.744+k*.467,.402,.052,.028,chrome)
        b.box(2.714,-.052,.739+k*.467,.397,.014,.008,seal)
    b.box(2.617,-.068,1.142,.063,.024,.021,pewter)
    b.box(2.618,-.081,1.138,.041,.011,.007,dark)
    show(b,32,'Terminal stile and handle')
    for n in (32,35,34,37):
        a,b1,f=CUTS[n]
        for i in range(18 if n in (34,37) else 4):
            if n==35:x,z=u(1.894,2.281),1.606+u(-.008,.009)
            elif n==32:x,z=u(1.543,2.361),1.763+u(-.023,.019)
            else:
                x=rng.choice((.732,2.033,2.09))+u(-.057,.057)
                z=rng.choice((.879,1.761))+u(-.047,.049)
            d=.034 if n==35 else .047 if n==32 else .123
            ang=u(-.87,1.72)+rng.choice([0.,pi])
            y=-.1179 if n==35 else -.119
            q=[]
            for k in range(8):
                q.append((x,y+u(-.001,.001),z))
                x+=d*(cos(ang)+u(-.47,.47))*.157
                z+=d*(sin(ang)+u(-.47,.47))*.157
            seam(col,'Hair fracture • '+str(n),hole,q,u(.00041,.00085) if n==35 else u(.00056,.0016) if n==32 else u(.0026,.008),a,b1)
    count=0
    for n,number in ((32,11),(34,24),(37,32)):
        a,end,hero=CUTS[n]
        for k in range(number):
            plaster=k%4==0
            birth=(1696+k%3 if n==32 else 1792+k%12 if n==34 else 1873+k%5)
            radius=u(.0037,.0213) if n==32 else u(.011,.053 if n==34 else .089)
            length=radius*u(.75,2.8 if not plaster else 1.4)
            thick=radius*u(.033,.117 if not plaster else .563)
            verts=[(-radius,-thick,-length*.17),(.28*radius,-thick,-.471*length),
                (.22*radius,thick,.543*length),(.034*radius,thick,-length*.116)]
            faces=[(0,1,2),(0,2,3),(2,1,3),(0,3,1)]
            materials=[cement,iron] if plaster else [glint,lead]
            ob=chip(col,'Loosened %02d.%02d'%(n,k),materials,verts,faces)
            if n==32:
                start=V((u(.422,.937),-.183,u(1.548,1.988)))
            elif n==34:
                start=V((u(-.106,.58),-.211,u(1.55,2.417)))
                if k%3==2:start=V((u(1.685,2.218),-.219,u(1.237,1.737)))
            else:
                start=V((u(-.476,.503),-.197,u(-.381,.199)))
                if k%5==1:start=V((u(.798,1.38),-.662,u(1.277,1.79)))
            velocity=V((u(-1.38,1.29),u(-3.654,-.51),u(.369,3.312)))
            if n==32:velocity*=.566
            spin=V((u(3.,21.),u(-11.,21.),u(-16.,17.)))
            first=max(birth,a);last=min(end,birth+(10 if n==32 else 19))
            appearance(ob,first,last)
            t0=u(0.,4.8)
            for f in range(first,last+1):
                age=(f-birth)/24.
                ob.location=start+age*velocity-M.Z*(4.905*age*age)
                ob.rotation_euler=spin*(age+t0)
                ob.keyframe_insert(data_path='location',frame=f,group='Fracture')
                ob.keyframe_insert(data_path='rotation_euler',frame=f,group='Fracture')
            count+=1
    report['chips']=count

def droplets(s,cast,report):
    # Actual beads of sweat in the grazing light. Barycentric adhesion keeps
    # the base of every bead in the same triangle through cheek compression.
    head=next(iter(cast['head']),None)
    if not head:return
    report.setdefault('anatomy',{})
    p=E.at('head',head,'Lattice',1838,report)
    me=head.data
    me.calc_loop_triangles()
    tri=np.empty((len(me.loop_triangles),3),dtype='i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    a,b,c=p.v[tri[:,0]],p.v[tri[:,1]],p.v[tri[:,2]]
    x,y,z=((a+b+c)/3.).T
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    front=gate(y,-.116,-.213)*gate(z,2.396,2.459)*gate(z,2.721,2.654)
    cheek=g(abs(x)-.117,.029)*g(z-2.508,.053)
    temple=g(abs(x)-.135,.027)*g(z-2.61,.056)
    brow=g(abs(x)-.063,.052)*g(z-2.65,.024)
    alar=g(x,.026)*g(z-2.545,.014)
    safe=gate(abs(x),.082,.105)+gate(z,2.606,2.631)+gate(z,2.532,2.544)*gate(z,2.561,2.552)
    weights=(front*sat(safe)*(.66*cheek+.515*temple+.26*brow+.071*alar)*gate(x,.005,-.114)*area).astype('d')
    if weights.sum()<1.e-9:return
    rng=np.random.default_rng(45173)
    count=389
    indices=tri[rng.choice(len(tri),size=count,p=weights/weights.sum())]
    uv=rng.uniform(0.,1.,(count,2));uv=np.where(uv.sum(axis=1)[:,None]>1.,1.-uv,uv)
    bary=np.c_[uv,1.-uv.sum(axis=1)]
    radius=.000167+.000512*rng.uniform(0.,1.,count)**2.26
    taper=rng.uniform(.38,.73,count)
    aspect=1.02+.71*rng.uniform(0.,1.,count)**3.
    ring=np.array([-.25,.08,.63,1.11,1.54])[None,:,None,None]
    angle=(np.arange(7)[None,None,:,None]*(2.*pi/7.))
    def build(f):
        pts=T._sample(p,f)[indices]
        origin=(pts*bary[:,:,None]).sum(1)
        n=T._normal(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))
        out=T._normal(origin-np.array([.0,-.095,2.536]))
        n=np.where((n*out).sum(1)[:,None]>=0.,n,-n)
        e=T._normal(np.cross(n,np.array([-.017,.0,1.])))
        u=np.cross(e,n)
        basis=np.cos(angle)*e[:,None,None,:]+np.sin(angle)*u[:,None,None,:]*aspect[:,None,None,None]
        layer=np.cos(ring)*basis+np.sin(ring)*n[:,None,None,:]*taper[:,None,None,None]
        return (origin[:,None,None,:]+radius[:,None,None,None]*layer).astype('f').reshape(-1,3)
    base=build(1838)
    index=np.arange(count*5*7,dtype='i').reshape(count,5,7)
    nxt=np.roll(index,-1,axis=2)
    faces=np.stack([index[:,:-1],index[:,1:],nxt[:,1:],nxt[:,:-1]],axis=3).reshape(-1,4)
    mat,bs=surface('condensation at the hairline',(.072,.091,.054),.162,.0,.627)
    bs.inputs['IOR'].default_value=1.336
    bs.inputs['Transmission Weight'].default_value=.796
    bs.inputs['Coat IOR'].default_value=1.34
    q=E.sheet(p,'Temple and cheek • salt droplets',base,faces.tolist(),mat)
    q.o.visible_shadow=False
    appearance(q.o,1696,1718)
    frames=[1696,1701,1706,1709,1711,1714,1718,1817,1821,1825,1827,1828,1831,1833,1838,1841,1844]
    for i,f in enumerate(frames):
        if f==1838:continue
        lo=frames[i-1] if i else 1695
        hi=frames[i+1] if i+1<len(frames) else 1845
        E.correction(q,'Trellis • adhesion '+str(f),build(f)-base,[(lo,0.),(f,1.),(hi,0.)],.14)
    cast['whisker'].append(q.o);report['droplets']=count




def optics(s,cameras,report):
    # Adjust actual exposure time, not a blurred proxy. Preserve shorter
    # shutter samples either side of the edit to neighbouring cameras.
    settings={29:(.639,4.44),30:(.553,3.3),31:(.512,4.673),
        32:(.376,4.19),33:(.717,23.82),34:(.493,5.09),
        35:(.416,4.977),36:(.561,2.46),37:(.41,3.81)}
    report['lenses']={}
    schedule=[]
    for n,(speed,fstop) in settings.items():
        d=cameras[n].data
        if n==33:
            # Physical eye relief of the existing luminous letters is
            # 0.076 m. Set critical focus there; let actual focus fall off
            # behind this glass to the knuckles, blinds and distant window.
            d.dof.use_dof=True
            d.dof.focus_distance=.0932
            d.dof.aperture_blades=8
        if d.dof.use_dof:
            base=d.dof.aperture_fstop
            scale(d,'dof.aperture_fstop',fstop/max(.1,base))
        a,b,test=CUTS[n]
        profile={a:.136,a+1:speed,b-1:speed,b:.137}
        if n==29:profile.update({1601:.306,1602:.684})
        if n==32:profile.update({1701:.487,1707:.401,1710:.313,1714:.302})
        if n==35:profile.update({1819:.215,1822:.463,1829:.377,1838:.353})
        if n==37:profile.update({1875:.472,1881:.351,1883:.377,1885:.283,1887:.334,1888:.447,1893:.573})
        profile=sorted(profile.items())
        for f in range(a,b+1):
            schedule.append((f,B.spline(f,profile)[0]))
        report['lenses'][str(n)]=[speed,fstop]
    for f,exposure in schedule:
        s.render.motion_blur_shutter=exposure
        s.keyframe_insert(data_path='render.motion_blur_shutter',frame=f,group='Trellis / lens')
    for curve in curves(s,'render.motion_blur_shutter'):
        for pt in curve.keyframe_points:pt.interpolation='LINEAR'
    s.render.use_motion_blur=True

def damp_socket(socket,gain):
    path=socket.path_from_id('default_value')
    if curves(socket.id_data,path):scale(socket.id_data,path,gain)
    else:socket.default_value*=gain

def corrections(s,groups):
    for head in groups['head']:
        mat=head.active_material;nt=mat.node_tree
        for q in nt.nodes:
            if 'Granular dust' in q.label and q.type=='MIX_RGB' and not q.inputs[0].is_linked:
                damp_socket(q.inputs[0], .256)
    for mat in list(bpy.data.materials):
        if not mat.use_nodes:continue
        title=mat.name.lower()
        if title.startswith('ashlar'):
            shade(mat,32,(.931,1.019,.959),{'Roughness':1.041,'Specular IOR Level':.862})
            shade(mat,34,(.864,.856,.824),{'Roughness':.934,'Specular IOR Level':1.164})
            shade(mat,35,(.883,.878,.841),{'Roughness':1.124,'Specular IOR Level':.736})
            shade(mat,37,(.974,1.002,.984),{'Roughness':.813,'Specular IOR Level':1.503})
        if 'torn umber' in title or 'unraveled edge' in title or 'welt' in title:
            shade(mat,37,(.195,.214,.287),{'Roughness':1.14,'Specular IOR Level':.6})
        if 'l / dressed edge' in title:
            shade(mat,35,(.229,.254,.227),{'Roughness':1.039})
        if 'l / inside' in title or 'l / window shade' in title:
            shade(mat,34,(1.383,1.237,1.11),{'Metallic':1.38,'Roughness':.711})
        if title.startswith('gx 0') and any(p in title for p in ('gilt','burnished','nickel','chrome','bronze')):
            for shot in (29,30,31,37):
                shade(mat,shot,(1.418,1.361,1.263),{'Roughness':.73,'Specular IOR Level':1.071})
        if 'f33 ' in title and 'pearl' not in title:
            shade(mat,33,(.472,.539,.571),{'Specular IOR Level':.524,'Roughness':1.41})
        factor=1.
        if 'or tube' in title:factor=.09
        elif 'or cove' in title:factor=.681
        elif 'or sky' in title:factor=.807
        elif 'or tungsten' in title:factor=.623
        elif 't33 amber' in title:factor=1.217
        if factor==1.:continue
        for bs in mat.node_tree.nodes:
            if bs.type not in ('BSDF_PRINCIPLED','EMISSION'):continue
            val=bs.inputs['Strength' if bs.type=='EMISSION' else 'Emission Strength']
            if val.is_linked:continue
            damp_socket(val,factor)
    # The warm sconces are nested in the flying room, not direct
    # members of the scene. Reduce the bounce as well as the tube.
    for lightdata in bpy.data.lights:
        if not lightdata.library and 'brass cup' in lightdata.name.lower():
            scale(lightdata,'energy',.231)
    for ob in list(s.objects):
        if ob.type!='LIGHT':continue
        for title,factor in [('White trace on the ear',.561),('Hollow of cheek',.776),
                         ('White temple',1.086),('High edge • follicles',1.103)]:
            if title in ob.name:
                scale(ob.data,'energy',factor);break

def light(s,col,groups,marks,actors,report):
    receivers={}
    spider=[ob for ob in s.objects if ob.type in ('MESH','CURVE') and ob.name.startswith(('S  /','S2  /'))]
    gauntlet=[ob for ob in s.objects if ob.type in ('MESH','CURVE') and ob.name.startswith(('GX','50 |'))]
    def add(tag,items):
        seen=set(items)
        if not seen:return
        g=bpy.data.collections.new(TAG+'lit • '+tag)
        for ob in seen:g.objects.link(ob)
        receivers[tag]=g
    def join(*items):return [o for key in items for o in groups[key]]
    add('mask',spider)
    add('brass',gauntlet)
    add('grey',join('curl','grey','scalp','wisp','fibres'))
    add('eye',join('globe','white','iris','limbus','pupil'))
    add('bite',join('teeth','cavity','oral','lip'))
    add('tongue',join('oral','cavity'))
    add('temple',join('head','cuff','brow','whisker','beard','ear','lip'))
    add('stubble',join('whisker','beard'))
    add('arms',join('body','vasculature','hand','carpal','nail'))
    add('hand',join('hand','carpal','nail'))
    report['receivers']={k:len(v.objects) for k,v in receivers.items()}
    ivory=(1.,.919,.767);salt=(.811,.911,1.);cool=(.649,.811,1.)
    silver=(.913,.981,1.);mist=(.773,.867,.93)
    def lamp(n,label,site,at,delta,aim,size,height,power,tone,angle=67,follow=None):
        if site and site not in receivers:return
        c,sp,h=marks[n]
        a,b,frame=CUTS[n]
        p=at+c.q@V(delta);goal=at+c.q@V(aim)
        inv=s.camera.matrix_world.inverted_safe()
        obj=card(s,col,n,'Trellis • '+label,inv@p,inv@goal,size,power,tone,angle,height/size)
        if site:obj.light_linking.receiver_collection=receivers[site]
        if follow:
            q=actors[int(site not in ('mask','brass'))]
            path=[]
            for f in range(a,b+1):
                actor=q.pose(f)
                target=actor.at(follow) if isinstance(follow,str) else headpoint(actor,follow)
                path.append((f,target+c.q@V(delta)))
            keys(obj,'location',path)
        return obj
    for n in (29,30,31,32,34,35,36,37):
        c,sp,h=marks[n]
        s.frame_set(CUTS[n][2]);bpy.context.view_layer.update()
        if n in (29,30,31,36,37):
            # Photometric fill is restricted to the two actual moving
            # objects, to avoid blasting the window behind the red suit.
            watts={29:.464,30:.647,31:2.74,36:.287,37:1.241}[n]
            lamp(n,'cast through the lapel','mask',sp.at('Chest'),(-.447,.52,.811),
                 (.067,.017,0.),.682,.391,watts,ivory if n in (29,30,31) else salt,82,'Chest')
            lamp(n,'canopy return','mask',sp.at('Chest'),(.313,.721,-.531),
                 (0.,-.127,.039),.829,.39,.603*watts,cool,75,'Chest')
            lamp(n,'edge of the module','brass',sp.at('Hand.R'),(-.119,.22,.183),
                 (0.,0.,-.027),.137,.276,
                 {29:.862,30:2.56,31:3.44,36:1.971,37:2.096}[n],ivory,85,'Hand.R')
            lamp(n,'polished copper','brass',sp.at('Hand.R'),(.118,-.102,.189),
                 (0.,0.,.013),.221,.033,.347,salt,76,'Hand.R')
        if n in (32,35):
            close=n==35;early=n==32
            eye=(-.072,-.269,2.587)
            tooth=(.003,-.291,2.459 if early else 2.422)
            brow=(-.142,-.086,2.643)
            cheek=(-.121,-.178,2.476)
            hand=h.at('Hand.R')
            lamp(n,'high overcast','grey',headpoint(h,brow),(-.316,.281,.083),
                 (.031,.009,-.047),.285,.419,.924 if close else .751,silver,73,brow)
            lamp(n,'silver through the crown','grey',headpoint(h,brow),(-.143,.208,-.287),
                 (.027,.037,.061),.164,.267,1.025 if close else 1.177,salt,62,brow)
            lamp(n,'wet ocular streak','eye',headpoint(h,eye),(-.093,.106,.257),
                 (0.,0.,0.),.052,.109,.051 if close else .049,salt,58,eye)
            lamp(n,'malar return','temple',headpoint(h,cheek),(-.244,.229,.291),
                 (.012,.019,.034),.516,.347,.065 if close else .1,ivory,71,cheek)
            lamp(n,'jaw return','temple',headpoint(h,tooth),(.017,-.13,.321),
                 (-.044,.018,.018),.244,.181,.044 if close else .044,mist,66,tooth)
            lamp(n,'beard frost','stubble',headpoint(h,cheek),(-.219,.052,.276),
                 (-.014,-.013,-.016),.121,.396,.895 if close else .331,salt,72,cheek)
            lamp(n,'interdental shade','bite',headpoint(h,tooth),(-.042,-.003,.306),
                 (0.,0.,-.001),.222,.137,.037 if close else .027,silver,68,tooth)
            if close:
                lamp(n,'lingual light','tongue',headpoint(h,tooth),(.059,-.028,.248),
                     (.003,-.021,.014),.251,.154,.112,mist,66,tooth)
            else:
                lamp(n,'light on knuckle','hand',hand,(-.229,.318,.531),
                     (-.028,.062,.011),.333,.544,2.39,ivory,74)
            lamp(n,'key across chalk','arms',h.at('UpperArm.R'),(-.701,.326,.291),
                 (.023,-.005,-.071),.474,.841,.121 if close else 1.25,ivory,67,'UpperArm.R')
        if n in (34,37):
            lamp(n,'sun on the return',None,h.at('Chest'),(-1.209,2.896,2.13),
                  (.08,-.641,-.102),1.214,1.67,8.63 if n==34 else 21.43,ivory,103)
            lamp(n,'broken side light','arms',h.at('Chest'),(1.613,.083,.572),
                  (.311,.063,.11),.749,1.443,5.467 if n==34 else 6.41,cool,83)

def haze(s,col):
    # Local air, not an alpha surface. Each volume is closed geometry and
    # catches the sun as it falls in front of a different stone course.
    import bmesh
    m=bpy.data.materials.new(TAG+'limestone air');m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    fog=nt.nodes.new('ShaderNodeVolumePrincipled');fog.location=(-316,118)
    fog.inputs['Color'].default_value=(.477,.546,.617,1.)
    fog.inputs['Density'].default_value=.369;fog.inputs['Anisotropy'].default_value=.21
    nt.links.new(fog.outputs[0],out.inputs['Volume'])
    me=bpy.data.meshes.new(TAG+'chalk plume')
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1.)
    bm.to_mesh(me);bm.free();me.materials.append(m);me.update()
    rng=Random(1903)
    for n in (34,37):
        a,b,f=CUTS[n]
        for j in range(4):
            ob=bpy.data.objects.new(TAG+'dust drag • %d.%d'%(n,j),me);col.objects.link(ob)
            appearance(ob,a,b)
            origin=V((.373+.339*j,-.321-.179*(j%2),1.294-.111*j if n==34 else .31-.153*j))
            step=V((rng.uniform(-.279,.463),-.413,-.864))
            ob.rotation_euler=(.112*j,.441*j,.92*j)
            keys(ob,'location',[(a,origin),(b,origin+step)])
            size=V((.395,.39,.526))*(.651 if n==34 else 1.197)
            keys(ob,'scale',[(a,.286*size),(f,.81*size),(b,1.011*size)])

def apply(s,ctx):
    if ctx.get('take')!='Lattice' or s.get(STAMP):return {}
    f=s.frame_current;fraction=s.frame_subframe
    audit={'keys':Counter(),'samples':0,'actors':[],'preserved':[],'marks':{}}
    cameras={int(m.camera.name[:2]):m.camera for m in s.timeline_markers if m.camera}
    banks={}
    def bank(data):
        if data not in banks:banks[data]=M.Tracks(data,1601,1894,{v[0] for v in CUTS.values()})
        return banks[data]
    try:
        s.frame_set(1838);bpy.context.view_layer.update()
        col=bpy.data.collections.new('21    /    Trellis • wall and swing')
        s.collection.children.link(col)
        actors=M.find_cast(s,bank,audit)
        if not (0 in actors and 1 in actors and set(CUTS).issubset(cameras)):
            raise ValueError('Trellis requires the native Lattice doubles and nine cuts')
        groups=sections(s,audit)
        portrait(s,groups,audit)
        droplets(s,groups,audit)
        shoulder(s,groups,actors[1],audit)
        moves,marks=passes(s,bank,actors,cameras,audit)
        audit['body_keys']=sum(t.commit() for t in banks.values())
        banks.clear()
        draw(s,col,groups,bank,moves,audit)
        audit['wire_keys']=sum(t.commit() for t in banks.values())
        banks.clear()
        optics(s,cameras,audit)
        corrections(s,groups)
        skyline(s,col,marks,audit)
        breakage(s,col,audit)
        light(s,col,groups,marks,actors,audit)
        haze(s,col)
        audit['keys']=dict(audit['keys'])
        audit['lights']=sum(ob.type=='LIGHT' for ob in col.objects)
        audit['geometry']=sum(ob.type in ('MESH','CURVE') for ob in col.objects)
        s[STAMP]='S29–37 / native exterior'
        print('TRELLIS',audit['tissue'],audit['shoulder'],audit['braids'],audit['districts'],flush=True)
        return audit
    finally:
        s.frame_set(f,subframe=fraction);bpy.context.view_layer.update()

