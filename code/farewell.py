"""FAREWELL  /  pressure, recognition, release • shot 69
Additive edits to a native, reflected sculpt. All distances on the set are
metres; x,h,d denote transverse, inferior and anterior sculpt coordinates
on the original head. No film, image, projection, drivers or Python links.
"""
import bpy
import numpy as np
import math
from mathutils import Vector as V, Matrix as M
from mathutils.kdtree import KDTree
from types import SimpleNamespace
from collections import Counter
import anatomy_hulk as H
from anatomy_hulk import sat,gate,g,ellipse,mix,mul,xyz,_field,_anatomical,_volume,_smooth_curve
from pore import _mouth
from express import read,write
from keyring import scale
import titan
STAMP='Farewell / 1.5'
TAG='Afterimage  •  '
WET='A9 / intermittent perspiration'
RIB='A9 / phalange • transverse stretch'
JOINT='A9 / phalange • articulation'
GRIP_SPACE='A9 / phalange • rest metres'
STEP=.00055555555556

def named(s,w):
    return next((o for o in s.objects if w in o.name),None)

def actor(o,label,out):
    v=H._basis(o.data)
    return SimpleNamespace(o=o,v=v,n=len(v),label=label,now=3435,take='End',audit=out,family='bust')

def shape(p,name,D,cap=.129,beats=None):
    assert np.isfinite(D).all(),(name,p.o.name)
    D=mul(D,np.minimum(1.,cap/np.maximum(.000001,np.linalg.norm(D,axis=1))))
    titan._key(p,'9 '+name,D,beats,cap+.00001)
    return D

def attr(o,name,w):
    a=o.data.attributes.get(name) or o.data.attributes.new(name=name,type='FLOAT',domain='POINT')
    a.data.foreach_set('value',np.ascontiguousarray(w,'f').ravel())

def breath(s):
    # The same motion drives the actual eyelid, its wet rim, and each lash.
    # Amend the existing tracks on the sculpt rather than duplicating poses.
    seen=set();cuts=0
    for o in H._objects(s):
        kb=o.data.shape_keys
        if not kb or kb.as_pointer() in seen or not kb.animation_data or not kb.animation_data.action:continue
        seen.add(kb.as_pointer())
        for fc in kb.animation_data.action.fcurves:
            key=fc.data_path
            if not any(q in key for q in ('Lids |','Lips | seal','Brow | glabella')):continue
            for k in fc.keyframe_points:
                f,w=k.co
                if f<3347 or f>3454:continue
                if 'Lids |' in key:
                    ref=np.interp(f,[3348,3408,3415,3420,3424,3428,3431,3434,3436,3440,3445,3453],
                                    [.22,.35,.39,.29,.24,.22,.48,.94,.93,.59,.51,.46])
                    if 'right' in key:ref+=.042
                elif 'Lips | seal' in key:
                    ref=np.interp(f,[3348,3410,3426,3431,3435,3439,3444,3449,3453],
                                    [.955,.954,.931,.938,.914,.829,.601,.561,.493])
                else:
                    ref=np.interp(f,[3348,3417,3427,3432,3436,3443,3453],
                                    [.58,.65,.59,.728,.82,.968,.913])
                val=.88*min(float(ref),1.)+.12*w
                k.co.y=val;k.handle_left.y=val;k.handle_right.y=val
            fc.update();cuts+=1
    return cuts

def sculpt(p):
    x,h,d=_anatomical(p)
    def E(a,b,c,u,tilt=0.):return ellipse(x,h,a,b,c,u,tilt)
    face=gate(d,31.,141.)
    r=_field(x,h,d,7.47,611)
    v=_field(x,h,d,16.68,477)
    b=_field(x,h,d,3.261,8753)
    # Three-quarter return. The upper rim rotates out of the shadow as
    # the corrugator draws the brows down and into the glabella.
    opening=E(389,143,52,12,.106)+E(582,161,43,12,.111)
    safe=1.-sat(1.81*opening)
    brow=E(407,99,77,37,.206)+1.14*E(586,120,81,42,.138)
    orbit=E(386,142,69,23,.131)+1.08*E(581,162,64,22,.074)
    head=E(454,102,32,46,-.11)+E(539,109,34,36,.17)
    rail=E(399,121,78,13,.149)+1.25*E(576,136,62,15,-.024)
    inner=E(497,112,34,37)
    arch=E(493,67,139,74)
    blend=E(407,92,111,56)+E(591,112,85,58)
    late=E(635,149,43,70,.22)
    soft=E(582,186,63,18,.1)+.71*E(387,165,67,21,.133)
    furrow=np.zeros_like(x);bulb=furrow.copy()
    for anchor,ax,sign in [(462.,.147,1.),(485.,.113,1.),(511.,-.137,-1.),(534.,-.218,-1.)]:
        e=x-anchor-ax*(h-78.)+1.31*r+.88*np.sin(.09*h+anchor)
        w=g(h-79.,46.)
        furrow+=g(e,4.)*w
        bulb+=g(e-6.7*sign,6.91)*w
    eyelid=np.zeros_like(x);fold=eyelid.copy();tail=eyelid.copy()
    for cx,cy,side in ((388.,143.6,-1.),(582.,161.4,1.)):
        dist=x-cx;u=dist*side
        dh=h-cy-dist*.129+.00361*dist*dist+.694*r
        eyelid+=g(dh-15.3,8.2)*g(dist,44.)
        fold+=g(dh-25.,4.23)*g(dist+.13*u,48.)+.81*g(dh-34.,2.47)*g(dist,34.)
        for i,a in enumerate((-.091,.134,.219,.361)):
            tail+=g(u-59.,26.)*gate(u,28.,51.)*g(dh-8.-5.*i-a*(u-49.),1.93)
    # The previously rigid brow clefts are faired in depth without
    # disturbing the lid edges. Tensor neighbours are physical topology.
    P=titan._sample(p,3435)
    X,Y,Z=466.+250.*P[:,0],155.-250.*P[:,2],195.-250.*P[:,1]
    region=np.zeros((414,487),'f');region[:,:393]=1.
    top,low=_mouth(x)
    lip=g(x-471.,137.)*g(h-377.,53.)
    mask=(face*safe*(1.-sat(1.65*lip))).reshape(region.shape)*region
    def fair(a,m,n):return titan._knit_grid(a.reshape(region.shape),mask,m,n).ravel()-a
    fairing=np.clip(fair(Z,6,5),-15.,15.)
    temple=E(619,214,83,66,.341)+.91*E(342,227,94,75,-.21)
    malar=E(598,241,37,57,.27)+.838*E(379,201,54,44,-.414)
    pad=E(594,303,63,77,.41)+E(342,302,65,89,-.67)
    # Curve two independent buccal sheets into the alar wall.
    A=x-_smooth_curve(h,[150,177,188,214,247,289,322,359,380],[478,445,421,399,369,335,316,305,301])
    B=x-_smooth_curve(h,[169,188,216,260,295,326,365,389],[527,546,564,584,605,614,619,620])
    w=gate(h,162,219)*gate(h,363,298)
    valley=w*(g(B+.89*r,10.34)+.73*g(A-.96*r,6.3))
    dull=w*(g(B-1.+.86*v,15.2)+.46*g(A+5.+.94*r,11.75))
    outside=w*(g(B-19.,18.2)+.71*g(A+17.,17.1))
    # Low nasal bulb and ala, with the rim partially turned away.
    peak=E(500,222,36,27)
    bridge=E(503,176,35,57,.07)
    alar=E(546,225,24,26,-.32)+E(445,222,24,28,.21)
    nares=E(536,238,15,7.9,-.167)+E(457,237,18.,7.5,.25)
    sept=E(495,245,24,15)
    shelf=E(487,260,48,11,.043)
    dx=safe*(-.031*(x-505.)*head-.041*(x-499.)*peak-.07*(x-501.)*alar-1.15*peak+1.91*temple)
    dh=safe*(4.68*rail+1.51*head-1.64*eyelid+1.02*fold+2.13*temple-2.01*outside
           +3.37*peak+1.58*sept+2.61*alar+.53*bridge)
    dz=safe*(6.11*brow+2.21*inner+2.77*head+3.73*rail+2.14*late
           +3.82*eyelid-1.34*fold-1.13*tail-1.06*furrow+.89*bulb
           +4.22*temple+4.61*malar+3.87*dull+5.52*valley-2.42*outside
           +7.39*peak+2.62*alar+4.81*sept+4.27*nares+2.32*bridge-2.34*shelf
           +.61*r+.23*b+.95*v)
    dz+=fairing*sat(.613*arch+.78*dull+.88*valley+.625*blend+.41*pad+.43*malar)
    # A softly broken superciliary margin keeps the brow from becoming
    # a flat rectangular streak when his head enters the silver.
    outer_eye=E(636,124,29,23,-.268)
    lid_roll=E(582,103,33,24,-.192)
    lid_end=E(540,141,31,16,-.047)
    eye_fold=E(611,179,32,11,.128)
    dh+=safe*(5.16*outer_eye-2.27*lid_roll+1.07*lid_end)
    dz+=safe*(-3.91*outer_eye+3.46*lid_roll+1.92*lid_end+2.02*eye_fold)
    dz+=safe*(.644*r+.441*b)*sat(1.71*blend+1.3*temple)
    # The left mouth corner must not pull into the smile of the previous
    # instant. Place both banks of the sealed lip on the same tilted keel.
    a=x-473.
    mouth=gate(x,331.,375.)*gate(x,608.,559.)
    centre=g(a,94.5)
    outer=E(356,368,47,35,.09)+1.31*E(572,371,47,33,-.07)
    core=g(a,143.)*g(h-374.,56.)
    upper=mouth*g(h-top+8.,13.8)
    lower=mouth*g(h-low-9.,13.)
    edge=mouth*(g(h-top,4.3)+g(h-low,5.8))
    fulcrum=E(465.,413.,109.,34.)
    groove=E(464.,433.,81.,8.,-.097)
    softjaw=E(453.,454.,139.,69.)
    tip=E(476,378,66,30,.12)
    corners=E(574.,373.,45.,49.)+.73*E(348.,364.,42.,37.)
    stubble=g(a,131.)*g(h-311.,43.)
    mucosa=g(a,128.)*g(h-404.,17.)
    rail2=gate(h,307.,382.)*gate(h,478.,421.)*g(a,149.)
    compressed=gate(h,246.,357.)*gate(h,539.,471.)
    stripe=1.55*np.sin(.64*x+.042*h+.44*r)+.78*np.sin(1.336*x-.067*h)
    dx+=-.111*a*core-.038*a*rail2-.863*tip-3.11*outer+1.646*fulcrum
    dh+=-7.21*core+10.11*outer+1.61*corners+3.49*tip-2.47*fulcrum-2.09*softjaw+1.04*upper-1.541*lower
    dh+=.015*a*core+.47*stripe*lower+1.19*r*core+1.61*v*core
    dh+=2.38*E(498,372,21,33,.143)-.917*E(448,371,21,39,-.139)+2.41*E(549,379,27,26)
    dz+=1.63*lower*g(a+12.,48.)+1.21*E(477,342,61,23,-.068)
    dz+=3.77*lip+4.811*upper+3.781*lower+7.97*fulcrum-1.25*groove+4.96*pad
    dz+=-4.166*corners+4.29*softjaw+.81*stripe*(lower+.72*upper)+1.83*v*stubble+1.25*r*compressed+.46*b*compressed
    jaw=gate(d,-73.,73.)*compressed*g(a,275.)
    delta=mul(_volume(dx,dh,dz),face)+_volume(.051*a*jaw,2.26*jaw,.84*jaw)
    delta=shape(p,'01   Hinge • settle under eyes',delta,.131)
    fall=mul(_volume(-.039*(x-497.)*head-.054*a*core,1.344*head-1.77*eyelid-.87*upper+1.42*outer,
           2.61*head-1.71*furrow+1.73*outside-.861*valley+1.83*pad+2.1*lower),safe*face)
    follow=shape(p,'02   Hold the breath',fall,.031,BEAT)
    pigment=read(p,H.COLOUR);oil=read(p,H.SHEEN);relief=read(p,H.RELIEF)
    # Chromatic mass, not painted highlights. The lit side of the face
    # is the actor's LEFT in the mirror.
    skin=sat(.33*malar+.3*alar+.16*temple+.26*lower)
    pigment=mix(pigment,(.093,.072,.04),skin*face*.447)
    pigment=mix(pigment,(.032,.047,.036),face*sat(.661*lower+.581*upper+.361*stubble))
    pigment=mix(pigment,(.051,.071,.046),face*sat(.318*valley+.191*furrow))
    pigment=mul(pigment,1.+face*(-.132*arch+.067*bulb-.072*furrow-.09*orbit-.116*rail+.097*soft-.113*fold
                  +.035*malar+.014*temple+.061*pad+.031*outside+.184*valley+.029*peak-.233*nares
                  -.117*shelf-.117*stubble+.237*lower+.089*upper+.052*stripe*(upper+lower)-.167*edge-.121*groove
                  +.161*v+.277*r+.18*b))
    pigment*=np.asarray([.934,.953,.969],'f')
    saline=sat(face*(.521*brow+.394*malar+.515*eyelid+.33*peak+.453*lower+.199*softjaw-.223*furrow+.16*r+.11*b))
    oil=oil*.81+saline*.566-.16*stubble+.076*r+.131*pad
    relief=relief+saline*.16+.128*stubble+.141*temple+.088*late+.078*upper+.092*lower
    titan._surface(p,pigment,oil,relief)
    titan._roots(p,sat(face*(stubble*.69+.72*softjaw+.411*pad-.682*lip)))
    attr(p.o,WET,saline)
    return delta,follow

BEAT=[(3348,.29),(3399,.29),(3410,.54),(3419,.36),(3426,.149),(3431,.329),(3435,.815),
      (3438,1.),(3442,.746),(3447,.884),(3453,.65)]

def follow(p,rep,items,delta,drive):
    # Every follicle keeps its original root offset and follows the same
    # local tissue. No hair is placed on the mirror or parented to the lens.
    x,h,d=_anatomical(p)
    ids=np.flatnonzero((d>23.)&(h>2.)&(h<518.))
    tree=KDTree(len(ids))
    for i in ids:tree.insert(p.v[i].tolist(),int(i))
    tree.balance()
    count=0
    for o,label in items:
        if label not in ('beard','brow','tear','lashes'):continue
        q=actor(o,label,rep)
        n={'beard':9,'brow':3,'tear':1,'lashes':1}[label]
        if q.n%n:continue
        roots=q.v.reshape(-1,n,3)[:,:min(n,3)].mean(axis=1)
        shift=np.zeros_like(roots);under=shift.copy()
        for j,root in enumerate(roots):
            _,i,dst=tree.find(root.tolist())
            if dst<.093:
                shift[j]=delta[i]*min(1.,2.-dst/.0465)
                under[j]=drive[i]*min(1.,2.-dst/.0465)
                count+=1
        if label=='brow':shift[:,1]-=.0065
        shape(q,'03   Root adhesion',np.repeat(shift,n,axis=0),.14)
        shape(q,'04   Tension and give',np.repeat(under,n,axis=0),.037,BEAT)
        c=read(q,H.COLOUR)
        if c is not None and label=='brow':
            rng=np.random.default_rng(177+int(q.v[:,0].mean()>0))
            cross=q.v.reshape(-1,6,3,3)
            pieces=len(cross)
            # A few coarse guard hairs, many short broken ones. Reduce
            # cross-section instead of making black pigment transparent.
            scales=rng.uniform(.27,.983,pieces)
            d=(cross-cross.mean(axis=2,keepdims=True))*(scales[:,None,None,None]-1.)
            t=np.linspace(0.,1.,6)[None,:,None]
            def fan(mean,sd):return rng.normal(mean,sd,pieces)[:,None,None]*t
            d[:,:,:,0]+=fan(-.003,.009);d[:,:,:,1]+=fan(-.0023,.007)
            d[:,:,:,2]+=fan(.00427,.009)
            shape(q,'13   Broken brow silhouette',d.reshape(-1,3),.026)
            write(q,H.COLOUR,mul(c,np.repeat(rng.uniform(1.,3.,pieces),18)))
        if c is not None and label=='beard':
            x,h,d=_anatomical(q)
            write(q,H.COLOUR,mul(c,.978+.71*gate(x,572.,650.)+.214*gate(h,360.,446.)))
    rep['root_count']=count

def bristles(p,grp,rep):
    """A small, separate guard coat in the key space of the overlying
    skin. The same animation action is shared by the two ShapeKey IDs.
    Copying the three neighbouring displacements at each follicle lets
    even the cheek closest to the lip follow the exact native motion."""
    rng=np.random.default_rng(3745)
    x,h,d=_anatomical(p)
    top,low=_mouth(x)
    coarse=g(x-477.,134.)*g(h-316.,44.)*gate(h,top-10.,top-27.)
    chin=g(x-462.,139.)*g(h-458.,61.)*gate(h,low+21.,low+38.)
    jaw=gate(abs(x-466.),96.,164.)*gate(h,177.,309.)*gate(h,470.,375.)
    outer=gate(x,601.,651.)*g(h-265.,94.)
    w=sat(.71*coarse+.58*chin+.52*jaw+.59*outer)*gate(d,20.,109.)
    grid=np.arange(p.n)
    ids=np.flatnonzero((w>.023)&(grid%487<391)&(grid//487<412))
    weights=w[ids].astype(float)
    pick=rng.choice(ids,size=5857,replace=True,p=weights/weights.sum())
    P=titan._sample(p,3435)
    def unit(v):
        return mul(v,1./np.maximum(.0000001,np.linalg.norm(v,axis=1)))
    A=P[pick+1]-P[pick];B=P[pick+487]-P[pick]
    normal=unit(np.cross(B,A))
    if np.median(normal[:,1])>0.:normal*=-1.
    ok=normal[:,1]<-.049
    pick=pick[ok];N=len(pick)
    if not N:raise ValueError('Empty epidermal surface')
    normal=normal[ok];along=unit(A[ok]);down=unit(B[ok])
    u=rng.uniform(.019,.941,N)
    v=rng.uniform(.021,.897,N)*(1.-u)
    def surface(q):
        return mul(q[pick],1.-u-v)+mul(q[pick+1],u)+mul(q[pick+487],v)
    tilting=unit(mul(along,rng.normal(.21,.54,N))+mul(down,rng.uniform(.51,1.27,N))+
                 mul(normal,rng.uniform(.49,1.54,N)))
    hedge=outer[pick]
    length=rng.uniform(.0048,.0147,N)*(1.+.49*hedge)
    width=rng.uniform(.00063,.00167,N)
    tangent=unit(np.cross(tilting,along))
    circum=unit(np.cross(tilting,tangent))
    root=surface(p.v)-normal*.00118
    tip=root+mul(tilting,length)
    base=[root+mul(tangent*math.cos(i*math.tau/3)+circum*math.sin(i*math.tau/3),width)
          for i in range(3)]
    points=np.stack([*base,tip],axis=1).reshape(-1,3)
    tri=np.array([(0,1,3),(1,2,3),(2,0,3)],int)
    faces=(tri[None]+np.arange(N)[:,None,None]*4).reshape(-1,3)
    me=bpy.data.meshes.new(TAG+'Cut whiskers')
    me.from_pydata(points.tolist(),[],faces.tolist());me.update()
    ob=bpy.data.objects.new(TAG+'Jaw • short bristles',me)
    grp.objects.link(ob);ob.parent=p.o
    for which,tint,rough in [('Ash',(.024,.028,.019,1.),.524),
                             ('Flax',(.089,.088,.052,1.),.409),
                             ('Silver',(.198,.209,.171,1.),.363)]:
        mat=Skin('Remnant • '+which)
        mat.put(tint,'Base Color');mat.put(rough,'Roughness')
        mat.put(.084,'Sheen Weight')
        me.materials.append(mat.m)
    tone=rng.random(N)+.23*hedge-.137*coarse[pick]
    chips=np.where(tone<.814,0,np.where(tone<.97,1,2))
    me.polygons.foreach_set('material_index',np.repeat(chips,3).astype('i'))
    keys=p.o.data.shape_keys
    basis=ob.shape_key_add(name=keys.reference_key.name,from_mix=False)
    buf=np.empty_like(p.v)
    for original in list(keys.key_blocks)[1:]:
        original.data.foreach_get('co',buf.ravel())
        dst=ob.shape_key_add(name=original.name,from_mix=False)
        dst.relative_key=basis
        vec=points+np.repeat(surface(buf-p.v),4,axis=0)
        dst.data.foreach_set('co',np.ascontiguousarray(vec,'f').ravel())
        dst.slider_min=original.slider_min
        dst.slider_max=original.slider_max
        dst.mute=original.mute
        dst.value=original.value
    if keys.animation_data and keys.animation_data.action:
        animation=me.shape_keys.animation_data_create()
        animation.action=keys.animation_data.action
        if getattr(keys.animation_data,'action_slot',None) is not None:
            animation.action_slot=keys.animation_data.action_slot
    rep['whiskers']=N
    rep['bound_keys']=len(keys.key_blocks)

def brow_material(p):
    m=p.o.active_material
    if not m or not m.use_nodes:return
    tr=m.node_tree
    bs=next((n for n in tr.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    def node(typ,name,x,y):
        n=tr.nodes.new('ShaderNode'+typ);n.label=name;n.location=(x,y);return n
    wet=node('Attribute','Intermittent sweat',-1450,-2724);wet.attribute_name=WET
    uv=node('TexCoord','Dermal grain • rest',-1485,-3265)
    n=node('TexNoise','Broken skin',-1241,-3251)
    n.inputs['Scale'].default_value=83.7;n.inputs['Detail'].default_value=2.71;n.inputs['Roughness'].default_value=.618
    tr.links.new(uv.outputs['Generated'],n.inputs['Vector'])
    bump=node('Bump','Shear across temple',-634,-3122)
    bump.inputs['Strength'].default_value=.626;bump.inputs['Distance'].default_value=.00071
    tr.links.new(n.outputs[0],bump.inputs['Height'])
    sock=bs.inputs['Normal']
    if sock.is_linked:tr.links.new(sock.links[0].from_socket,bump.inputs['Normal'])
    tr.links.new(bump.outputs[0],sock);tr.links.new(bump.outputs[0],bs.inputs['Coat Normal'])
    for i,(k,w) in enumerate([('Roughness',-.12),('Coat Weight',.117),('Specular IOR Level',.119),('Coat Roughness',-.052)]):
        n=node('Math','Meniscus • '+k,-855,-2347-i*193);n.operation='MULTIPLY_ADD'
        tr.links.new(wet.outputs['Fac'],n.inputs[0]);n.inputs[1].default_value=w
        inp=bs.inputs[k]
        if inp.is_linked:tr.links.new(inp.links[0].from_socket,n.inputs[2])
        else:n.inputs[2].default_value=inp.default_value
        n.use_clamp=True;tr.links.new(n.outputs[0],inp)

def position(s,items,rep):
    # Retain the camera residual and the original full animated 3-D parent.
    # The slight roll is local to the reflected head and shoulders.
    hero=named(s,'Reflected giant')
    hero.scale.x*=.92
    hero.scale.z*=.964
    hero.rotation_euler.y+=math.radians(2.86)
    hero.rotation_euler.z+=math.radians(.88)
    hero.location+=hero.parent.matrix_world.to_3x3().inverted_safe()@V((.0042,0.,-.0028))
    for o,label in items:
        if label not in ('pectoral','filament','neck'):continue
        p=actor(o,label,rep)
        x,h,d=_anatomical(p)
        outer=gate(abs(x-463.),155.,421.)
        right=gate(x,354.,83.)
        weight=outer*(1.+.29*g(h-225.,155.))
        shift=weight*(9.+28.*right)
        shape(p,'05   The load leaves the shoulders',_volume(4.*right*weight,shift,-3.*weight),.204)
        shape(p,'06   Expire',_volume(-1.*weight,5.21*weight,-1.11*weight),.035,BEAT)
        pigment=read(p,H.COLOUR);oil=read(p,H.SHEEN)
        if pigment is not None:write(p,H.COLOUR,mul(pigment,.762-.217*right-.091*outer))
        if oil is not None:write(p,H.SHEEN,oil*.782)
    # Follow the approach to the window in the real reflected volume.
    # Keys are in the moving carrier's frame, independently of the lens.
    tracks=[(3348,0.,0.),(3392,0.,0.),(3404,.0078,-.0121),(3411,.0119,-.0164),
            (3418,.0074,-.0093),(3424,.0051,-.0041),(3433,0.,0.),(3453,0.,0.)]
    for frame,right,up in tracks:
        s.frame_set(frame)
        hero.delta_location=hero.parent.matrix_world.to_3x3().inverted_safe()@V((right,0.,up))
        hero.keyframe_insert(data_path='delta_location',frame=frame,group='Approach the mirror')
    s.frame_set(3435);bpy.context.view_layer.update()
    rep['approach']=tracks
    shard=named(s,'Hanging splinter')
    ctr=shard.matrix_world@(sum((V(a) for a in shard.bound_box),V((0.,0.,0.)))/8.)
    shard.matrix_world=(M.Translation(ctr)@M.Rotation(-.0211,4,'Z')@M.Rotation(.0118,4,'X')@
                        M.Translation(-ctr)@shard.matrix_world)
    for a in shard.material_slots:
        m=a.material
        for n in m.node_tree.nodes:
            if 'true ray mirror' in m.name and n.inputs.get('Roughness') and (n.type in ('BSDF_GLOSSY','BSDF_ANISOTROPIC') or 'silver' in n.name):
                n.inputs['Roughness'].default_value=.0018
            if 'Cracked edge' in m.name and n.type=='BSDF_PRINCIPLED':
                n.inputs['Emission Strength'].default_value=.247
    for key in ('Limestone • torn upper face','Spalling • broken silica','parapet erosion and concrete spalls'):
        o=named(s,key)
        if o is None:continue
        p=actor(o,key,rep)
        x,y,z=p.v.T
        u=x/STEP+480.
        notch=gate(u,-217.,-298.)*gate(u,-577.,-412.)*(1.-.269*np.sin(.027*u))+.159*g(u+282.,47.)
        fall=xyz(0.,0.,-.095*notch)
        if p.n==8685:
            # Average the long horizontal datum of the slab while keeping
            # the upper spalled courses sharp. Limestone retains cool veins
            # and sun-bleached sandstone underneath, not moulded ridges.
            grid=p.v.reshape(45,193,3)
            softened=grid.copy()
            for _ in range(12):
                softened[:,1:-1]=.52*softened[:,1:-1]+.24*(softened[:,:-2]+softened[:,2:])
            fade=gate(np.arange(p.n)//193,2.,7.)
            fall+=mul(softened.reshape(-1,3)-p.v,fade*.934)
        shape(p,'07   Fractured parapet',fall,.192)
    slab=named(s,'Limestone • torn upper face')
    slot=slab.material_slots[0]
    plaster=slot.material.copy()
    slot.link='OBJECT';slot.material=plaster
    px,py,pz=H._basis(slab.data).T
    z=201.-pz/STEP;u=480.+px/STEP
    scuff=_field(px,py,pz,.0381,55)
    runoff=gate(z,398.,673.)*gate(u,-81.,128.)
    attr(slab,'A9 / weathering',sat(1.-.836*runoff+.099*scuff))
    tr=plaster.node_tree
    for n in list(tr.nodes):
        if n.type=='VALTORGB':
            ramp=n.color_ramp
            ramp.elements[0].color=(.121,.173,.181,1.)
            ramp.elements[0].position=.321
            ramp.elements[-1].position=.674
            ramp.elements[-1].color=(.889,.689,.413,1.)
        elif n.type=='TEX_NOISE':
            n.inputs['Scale'].default_value=18.2
            n.inputs['Detail'].default_value=5.71
        elif n.type=='BSDF_PRINCIPLED':
            inlet=n.inputs['Base Color']
            v=tr.nodes.new('ShaderNodeAttribute');v.attribute_name='A9 / weathering'
            v.location=(n.location.x-493,n.location.y+224)
            m=tr.nodes.new('ShaderNodeMixRGB');m.blend_type='MULTIPLY'
            m.location=(n.location.x-242,n.location.y+186);m.inputs[0].default_value=1.
            if inlet.is_linked:tr.links.new(inlet.links[0].from_socket,m.inputs[1])
            else:m.inputs[1].default_value=inlet.default_value
            tr.links.new(v.outputs['Fac'],m.inputs[2])
            tr.links.new(m.outputs[0],inlet)
    return hero

def luminaire(col,name,location,target,color,energy,width,height,spread=76.):
    light=bpy.data.lights.new(TAG+name,'AREA')
    light.energy=energy;light.color=color
    light.shape='RECTANGLE';light.size=width;light.size_y=height
    light.spread=math.radians(spread)
    ob=bpy.data.objects.new(TAG+name,light)
    ob.location=location
    ob.rotation_euler=(V(target)-V(location)).to_track_quat('-Z','Y').to_euler()
    col.objects.link(ob)
    return ob

def lamps(s,grp,thumb,index):
    import atrium as A
    powers={'Face • cold side':.281,'Face • soft frontal':1.539,'Face • rim':.63,
            'Exterior spill':.663,'Return • shuttered brow':.33,'Cloud wash':.909}
    for o in s.objects:
        if o.type!='LIGHT':continue
        for name,factor in powers.items():
            if name in o.name:
                scale(o.data,'energy',factor)
    luminaire(grp,'Edge through window',(-.111,-2.082,.107),(.022,-2.154,.034),
              (.829,.879,.802),.0217,.029,.082,72.)
    luminaire(grp,'Rear skylight',(-.05,-2.22,.075),(.017,-2.164,.046),
              (.831,.911,.846),.051,.021,.11,79.)
    luminaire(grp,'Fine jaw edge',(-.034,-2.172,.035),(.020,-2.150,.027),
              (.839,.956,.898),.0174,.0116,.095,77.)
    luminaire(grp,'Tower through silver',(-.102,-2.325,.174),(-.121,-2.608,.031),
              (.839,.906,.979),.462,.326,.343,110.)
    luminaire(grp,'Breadcrumb • opposite arch',(-.156,-2.378,.008),(-.087,-2.669,.011),
              (.756,.861,.938),.326,.204,.274,99.)
    graze=luminaire(grp,'Graze over knuckles',(-.528,-.172,-.077),(-.287,-.133,-.217),
              (.885,.945,.934),.391,.315,.081,95.)
    accent=luminaire(grp,'Trace across the thumb',(-.362,-.081,-.044),(-.268,-.104,-.156),
                (.971,.957,.774),.0849,.146,.053,85.)
    # Separate flags for the glazing and the hand. Blender 4.5 receiver
    # collections are local datablocks, not extra scene instances.
    if hasattr(graze,'light_linking'):
        receiver=bpy.data.collections.new(TAG+'Pressure unit')
        for o in [thumb,index]+[o for o in grp.objects if 'Fine hairs' in o.name]:
            receiver.objects.link(o)
        graze.light_linking.receiver_collection=receiver
        accent.light_linking.receiver_collection=receiver
    for title,tint,glow,density,pos,r in (
            ('Painters dust','a5acac',.534,1.61,(-.071,-2.303,.025),(.226,.158,.157)),
            ('Muzzle haze','a29994',.192,1.98,(.211,-1.864,.089),(.248,.175,.152))):
        A.volume(title,tint,glow=glow,density=density,fall=1.75)
        A.mist(grp,A.ALL,title,pos,r)

class Skin:
    """Procedural construction in rest coordinates. Every pattern is
    attached to the volume, not to a viewpoint, projector or texture."""
    def __init__(self,title):
        self.m=bpy.data.materials.new(TAG+title)
        self.m.use_nodes=True;self.tree=self.m.node_tree
        self.tree.nodes.clear()
        self.bs=self.node('BsdfPrincipled',title,622,460)
        self.out=self.node('OutputMaterial','To Cycles',974,429)
        self.link(self.bs.outputs[0],self.out.inputs['Surface'])
        self.uv=self.node('TexCoord','Rest domain',-2570,310).outputs['Object']
        self.slots=Counter()
    def node(self,kind,name,x,y):
        n=self.tree.nodes.new('ShaderNode'+kind)
        n.name=n.label=name;n.location=(x,y)
        return n
    def link(self,x,to):
        if isinstance(x,bpy.types.NodeSocket):self.tree.links.new(x,to)
        else:to.default_value=x
    def put(self,x,k):
        if self.bs.inputs.get(k):self.link(x,self.bs.inputs[k])
    def auto(self,kind,label,col,dy=212):
        x=-2410+col*212
        n=self.node(kind,label,x,846-self.slots[col])
        self.slots[col]+=dy
        return n
    def scalar(self,op,col,a,b=None,c=None,label=''):
        n=self.auto('Math',label or op.title(),col)
        n.operation=op
        for i,w in enumerate((a,b,c)):
            if w is not None:self.link(w,n.inputs[i])
        return n.outputs[0]
    def noise(self,label,freq,detail,rough):
        n=self.auto('TexNoise',label,1,485)
        self.link(self.uv,n.inputs['Vector'])
        for k,x in [('Scale',freq),('Detail',detail),('Roughness',rough)]:
            n.inputs[k].default_value=x
        return n.outputs[0]
    def attribute(self,name):
        n=self.auto('Attribute',name,2,231)
        n.attribute_name=name
        return n.outputs['Fac']
    def ramp(self,x,values,col,label):
        n=self.auto('ValToRGB',label,col,390)
        self.link(x,n.inputs['Fac'])
        r=n.color_ramp;r.interpolation='EASE'
        for i,(t,c) in enumerate(values):
            ep=r.elements[i] if i<2 else r.elements.new(t)
            ep.position=t;ep.color=(*c,1.)
        return n.outputs[0]
    def bump(self,h,strength,dist,normal=None,col=11):
        n=self.auto('Bump','Relief',col,291)
        self.link(h,n.inputs['Height'])
        n.inputs['Strength'].default_value=strength
        n.inputs['Distance'].default_value=dist
        if normal is not None:self.link(normal,n.inputs['Normal'])
        return n.outputs[0]

def phalange():
    a=Skin('Pressure • cornified skin')
    rest=a.node('Attribute','Undeformed metres',-2570,572)
    rest.attribute_name=GRIP_SPACE;a.uv=rest.outputs['Vector']
    S=a.scalar
    thick=a.noise('Subdermal clouds',21.4,3.2,.69)
    islands=a.noise('Freckled olive',94.5,3.26,.72)
    tears=a.noise('Bunched epidermis',294.,2.87,.62)
    pores=a.noise('Minute cells',772.,2.46,.71)
    stretch=a.attribute(RIB)
    crest=a.attribute(JOINT)
    # On a flexed knuckle wrinkles cluster at the joint. Their phase
    # curves round the shaft rather than following object axes.
    twist=S('MULTIPLY_ADD',3,islands,6.31,S('MULTIPLY',2,thick,9.78))
    angle=S('MULTIPLY_ADD',4,stretch,727.,twist)
    phase=S('MULTIPLY_ADD',5,tears,3.458,angle)
    ridges=S('MULTIPLY_ADD',7,S('SINE',6,phase),.5,.5)
    fold=S('POWER',8,ridges,3.86)
    fine=S('SINE',7,S('MULTIPLY_ADD',6,phase,1.96,twist))
    grooves=S('MULTIPLY_ADD',9,fold,-1.,S('MULTIPLY',8,fine,.173))
    compressed=S('MULTIPLY',10,grooves,S('MULTIPLY_ADD',9,crest,.83,.093))
    # Blotchy flecks are separate from the fold mechanism and are
    # continuous across the full cylinder, including its underside.
    a0=S('MULTIPLY_ADD',3,thick,.251,S('MULTIPLY',2,islands,.38))
    a1=S('MULTIPLY_ADD',4,tears,.27,a0)
    a2=S('MULTIPLY_ADD',5,pores,.101,a1)
    a3=S('MULTIPLY_ADD',6,crest,.043,a2)
    pigment=S('MULTIPLY_ADD',11,compressed,.056,a3)
    alb=a.ramp(pigment,[(.293,(.013,.022,.017)),(.446,(.031,.041,.03)),
                (.51,(.047,.071,.046)),(.576,(.067,.09,.061)),
                (.72,(.099,.121,.074))],12,'Oxide, olive, salt')
    a.put(alb,'Base Color')
    a.put(S('MULTIPLY_ADD',11,islands,-.407,.719),'Roughness')
    a.put(.237,'Specular IOR Level');a.put(1.397,'IOR')
    a.put(S('MULTIPLY_ADD',12,crest,.047,.006),'Coat Weight')
    a.put(.357,'Coat Roughness')
    a.put(.078,'Subsurface Weight')
    a.put((.67,1.,.45),'Subsurface Radius');a.put(.0017,'Subsurface Scale')
    b0=a.bump(islands,.514,.00178,col=8)
    b1=a.bump(tears,.658,.000836,b0,9)
    b2=a.bump(pores,.723,.000427,b1,10)
    b3=a.bump(compressed,.724,.00054,b2,11)
    a.put(b3,'Normal');a.put(b3,'Coat Normal')
    return a.m

def pressure(o,n,rep,material):
    p=actor(o,'thumb' if n==64 else 'index',rep)
    t=np.arange(p.n,dtype='f')//n/(p.n//n-1.)
    w=(np.arange(p.n,dtype='f')%n)*(2.*math.pi/n)
    c=np.cos(w);v=np.sin(w);front=gate(v,.1,-.7)
    x,y,z=p.v.T
    a=_field(x,y,z,.017,136);f=_field(x,y,z,.0063,236)
    # Stroke the digital extensor to one side; contact pinches the
    # lateral fat pad and bunches the two proximal flexion folds.
    u=t+.084*c-.016*c*c+.0183*np.sin(13.*t+1.74*c)+.0053*a
    if n==56:u=t+.104*c+.016*np.sin(17.3*t+.73*c)+.0078*f
    prox=g(u-.437,.092);dist=g(u-.654,.086)
    peaks=prox+.821*dist
    if n==56:
        peaks=g(u-.593,.146)+.29*g(u-.393,.122)
    tube=gate(t,.002,.119)*gate(t,.979,.736)
    coordinates=o.data.attributes.get(GRIP_SPACE) or o.data.attributes.new(name=GRIP_SPACE,type='FLOAT_VECTOR',domain='POINT')
    coordinates.data.foreach_set('vector',np.ascontiguousarray(p.v,'f').ravel())
    attr(o,RIB,u*(1. if n==64 else .616))
    attr(o,JOINT,sat((1.14*peaks+.107*tube)*gate(c,.881,.177)+.133*a+.169*f))
    sash=.5*np.cos(2.8*u+1.8)-.469
    tendon=g(c-sash+.157*a,.143)*gate(t,.12,.233)*gate(t,.512,.334)*front
    trough=g(c-sash+.21+.092*a,.133)*gate(t,.12,.233)*gate(t,.546,.337)*front
    fold=g(u-.431,.016)+.58*g(u-.456,.0084)+.467*g(u-.474,.0071)+.772*g(u-.624,.014)
    knuckle=g(t-.513,.078)+.672*g(t-.69,.091)+.737*g(t-.206,.062)
    lat=(.0043*knuckle-.00272*fold+.00198*a+.00138*f)*tube
    lift=.00735*peaks+.00481*tendon-.00368*trough-.00407*fold
    lift+=.00299*g(t-.313,.123)*np.cos(10.3*c+11.4*t+1.3*a)*front
    lift+=(.00261*a+.00163*f)
    spread=gate(c,.125,.921)*gate(t,.039,.169)*gate(t,.921,.762)
    heel=g(t-.194,.068)*g(c+.389,.316)
    if n==64:
        dx=lat*c+.0209*spread*gate(t,.457,.228)+.00152*heel-.0108*spread*g(t-.467,.082)+.01257*spread*g(t-.425,.078)+.00264*spread*g(t-.724,.129)
        dx-=.00513*gate(t,.619,.787)*gate(c,-.55,.461)
        dy=lift*v*tube+.0029*spread-.00777*heel
        dz=-lat*c-.00341*spread-.00268*heel+.00303*dist*tube+.0031*spread*g(t-.546,.089)-.00521*g(t-.783,.129)*gate(c,.24,.78)
        # Carry the last ring as a single rounded cap. An azimuthal
        # offset must vanish at the pole or it inverts the final loops.
        cap=gate(t,.788,.981)
        dx=dx*(1.-cap)-.00313*cap
        dz=dz*(1.-cap)-.00149*cap
    else:
        dx=lat*c*.772
        dy=lift*v*tube*.641
        dz=-lat*c*.717+.0019*front*peaks
    D=shape(p,'08   Compression and traction',xyz(dx,dy,dz),.0236)
    pulse=shape(p,'09   Tighten then loosen',xyz(.00136*spread,-.001639*peaks*tube*front,-.001217*spread),
            .00385,HOLD)
    o.material_slots[0].link='OBJECT';o.material_slots[0].material=material
    return p.v+D,pulse

HOLD=[(3348,.399),(3357,.56),(3366,.817),(3377,.913),(3385,.69),
      (3394,.393),(3403,.531),(3415,.477),(3435,.41),(3453,.41)]

def vellus(o,n,rest,pulse,grp,rep):
    # Sample the cubic limit of the same closed Catmull-Clark tube. The
    # fine tapered strands follow the control mesh's pressure animation.
    rng=np.random.default_rng(469+int(n))
    N=1059 if n==64 else 428
    t=rng.uniform(.077,.692,N)
    a=rng.uniform(.464,.829,N)
    edge=int(N*.47)
    a[:edge]=rng.normal(.504,.029,edge)
    t[:edge]=rng.uniform(.099,.464,edge)
    def basis(u):
        return np.array([(1-u)**3,4.+3.*u*u*(u-2.),1.+3.*u*(1.+u*(1.-u)),u**3])/6.
    def sample(v,t,a):
        v=v.reshape(-1,n,3)
        row=t*(len(v)-1.);col=a*n
        i=row.astype(int);j=col.astype(int)
        U=basis(row-i);W=basis(col-j)
        return sum(v[i+k-1,(j+l-1)%n]*(U[k]*W[l])[:,None] for k in range(4) for l in range(4))
    base=sample(rest,t,a)
    dis=sample(pulse,t,a)
    def unit(x):return mul(x,1./np.maximum(np.linalg.norm(x,axis=1),1e-7))
    along=unit(sample(rest,t+.003,a)-base)
    lat=unit(sample(rest,t,a+.003)-base)
    norm=unit(np.cross(along,lat))
    central=sample(rest,t,a+.5)
    norm=mul(norm,np.where(np.sum((base-central)*norm,axis=1)>0.,1.,-1.))
    radial=unit(np.cross(norm,along))
    drift=rng.normal(-.127,.619,N)
    bend=unit(along+mul(radial,drift))
    length=rng.uniform(.0018,.0091,N)*(.931-.531*gate(t,.34,.66))
    width=rng.uniform(.000067,.000121,N)
    lift=rng.uniform(.293,.791,N)
    low=base-.00058*norm
    mid=base+mul(bend,length*.36)+mul(norm,length*lift*.594)
    high=base+mul(bend,length*.84)+mul(norm,length*lift*.822)
    ring=[mul(along*math.cos(k*math.tau/3.)+radial*math.sin(k*math.tau/3.),width) for k in range(3)]
    verts=np.stack([low+q for q in ring]+[mid+q*.727 for q in ring]+[high],axis=1).reshape(-1,3)
    faces=[]
    for k in range(3):
        l=(k+1)%3
        faces.extend((np.arange(N)[:,None]*7+np.array([k,l,l+3,k+3])).tolist())
        faces.extend((np.arange(N)[:,None]*7+np.array([k+3,l+3,6])).tolist())
    me=bpy.data.meshes.new(TAG+'Curled follicles')
    me.from_pydata(verts.tolist(),[],faces);me.update()
    obj=bpy.data.objects.new(TAG+'Fine hairs • '+('thumb' if n==64 else 'index'),me)
    grp.objects.link(obj);obj.parent=o
    hair=Skin('Translucent vellus')
    hair.put((.127,.142,.086,1.),'Base Color');hair.put(.4,'Roughness')
    hair.put(.17,'Sheen Weight');hair.put(.28,'Metallic')
    me.materials.append(hair.m)
    shape(actor(obj,'fuzz',rep),'10   Follow the parted skin',np.repeat(dis,7,axis=0),.005,HOLD)
    return N

def grip(s,rep,grp):
    palm=phalange()
    thumb=named(s,'Thumb • layered pressure pad')
    index=named(s,'Flexed index • second knuckle')
    count=0
    for o,n in ((thumb,64),(index,56)):
        rest,tension=pressure(o,n,rep,palm)
        count+=vellus(o,n,rest,tension,grp,rep)
    rep['vellus']=count
    tube=named(s,'Dermal folds and raised vessels')
    if tube:tube.hide_render=True;tube.hide_viewport=True
    return thumb,index

def webbing(s,rep):
    # Fit each finger and its three courses of trim with one continuous
    # field. The source hand's four identical blunt ends made a flat rake.
    grip=named(s,'CTRL   |   Clenched glove')
    grip.rotation_euler.y+=.079
    grip.location+=V((-.0016,0.,-.0034))
    lower=named(s,'CTRL   |   Lower glove')
    lower.rotation_euler.y+=-.024
    lower.location+=V((.0027,0.,.0021))
    a=Skin('Weathered garnet • short staple')
    flecks=a.noise('Areas of wear',85.,4.41,.66)
    knit=a.noise('Stretched braid',497.,2.8,.59)
    nap=a.noise('Silk flecks',1197.,2.4,.581)
    S=a.scalar
    tone=S('MULTIPLY_ADD',4,knit,.292,S('MULTIPLY',3,flecks,.544))
    tone=S('MULTIPLY_ADD',5,nap,.164,tone)
    alb=a.ramp(tone,[(.319,(.042,.0026,.003)),(.47,(.155,.0072,.0081)),
                     (.598,(.263,.0125,.0091)),(.732,(.383,.027,.017))],8,'Crimson thread')
    a.put(alb,'Base Color')
    a.put(S('MULTIPLY_ADD',6,knit,-.255,.729),'Roughness')
    a.put(.128,'Specular IOR Level');a.put(.026,'Sheen Weight')
    a.put(a.bump(nap,.537,.000239,a.bump(knit,.723,.000392,col=6),8),'Normal')
    piping=Skin('Black spun welt')
    piping.put((.008,.012,.016,1.),'Base Color')
    piping.put(.551,'Roughness');piping.put(.198,'Specular IOR Level')
    piping.put(.08,'Metallic')
    for part in ('Clenched glove • curved fingers','Glove • joint trim','Cuff • compressed against chin','Cuff • black molded'):
        o=named(s,part);p=actor(o,'grip',rep)
        x,y,z=p.v.T
        if 'curved' in part or 'compressed' in part:
            o.material_slots[0].link='OBJECT';o.material_slots[0].material=a.m
        else:
            o.material_slots[0].link='OBJECT';o.material_slots[0].material=piping.m
        u=x/STEP+480.;h=201.-z/STEP
        noise=_field(x,y,z,.028,454)
        if 'Cuff' in part:
            corner=gate(h,409.,318.)
            D=xyz(.0021*noise+.00269*corner-.0049*g(u-675.,20.)*g(h-331.,39.),
                -.00173*noise+.0026*corner,.00141*noise+.00331*corner*np.sin(.034*u-1.316)+.00573*corner*gate(u,575.,678.)+.00699*corner*g(u-546.,69.)-.00631*corner*g(u-615.,56.))
        else:
            tips=gate(u,68.,162.)
            edge=gate(u,27.,-49.)
            cover=gate(y,-.083,-.048)*gate(u,94.,37.)
            D=xyz(.00131*noise-.00431*cover-.007*edge+.0047*tips,
                  .00167*noise+.0124*cover-.00271*tips,
                  .001411*noise-.00774*cover-.0088*edge-.00317*tips+.00413*g(u-78.,34.))
        # The four digit ends close successively round the load. The seam
        # rings lie at samples 2, 4 and 5 of each finger's seven spans.
        if ('curved' in part and p.n==4952) or ('trim' in part.lower() and p.n==1656):
            num=24 if p.n==4952 else 138
            span=36 if num==24 else 3
            u=np.linspace(0.,1.,36) if span==36 else np.array([2.,4.,5.])/7.
            bends=gate(u,.47,.89);ends=gate(u,.79,1.)
            root=g(u-.278,.112);mid=g(u-.582,.095)
            base=p.v[-4*span*num:].reshape(4,span,num,3)
            sheath=base-base.mean(axis=2,keepdims=True)
            J=D[-4*span*num:].reshape(base.shape)
            for i in range(4):
                J[i]+=mul(sheath[i],(.075*root+.11*mid+.079*ends-.021*bends)[:,None])
                C=xyz((-.0059+.0011*i)*bends+(.0019*i-.00475)*root-.00342*ends,
                      (.00259-.00052*i)*bends-.00136*mid-.00105*root+.0021*ends,
                      (-.00163+.00157*i)*root+(.00106*i-.0013)*mid
                       +.0036*ends-.00159*bends+(.00103 if i==2 else -.00039))
                J[i]+=C[:,None,:]
        if 'trim' in part.lower() and p.n==12*23*6:
            rings=p.v.reshape(12,23,6,3)
            D+=(.419*(rings-rings.mean(axis=2,keepdims=True))).reshape(-1,3)
        if 'black molded' in part.lower():
            rings=p.v.reshape(-1,7,3)
            D+=(.337*(rings-rings.mean(axis=1,keepdims=True))).reshape(-1,3)
        shape(p,'11   Hand set and seams',D,.024)
    for name in ('Far diffuser','Near diffuser','Mask • measured quad shell'):
        o=named(s,name);slot=o.material_slots[0]
        mat=slot.material.copy();slot.link='OBJECT';slot.material=mat
        tr=mat.node_tree
        far=name.startswith('Far')
        for bs in list(tr.nodes):
            if bs.type!='BSDF_PRINCIPLED':continue
            if 'diffuser' in name:
                gains=(.82,1.62,1.63) if far else (.444,.663,.738)
                if far:
                    for link in list(bs.inputs['Emission Color'].links):tr.links.remove(link)
                bs.inputs['Emission Color'].default_value=(.271,.521,.691,1.)
                bs.inputs['Emission Strength'].default_value=.334 if far else .035
                bs.inputs['Specular IOR Level'].default_value=.216
            else:
                gains=(.947,1.089,.636)
                bs.inputs['Specular IOR Level'].default_value=.129
            sock=bs.inputs.get('Base Color')
            if sock is not None:
                if sock.is_linked:
                    n=tr.nodes.new('ShaderNodeMixRGB');n.blend_type='MULTIPLY'
                    n.location=(bs.location.x-246,bs.location.y+364)
                    n.label='Tint through glass' if 'diffuser' in name else 'Scarlet thread'
                    n.inputs[0].default_value=1.;n.inputs[2].default_value=(*gains,1.)
                    tr.links.new(sock.links[0].from_socket,n.inputs[1]);tr.links.new(n.outputs[0],sock)
                else:sock.default_value=tuple(sock.default_value[j]*gains[j] for j in range(3))+(1.,)

def architecture(s,rep):
    # The iron structure behind the reflected actor is distant, oxidised
    # metal, not another luminous crack on the silver.
    far=named(s,'Opposite building • fluted')
    for slot in far.material_slots:
        if 'Rib' not in slot.material.name:continue
        m=Skin('Oxidised beam')
        m.put((.048,.062,.078,1.),'Base Color')
        m.put(.731,'Roughness');m.put(.12,'Metallic')
        m.put(.154,'Specular IOR Level')
        slot.link='OBJECT';slot.material=m.m
    masonry=named(s,'Pier • masonry')
    x,y,z=H._basis(masonry.data).T
    p=actor(masonry,'masonry',rep)
    shade='A9 / shadow of collapsed jamb'
    dark=.085+.915*gate(x,-.391,-.255)
    if p.n==456:
        # Thirty-six traditional 8-point blocks followed by the mortar
        # wall, the jamb, and its cross-joints. Stagger the broken-out
        # blocks as the camera travels between the glove and reflection.
        D=np.zeros_like(p.v)
        for i in range(36):
            ix=slice(i*8,i*8+8)
            low=p.v[ix].min(axis=0);high=p.v[ix].max(axis=0)
            start=low[0]/STEP+480.
            end=high[0]/STEP+480.
            mid=201.-(low[2]+high[2])/(2*STEP)
            if mid>456. or mid < -25.:continue
            if end<-215.:continue
            # A missing span of an old lintel, broken on three courses.
            lip=(-79. if mid>326. else -20. if mid>189. else 43.)
            if end<lip+18.:
                D[ix,0]=min(-.001,(-258.-end)*STEP)
            elif start<lip:
                edge=gate(p.v[ix,0],low[0],high[0])
                D[ix,0]=(lip-start)*(1.-edge)*STEP
                D[ix,2]=.007*np.sin(37.*mid+p.v[ix,2]*18.8)*(1.-edge)
        D[288:296,1]=.138
        dark[288:296]=.029
        shape(p,'12   Wind through the jamb',D,.235)
    attr(masonry,shade,dark)
    for slot in masonry.material_slots:
        material=slot.material.copy();slot.link='OBJECT';slot.material=material
        tr=material.node_tree
        for n in list(tr.nodes):
            if n.type!='BSDF_PRINCIPLED':continue
            inlet=n.inputs['Base Color']
            att=tr.nodes.new('ShaderNodeAttribute');att.attribute_name=shade
            att.location=(n.location.x-529,n.location.y+237)
            mix=tr.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
            mix.inputs[0].default_value=1.
            mix.location=(n.location.x-276,n.location.y+217)
            if inlet.is_linked:tr.links.new(inlet.links[0].from_socket,mix.inputs[1])
            else:mix.inputs[1].default_value=inlet.default_value
            tr.links.new(att.outputs['Fac'],mix.inputs[2])
            tr.links.new(mix.outputs[0],inlet)
    # Tiny strands of the torn vest should catch light only on broken edges.
    thread=named(s,'Silk   |   Frayed')
    if thread is not None and thread.material_slots:
        m=Skin('Tattered seam')
        m.put((.032,.041,.049,1.),'Base Color')
        m.put(.66,'Roughness')
        for slot in thread.material_slots:
            slot.link='OBJECT';slot.material=m.m

def substrate(s,grp,rep):
    # The chips at the leading edge are actual stone with varying depth;
    # the broken rod passes through them, and stays visible in patches.
    import atrium as A
    from random import Random
    rng=Random(6931)
    U=rng.uniform
    for name,light,dark,rough in [('Basalt','4c5152','282d2d',.797),
            ('Carbon dust','303237','1c1c1b',.776),('Spalling','7e8382','474d4f',.81),
            ('Pale chips','ada698','4c4a46',.839),('Oxide skin','3b3431','292829',.667)]:
        A.mat('69 · '+name,light,rough,.07,dark,(171.,119.,176.))
    b=A.Batch(grp,'69 • broken stone on oxide')
    def flake(x,h,y,r,t,tag):
        # A lumpy aggregate with a shallow, oblique chisel break.
        phi=U(0,math.tau);n=rng.randint(4,7)
        ring=[];rim=[]
        for j in range(n):
            theta=phi+math.tau*j/n+U(-.103,.142)
            a=math.cos(theta)*r*U(.76,1.26)
            c=math.sin(theta)*r*U(.61,1.1)
            ring.append(V((x+a-480.,y+.39*t,201.-h+c))*STEP)
            rim.append(V((x+.68*a-480.,y-U(.42,1.21)*t,201.-h+.713*c))*STEP)
        k=b.push(ring+rim)
        b.poly([k+i for i in reversed(range(n))],tag)
        for j in range(n):
            a=k+j;c=k+(j+1)%n
            b.poly((a,c,n+c,n+a),tag)
        for j in range(1,n-1):
            b.poly((k+n,k+n+j,k+n+j+1),tag)
    for i in range(492):
        t=rng.betavariate(1.04,1.19)
        a=319.+707.*t
        h=224.+247.7*t+7.6*math.sin(9.2*t)
        y=589.+26.*t+12.*math.sin(6.9*t)
        q=U(-18.,14.)
        r=U(4.8,14.) if i<97 else U(.87,6.1)
        tag=rng.choice(['Basalt','Basalt','Carbon dust','Carbon dust','Spalling','Oxide skin'])
        if q<-9. and i%6==2:tag='Pale chips'
        flake(a,h+q,y-U(6.,19.),r,U(.67,1.37)*r,'69 · '+tag)
    rock=b.finish()
    rock.parent=named(s,'Buckled rebar • charcoal')
    rep['aggregate']=len(rock.data.polygons)
    lintel=A.Batch(grp,'69 • exposed return beam',bevel=.00053)
    for x,h,y,W,D,thickness,tag in [(-59.,152.,956.,371.,35.,38.,'Basalt'),
                            (-61.,151.,932.,373.,14.,21.,'Spalling'),
                            (-61.,141.,931.,373.,9.,3.8,'Pale chips'),
                            (-59.,171.,954.,371.,24.,5.7,'Carbon dust')]:
        lintel.box(V((x-480.,y,201.-h))*STEP,V((W,D,thickness))*STEP,
                   '69 · '+tag,(0.,-.515,0.))
    lintel.finish()
    slab=named(s,'Limestone • torn upper face')
    for mod in slab.modifiers:
        if mod.type=='SOLIDIFY':mod.thickness=.0168
    pier=named(s,'cracked west jamb and spalls')
    if pier is not None:
        p=actor(pier,'jamb',rep)
        X,Y,Z=p.v.T
        x=X/STEP+480.;h=201.-Z/STEP
        fade=gate(x,132.,-47.)
        shift=fade*(13.+76.*gate(h,244.,112.)+6.43*np.sin(.024*h)+3.99*np.sin(.132*h))
        shape(p,'14   Ragged west wall',xyz(shift*STEP,.0031*fade*np.sin(h*.091),-.0024*fade*np.cos(.123*x)),.077)
    grit=named(s,'concentric fracture and branched silver')
    if not grit:return
    X,Y,Z=H._basis(grit.data).T
    x=X/STEP+480.;h=201.-Z/STEP
    # Raise a few grazing rays under the struck pane. At the top the
    # frontal crack is dull; at the torn margins the exposed silver shines.
    gleam=(.776+3.76*gate(x,424.,281.)*gate(h,51.,141.)+1.29*g(x-449.,42.)*g(h-127.,61.))
    key='A9 / silvering'
    attr(grit,key,gleam)
    for slot in grit.material_slots:
        tr=slot.material.node_tree
        for n in list(tr.nodes):
            if n.type!='BSDF_PRINCIPLED':continue
            f=n.inputs.get('Emission Strength')
            if not f or f.is_linked or f.default_value<=0:continue
            field=tr.nodes.new('ShaderNodeAttribute');field.attribute_name=key
            field.location=(n.location.x-511,n.location.y-1137)
            mult=tr.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY'
            mult.location=(n.location.x-254,n.location.y-1172)
            mult.inputs[0].default_value=f.default_value
            tr.links.new(field.outputs['Fac'],mult.inputs[1]);tr.links.new(mult.outputs[0],f)

def rack(s):
    # Follow the virtual image behind the glazing rather than the glass.
    # All existing focal marks before the hand releases are preserved.
    cam=s.camera.data
    depth=((3397,1.319),(3401,1.391),(3406,1.788),(3410,2.203),(3416,2.677),
           (3419,3.104),(3423,3.953),(3428,4.442),(3436,4.551),(3453,4.573))
    aperture=((3397,30.8),(3401,38.),(3405,67.),(3410,128.),(3417,80.5),
              (3426,70.7),(3435,63.9),(3453,60.8))
    from keyring import curves
    for field,beats in [('focus_distance',depth),('aperture_fstop',aperture)]:
        path='dof.'+field
        for fc in curves(cam,path):
            for k in reversed(list(fc.keyframe_points)):
                if 3397<=k.co.x<=3453:fc.keyframe_points.remove(k,fast=True)
            fc.update()
        for f,w in beats:
            setattr(cam.dof,field,w)
            cam.dof.keyframe_insert(data_path=field,frame=f,group='Afterimage • reflected image')
    return dict(focus=depth,iris=aperture)

def fade(s):
    # A closing shutter over the rendered scene only; no image, footage
    # or second plate input. Stops are keyframed in linear working space.
    s.use_nodes=True
    s.render.use_compositing=True
    tr=s.node_tree
    target=next(n for n in tr.nodes if n.type=='COMPOSITE' and getattr(n,'is_active_output',True))
    inlet=target.inputs[0].links[0].from_socket
    n=tr.nodes.new('CompositorNodeExposure')
    n.name=n.label='Farewell • fade to black'
    n.location=target.location.copy()
    target.location.x+=267
    tr.links.new(inlet,n.inputs[0]);tr.links.new(n.outputs[0],target.inputs[0])
    marks=[(3348,0.),(3437,0.),(3439,0.),(3440,-.089),(3441,-.277),
        (3442,-.482),(3443,-.722),(3444,-.978),(3445,-1.27),(3446,-1.576),
        (3447,-1.91),(3448,-2.267),(3449,-2.716),(3450,-3.297),(3451,-3.951),
        (3452,-4.875),(3453,-6.858),(3454,-14.)]
    marks=[(f,w*.746 if f<3454 else w) for f,w in marks]
    for f,w in marks:
        n.inputs[1].default_value=w
        n.inputs[1].keyframe_insert(data_path='default_value',frame=f,group='Farewell • exposure')
    return marks

def apply(scene,ctx):
    if ctx.get('take','End')!='End':return {'skipped':'Only the mirror take'}
    if scene.get(STAMP):return {'skipped':'Already installed'}
    s=scene
    rep=dict(version=STAMP,keys=Counter(),keyframes=0,fixed=[],errors=[])
    rep['curves']=breath(s)
    s.frame_set(3435);bpy.context.view_layer.update()
    items=[]
    for o in H._objects(s):
        who=titan._identity(o)
        if who and who[0]=='bust':items.append((o,who[1]))
    o=next(obj for obj,label in items if label=='portrait')
    p=actor(o,'portrait',rep)
    assert p.n==201618,'Not the calibrated reflection bust'
    delta,drive=sculpt(p)
    follow(p,rep,items,delta,drive)
    brow_material(p)
    position(s,items,rep)
    col=bpy.data.collections.new(TAG+'69 • last look')
    s.collection.children.link(col)
    bristles(p,col,rep)
    thumb,index=grip(s,rep,col)
    webbing(s,rep)
    lamps(s,col,thumb,index)
    architecture(s,rep)
    substrate(s,col,rep)
    rep['rack']=rack(s)
    rep['fade']=fade(s)
    rep['keys']=dict(rep['keys'])
    s[STAMP]='Reflected bust, native aperture, surface anatomy and motion'
    s.frame_set(int(ctx.get('start',3348)))
    bpy.context.view_layer.update()
    print('FAREWELL',p.n,'vertices',sum(rep['keys'].values()),'keys',
          rep['curves'],'tracks',rep['root_count'],'hair roots',flush=True)
    return rep

