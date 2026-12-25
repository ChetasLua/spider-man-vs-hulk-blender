"""WINDOW / Daybreak. Additional acting, sculpt and set work for shot 01.
Blender 4.5.9; call after the H2 and R2 bind-space passes and movement.
No handlers. The passage, costume and lighting remain editable in the file.
Distance units are metres except cm performance corrections below.
"""
from math import sin,cos,pi,radians
from random import Random
import numpy as np
import bpy
from mathutils import Vector,Quaternion
from movement import X,Y,Z,V,R,unit,ease,beat,suf,Tracks,find_cast,align
import anatomy_hulk as H

TAG='S01 / Daybreak 1.2'


def cue(f,rows):
    # Nonuniform Hermite. Preserve a corner at a reversal but carry velocity
    # through the intervening keys, particularly in the first arm sweep.
    if f<=rows[0][0]:return rows[0][1:]
    if f>=rows[-1][0]:return rows[-1][1:]
    i=next(i for i,v in enumerate(rows) if v[0]>f)-1
    a,b=rows[i:i+2]
    h=b[0]-a[0]
    t=(f-a[0])/h
    def slope(i,j):
        if i==0 or i+1==len(rows):return 0.
        p,q,r=rows[i-1:i+2]
        u=(q[j]-p[j])/(q[0]-p[0])
        v=(r[j]-q[j])/(r[0]-q[0])
        return 2.*u*v/(u+v) if u*v>0 else 0.
    return tuple(a[j]+(b[j]-a[j])*t*t*(3.-2.*t)
             +h*t*(1.-t)*((1.-t)*slope(i,j)-t*slope(i+1,j))
             for j in range(1,len(a)))


# Offsets to the existing moving hand marks, not arm poses. X Y Z / cm,
# followed by a lateral & vertical bias at the elbow. A positive Y is upstage.
R_MARKS=[
    (1, 1,-2,3, -1,0),(6, 2,-3,1, -1,1),
    (12, 0,-3,2, 2,2),(18, 0,-4,4, 1,3),
    (24,-1,-4,10, 1,4),(30,-2,-4,10, 1,4),
    (36, 1,-4,10, 0,3),(44, 7,-3,6, 2,2),
    (52, 8,-4,3, 3,2),(59, 6,-3,2, 3,0),
    (66, 4,-3,2, 1,0),(74, 1,-1,1, 0,1),
    (82, 0,0,1, 0,1),(88, 0,0,0, 0,0),
    (94, 1,0,1, -1,-1),(101, 1,1,1,-2,0),
    (107, 0,1,2, -1,0),(112,1,2,1, 0,0),
    (119, 1,0,-1, 0,1),(126, 3,0,0, 1,0),
    (131, 4,0,0, 1,0)]
L_MARKS=[
    (1,-3,1,8, -1,0),(7,-10,4,9, -2,-1),
    (12,-14,4,1, -4,-3),(17,-9,4,-2, -2,-2),
    (22,-6,4,-3, 0,0),(26,-4,4,1, 1,0),
    (31,-1,0,3, 1,1),(37, 0,-2,4, 1,1),
    (44,-1,-3,4, 0,1),(54, 2,-4,2, 0,1),
    (64, 1,-3,2, 1,1),(74, 1,-6,4, 1,2),
    (82, 1,-7,5, 1,2),(89,1,-5,4,1,1),
    (94, 1,-4,3, 1,0),(99, 1,-4,1, 2,1),
    (105,-1,-4,1, 0,1),(111, 0,-4,-2, 1,2),
    (117, 2,-6,-1, 2,2),(122, 3,-6,0, 2,2),
    (127, 2,-5,0, 0,1),(131, 1,-4,-2, 0,0)]
# Shoulder girdle slides independently from the humerus. The head chases
# the eyes, then the thorax turns after it. Rock back on the second step.
#             Chest yaw,pitch,bank | R lift,L lift | chin yaw,pitch,roll
TURN=[
    (1,     1,  2,  1,    2, 1,   3, 4, 1),
    (6,     2,  1,  1,    3, 0,   2, 3, 0),
    (13,    3,  0,  2,    5,-1,   0, 2, 0),
    (20,    1, -2,  2,    6, 0,  -6, 0,-2),
    (28,   -3, -2,  1,    6, 2,  -7, 0,-2),
    (37,   -1, -1,  1,    6, 2,  -3, 1, 0),
    (44,    1,  0,  0,    6, 1,   1, 1, 1),
    (51,    1,  1, -1,    5, 3,  -6, 0,-2),
    (57,   -1,  1, -2,    3, 4,  -8,-1,-3),
    (64,   -1, -1, -3,    2, 5,  -2,-1,-3),
    (72,    1, -2, -3,    2, 5,   5, 0,-2),
    (82,    2, -2, -3,    2, 5,   8, 2,-1),
    (88,    2, -2, -2,    2, 6,   8, 1, 1),
    (94,    1, -2, -2,    1, 7,   7, 0, 0),
    (100,  -2, -4, -1,    0, 8,   6, 0,-2),
    (107,  -4, -6, -1,   -2, 8,   4,-1,-1),
    (114,  -5, -6, -1,   -3, 8,   2, 0, 1),
    (119,  -5, -5,  0,   -3, 8,   1, 1, 1),
    (124,  -4, -4,  0,   -2, 8,   1, 3, 3),
    (128,  -3, -2,  0,    0, 7,   2, 4, 3),
    (131,  -1, -1,  0,    1, 6,   0, 5, 2)]


def giant(p,f):
    a,b,c,v,w,yaw,nod,bank=cue(f,TURN)
    before={k:p.rot(k) for k in ('Spine','Chest','Neck','Head')}
    marks={}
    for s in (-1,1):
        t=suf(s)
        marks[s]=(p.at('Hand'+t),p.at('Forearm'+t),p.rot('Hand'+t))
    lean=beat(f,92,108,120,131)
    p.rotate('Spine',before['Spine'] @ R(a*.26,-3.6*lean,c*.21))
    p.rotate('Chest',before['Chest'] @ R(a,b,c))
    p.rotate('Neck',before['Neck'] @ R(yaw*.57,nod*.39+5.6*lean,bank*.47))
    p.rotate('Head',before['Head'] @ R(yaw,nod,bank))
    for sd in (-1,1):
        t=suf(sd)
        hand,elbow,q=marks[sd]
        dx,dy,dz,ox,oz=cue(f,R_MARKS if sd<0 else L_MARKS)
        lift=v if sd<0 else w
        clav='Clavicle'+t
        sweep=2.2+1.3*beat(f,34,45,68,84)
        p.rotate(clav,p.rot(clav) @ R(-sd*sweep,0,-sd*lift))
        upper='UpperArm'+t; lower='Forearm'+t
        # Parallel transport of the original bend plane about the new
        # shoulder-to-wrist axis. Don't flip an elbow as it straightens.
        wrist='Hand'+t
        start=p.at(upper)
        goal=hand+.01*V(dx,dy,dz)
        old_axis=unit(p.at(wrist)-start)
        direction=unit(goal-start)
        arm=p.at(lower)-start
        pole=arm-old_axis*arm.dot(old_axis)
        transported=align(old_axis,direction) @ unit(pole)
        bias=elbow-p.at(lower)+.01*V(ox,0,oz)
        pole=start+transported*.29+bias*.64
        p.ik(sd,False,goal,pole)
        correction=align(hand-elbow,p.at(wrist)-p.at(lower))
        p.rotate(wrist,q.slerp(correction @ q,.54))
        # Uncurl irregularly on the sweep, then brace, hooking the two
        # ulnar digits first. The opening silhouette has an extended thumb.
        if sd<0:
            out=1.-ease(f,13,23)
            if out:
                p.fingers(sd,(.145,.192,.245,.276,.105),7.6,.83*out)
                p.rotate(wrist,Quaternion(Y,radians(-8.*out)) @ p.rot(wrist))
            p.fingers(sd,(.29,.36,.46,.52,.36),4.7,beat(f,13,19,28,38)*.72)
            p.fingers(sd,(.82,.91,.95,.95,.81),2.1,beat(f,33,43,66,79)*.82)
            p.fingers(sd,(.48,.63,.72,.77,.53),3.6,beat(f,67,75,89,98)*.84)
            release=beat(f,92,102,107,116)
            p.fingers(sd,(.084,.129,.215,.292,.153),8.6,release)
            # Turn palm up as he reaches for the smaller figure.
            d=p.end(wrist)-p.at(wrist)
            p.rotate(wrist,Quaternion(unit(d),radians(26.*release)) @ p.rot(wrist))
        else:
            p.fingers(sd,(.47,.59,.73,.82,.43),4.4,beat(f,0,6,12,19)*.85)
            p.fingers(sd,(.72,.89,.92,.94,.76),1.6,beat(f,35,42,60,74)*.85)
            p.fingers(sd,(.289,.414,.512,.596,.36),4.8,beat(f,61,73,92,102)*.92)
            p.fingers(sd,(.58,.72,.83,.88,.63),2.6,beat(f,99,108,111,117)*.76)
            p.fingers(sd,(.84,.94,.97,.95,.82),1.8,ease(f,108,118))
    return p.at('Pelvis'),p.rot('Pelvis')


def small(p,f):
    # Lift the chin against the taller opponent. The near elbow recoils
    # first; keep both boots on the original rig's planted/stepping marks.
    brace=beat(f,1,11,18,31)
    look=beat(f,47,72,118,137)
    flinch=ease(f,107,131)
    thorax=p.rot('Chest')
    neck=p.rot('Neck')
    face=p.rot('Head')
    saved={s:(p.at('Hand'+suf(s)),p.at('Forearm'+suf(s))) for s in (-1,1)}
    p.rotate('Chest',thorax @ R(1.8+1.5*brace,1.42+1.3*look,-.39-1.3*flinch))
    p.rotate('Neck',neck @ R(.91,-2.6-1.5*flinch,-.8))
    p.rotate('Head',face @ R(2.4+2.5*look,-1.9-.8*look,1.6*brace-2.4*flinch))
    for sd in (-1,1):
        t=suf(sd)
        wrist,elbow=saved[sd]
        end=wrist+V(.012+.009*look,.005,.013)
        if sd<0:
            end+=V(-.025*brace,-.032*brace,.026*brace+.009*look)
            a=unit(wrist-p.at('UpperArm'+t))
            root=p.at('UpperArm'+t)
            up=elbow-root
            p.ik(sd,False,end,root+unit(up-a*up.dot(a))*.33+V(-.017,-.018,.009),.76)
            p.fingers(sd,(.102,.147,.226,.316,.233),7.,.51*look)
        else:
            p.fingers(sd,(.103,.19,.227,.339,.354),8.,.68*brace)


def action(scene,ctx,rec):
    start=max(1,int(ctx['start']));end=min(131,int(ctx['end']))
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,start,end,{1})
        return banks[o]
    cast=find_cast(scene,bank,rec)
    hips={}
    rec['effort']={-1:[],1:[]}
    for f in range(start,end+1):
        for role,r in cast.items():
            p=r.pose(f)
            if role:
                hips[f]=giant(p,f)
                for sd in (-1,1):
                    a=suf(sd);e=p.at('Forearm'+a)
                    flex=unit(p.at('UpperArm'+a)-e).dot(unit(p.at('Hand'+a)-e))
                    # Ease into the apex as the forearm folds over the biceps.
                    rec['effort'][sd].append((f,.14+.86*ease(flex,-.92,.07)))
            else:
                small(p,f)
            p.write()
    rec['channels_written']=sum(a.commit() for a in banks.values())
    return hips


def corrective(o,base,delta,name,curve=None,cap=.026):
    # Add relative keys so the live facial rig and respiration stay editable.
    mesh=o.data
    old=o.active_shape_key_index
    if not mesh.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    keys=mesh.shape_keys
    if not keys.use_relative or keys.library:return
    dist=np.linalg.norm(delta,axis=1)
    if not np.isfinite(dist).all() or dist.max()<1.e-6:return
    delta*=np.minimum(1.,cap/np.maximum(dist,1.e-6))[:,None]
    try:
        k=o.shape_key_add(name='01 / '+name,from_mix=False)
        k.relative_key=keys.reference_key
        k.data.foreach_set('co',np.ascontiguousarray(base+delta,'f').ravel())
        if curve:
            for f,val in curve:
                k.value=val
                k.keyframe_insert(data_path='value',frame=f,group='Window / effort')
        else:k.value=1.
    finally:o.active_shape_key_index=old


def tint(mesh,gain,polish=0.,rough=0.):
    for n,change in ((H.COLOUR,gain),(H.SHEEN,polish),(H.RELIEF,rough)):
        a=mesh.attributes.get(n)
        if a is None or a.domain!='POINT':continue
        rgb=n==H.COLOUR
        buf=np.empty((len(a.data),4 if rgb else 1),'f')
        prop='color' if rgb else 'value'
        a.data.foreach_get(prop,buf.ravel())
        if rgb:
            buf[:,:3]*=change
            np.clip(buf,0.,.8,out=buf)
        else:
            buf[:,0]+=change
            np.clip(buf,.01,.87,out=buf)
        a.data.foreach_set(prop,buf.ravel())
    mesh.update()


def shoulders(o,effort):
    b=H._basis(o.data)
    x,y,z=b.T
    a=np.abs(x);s=np.sign(x)
    g,gate=H.g,H.gate
    def E(cx,cz,w,h,slope=0.):
        return H.ellipse(a,z,cx,cz,w,h,slope)
    # Humeral stations and polar coordinates. Zero angle = bicipital
    # groove, pi/2 = outside of the arm; keep the deep insertion continuous.
    u=.75471*(a-.456)-.65606*(z-2.226)
    r=.65606*(a-.456)+.75471*(z-2.226)
    v=-y-.020
    radial=np.maximum(.079,np.hypot(v,r))
    t=np.arctan2(r,v)
    head=gate(a,.355,.519)*gate(u,-.162,-.028)*gate(u,.546,.457)
    def angular(q,angle,width):
        return np.exp((np.cos(q-angle)-1.)*(2./(width*width)))
    def stripe(angle,width):
        return angular(t,angle,width)
    # Three deltoid bellies converge at the V on the outer arm. The front
    # and rear lobes end above the middle one, not at a lathed ring.
    vertex=.13+.114*stripe(1.51,.92)+.011*np.cos(t*4.+.93)
    crest=g(u-.041,.142)*head
    anterior=stripe(.34+1.67*u,.49)
    middle=stripe(1.44+.69*u,.54)
    posterior=stripe(2.62-1.92*u,.49)
    cap=crest*(.94*anterior+middle+posterior)
    seam=(g(u-vertex,.024)+.41*g(u-vertex-.025,.041))*head*gate(r,-.066,.072)
    split=crest*(stripe(.857+1.19*u,.117)+stripe(2.06-.19*u,.124))
    stria=crest*gate(r,-.063,.068)*(np.sin(t*17.-u*19.+s*.47)+.51*np.sin(t*31.+u*31.))
    # Brachialis, both heads of biceps and the fork at the triceps.
    sulcus=g(u-.336,.123)*stripe(.72+.7*(u-.31),.159)*head
    bi=g(u-.338,.133)*stripe(.12-.63*(u-.294),.825)*head
    outer=g(u-.395,.098)*stripe(1.11+.87*(u-.31),.318)*head
    long=g(u-.306,.164)*stripe(2.97-.71*(u-.22),.611)*head
    short=g(u-.32,.137)*stripe(2.047+.41*(u-.31),.505)*head
    line=g(u-.327,.166)*head*(stripe(2.514-.71*(u-.218),.121)+
              .72*stripe(1.58+.66*(u-.29),.15))
    notch=g(u-.444,.048)*stripe(2.51,.42)*head
    belly=g(u-.315,.173)*head
    # Hold volume around the elbow on extension; avoid a round toy cuff.
    dr=.001*(12.7*cap-11.3*seam-5.4*split+1.8*stria
             -10.4*belly+11.9*bi+8.7*outer+10.1*long+8.3*short
             -6.1*sulcus-6.3*line-4.52*notch)
    # Forearm planes spiral out of the proximal radial head, merging
    # above the original hand junction. No displacement on the palm.
    j=.642788*(a-.87109)-.766044*(z-1.86517)
    d=.766044*(a-.87109)+.642788*(z-1.86517)
    rho=np.maximum(.067,np.hypot(v,d))
    theta=np.arctan2(d,v)-.76*j
    fore=gate(j,-.028,.074)*gate(j,.39,.287)*gate(a,.77,.896)
    ridge=(.87*angular(theta,.23,.43)+angular(theta,1.178,.37)
              +.85*angular(theta,1.94,.34)+.56*angular(theta,-1.25,.37))
    channel=angular(theta,.695,.102)+angular(theta,1.57,.109)+angular(theta,2.356,.14)
    dr2=.001*fore*((10.2*ridge-4.1*channel)*g(j-.159,.17)-6.96+
                  1.45*np.cos(theta*13.-.41*s+j*5.))
    def across(du,dv):
        return H.xyz(s*(.65606*r/radial*du+.766044*d/rho*dv),
                   -v/radial*du-v/rho*dv,.75471*r/radial*du+.642788*d/rho*dv)
    delta=across(dr,dr2)
    # Pectoral shelf lifted off the ribcage, low cut at the armpit,
    # oblique heads underneath. The outer edge runs into the front delt.
    front=gate(y,-.099,-.206);back=gate(y,.054,.156)
    pec=E(.228,2.079,.206,.162,.097)
    lower=E(.224,1.963,.184,.027,.065)
    border=E(.211,1.923,.198,.016,.082)
    notch_p=g(a-.394-.31*(z-2.134),.021)*g(z-2.138,.128)
    sternum=E(.005,2.091,.017,.157)
    chord=E(.242,2.205,.174,.023,.214)
    clav=E(.224,2.239,.196,.018,.131)
    ribs=0.
    for i in range(4):
        rib=1.929-.072*i
        ribs+=E(.332-.016*i,rib,.064,.019,-.515)-.79*E(.325-.015*i,rib-.033,.065,.017,-.505)
    rake=g(a-.044-(z-2.244)*.488,.021)*g(z-2.327,.092)
    pit=E(.002,2.253,.039,.046)
    trap=E(.248,2.303,.201,.077,-.352)
    cut=E(.229,2.257,.153,.019,-.325)
    scap=E(.262,2.108,.15,.053,.44)
    ridge_back=E(.257,2.025,.158,.023,.539)
    tide=gate(z,1.539,1.61)*gate(z,2.388,2.332)
    lower_ribs=E(.199,1.787,.135,.178,-.032)*tide
    # Soften the too-even abdominal grid. Shift the linea slightly with
    # the asymmetric stance; don't expand the waistband or thighs.
    mid=g(x-.006*np.sin(22.*z),.023)*g(z-1.807,.203)
    oblique=E(.289,1.775,.056,.142,-.48)
    fwd=(11.7*pec+6.2*lower-7.2*border-9.4*notch_p-4.7*sternum
         -4.4*chord+5.2*clav+5.9*ribs+8.5*rake-7.2*pit
         +4.1*oblique-4.8*mid+3.7*lower_ribs*(1.+.3*np.sin(27.*z+1.1*s)))
    dorsal=11.1*trap-5.4*cut+9.5*scap-6.3*ridge_back
    delta+=.001*H.xyz(s*(4.4*pec*front+6.1*trap+6.4*oblique*front*tide),
                        -front*fwd+back*dorsal,
                        9.4*trap+6.3*cap+front*(6.3*pec+3.41*clav))
    corrective(o,b,delta,'Deltoid / triceps / clavicle')
    flex=across(.001*(12.3*bi+3.6*cap+4.2*outer-3.7*seam-2.7*long),
                .0046*fore*ridge)
    flex[:,1]-=.0037*front*(pec+.89*rake)
    for side in (-1,1):
        influence=gate(x*side,-.015,.101)
        corrective(o,b,flex*influence[:,None],'Forearm load '+suf(side),
                    effort.get(side),cap=.017)
    shade=(.18*seam+.13*split+.149*sulcus+.13*line+.082*fore*channel
              +front*(.17*border+.14*notch_p+.139*sternum+.11*chord+.12*pit+.119*mid)
              +back*(.12*cut+.15*ridge_back))
    gain=(1.-shade+.067*cap+.06*bi+.057*short+.092*front*(pec+rake+clav)
              +.039*np.sin(53.*x+14.*y+33.*z+np.cos(116.*z)))
    gain*=1.-.16*gate(z,1.59,1.36)
    tint(o.data,gain[:,None]*np.array([1.092,1.018,.986],'f'),
         .068+.091*cap+.063*fore*ridge+.125*pec*front-.21*shade,
         .126+.076*cap+.051*fore+.066*front*pec)


def features(o,role):
    # Continuous low-order changes applied to brow hairs, skin, cavities,
    # lips and facial attachments alike. Keep lids, blink and teeth aligned.
    b=H._basis(o.data)
    x,y,z=b.T
    a=np.abs(x);s=np.sign(x)
    def E(cx,cz,w,h,slope=0.):
        return H.ellipse(a,z,cx,cz,w,h,slope)
    front=H.gate(y,-.123,-.227)
    nose=E(.015,2.539,.034,.037)
    arch=E(.061,2.635,.054,.026,.31)
    cavity=E(.068,2.591,.048,.016,.119)
    cheek=E(.107,2.544,.041,.028,.272)
    cut=E(.12,2.497,.038,.032,.631)
    line=E(.101,2.441,.05,.019,.247)
    jaw=E(.116,2.442,.045,.051,.093)*H.gate(y,-.019,-.139)
    chin=E(.039,2.403,.069,.029,.047)
    temple=E(.139,2.616,.026,.054)*H.gate(y,-.044,-.146)
    weight=front*(1.-.999*cavity)
    n=H.xyz(s*(5.9*jaw+weight*(3.8*cheek-2.9*cut)-1.62*temple),
             weight*(-5.7*arch-4.5*cheek+6.1*cut-3.4*chin+1.67*nose)-1.8*jaw,
             weight*(-2.3*arch+2.1*cheek-2.1*chin-1.3*line))
    corrective(o,b,.001*n,'Cheek break / angle of jaw',cap=.0084)
    if role in ('head','lower_lid','lip'):
        gain=1.+front*(.12*cheek+.10*arch-.093*cut+.126*nose-.086*line)-.113*temple
        tint(o.data,gain[:,None]*np.array([1.12,1.064,1.005],'f'),
             .069+.071*cheek+.102*arch,.092+.05*jaw)


def sculpt(scene,stats):
    effort=stats.pop('effort')
    meshes=[]
    for o in list(scene.objects):
        if o.type!='MESH' or o.library or o.data.library:continue
        role=o.get(H.STAMP,'')
        if not role.startswith('live:'):continue
        role=role[5:]
        if role in ('body','vasculature'):
            shoulders(o,effort)
        elif role in ('head','fold','beard','brow','teeth','lip','cavity','lower_lid'):
            features(o,role)
        elif role in ('curl','wisp','grey','scalp'):
            b=H._basis(o.data)
            x,y,z=b.T
            # Sweep the crest off the forehead; expose a rim along the
            # temples rather than flattening the whole cap into a black mass.
            crown=H.gate(z,2.687,2.85)
            n=H.xyz(.0074*crown,.0075*crown*(1.+.15*np.sin(x*69.)),-.0097*crown)
            corrective(o,b,n,'Crown / swept locks')
            tint(o.data,np.array([1.24,1.196,1.193],'f'))
        else:continue
        meshes.append(o.name)
    # Added secondary hair fibres follow the same crown offset.
    for o in list(scene.objects):
        if o.get(H.STAMP)=='fibres' and not o.library and not o.data.library:
            b=H._basis(o.data);x,y,z=b.T
            crown=H.gate(z,2.687,2.85)
            corrective(o,b,H.xyz(.0074*crown,.0075*crown*(1.+.15*np.sin(x*69.)),-.0097*crown),
                       'Crown / loose fibres')
    stats['sculpt']=meshes


def node(nt,kind,label,x,y):
    n=nt.nodes.new('ShaderNode'+kind)
    n.label=label;n.location=(x,y)
    return n


def setv(n,k,v):
    sock=n.inputs.get(k)
    if sock is not None and not sock.is_linked:sock.default_value=v


def multiply(nt,sock,rgb,label,x,y):
    n=node(nt,'MixRGB',label,x,y)
    n.blend_type='MULTIPLY';n.inputs[0].default_value=1.
    if sock.is_linked:nt.links.new(sock.links[0].from_socket,n.inputs[1])
    else:n.inputs[1].default_value=tuple(sock.default_value)
    n.inputs[2].default_value=(*rgb,1.)
    nt.links.new(n.outputs[0],sock)
    return n


def organic(nt,bs,role):
    def labelled(label):
        return next((n for n in nt.nodes if n.label.startswith(label)),None)
    # Rebalance existing bands rather than spending rays on more octaves.
    broad=labelled('Blood supply')
    if not broad:return
    face=role in ('face','lip')
    setv(broad,'Scale',26.4 if face else 19.2)
    setv(broad,'Detail',3.1)
    flake=labelled('Oil breaks')
    if flake:
        setv(flake,'Scale',122. if face else 81.)
        setv(flake,'Detail',3.17)
        setv(flake,'Roughness',.649)
    dots=labelled('Small pigment')
    if dots:
        dots.inputs[1].default_value=1.27
        dots.inputs[2].default_value=.364
    smooth=labelled('Sebum distribution')
    if smooth:
        smooth.inputs[1].default_value=-.207
        smooth.inputs[2].default_value=.532
    edges=labelled('Broken dry edges')
    if edges:
        edges.inputs[1].default_value=-.251
    wells=labelled('Follicle wells')
    if wells:setv(wells,'Scale',485. if face else 336.)
    grain=labelled('Stratum')
    if grain:
        setv(grain,'Scale',833. if face else 652.)
        setv(grain,'Detail',1.5)
    dermis=labelled('Epidermis')
    if dermis and flake:
        # Residual coarse scale still catches the slit of window light
        # at the subject's actual distance from this 32 mm lens.
        setv(dermis,'Distance',.00084 if face else .00104)
        bump=node(nt,'Bump','S01 / Dry scuff beneath the pores',-196,-1050)
        setv(bump,'Strength',.43 if face else .51)
        setv(bump,'Distance',.0024 if face else .00425)
        nt.links.new(flake.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],dermis.inputs['Normal'])
    setv(bs,'Specular IOR Level',.364 if face else .304)
    setv(bs,'Coat Roughness',.283)
    setv(bs,'Subsurface Weight',.038 if face else .022)


def costumes(nt,bs,nm):
    # The tailor's actual panel boundaries and chest badge stay intact.
    if 'Optical grille' in nm:
        setv(bs,'Emission Strength',.084)
        setv(bs,'Coat Weight',.127)
    if any(z in nm for z in ('Cowl','Structural knit','Glove','Crimson')):
        multiply(nt,bs.inputs['Base Color'],(.919,1.115,1.223),'01 / cooler red under blue skylight',
                 bs.location.x-240,bs.location.y+373)
        setv(bs,'Sheen Weight',.019)
        setv(bs,'Specular IOR Level',.147)
        for n in nt.nodes:
            if n.label.startswith('Tailoring') and n.type=='MIX_RGB':
                if not n.inputs[1].is_linked:n.inputs[1].default_value=(.0051,.0265,.083,1.)
    if 'Pewter web' in nm:
        setv(bs,'Specular IOR Level',.233)
    if 'Chest insignia' in nm:
        setv(bs,'Specular IOR Level',.37)


def umber(nt,bs):
    # Bring back the deep brown in the corduroy, and a broken dry nap.
    # The old stripe height was much larger than the threads themselves.
    for n in list(nt.nodes):
        if n.type=='VALTORGB':
            n.color_ramp.elements[0].color=(.0082,.0047,.0058,1.)
            n.color_ramp.elements[-1].color=(.106,.044,.023,1.)
        if n.type=='BUMP':
            setv(n,'Distance',.00049)
            setv(n,'Strength',.23)
        if n.type=='TEX_NOISE':
            setv(n,'Scale',16.9)
        if n.type=='TEX_WAVE':
            setv(n,'Scale',87.)
            setv(n,'Distortion',.54)
    setv(bs,'Specular IOR Level',.122)
    setv(bs,'Sheen Weight',.032)
    setv(bs,'Roughness',.734)


def lighting(scene,rec):
    # Relight using the existing practical rig. A narrow key at the near
    # right window rakes across the arms; high side-return lights hair.
    lamps={}
    for o in scene.objects:
        if o.type=='LIGHT' and not o.library and not o.data.library:
            lamps[o.name.partition('P03 • ')[2]]=o
    def light(name,power,tint=None,p=None,to=None,wh=None,spread=None):
        o=lamps.get(name)
        if not o:return
        d=o.data
        d.energy=power
        if tint:d.color=tint
        if p:o.location=p
        if to:o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler()
        if wh and d.type=='AREA':d.shape='RECTANGLE';d.size,d.size_y=wh
        if spread and d.type=='AREA':d.spread=radians(spread)
        return d
    def output(d,keys):
        if not d:return
        # Retain the reveal side silhouette and a small glint rather than a frontal wash.
        for f,w in keys:
            if 'Key' in d.name or d == k:
                w*=.115+.118*beat(f,28,49,86,114)
            else:
                w*=.43
            d.energy=w;d.keyframe_insert(data_path='energy',frame=f,group='Window / falloff')
    # Shift the key away from the back plane so it models the pectoral
    # shelf. The two steps carry him into the shadow of the next pier.
    k=light('Key • east window',26.,(.909,.959,1.),(2.451,-.267,2.695),
            (1.065,.004,2.069),(.762,1.645),126)
    output(k,[(1,103.),(11,112.),(26,132.),(43,137.),(64,145.),
              (83,147.),(96,141.),(106,123.),(118,105.),(124,88.),(131,76.)])
    light('Window • back light',42.,(.693,.885,1.),wh=(1.52,2.34))
    light('Cool wrap • high',16.8,(.678,.846,1.),
          (1.853,1.033,3.252),(.921,-.08,2.061),(.644,1.142),109.)
    light('Low frontal return',2.71,(.443,.686,.912))
    light('Floor bounce • warm',1.46,(.915,.69,.551))
    light('Monitor return',3.68,(.236,.641,1.))
    light('Monitor • fracture',2.38)
    light('Reflected screen • west wall',1.18)
    light('Specular pool • battens',2.91,(.585,.811,.871),wh=(.931,.76))
    light('Proscenium • cyan edge',4.06,(.278,.623,.861),
          (-.239,2.942,2.751),(.963,-.06,2.082),(.289,.874),55.)
    # Existing skylight doubles as an oblique warm hair glint. Avoid the
    # broad flat white strip on both shoulders in the original lighting.
    sky=light('Cloud over aperture • high frontal',8.31,(1.,.914,.782),
               (1.929,-1.624,3.281),(1.075,-.068,2.48),(.446,.615),76.)
    output(sky,[(1,6.3),(12,5.3),(26,8.5),(48,10.4),(65,8.75),
                (90,7.1),(105,5.3),(119,3.2),(126,.92),(131,.89)])
    light('Desk practical • 2400K',2.85)
    light('Tipped lamp • gold',7.3)
    light('Projector • lens spot',10.8)
    light('Projector • cool spill',3.51)
    for j in (1,2):
        light('F0%d • filament'%j,9.3)
        for end in ('','.001'):
            light('F0%d • pool'%j+end,5.31)
    rec['existing_lights']=len(lamps)


def finish(scene,stats):
    mats={m.material for o in scene.objects for m in o.material_slots
          if m.material and not m.material.library and m.material.use_nodes}
    for m in mats:
        nt=m.node_tree
        bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        nm=m.name
        role=m.get(H.STAMP)
        if bs and role in ('face','lip','skin','vein'):
            organic(nt,bs,role)
        elif bs and role in ('root','lock','ash'):
            setv(bs,'Specular IOR Level',.375)
            setv(bs,'Sheen Weight',.088)
            setv(bs,'Sheen Tint',(.283,.324,.353,1.))
        elif bs and nm.startswith('R2 · S / '):costumes(nt,bs,nm)
        elif bs and 'Torn umber' in nm:umber(nt,bs)
        elif bs and nm.startswith('H  /  ') and ('Welt' in nm or 'Unraveled' in nm):
            setv(bs,'Specular IOR Level',.165)
        if not nm.startswith('P03'):continue
        nm=nm.split('•')[-1].strip()
        # Real set practicals. The display behind the smaller figure was
        # brighter than the white lenses and merged with his silhouette.
        emissive={'LCD blue':.094,'Panel blue':.13,'Strip blue':.106,
                  'Warm glass':2.80,'Shade seam':2.14,'Cold horizon':6.9,
                  'Cloud facade':3.72,'Pearl facade':4.93}
        if nm in emissive:
            n=next((n for n in nt.nodes if n.type=='EMISSION'),None)
            if n:setv(n,'Strength',emissive[nm])
        if nm.startswith('Linen '):
            gain=nt.nodes.get('Luminous weft')
            if gain:gain.inputs[1].default_value=1.32 if nm!='Linen 3' else 1.06
        elif bs and nm=='Window bars':
            setv(bs,'Emission Strength',.68)
        elif bs and nm=='Crystal fracture':
            setv(bs,'Emission Strength',.083)
        elif bs and nm=='Burnished chair':
            setv(bs,'Specular IOR Level',.071)
            setv(bs,'Coat Weight',.014)
        elif bs and nm=='Walnut ribs':
            setv(bs,'Roughness',.457)
            setv(bs,'Coat Weight',.128)
        elif bs and nm=='Tipped lamp fabric':
            core=nt.nodes.get('Lamp core')
            if core:core.inputs[3].default_value=2.49;core.inputs[4].default_value=1.23
        # Existing 3D falloff volumes: tighten core, blue the periphery,
        # drop the floor-level veil. No new atmospheric objects or passes.
        levels={'Light field':(.394,3.16,(.233,.631,.833,1.)),
                'Lens aureole':(6.92,3.64,(.792,1.,.924,1.)),
                'Cool haze':(.017,1.94,(.182,.521,.674,1.)),
                'Trace fog':(.0069,1.72,(.177,.423,.589,1.)),
                'Frost':(.141,2.32,(.259,.673,1.,1.)),
                'Corona':(.091,1.92,(.537,.792,.851,1.)),
                'Shaft':(2.81,1.75,(.815,1.,.798,1.))}
        if nm in levels:
            w,k,col=levels[nm]
            g=nt.nodes.get('Radiance')
            exp=nt.nodes.get('Photometric shoulder')
            pv=nt.nodes.get('Light through suspended dust')
            if exp:exp.inputs[1].default_value=k
            if pv:setv(pv,'Emission Color',col)
            if g:
                g.inputs[1].default_value=w
                if nm=='Frost':
                    # Projector spill catches dust crossing the aisle.
                    # Extinguish it as the silhouette masks the projector.
                    for f,r in [(1,.094),(17,.145),(41,.131),(82,.128),
                                (97,.188),(105,.477),(115,.718),(120,.683),
                                (123,.287),(126,.043),(131,.034)]:
                        g.inputs[1].default_value=r
                        g.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    stats['materials_checked']=len(mats)


def published(col,name,verts,faces,mats,indices=None,smooth=False):
    me=bpy.data.meshes.new('01 / '+name)
    me.from_pydata(verts,[],faces)
    for m in mats:me.materials.append(m)
    if indices is not None:
        me.polygons.foreach_set('material_index',np.asarray(indices,'i'))
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    me.update()
    obj=bpy.data.objects.new(me.name,me)
    col.objects.link(obj)
    return obj


def blue_material():
    m=bpy.data.materials.new('01 / Midnight poplin • two-sided ragged weft')
    m.diffuse_color=(.012,.029,.066,1.)
    m.use_nodes=True
    nt=m.node_tree;link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    setv(bs,'Roughness',.677)
    setv(bs,'Specular IOR Level',.183)
    setv(bs,'Sheen Weight',.083)
    setv(bs,'Sheen Tint',(.224,.326,.495,1.))
    st=node(nt,'Attribute','Weft chart',-1010,164)
    st.attribute_name='01 / fabric metres'
    sky=node(nt,'TexNoise','Broken dye',-775,227)
    link(st.outputs['Vector'],sky.inputs['Vector'])
    setv(sky,'Scale',35.);setv(sky,'Roughness',.69);setv(sky,'Detail',3.4)
    color=node(nt,'ValToRGB','Faded navy',-492,253)
    color.color_ramp.elements[0].color=(.003,.006,.017,1.)
    color.color_ramp.elements[0].position=.252
    color.color_ramp.elements[1].color=(.021,.049,.101,1.)
    color.color_ramp.elements[1].position=.784
    link(sky.outputs['Fac'],color.inputs[0])
    link(color.outputs[0],bs.inputs['Base Color'])
    twill=node(nt,'TexNoise','Torn fibres',-765,-131)
    link(st.outputs['Vector'],twill.inputs['Vector'])
    setv(twill,'Scale',697.);setv(twill,'Detail',1.72)
    n=node(nt,'Bump','Poplin nap',-418,-121)
    setv(n,'Distance',.00058);setv(n,'Strength',.337)
    link(twill.outputs['Fac'],n.inputs['Height']);link(n.outputs[0],bs.inputs['Normal'])
    return m


# Height of gathered edge above hip, breadth, azimuth, length of wrap,
# stand-off from belt, leading tip fall, lag of the back corner.
DRAPE=[
    (1, .264,.159,-.78,3.76,.005,.021,.003),
    (9, .244,.183,-.741,3.72,.009,.026,.023),
    (16,.224,.198,-.699,3.65,.005,.033,.044),
    (22,.18,.175,-.682,3.61,.009,.047,.023),
    (28,.106,.119,-.675,3.5,.019,.056,.018),
    (32,.078,.094,-.70,3.46,.029,.072,.014),
    (38,.063,.089,-.736,3.18,.045,.109,.014),
    (44,.036,.083,-.783,2.96,.073,.123,.033),
    (49,.009,.091,-.822,2.76,.097,.143,.065),
    (53,-.043,.093,-.868,2.63,.124,.172,.081),
    (56,-.105,.124,-.899,2.47,.156,.201,.089),
    (60,-.31,.133,-.808,2.255,.213,.235,.095),
    (63,-.617,.138,-.774,2.124,.26,.194,.113),
    (66,-1.031,.123,-.748,1.986,.301,.168,.081),
    (69,-1.317,.101,-.751,1.905,.336,.096,.037),
    (73,-1.329,.096,-.754,1.879,.334,.063,.027),
    (80,-1.33,.089,-.75,1.873,.338,.041,.026)]


def falling_hem(col,hips,rec):
    # The blue remnant starts on the waist, lags against the right hip and
    # drops past the knee. Continuous open fabric, solidified after deformation.
    if not hips or min(hips)>1 or max(hips)<80:return
    rng=Random(33321)
    cols=95;rows=17
    marks=[(i/(cols-1.),j/(rows-1.)) for j in range(rows) for i in range(cols)]
    faces=[]
    for j in range(rows-1):
        for i in range(cols-1):
            k=j*cols+i
            faces.append((k,k+cols,k+cols+1,k+1))
    for i in (4,9,10,11,17,32,33,48,54,71,72,74,86,89,90,91):
        # Shared-root narrow torn teeth. Random lengths stay bound to the
        # same fabric station through the whole fall.
        k=(rows-1)*cols+i
        marks.append(((i+rng.uniform(-.48,1.21))/(cols-1.),rng.uniform(1.11,1.353)))
        faces.append((k,len(marks)-1,k+1))
    u,v=np.array(marks,dtype='f').T
    loss=.057*np.sin(77.*u+1.46*np.sin(104.*u))+.06*np.cos(232.*u)
    height=v+loss*v*v
    def shape(f):
        z,ht,rot,span,slack,drop,lag=cue(f,DRAPE)
        loose=ease(f,18,54)
        letgo=ease(f,49,59)
        skid=ease(f,64,69)
        # Raked warp lines and a split, tightly rolled upper edge.
        phi=rot+span*(u-.5)+.07*(v-.5)*np.sin(11.*u+.75*loose)
        groove=2.*pi*v+.317*np.sin(16.*u+.16*f)+.26*np.sin(24.*u+3.2*v)
        ridge=np.cos(2.*groove+4.1*u+.073*f)
        rumple=(.014+.009*loose)*ridge+.011*np.sin(28.*u+.183*f+.72*v)
        rumple+=.008*np.cos(66.*u+7.6*v-.12*f)
        peel=(.035+.061*loose)*np.exp(-((u-.89)/.114)**2)
        fold=rumple+peel*height+slack
        radius_x=.343+.038*ease(z,.193,.055)+fold
        radius_y=.242+.043*ease(z,.146,.028)+fold
        dx=radius_x*np.sin(phi)
        dy=-radius_y*np.cos(phi)
        # The knee now passes inside the freed loop: open the wrap and
        # carry the trailing selvage forward, not through the shin.
        dy-=letgo*.34*(1.-np.cos(phi))+.144*letgo+.051*loose*v
        dx+=.069*letgo*np.sin(phi)
        dz=z-height*ht-drop*u**2.15+lag*(1.-u)**1.9
        dz+=.016*np.sin(19.*u+1.1*v+.07*f)+.007*np.sin(36.*u-2.*v)
        dz-=.019*loose*np.cos(12.6*u+.28*f)
        root,q=hips[min(f,56)]
        pts=H.xyz(dx,dy,dz)
        pts=pts@np.asarray(q.to_matrix(),dtype='f').T+np.array(root,'f')
        if skid:
            cloth=.009+.035*(1.+np.cos(22.*u+7.*v+.9))+.012*(1.+np.sin(69.*u+4.*v))
            pts[:,2]=np.maximum(.006,pts[:,2]*(1.-skid)+skid*cloth)
            pts[:,1]-=skid*(.036+v*.102)
        return np.ascontiguousarray(pts,dtype='f')
    base=shape(1)
    o=published(col,'Poplin / snag, peel and release',base.tolist(),faces,[blue_material()],smooth=True)
    chart=o.data.attributes.new('01 / fabric metres','FLOAT_VECTOR','POINT')
    chart.data.foreach_set('vector',H.xyz(u*1.048,v*.149,0.*u).ravel())
    o.shape_key_add(name='Belt / held',from_mix=False)
    seq=[1,5,9,13,16,19,22,25,28,31,34,37,40,43,46,49,51,53,55,57,59,61,63,65,66,67,68,69,72,76,80]
    for j,f in enumerate(seq[1:],1):
        key=o.shape_key_add(name='Fold • %03d'%f,from_mix=False)
        key.data.foreach_set('co',shape(f).ravel())
        cues=[(seq[j-1],0.),(f,1.)]
        if j+1<len(seq):cues.append((seq[j+1],0.))
        for t,vv in cues:
            key.value=vv
            key.keyframe_insert(data_path='value',frame=t,group='Fabric / unroll')
    a=o.data.shape_keys.animation_data.action
    for fc in a.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.update()
    mod=o.modifiers.new('Selvage thickness','SOLIDIFY')
    mod.thickness=.0031
    mod.offset=0.
    rec['fabric']={'object':o.name,'samples':len(seq),'verts':len(marks)}


def shutters(o):
    # Each strip: 35 five-vertex cloth rows, then a two-row sewn return.
    # The two hems share the same offset. Leave the carrier rail stationary.
    b=H._basis(o.data)
    if len(b)!=23*185:return
    i=np.arange(len(b))
    blade=i//185
    j=i%185
    u=(j%5)*.25-.5
    t=np.minimum(1.,(j//5)/34.)
    wave=np.sin(t*pi)
    seed=blade*1.627
    gust=np.zeros(len(b),'f')
    for k,v in [(2,.045),(4,.11),(5,.051),(7,.129),(8,.067),(9,.108),(12,.146),(13,.031),(16,.042)]:
        gust[blade==k]=v
    # A few blades take a permanent set after the blow. In particular
    # the strip nearest the fractured reveal cups back into the room.
    sag=t**1.36*(.56+.44*wave)
    displaced=gust*(sag+.39*wave*np.sin(3.73*t+seed))
    dx=-displaced-.022*t*(1+.83*np.cos(3.71*blade))-.061*gust*u*wave
    dy=displaced*(.64*np.sin(2.83*t+seed)-.34)
    dy+=.024*t*np.sin(4.17*blade)+.045*u*np.sin(3.51*t+seed)*wave
    dz=.029*displaced+.0015*t*np.sin(9.42*u+seed)
    corrective(o,b,H.xyz(dx,dy,dz),'Linen / crushed return',cap=.173)
    for n in range(2):
        ph=seed+1.65*n
        wind=(.005+gust*.44)*(.29*t+.68*wave)*np.cos(6.92*t+ph)
        lean=gust*(.4*t*t+.5*wave)*np.sin(5.47*t+.47*ph)
        curve=[(f,.48+.455*np.sin(.112*f+1.75*n)*(.58+.42*beat(f,0,4,24,63)))
               for f in range(1,132,4)]
        corrective(o,b,H.xyz(-wind,.63*wind+lean,.061*lean),'Linen / billow %d'%(n+1),
                   curve,cap=.084)


def trim_chair(o,col,metal):
    # The tilted chair is a real bent shell. Add the missing outer
    # pressing ribs following the original grid; no duplicate silhouette.
    if len(o.data.vertices)!=238:return
    grid=H._basis(o.data).reshape(14,17,3)
    verts=[];faces=[]
    M=o.matrix_world
    for i in (3,8,13):
        index=len(verts)
        for j in range(14):
            p=Vector(grid[j,i])
            a=unit(Vector(grid[j,i+1])-Vector(grid[j,i-1]))
            b=unit(Vector(grid[min(j+1,13),i])-Vector(grid[max(j-1,0),i]))
            normal=unit(a.cross(b))
            for k in range(8):
                angle=k*pi/4.
                v=p+.0073*(cos(angle)*a+sin(angle)*normal)-.007*normal
                verts.append(tuple(M @ v))
                if j>0:
                    start=index+(j-1)*8
                    u=start+k;w=start+(k+1)%8
                    faces.append((u,w,w+8,u+8))
    obj=published(col,'Pressed chair / rolled nickel ribs',verts,faces,[metal],smooth=True)
    m=obj.matrix_world.copy()
    obj.parent=o.parent
    obj.matrix_world=m


def spill(col,glass,silver):
    # Wider shards on the sloped stone lip catch the skylight along the
    # lower window edge. Triangular fractured sections with actual thickness.
    rng=Random(1612)
    verts=[];faces=[];indices=[]
    for i in range(63):
        y=rng.uniform(-.55,1.22)
        x=rng.uniform(2.49,2.594)
        a=rng.uniform(.012,.044)
        angle=rng.uniform(.0,2.*pi)
        tilt=rng.uniform(.04,.54)
        p=len(verts)
        for z in (0.,rng.uniform(.003,.008)):
            for j in range(3):
                r=angle+j*2.*pi/3.
                xx=x+a*cos(r);yy=y+a*1.66*sin(r)
                zz=.521+(1.31-yy)*.136+z+tilt*a*(1.+cos(r))
                verts.append((xx,yy,zz))
        faces.extend([(p,p+2,p+1),(p+3,p+4,p+5)])
        indices.extend((0,0))
        for j in range(3):
            u=p+j;v=p+(j+1)%3
            faces.append((u,v,v+3,u+3))
            indices.append(1)
    return published(col,'Raked glass / broken lips',verts,faces,[glass,silver],indices)


def dress(scene,col,rec):
    def find(prefix):
        return next((o for o in scene.objects if o.name.startswith(prefix) and not o.library),None)
    def mat(tag):
        return next((m for m in bpy.data.materials if m.name=='P03   •   '+tag),None)
    # Move the two upright rear chairs out of the aisle. Their tubular
    # feet and bent backs rest on the real stage, not below the floor.
    for n,x,y,theta,yaw in [(1,-1.36,4.006,1.474,-.29),(2,.028,4.054,-1.537,.18)]:
        root=find('P03   /   Chair %02d'%n)
        if not root:continue
        q=Quaternion(Z,yaw) @ Quaternion(Y,theta)
        pts=[q @ (kid.matrix_local @ v.co) for kid in root.children
             if kid.type=='MESH' for v in kid.data.vertices]
        if pts:
            # Centre horizontally over each chair's old footprint.
            root.location=V(x-.5*(min(p.x for p in pts)+max(p.x for p in pts)),
                            y,.003-min(p.z for p in pts))
            root.rotation_euler=q.to_euler()
    o=find('C206 ')
    if o and mat('Alloy') and mat('Ivory polymer'):
        o.data.materials[0]=mat('Ivory polymer')
        trim_chair(o,col,mat('Alloy'))
    o=find('C04 ')
    if o:
        o.rotation_euler.z=-.243
        o.location.x+=.104
    if mat('Smoked shard') and mat('Crystal fracture'):
        spill(col,mat('Smoked shard'),mat('Crystal fracture'))
    o=find('B11 ')
    if o:shutters(o)
    # A small change in the projector barrel's angle broadens the shaft
    # without adding a volume. Pull the soft front spill onto its axis.
    o=find('F06 ')
    if o:
        o.rotation_euler=V(.169,-4.864,.253).to_track_quat('Z','Y').to_euler()
        o.scale=V(1.34,1.13,1.0)
    o=find('F04 ')
    if o:o.scale=V(.96,.93,.92)
    o=find('F05 ')
    if o:o.scale=V(.682,.936,1.063)
    o=find('F12 ')
    if o:
        o.scale=V(.644,.965,.733)
        o.location.x-=.106
        o.location.z+=.049
    o=find('F13 ')
    if o:o.scale=V(.984,1.,.791)
    rec['additions']=[o.name for o in col.objects]


def apply(scene,ctx):
    if ctx.get('take')!='Window' or scene.get(TAG):
        return {'take':ctx.get('take'),'applied':False}
    saved=scene.frame_current
    sub=scene.frame_subframe
    rec={'take':'Window','pass':TAG,'actors':[],'preserved':[],
         'camera':'original 131-frame tracked aperture and roll'}
    col=bpy.data.collections.new('39 / Morning after the blow')
    scene.collection.children.link(col)
    hips=action(scene,ctx,rec)
    sculpt(scene,rec)
    lighting(scene,rec)
    finish(scene,rec)
    falling_hem(col,hips,rec)
    dress(scene,col,rec)
    scene[TAG]=True
    scene.frame_set(saved,subframe=sub)
    print('DAYBREAK',len(rec['sculpt']),'sculpts',rec['channels_written'],
          'pose keys',len(rec['additions']),'props',flush=True)
    return rec
