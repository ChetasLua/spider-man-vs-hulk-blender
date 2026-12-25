"""Torsion | S59–65, native wrist contacts and load transfer for Blender 4.5 LTS.

Runs after camera splitting, the two anatomy passes and the stage lighting.
Only reads the current scene. No outside media, spatial cards, handlers, or physics cache.
All new contacts, including the mortar relief, are 3-D and stay attached on an orbit.
Frame numbers refer to the untrimmed 24000/1001 performance. Dimensions in metres.
"""
from math import sin,cos,radians,pi,sqrt,exp
from random import Random
import numpy as np
import bpy
from mathutils import Quaternion,Vector as V
import anatomy_spider as S
import movement as M
import tracks
import atrium as A

VERSION='Torsion 2.5'
TAG='R2 · Torsion'
X,Y,Z=M.X,M.Y,M.Z
O=V((0.,0.,0.))
N=M.unit(V((-.412,0.,1.)))
T=M.unit(V((1.,0.,.412)))
ORIGIN=V((.372,.0,.55))
CASES={'Aftershock':(2806,2918),'Slab':(2829,2848),'Pressure':(2919,3131)}
TAKES={59:(2806,2828),60:(2829,2848),61:(2849,2918),62:(2919,2954),63:(2955,3012),
       64:(3013,3059),65:(3060,3131)}
unit=M.unit
ease=M.ease
beat=M.beat
suf=M.suf
label=S.label
clamp=A.clamp


def rounded(v):
    return [round(float(x),5) for x in v] if v is not None else None


def mark(name):
    return 'Compression   /   '+name


def tilt(q,v,deg):
    return Quaternion(unit(v),radians(float(deg)))@q


def frame(scene,f):
    scene.frame_set(f)
    bpy.context.view_layer.update()


def hold(o,*props):
    if not o.animation_data or not o.animation_data.action:return
    for curve in o.animation_data.action.fcurves:
        if curve.data_path not in props:continue
        value='CONSTANT' if 'hide' in curve.data_path else 'LINEAR'
        for k in curve.keyframe_points:k.interpolation=value
        curve.update()


def gate(o,ranges):
    for lo,hi in ranges:
        for t,off in [(lo-1,True),(lo,False),(hi,False),(hi+1,True)]:
            o.hide_render=off
            o.hide_viewport=off
            for k in ('hide_render','hide_viewport'):o.keyframe_insert(data_path=k,frame=t)
    hold(o,'hide_render','hide_viewport')


def surface(eye,u,v,h):
    d=eye.q@V(((u-480.+960.*eye.sx)*eye.width/(eye.l*960.),
               (200.5-v+960.*eye.sy)*eye.width/(eye.l*960.),-1.))
    k=d.dot(N)
    if abs(k)<.011:raise ValueError('The overhead camera cannot resolve the contact plane')
    return eye.p+d*((ORIGIN-eye.p).dot(N)+h)/k


def height(p):
    return (p-ORIGIN).dot(N)


def landing_edge(y):
    return min(.188-.641*abs(y),.176-.61*abs(y))+.0058*sin(137.*y)+.0074*sin(53.*y)


def move_joint(p,name,d):
    # Move the paired scapulae in the torso's coordinate frame. Digit and
    # lower-arm lengths are never changed to cover an impossible target.
    if d.length<1.e-7:return
    p.local(name)
    p.d[name]+=p.base(name).to_3x3().inverted_safe()@d
    p.cache.clear()
    p.r.bank.push(M.rigpath(name,'location'),p.f,p.d[name],p.r.dl[name])


def upper_arm(p,sd):
    a,b,k=M.chain(sd,False)
    root=p.at(a)
    elbow=p.at(b)
    wrist=p.at(k)
    return root,elbow,wrist,(root-elbow).length,(wrist-elbow).length


def bend(p,k,axis,angle):
    if abs(angle)>1.e-5:
        p.rotate(k,tilt(p.rot(k),axis,angle))


def relation(p,name,v):
    return p.at(name)+p.rot(name)@(V(v)-p.r.rest[name].translation)*p.world.to_scale().x


def reference_face(p):
    return relation(p,'Head',(0.,-.148,1.662))


def scalar(pts,k):
    return np.asarray(pts,dtype=np.float64)@np.asarray(k,dtype=np.float64)


def digits(s):
    return [n+'.0'+str(i)+suf(s) for n in ('Index','Middle','Ring','Little','Thumb') for i in (1,2,3)]


def bound_to(o,p):
    if o.type!='MESH':return False
    return o.parent==p.ob or any(md.type=='ARMATURE' and md.object==p.ob for md in o.modifiers)


class Palm:
    """In-memory probe of the authored hand and fingers. Use the actual rest
    mesh and its joint weights, not a digit chart shared by the two actors.
    For support fitting, only rigid inner weights are used as hard constraints.
    """
    def __init__(self,scene,rig,side,report):
        self.sd=side
        self.rig=rig
        self.hand='Hand'+suf(side)
        self.cells=[]
        names=[self.hand]+digits(side)
        lower=suf(side).lower()
        candidates=[]
        for o in scene.objects:
            if not bound_to(o,rig) or self.hand not in o.vertex_groups:continue
            tag=label(o.name)
            if 'sculpted hand' in tag or ('glove'+lower) in tag:
                candidates.append(o)
        for o in candidates:
            data=o.data
            ids={g.index:g.name for g in o.vertex_groups if g.name in names}
            weights={n:[] for n in names}
            for v in data.vertices:
                if not v.groups:continue
                g=max(v.groups,key=lambda a:a.weight)
                if g.group not in ids or g.weight<.64:continue
                weights[ids[g.group]].append(v.index)
            basis=S.points(data.vertices)
            for bone,ix in weights.items():
                if not ix:continue
                ix=np.asarray(ix)[::max(1,len(ix)//1550)]
                base=basis[ix].astype(float)-np.asarray(rig.rest[bone].translation)
                self.cells.append((bone,base))
        n=sum(len(b) for _,b in self.cells)
        report['pads'].append(dict(rig=rig.ob.name,side=suf(side),meshes=[o.name for o in candidates],samples=n))
    def posed(self,p,palm_only=False):
        s=float(p.world.to_scale().x)
        chunks=[]
        for b,rest in self.cells:
            if palm_only and b!=self.hand:continue
            mat=np.asarray(p.rot(b).to_matrix()).T
            chunks.append((rest@mat)*s+np.asarray(p.at(b)))
        if chunks:return np.concatenate(chunks)
        # A broad, tapered metacarpal fall-back for nonstandard hand names.
        w=p.at(self.hand)
        d=unit(p.end(self.hand)-w)
        base=p.r.ob.data.bones[self.hand]
        axis=unit(base.tail_local-base.head_local)
        u=p.rot(self.hand)@unit((-Y).cross(axis))*self.sd
        l=d.cross(u)
        r=.079 if p.r.giant else .027
        n=.213 if p.r.giant else .101
        for j in range(7):
            for i in range(12):
                a=i*2.*pi/12.
                chunks.append(tuple(w+d*(n*j/6.)+u*(cos(a)*r*(1.-.04*j))+l*(sin(a)*r*1.42)))
        if not palm_only:
            for k in digits(self.sd):
                v=p.end(k)
                for a in (u,l,d):
                    for sign in [-1,1]:
                        chunks.append(tuple(v+a*r*.345*sign))
        return np.asarray(chunks,dtype=float)


class Context:
    def __init__(self,scene,ctx):
        self.sc=scene
        self.take=ctx['take']
        self.first,self.last=CASES[self.take]
        self.rep=dict(take=self.take,version=VERSION,actors=[],preserved=[],pads=[],checks=[],
                      lights=[],dust=[],warnings=[],shapes=[],contacts=[],
                      metric='World metres. Projected checks at 960 active width; compression probes in mm.')
        self.rep['split']=tracks.apply(scene,ctx)
        self.cuts={q.frame for q in scene.timeline_markers if q.camera}
        self.marks=sorted([(q.frame,q.camera) for q in scene.timeline_markers if q.camera],key=lambda v:v[0])
        self.banks={}
        self.cast=M.find_cast(scene,self.bank,self.rep)
        self.col=A.make_collection(scene,'FX   /   Reaction, contact and suspended grit')
    def bank(self,o):
        if o not in self.banks:self.banks[o]=M.Tracks(o,self.first,self.last,self.cuts)
        return self.banks[o]
    def camera(self,f):
        cam=next((c for t,c in reversed(self.marks) if t<=f),self.sc.camera)
        return M.Camera(cam,self.bank(cam),self.bank(cam.data),f)
    def focus(self,c,p,fstop):
        cam=c.ob.data
        if not c.usable or cam.dof.focus_object:return
        z=(c.p-p).dot(c.q@Z)
        if z<.18:return
        cam.dof.use_dof=True
        cam.dof.aperture_blades=8
        cam.dof.aperture_fstop=fstop
        c.d.push('dof.focus_distance',c.f,(z,),(cam.dof.focus_distance,))
    def probe(self,p,c,j,names):
        self.rep['checks'].append(dict(frame=c.f,shot=j,role=p.r.kind,uv={
             n:rounded(c.uv(p.at(n))) for n in names}))
    def finish(self):
        self.rep['parameters']=sum(b.commit() for b in self.banks.values())
        self.sc[TAG]=VERSION
        self.rep['new_objects']=len(self.col.objects)
        return self.rep


# --- S59: a forearm landing, not a wrist held up to the lens -----------------

def supported_chain(root,e,w,L,D,eh,wh,seed):
    """The elbow and wrist lie on two distinct parallel support surfaces.
    Intersect an elbow sphere and a forearm sphere with these surfaces, then
    minimize the angular discrepancy to the physical shoulder/elbow silhouette.
    This avoids arbitrary wrist offsets and preserves both rest lengths."""
    a=eh-height(root)
    a=clamp(a,-.956*L,.956*L)
    b=wh-height(root)-a
    b=clamp(b,-.938*D,.938*D)
    le=sqrt(max(1.e-7,L*L-a*a))
    lw=sqrt(max(1.e-7,D*D-b*b))
    v=unit((e-root)-N*(e-root).dot(N),Y)
    def error(k,j):
        u=Quaternion(N,k*.039)@v
        elbow=root+N*a+u*le
        chord=w-elbow
        aim=unit(chord-N*chord.dot(N),T)
        d=Quaternion(N,.066*j)@aim
        wrist=elbow+N*b+d*lw
        area=landing_edge(wrist.y)-(wrist-ORIGIN).dot(T)
        clearance=landing_edge(elbow.y)-(elbow-ORIGIN).dot(T)
        score=((wrist-w).length/.048)**2+((elbow-e).length/.056)**2
        score+=(max(.031-area,0.)/.018)**2+(max(.019-clearance,0.)/.021)**2
        score+=.023*j*j+.0029*k*k
        score+=max(0.,-d.dot(u)-.714)**2*119.
        if seed is not None:score+=((seed-elbow).length/.105)**2
        return score,k,j,elbow,wrist
    # Continuous refinement avoids a one-lattice-step pop as the arm unloads.
    best=min((error(k,j) for k in range(-17,18) for j in range(-5,6)),key=lambda row:row[0])
    for step in (.5,.25,.125,.0625,.03125):
        _,k,j,_,_=best
        best=min((error(k+i*step,j+l*step) for i in (-1,0,1) for l in (-1,0,1)),key=lambda row:row[0])
    result=best[3:]
    return result


def slap(p,c,rest,pad,seed,C):
    f=p.f
    pressure=beat(f,2808.5,2811.5,2818.,2823.)
    support=beat(f,2808.,2811.,2819.,2825.)
    release=ease(f,2817.,2824.)
    rebound=exp(-((f-2811.2)/1.67)**2)
    if support<.001:return None
    # The deltoid rolls back. Its joint sits lower than the sternum, but not in stone.
    move_joint(p,'Clavicle.R',(T*(-.026)+Y*.028+N*.006)*support)
    move_joint(p,'Clavicle.L',(T*.004+Y*.021+N*.009)*support)
    r,e,w,a,b=upper_arm(p,-1)
    base=p.rot('Hand.R')
    we=surface(rest,298.+2.*release,121.+13.*release,.035)
    ep=surface(rest,218.,194.+13.*release,.064)
    high=surface(rest,331.,52.,.035)
    wrist_tilt=unit(unit(high-we-N*(high-we).dot(N))-N*(.073-.027*release))
    down=Quaternion(wrist_tilt,radians(-6.7+3.1*rebound-3.4*release))@(-N)
    # The filmed palm is facing the breach; the dorsal cuff meets concrete first.
    p.wrist(-1,wrist_tilt,down)
    p.fingers(-1,(.051+.043*rebound,.061,.107,.166,.248),6.94)
    raw=pad.posed(p,True)
    h=scalar(raw-np.asarray(w),N)
    thickness=clamp(float(-np.percentile(h,.82)),.021,.061)
    target=thickness+.00115-.0008*rebound
    we+=N*(target-height(we))
    pose=p.rot('Hand.R')
    elbow,wrist=supported_chain(r,ep,we,a,b,.056+.004*rebound,target,seed)
    p.ik(-1,False,wrist,elbow,pressure,keep_tip=True)
    # The cuff is narrower than the hand, so it catches a different band of light.
    bend(p,'Forearm.R',unit(p.at('Hand.R')-p.at('Forearm.R')),17.5*pressure)
    p.rotate('Hand.R',base.slerp(pose,pressure))
    # Return the five digit chains to the untouched recovery pose.
    old=p.r.pose(f)
    for name in digits(-1):
        p.setq(name,old.local(name).slerp(p.local(name),pressure))
    # The opposite forearm remains below the aperture until the guard rises.
    root,ee,ww,ll,dd=upper_arm(p,1)
    pole=ee+T*.021-Y*.056+N*.034
    target_l=ww+T*.034-Y*.043
    p.ik(1,False,target_l,pole,support*.84,keep_tip=True)
    # A pressure-induced lift of the clavicle must not tilt the cowl.
    if f in (2811,2814,2817,2821):
        pr=pad.posed(p,True)
        hh=scalar(pr-np.asarray(ORIGIN),N)
        C.rep['contacts'].append(dict(frame=f,part='Spider / R palm',skin_h_01_mm=round(1000*float(np.percentile(hh,1.)),3),
                    elbow_mm=round(1000*height(p.at('Forearm.R')),3),
                    wrist_mm=round(1000*height(p.at('Hand.R')),3),load=round(pressure,3)))
    return elbow


def cover(p,c):
    f=p.f
    urge=beat(f,2855.,2861.,2864.,2869.)
    tighten=beat(f,2873.,2878.,2886.,2896.)
    defense=beat(f,2901.,2904.,2907.,2913.)
    if max(urge,tighten,defense)<=.0001:return
    # Shift a little of the forced shrug toward the upper trapezius.
    for sd in (1,-1):
        tag=suf(sd)
        old=p.at('Hand'+tag)
        e=p.at('Forearm'+tag)
        q=p.rot('Hand'+tag)
        shift=(T*.072+N*.013+Y*.011)*(.91*urge+.31*tighten+.39*defense)
        if sd<0:shift*=.41
        move_joint(p,'Clavicle'+tag,shift)
        if sd==1:
            goal=old+(c.q@V((.039,.019,.006)))*urge
            pole=e+c.q@V((.033,.031,-.011))*urge+T*.014*tighten
            p.ik(sd,False,goal,pole,keep_tip=True)
            bend(p,'UpperArm.L',unit(p.at('Forearm.L')-p.at('UpperArm.L')),-5.7*urge)
            p.ik(sd,False,goal,pole,keep_tip=True)
            p.rotate('Hand.L',q)
            p.fingers(1,(.571,.631,.659,.724,.607),3.2,.686*urge+.247*tighten)
        else:
            goal=old+(c.q@V((.034,-.011,.018)))*urge
            p.ik(sd,False,goal,e+X*.029*urge,keep_tip=True)
            p.rotate('Hand.R',q)
            p.fingers(-1,(.131,.206,.289,.388,.264),6.,.741*urge)
    bend(p,'Head',c.q@Z,3.2*urge+1.9*defense)


def aftershock(C):
    if 0 not in C.cast:
        C.rep['warnings'].append('No unparented Spider-Man rig for contact')
        return
    rig=C.cast[0]
    rest=C.camera(2814)
    pad=Palm(C.sc,rig,-1,C.rep)
    seed=None
    for a,b,j in [(2806,2828,59),(2849,2918,61)]:
        for f in range(a,b+1):
            p=rig.pose(f)
            c=C.camera(f)
            if j==59:
                if rest.usable:seed=slap(p,c,rest,pad,seed,C)
                face=reference_face(p)
                pinch=beat(f,2808.,2811.,2819.,2826.)
                # Let the reveal breathe after the stop; keep the prone face and
                # the hand within one plausible depth envelope, not the distant glass.
                focus=face.lerp(p.at('Hand.R')+N*.037,.315*pinch)
                C.focus(c,focus,1.51)
                if c.usable:
                    c.write(l=c.l*.984)
                    bend(p,'Head',p.rot('Head')@X,-4.07*pinch)
            else:
                cover(p,c)
                C.focus(c,reference_face(p).lerp(p.at('Forearm.L'),.109),1.584)
            if f in (2811,2814,2818,2823,2852,2862,2883,2897,2904,2917):
                C.probe(p,c,j,['Head','UpperArm.R','Forearm.R','Hand.R','UpperArm.L','Forearm.L','Hand.L'])
            if p.dirty:p.write()


# --- S60: the low-angle reverse. Keep the slab pivot, web and contact pins. ----

def finger_strain(p,sd,pressure,peak,amount):
    """A short axial squeeze added to the authored, nonuniform finger poses.
    Flex from the distal pads, preserving thumb opposition and finger spread."""
    tag=suf(sd)
    d=unit(p.end('Hand'+tag)-p.at('Hand'+tag))
    rest=p.r.ob.data.bones['Hand'+tag]
    b=unit(rest.tail_local-rest.head_local)
    back=p.rot('Hand'+tag)@unit((-Y).cross(b))*sd
    hinge=unit(d.cross(back))
    for j,digit in enumerate(('Index','Middle','Ring','Little')):
        phase=(.158*j+.213*p.f)
        strength=(.81+.037*j)*pressure+peak*(.93-.12*j)+.093*pressure*cos(phase)
        for k,gain in enumerate((-.18,.816,.63),1):
            name=digit+'.0'+str(k)+tag
            bend(p,name,hinge,-gain*strength*amount)


def stone_relief(C,rock,clouds):
    """Chisel shallow undercuts for the digits, in the stone's own coordinates.

    The breakaway section is a closed chipped cylinder. Its first 37 rings
    run from the centre to the underside rim, then the next 6 climb the edge.
    Use all loaded contact samples, not just the anchor at the centre of the wrist.
    """
    data=rock.data
    if len(data.vertices)!=163*54 or data.shape_keys:
        C.rep['warnings'].append('Preserved a different stone mesh: '+rock.name)
        return
    xyz=S.points(data.vertices).astype(float)
    orig=xyz.copy()
    R=163
    out=xyz[:37*R]
    clean=[]
    for side,parts in clouds.items():
        if not parts:continue
        pad=np.concatenate(parts)
        good=(pad[:,2]>-.073)&(pad[:,2]<.347)&(abs(pad[:,1])<1.103)
        pad=pad[good]
        if not len(pad):continue
        # The rigid union of the middle load states makes one stable mould
        # in the concrete; no arbitrary per-frame geometry substitution.
        if len(pad)>9500:pad=pad[::int(np.ceil(len(pad)/9500))]
        x0,y0=np.min(pad[:,:2],axis=0)-.076
        x1,y1=np.max(pad[:,:2],axis=0)+.076
        hit=np.flatnonzero((out[:,0]>=x0)&(out[:,0]<=x1)&(out[:,1]>=y0)&(out[:,1]<=y1))
        if not len(hit):continue
        for a in range(0,len(hit),137):
            ids=hit[a:a+137]
            p=out[ids]
            dx=p[:,0,None]-pad[None,:,0]
            dy=p[:,1,None]-pad[None,:,1]
            # A rounded gouge around the fingers with a shorter shoulder
            # where the palm is merely resting instead of digging in.
            crown=np.max(pad[None,:,2]-26.71*(dx*dx+dy*dy),axis=1)
            wav=.004*np.sin(p[:,0]*141.)*np.cos(p[:,1]*197.)
            out[ids,2]=np.maximum(p[:,2],np.minimum(.243,crown-.0019+wav))
        clean.append(dict(hand=suf(side),samples=len(pad),footprint=len(hit),
                    maximum_pad_mm=round(float(pad[:,2].max())*1000,2)))
    if not clean:return
    # Prevent side hinge rings in the existing rock from folding inside out.
    for ring in range(37,43):
        prev=xyz[(ring-1)*R:ring*R,2]
        line=xyz[ring*R:(ring+1)*R,2]
        line[:]=np.maximum(line,prev+.007)
    moved=xyz[:,2]-orig[:,2]
    if float(moved.max())<.0017:return
    # A named editable shape key doubles as a direct before/after control.
    rock.shape_key_add(name='As cast',from_mix=False)
    relief=rock.shape_key_add(name='Load   /   torn finger recesses',from_mix=False)
    relief.data.foreach_set('co',S.mem(xyz))
    relief.value=1.
    rock.data.update()
    C.rep['relief']={'changed':int((moved>.0005).sum()),'depth_mm':round(float(moved.max()*1000),2),
                     'hands':clean,'object':rock.name}
    return


def arm_load(p,sd,c,f,strain):
    tag=suf(sd)
    onset=2833 if sd==-1 else 2836
    bear=beat(f,onset-1.55,onset+1.,2845.,2847.)
    reach=beat(f,onset-2.55,onset+1.68,2843.,2847.)
    if max(bear,reach)<.001:return
    sh,e,w,L,D=upper_arm(p,sd)
    hand=p.rot('Hand'+tag)
    # The clamped wrist is a positional constraint, not a shoulder target:
    # let the shoulder girdle float up as the body takes the falling weight.
    axis=unit(w-sh)
    side=V((0.,sd,0.))
    pull=(.021*reach+.021*strain)*axis
    shift=(pull+side*.023*reach+Z*(.019*reach+.009*strain)+X*.019*strain)
    move_joint(p,'Clavicle'+tag,shift)
    # The exposed elbow bows out and back to form a load-bearing arc instead of
    # remaining locked as a straight column. The same point on the slab is fixed.
    new=p.at('UpperArm'+tag)
    chord=unit(w-new)
    d=(w-new).length
    if d>L+D-.001:
        move_joint(p,'Clavicle'+tag,chord*(d-L-D+.003))
    pole=e+(c.q@V((sd*(.039*reach+.016*strain),-.018*reach,.153*reach)))
    p.ik(sd,False,w,pole,keep_tip=True)
    fore=p.rot('Forearm'+tag)
    upper_dir=unit(p.at('Forearm'+tag)-p.at('UpperArm'+tag))
    bend(p,'UpperArm'+tag,upper_dir,sd*(5.3*reach+6.4*strain))
    p.rotate('Forearm'+tag,fore)
    bend(p,'Forearm'+tag,unit(w-p.at('Forearm'+tag)),-sd*(7.53*reach+2.6*strain))
    p.rotate('Hand'+tag,hand)
    finger_strain(p,sd,bear,strain*bear,3.64)


def lift(C):
    if 1 not in C.cast:
        C.rep['warnings'].append('Preserved non-FK slab actor')
        return
    rig=C.cast[1]
    rock=next((o for o in C.sc.objects if o.type=='MESH' and 'block | 01 • fractured' in label(o.name)),None)
    sockets={sd:next((o for o in C.sc.objects if label(o.name)=='socket | '+suf(sd)[1].lower()),None) for sd in (-1,1)}
    clouds={-1:[],1:[]}
    samples={sd:Palm(C.sc,rig,sd,C.rep) for sd in (-1,1)}
    # Take a few true stone transforms. The section is already animated in the source
    # scene, including its attached fragments and steel. Never retime this action.
    transforms={}
    for f in (2836,2838,2840,2841,2843,2845):
        frame(C.sc,f)
        transforms[f]=(rock.matrix_world.inverted_safe().copy() if rock else None,
                 {sd:q.matrix_world.translation.copy() for sd,q in sockets.items() if q})
    for f in range(2829,2849):
        c=C.camera(f)
        p=rig.pose(f)
        strain=beat(f,2836.,2840.3,2841.8,2845.1)
        hold=beat(f,2830.,2833.,2842.,2847.)
        # Let the neck stay high for a fraction of the pull, then fall in behind it.
        nod=-8.9*strain+3.3*beat(f,2841.7,2843.,2844.,2846.5)
        bend(p,'Neck',p.rot('Head')@X,.34*nod)
        bend(p,'Head',p.rot('Head')@X,.66*nod)
        bend(p,'Head',p.rot('Head')@Z,5.4*hold)
        for sd in (-1,1):
            original=p.at('Hand'+suf(sd))
            arm_load(p,sd,c,f,strain)
            if f in transforms:
                local,goals=transforms[f]
                hand=p.at('Hand'+suf(sd))
                residual=(hand-goals[sd]).length if sd in goals else (hand-original).length
                C.rep['contacts'].append(dict(frame=f,part='Hulk / socket '+suf(sd),wrist_pin_mm=round(residual*1000,4)))
                if local is not None and f>=2838:
                    world=samples[sd].posed(p)
                    pack=np.asarray(local)
                    clouds[sd].append(world@pack[:3,:3].T+pack[:3,3])
        if f in (2831,2837,2841,2845,2848):
            C.probe(p,c,60,['Head','UpperArm.R','Forearm.R','Hand.R','UpperArm.L','Forearm.L','Hand.L'])
        if c.usable:
            target=(p.at('Hand.R')+p.at('Hand.L'))*.5
            focus=p.skull().lerp(target,.51*hold+.22)
            C.focus(c,focus,1.64)
            # Open above the hands at peak extension and return to the authored
            # optical centre for the foreground occlusion.
            c.d.push('shift_y',f,(c.sy-.0038*strain,),(c.ob.data.shift_y,))
            c.write(l=c.l*(1.+.016*strain))
        if p.dirty:p.write()
    if rock is not None:stone_relief(C,rock,clouds)
    else:C.rep['warnings'].append('No enrolled breakaway mesh')


# --- S62–65: support the pressure cage on the mask and in the two gloves. ----

def pin(c,f,p,s,C):
    # Pivot *about* the active index and thumb tips, not about the wrist.
    # Rolling about this line fixes the two principal skin contacts exactly.
    lock=beat(f,2950.,2964.,2993.,3013.)+.71*beat(f,3054.,3065.,3094.,3131.)
    if lock<.0001:return
    cap=p.end('Index.03.L')
    base=p.end('Thumb.03.L')
    axis=unit(cap-base)
    cuff=p.at('Hand.L')
    shoulder,elbow,hand,L,D=upper_arm(p,1)
    # Small transverse shifts become pronounced with the macro 58 mm lens.
    # Choose the roll direction that opens the far gap and lets the glove show.
    aid=beat(f,2964.,2975.,2979.,2994.)+.72*beat(f,3061.,3074.,3081.,3105.)
    desired=c.q@V((-.053,.018,-.013))
    cross=axis.cross(cuff-cap)
    amount=clamp(cross.dot(desired)/max(.029,cross.length_squared),-.075,.075)*lock
    a=amount*(.726+.241*aid+.045*sin(.171*f))
    turn=Quaternion(axis,a)
    target=cap+turn@(cuff-cap)
    if (target-shoulder).length>L+D-.003:
        move_joint(p,'Clavicle.L',unit(target-shoulder)*min(.065,(target-shoulder).length-L-D+.004))
    q=p.rot('Hand.L')
    pole=elbow+c.q@V((-.037,-.056,-.013))*lock
    p.ik(1,False,target,pole,keep_tip=True)
    p.rotate('Hand.L',turn@q)
    # Two independent red gloves remain coupled to their respective contact
    # patches. The later shot switches the right glove to the dorsal brace.
    for sd in (-1,1):
        k='Hand'+suf(sd)
        w=s.at(k)
        r=s.rot(k)
        contact=cap if sd<0 else base
        bias=(.93 if sd<0 else .54)
        adv=Quaternion(axis,a*bias)
        to=contact+adv@(w-contact)
        # Roll the right glove up onto the higher side of the dorsal cuff.
        # A rigid turn around the metacarpal axis preserves the existing grip.
        if sd<0:
            lng=unit(p.end('Hand.L')-target)
            center=target+lng*.118
            direction=lng.cross(to-center)
            arc=clamp(direction.dot(c.q@V((.039,.013,.038)))/max(.013,direction.length_squared),-.181,.181)
            step=Quaternion(lng,arc*lock)
            to=center+step@(to-center)
            adv=step@adv
        else:
            to+=c.q@V((-.021,-.017,-.004))*lock
        elbow=s.at('Forearm'+suf(sd))
        pole=elbow+c.q@V((-.018 if sd<0 else -.036,-.039,.014))*lock
        s.ik(sd,False,to,pole,keep_tip=True)
        s.rotate(k,adv@r)
        finger_strain(s,sd,lock,aid,2.31 if sd<0 else 3.19)
    # The central pads compress almost imperceptibly between the fixed contacts.
    transverse=unit(p.at('Index.01.L')-p.at('Little.01.L'))
    for j,name in enumerate(('Middle','Ring','Little')):
        b=name+'.02.L'
        bend(p,b,transverse,(-.64-.107*j)*aid)
    if f in (2963,2977,2995,3069,3074,3091,3118):
        C.rep['contacts'].append(dict(frame=f,part='Pressure / immobilized temple and jaw',
              index_drift_mm=round(1000.*(p.end('Index.03.L')-cap).length,4),
              thumb_drift_mm=round(1000.*(p.end('Thumb.03.L')-base).length,4),
              wrist_change_mm=round(1000.*(p.at('Hand.L')-cuff).length,3)))



def wrist_inlay(C):
    """Unify the separate hand and arm volumes at the loaded wrist. Probe
    the actual authored geometry along transverse sections and build one
    continuous native skin, dual-weighted over the ulnar bend. No component
    of the original hand meshes or contact keys is removed.
    """
    from mathutils.bvhtree import BVHTree
    if 1 not in C.cast:return
    rig=C.cast[1]
    cast=[o for o in C.sc.objects if bound_to(o,rig)]
    arm=next((o for o in cast if 'sculpted musculature' in label(o.name)),None)
    palm=next((o for o in cast if 'sculpted hand.l' in label(o.name)),None)
    if not arm or not palm:
        C.rep['warnings'].append('No enrolled left-hand pair; wrist seam unchanged')
        return
    if not palm.data.materials or 'H2 / dermis' not in palm.data.attributes:
        C.rep['warnings'].append('Wrist without H2 colour field; preserved')
        return
    B=rig.ob.data.bones['Hand.L']
    at=B.head_local.copy()
    axis=unit(B.tail_local-at)
    dorsal=unit((-Y).cross(axis))
    across=unit(axis.cross(dorsal))
    sections=67
    sides=84
    t=np.linspace(-.243,.144,sections)
    a=np.arange(sides)*2.*pi/sides
    ring=np.cos(a)[:,None]*np.asarray(dorsal)+np.sin(a)[:,None]*np.asarray(across)
    centers=np.asarray(at)[None,:]+t[:,None]*np.asarray(axis)
    span=(sections,sides)
    radius=np.zeros(span,'f')
    skin=np.zeros(span+(4,),'f')
    skin[:]=(.078,.118,.064,1.)
    hits=[]
    for ob in (arm,palm):
        data=ob.data
        v=S.points(data.shape_keys.reference_key.data if data.shape_keys else data.vertices)
        # Existing H2 sculpt keys are anatomical correctives, not face expression.
        if data.shape_keys:
            ref=v.copy()
            for k in data.shape_keys.key_blocks:
                if k.name.startswith('H2 / ') and k.value>.0001 and len(k.data)==len(v):
                    v+=(S.points(k.data)-ref)*k.value
        # Restrict the BVH to a 32 cm radius around the left wrist.
        data.calc_loop_triangles()
        tri=np.empty((len(data.loop_triangles),3),'i')
        data.loop_triangles.foreach_get('vertices',tri.ravel())
        local=v-np.asarray(at)
        along=local@np.asarray(axis)
        near=(along>-.286)&(along<.217)&((local*local).sum(axis=1)-along*along<.321**2)
        region=tri[near[tri].all(axis=1)]
        if not len(region):continue
        ids,index=np.unique(region.ravel(),return_inverse=True)
        tree=BVHTree.FromPolygons(v[ids].tolist(),index.reshape(-1,3).tolist(),all_triangles=True)
        attr=data.attributes.get('H2 / dermis')
        if attr:
            field=np.empty((len(data.vertices),4),'f')
            attr.data.foreach_get('color',field.ravel())
            palette=field[region].mean(axis=1)
        else:palette=None
        count=0
        for j,pt in enumerate(centers):
            if (ob==arm and t[j]>.081) or (ob==palm and t[j]<-.085):continue
            for i,ray in enumerate(ring):
                hit,no,face,distance=tree.ray_cast(V(pt),V(ray),.247)
                if face is None or distance is None or distance<.025 or distance<=radius[j,i]:continue
                count+=1
                radius[j,i]=distance
                if palette is not None:skin[j,i]=palette[face]
        hits.append(count)
    if (radius>.025).mean()<.95:
        C.rep['warnings'].append('Incomplete transverse survey; preserved original wrist')
        return
    missing=radius<.024
    radius[missing]=.089
    # Round off a notch where the two anatomical shells cross, then taper
    # each end several millimetres *inside* the loaded skin.
    def smooth(src,rounds):
        for i in range(rounds):
            y=(np.roll(src,1,axis=1)+np.roll(src,-1,axis=1)+2.*src)*.25
            y[1:-1]=(src[2:]+src[:-2]+2.*y[1:-1])*.25
            src=y
        return src
    # Radial rays can hit the articulated thumb instead of the metacarpals.
    # Exclude that outlying skin before blending, and bury the non-dorsal
    # section inside the flexor volume rather than bridging a finger gap.
    width=np.interp(t,[-.243,-.152,-.069,.0,.054,.114,.144],
                       [.157,.149,.134,.119,.112,.104,.095])
    radius=np.minimum(radius,width[:,None]+.006*np.sin(a)[None,:]**2)
    profile=smooth(radius.copy(),21)
    colour=smooth(skin.copy(),11)
    u=np.broadcast_to(t[:,None],span)
    front=np.broadcast_to(np.cos(a)[None,:],span)
    v=np.broadcast_to(np.sin(a)[None,:],span)
    edge=S.ease
    g=S.gaussian
    taper=edge(u,-.217,-.136)*edge(u,.121,.073)
    dorsal_crest=edge(front,.079,.508)
    # A single carpal plane arcs into the hand, with subtle extensor and
    # tendon definition. The volar face stays inside the thumb volume.
    profile=(.48*profile+.52*np.maximum(profile,radius))
    bulk=.0116*g(u+.012,.096)*(.63+.37*front)
    line=(.0024*g(v+.16-.392*u,.09)+.0018*g(v-.21-.379*u,.086)
           -.0023*g(v-.062+.492*u,.092))*dorsal_crest*g(u-.012,.147)
    seam=.0015*g(u+.049+.019*v,.007)+.0011*g(u+.062+.015*v,.0063)
    out=profile+bulk+line-seam
    interior=radius*(.472+.326*dorsal_crest)
    out=out*taper*dorsal_crest + interior*(1.-taper*dorsal_crest)
    xyz=centers[:,None,:]+out[:,:,None]*ring[None,:,:]
    # The lower edge is closed to itself so the section casts proper shadows.
    ids=np.arange(sections*sides).reshape(span)
    a0=ids[:-1];a1=np.roll(a0,-1,axis=1)
    faces=np.stack([a0,a1,a1+sides,a0+sides],axis=-1).reshape(-1,4).tolist()
    faces.append(ids[0,::-1].tolist());faces.append(ids[-1].tolist())
    mesh=bpy.data.meshes.new(mark('Carpal bridge • unbroken dermis'))
    mesh.from_pydata(xyz.reshape(-1,3).tolist(),[],faces)
    mesh.materials.append(palm.data.materials[0])
    mesh.update()
    for face in mesh.polygons:face.use_smooth=True
    def attr(name,kind,prop,x):
        a=mesh.attributes.new(name,kind,'POINT')
        a.data.foreach_set(prop,S.mem(x))
    colour[:,:,:3]*=(.992-.071*np.maximum(.0,-line/.0031)-.061*seam/.00155)[:,:,None]
    colour[:,:,3]=1.
    attr('H2 / rest m','FLOAT_VECTOR','vector',xyz)
    attr('H2 / dermis','FLOAT_COLOR','color',colour)
    attr('H2 / oil','FLOAT','value',.391+.032*front+.021*v)
    attr('H2 / relief','FLOAT','value',.408+.051*front+.016*v)
    o=bpy.data.objects.new(mesh.name,mesh)
    C.col.objects.link(o)
    o.parent=rig.ob
    groups=[o.vertex_groups.new(name=k) for k in ('Forearm.L','Hand.L')]
    w=edge(t,-.133,.086)
    for j,row in enumerate(ids):
        for k,weight in enumerate((1.-w[j],w[j])):
            if weight>1.e-5:groups[k].add(row.tolist(),float(weight),'REPLACE')
    md=o.modifiers.new('Compression / interpolated wrist','ARMATURE')
    md.object=rig.ob
    md.use_deform_preserve_volume=True
    tighten=g(u+.018,.074)*edge(front,-.09,.31)
    ridge=tighten*(.0036+1.1*line)
    delta=ring[None,:,:]*ridge[:,:,None]
    keyshape(C,o,'Retinaculum • tendon slide',xyz.reshape(-1,3),delta.reshape(-1,3),
        [(2919,.13),(2946,.238),(2959,.609),(2977,.984),(2996,.72),(3010,.812),
         (3025,.43),(3043,.33),(3061,.784),(3074,.923),(3097,.78),(3131,.667)])
    C.rep['carpal_bridge']=dict(mesh=o.name,vertices=len(mesh.vertices),survey=hits,rings=sections)


def pressure(C):
    if not all(k in C.cast for k in (0,1)):
        C.rep['warnings'].append('Paired contact skipped; missing FK double')
        return
    for f in range(2919,3132):
        c=C.camera(f)
        s=C.cast[0].pose(f)
        h=C.cast[1].pose(f)
        j=62 if f<2955 else 63 if f<3013 else 64 if f<3060 else 65
        pin(c,f,h,s,C)
        if j in (63,65):
            # Focus travels with the breathing mask and the loaded contact patch.
            iris=relation(s,'Head',(.047,-.146,1.677))
            knuckle=h.at('Index.01.L')
            point=iris.lerp(knuckle,.358 if j==63 else .282)
            C.focus(c,point,1.73 if j==63 else 1.941)
            if c.usable:
                c.write(l=c.l*(.971 if j==63 else .983))
                dx=-.021 if j==63 else -.010
                c.d.push('shift_x',f,(c.sx+dx,),(c.ob.data.shift_x,))
        elif j==62:
            C.focus(c,h.skull().lerp(h.at('Hand.L'),.27),2.07)
        elif j==64:
            C.focus(c,h.skull().lerp(s.skull(),.49),2.11)
        if f in (2933,2955,2977,2994,3025,3074,3110):
            C.probe(h,c,j,['Forearm.L','Hand.L','Index.01.L','Index.03.L','Thumb.03.L'])
        if s.dirty:s.write()
        if h.dirty:h.write()


# --- Corrective volumes. Every displacement is in true armature rest space. ----

def keyshape(C,o,name,p,delta,curve):
    span=float(np.max(np.linalg.norm(delta,axis=1)))
    if span<.00018 or not np.isfinite(span):return
    if span>.044:delta=delta*(.044/span)
    me=o.data
    if not me.shape_keys:o.shape_key_add(name='Rest',from_mix=False)
    if not me.shape_keys.use_relative:return
    key=o.shape_key_add(name=mark(name),from_mix=False)
    key.relative_key=me.shape_keys.reference_key
    key.data.foreach_set('co',S.mem(p+delta))
    for f,x in curve:
        key.value=x
        key.keyframe_insert(data_path='value',frame=f)
    # Do not modify timing on the underlying jaw, face or costume channels.
    act=key.id_data.animation_data
    if act and act.action:
        path=key.path_from_id('value')
        for fc in act.action.fcurves:
            if fc.data_path!=path:continue
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    me.update()
    C.rep['shapes'].append(dict(object=o.name,key=key.name,mm=round(1000*min(span,.044),3)))


def suit_delta(p):
    # Keep the collar, web and shoulder panels on the same field. A rounded
    # posterior shoulder folds down under the body's mass while the biceps roll.
    x,y,z=p.T
    a=np.abs(x)
    sg=np.sign(x)
    q=p.copy();q[:,0]=a
    t,centre,r=S.arm_field(q)
    g=S.gaussian
    edge=S.ease
    shoulder=g(a-.213,.071)*g(z-1.466,.086)
    roll=g(a-.171,.072)*g(z-1.448,.102)
    stretch=g(t-.147,.127)*edge(a,.17,.24)*edge(r,.156,.076)
    bound=edge(z,1.302,1.41)*edge(z,1.564,1.507)
    fold=g(z-1.481+.214*(a-.21)-.19*y,.012)*g(a-.212,.047)
    # Ease the triangular high point across the outer border of the deltoid.
    delta=p*0.
    delta[:,2]=-bound*(.0161*shoulder*edge(z,1.421,1.516)+.0029*fold)
    delta[:,0]=sg*bound*(.0098*roll-.0044*shoulder+.00088*fold)
    delta[:,1]=-y*.057*shoulder
    thick=(q-centre)*(.079*stretch)[:,None]
    thick[:,0]*=sg
    delta+=thick
    delta[:,1]-=y*.029*shoulder
    delta[:,2]+=.0062*stretch*g(t-.111,.091)
    # The sternum does not slide up with the loaded external clavicle.
    delta[:,1]-=.0037*edge(y,.006,-.09)*g(z-1.368,.082)*g(a-.113,.051)
    return delta


def muscle_delta(p,slab):
    # A-rest landmarks of the full-size rig, not points in a film image.
    x,y,z=p.T
    a=np.abs(x);sg=np.sign(x)
    edge=S.ease
    g=S.gaussian
    front=-y-.02
    u=.7547096*(a-.456)-.656059*(z-2.226)
    h=.656059*(a-.456)+.7547096*(z-2.226)
    t=.642788*(a-.87109)-.766044*(z-1.86517)
    w=.766044*(a-.87109)+.642788*(z-1.86517)
    dp=p*0.
    radius=np.maximum(.055,np.hypot(front,h))
    angle=np.arctan2(front,h)
    under=edge(front,-.019,-.111)
    head=g(u-.058,.145)*edge(h,-.086,.08)
    bicep=g(u-.306,.157)*(1.-.4*under)
    casing=g(u-.336,.123)*under
    insertion=g(u-.211+.046*np.cos(angle*2.),.027)*g(h-.043,.091)
    # The right and left shoulders have different phases in the lift.
    delta=(.0187*head+.022*bicep+.0138*casing-.0062*insertion)
    delta*=edge(a,.348,.504)*edge(u,.543,.434)*edge(radius,.022,.097)
    if not slab:delta*=.56
    dp[:,0]+=.656059*sg*h*delta/radius
    dp[:,2]+=.75471*h*delta/radius
    dp[:,1]-=front*delta/radius
    # Flexor fan runs into a sharper tendon at the compressed wrist.
    radius=np.maximum(.043,np.hypot(front,w))
    side=np.arctan2(w,front)
    ridge=g(t-.197,.159)
    bands=g(t-.342,.149)*edge(w,-.081,.069)
    groove=g(w+.028-.16*(t-.26),.011)*g(t-.261,.131)
    d=(.0142*ridge+.0039*bands*np.cos(side*6.-.927*t)-.0032*groove)
    d*=edge(t,-.013,.088)*edge(t,.443,.39)*edge(radius,.021,.073)
    if not slab:d*=edge(x,0.,.362)*1.24
    dp[:,0]+=.766044*sg*w*d/radius
    dp[:,2]+=.642788*w*d/radius
    dp[:,1]-=front*d/radius
    if slab:
        # Lift upper chest into the gap that opens below the armpit.
        c=g(a-.235,.171)*g(z-2.14-.109*(a-.221),.126)*edge(y,-.062,-.191)
        dp[:,1]-=.0129*c
        dp[:,2]+=.0091*c
    return dp


def hand_delta(p):
    # Insertion of four extensor tendons on the back of the broad left hand.
    # Keep the gripping fingertips and the palmar depth immovable.
    x,y,z=p.T
    g,edge=S.gaussian,S.ease
    t=(x-1.1584)*.642788-(z-1.52275)*.766044
    a=(x-1.1584)*.766044+(z-1.52275)*.642788
    h=edge(a,.013,.062)*edge(t,-.04,.067)*edge(t,.327,.191)
    seam=x*0.
    for j in range(4):
        pos=(j-1.5)*(.026+.122*t)-.014
        seam+=g(y-pos,.012)*(1.-.109*j)-.68*g(y-pos-.012,.008)
    lift=h*(.0032+.0026*seam+.0021*g(t-.216,.024))
    d=np.column_stack((.766044*lift,.069*y*h,.642788*lift))
    return d


def contours(C):
    # Native shape controls on the same dynamic skin. Do not apply modifiers.
    processed=set()
    small=[(2806,.079),(2809,.274),(2811,.909),(2814,1.),(2819,.92),(2828,.434),
           (2848,.33),(2849,.33),(2857,.61),(2862,.878),(2869,.51),(2876,.69),
           (2885,.937),(2893,.512),(2907,.916),(2918,.46)]
    heavy=[(2829,.11),(2832,.36),(2835,.684),(2839,.919),(2842,1.),(2844,.741),(2846,.51),(2848,.17)]
    grip=[(2919,.03),(2945,.434),(2954,.699),(2970,.851),(2977,.973),(2987,.819),(3002,.972),
          (3013,.796),(3027,.878),(3043,.719),(3063,.961),(3074,1.),(3091,.842),(3131,.72)]
    for o in list(C.sc.objects):
        if o.type!='MESH' or o.library or o.data.library or len(o.data.vertices)<12:continue
        me=o.data
        if me.as_pointer() in processed or me.users>1:continue
        title=label(o.name)
        if C.take=='Aftershock':
            if 0 not in C.cast or not bound_to(o,C.cast[0]):continue
            if not S.item(o).startswith(('seamless athletic form','suit • raised','suit • fitted panel','crest •','embedded grit')):continue
            fn=suit_delta;sequence=small;tag='Cloth • load over deltoids'
        else:
            if 1 not in C.cast or not bound_to(o,C.cast[1]):continue
            if any(t in title for t in ('sculpted musculature','veins • deltoid','veins / deltoid')):
                fn=lambda pts:muscle_delta(pts,C.take=='Slab')
                sequence=heavy if C.take=='Slab' else grip;tag='Long head • load and release'
            elif 'sculpted hand' in title and C.take=='Pressure' and 'Hand.L' in o.vertex_groups:
                fn=hand_delta;sequence=grip;tag='Tension • extensor fan'
            else:continue
        processed.add(me.as_pointer())
        basis=me.shape_keys.reference_key.data if me.shape_keys else me.vertices
        v=S.points(basis)
        keyshape(C,o,tag,v,fn(v),sequence)
        if C.take=='Aftershock' and S.item(o)=='seamless athletic form':
            # Smooth only the two shoulder caps, *after* they have rolled.
            # A selective low-pass filter catches the two hard pinches produced by
            # dual-quaternion interpolation where opposing joint frames meet.
            x,y,z=v.T
            g=S.gaussian
            w=g(abs(x)-.212,.073)*g(z-1.459,.098)*S.ease(abs(x),.087,.133)
            zone=o.vertex_groups.new(name='Compression / folded shoulders')
            ix=np.rint(w*16.).astype('i')
            for k in range(1,17):
                ids=np.flatnonzero(ix==k)
                if len(ids):zone.add(ids.tolist(),float(k)/16.,'REPLACE')
            md=o.modifiers.new('Compression / shoulder rollover','SMOOTH')
            md.factor=.637
            md.iterations=29
            md.vertex_group=zone.name
            # Keep the final Catmull-Clark pass after the smoothing step.
            mods=list(o.modifiers)
            arm=max((i for i,m in enumerate(mods) if m.type=='ARMATURE'),default=-1)
            if hasattr(o.modifiers,'move') and arm>=0 and arm<len(mods)-2:o.modifiers.move(len(mods)-1,arm+1)


# --- Lighting and atmosphere. No screen-space inputs or compositor changes. ---

def light(C,title,shots,P,Q,color,size,watts,angle=117.):
    ob=A.lamp(C.col,A.ALL,mark(title),P,Q,1.,color,size)
    ob.data.spread=radians(angle)
    if isinstance(watts,(int,float)):
        ob.data.energy=float(watts)
    else:
        for t,e in watts:
            ob.data.energy=e
            ob.data.keyframe_insert(data_path='energy',frame=t)
        hold(ob.data,'energy')
    gate(ob,[TAKES[j] for j in shots])
    C.rep['lights'].append(ob.name)
    return ob


def fog(C,title,shot,tint,density,glow,centre,radius,drift,freq=3.34,power=1.77):
    # A shaded cloud on a closed oblate volume. Both internal weather and
    # domain move in world space. The lighter particles scatter sky light.
    name=mark(title)
    A.volume(name,tint,glow,density,fall=power)
    tree=A.MAT[name].node_tree
    b=S.Nodes(tree)
    vol=tree.nodes['Dust in suspension']
    vol.inputs['Anisotropy'].default_value=.17
    vol.inputs['Color'].default_value=A.rgb(tint)
    co=tree.nodes['Beam domain'].outputs['Generated']
    pattern=b.node('TexNoise','Wind • clumps of stone flour')
    pattern.noise_dimensions='4D'
    b.put(pattern,'Vector',co)
    b.put(pattern,'Scale',freq)
    b.put(pattern,'Detail',3.731)
    b.put(pattern,'Roughness',.681)
    a,z=TAKES[shot]
    for f,w in ((a,.149),(z,.761)):
        pattern.inputs['W'].default_value=w
        pattern.inputs['W'].keyframe_insert(data_path='default_value',frame=f)
    field=b.smooth(pattern.outputs['Fac'],.33,.667,.174,1.73,'Ash pockets')
    field=b.mul(tree.nodes['Photometric rolloff'].outputs[0],field)
    for mult in ('Emission Strength · local','Density · local'):
        b.put(tree.nodes[mult],0,field)
    b.finish(tree.nodes['Volume only'])
    mist=A.mist(C.col,A.ALL,name,centre,radius)
    for f,p,s in drift:
        mist.location=V(centre)+V(p)
        mist.scale=(s,s,s) if isinstance(s,(float,int)) else s
        for k in ('location','scale'):
            mist.keyframe_insert(data_path=k,frame=f)
    hold(mist,'location','scale')
    gate(mist,[TAKES[shot]])
    C.rep['dust'].append(name)
    return mist


def glass_chips(C):
    # Tiny drifting angular stones; one keyed batch per eddy. Nothing rendered
    # as sprites and no billboards. Leave the mask and wrist area largely clear.
    rng=Random(5371)
    U=rng.uniform
    palette=[mark('Mica'),mark('Slate'),mark('Putty')]
    for name,tint in zip(palette,('817f75','3f484c','b9b09c')):
        A.mat(name,tint,.64,.043)
    for i in range(5):
        batch=A.Batch(C.col,mark('Fines • '+str(i+1)))
        for _ in range(33):
            s=U(.00053,.00267)
            pos=V((U(-.13,.13),U(-.141,.143),U(-.039,.119)))
            k=len(batch.v)
            batch.push(pos+V(q)*s for q in [(-1.,-.55,.0),(1.,-.511,.13),(.0,1.,-.367),(.234,.016,1.)])
            colour=rng.choice(palette)
            for poly in ((0,2,1),(1,3,0),(2,3,1),(0,3,2)):
                batch.poly(tuple(k+j for j in poly),colour)
        o=batch.finish()
        base=ORIGIN-T*U(.095,.533)+Y*U(.131,.394)+N*.056
        f=2808+i
        for dt in (0,1,3,6,10,14,19,23):
            t=dt/24.
            o.location=base+N*max(-.126,t*(1.91+.109*i)-4.11*t*t)+Y*(.517*t)-T*(.439*t)
            o.rotation_euler=(.262*dt,.119*dt,-.127*dt)
            o.scale=(.01 if dt==0 else (.517+.096*t),)*3
            for k in ('location','scale','rotation_euler'):o.keyframe_insert(data_path=k,frame=f+dt)
        hold(o,'location','scale','rotation_euler')
        gate(o,[(f,2828)])


def impact_weather(C):
    # The shoulder, chest and open palm see cool skylight and a broken-window
    # return, while the edge of the slab catches a weaker, warmer reflection.
    light(C,'59 • finger rake',[59],(.08,1.18,1.437),(.177,.307,.561),
        (.656,.844,.957),(.514,.981),8.92,98.)
    light(C,'59 • torn aperture',[59],(.641,-.751,1.763),(.32,-.38,.57),
        (1.,.861,.704),(.526,.497),21.71,81.)
    light(C,'59 • rim behind slab',[59],(.666,-.898,.516),(.367,-.315,.587),
        (.744,.957,1.),(.411,.279),11.16,79.)
    fog(C,'59 • impact, heavy chalk',59,'8496a2',.441,.109,(.083,.462,.953),
        (.667,.523,.471),[(2806,(-.124,.163,-.071),.035),(2809,(-.04,.087,-.025),.401),
        (2812,(-.06,.033,.084),.864),(2815,(-.116,.011,.121),1.07),
        (2821,(-.184,-.027,.152),1.192),(2828,(-.331,-.061,.29),1.466)],3.996,1.44)
    fog(C,'59 • powdered lintel',59,'8095a5',.21,.109,(.472,-.501,.931),
        (.814,.49,.39),[(2806,(-.016,-.019,-.03),.68),(2811,(.019,.071,.044),.97),
        (2821,(-.007,.109,.123),1.19),(2828,(-.183,.174,.21),1.28)])
    # The near eye stays crisp as the forearms sweep in front of the focus mark.
    light(C,'61 • window at floor level',[61],(-.661,.404,.743),(.139,-.107,.592),
        (.431,.834,1.),(.964,.977),[(2849,7.16),(2862,14.51),(2874,9.19),(2883,6.6),
        (2886,2.91),(2894,5.97),(2899,11.651),(2905,3.1),(2918,3.779)],111.)
    light(C,'61 • second bounce',[61],(-.113,-1.18,1.19),(.093,-.108,.526),
        (.673,.821,1.),(.981,.654),[(2849,3.4),(2862,6.86),(2874,5.63),(2885,1.96),
        (2894,2.86),(2900,5.17),(2904,2.25),(2918,2.74)],109.)
    fog(C,'61 • settling flour',61,'80a2ac',.286,.096,(-.114,.388,.813),
        (.783,.944,.861),[(2849,(-.207,.086,.134),1.06),(2863,(.012,.032,.013),1.09),
        (2881,(.073,.119,-.047),.917),(2891,(.143,.023,.132),1.091),
        (2904,(.037,.09,.116),1.26),(2918,(-.137,.133,.153),1.419)],3.42,1.81)
    fog(C,'61 • shoulder pocket',61,'6892a1',.177,.068,(-.103,-.586,.64),
        (.66,.514,.538),[(2849,(-.116,.019,.048),.7),(2862,(.031,.051,.106),.964),
        (2874,(.11,.137,.158),.71),(2883,(.036,.111,.023),.317),
        (2894,(.178,.267,.173),.739),(2905,(.281,.131,.116),.763),(2918,(.291,.062,.198),1.06)])
    light(C,'59 • soft edge on navy panel',[59],(-.627,.81,.649),(-.008,.257,.515),
          (.373,.739,1.),(.46,.459),8.314,94.)
    light(C,'61 • powder sky',[61],(-.641,-.472,1.523),(-.117,-.033,.428),
          (.534,.831,1.),(.691,.813),[(2849,9.7),(2858,14.6),(2867,17.1),(2876,12.5),
          (2884,4.2),(2893,6.6),(2896,14.1),(2903,8.4),(2907,4.6),(2918,7.1)],105.)
    light(C,'61 • soft sweep across side',[61],(-.793,-.349,.791),(-.141,-.019,.394),
          (.349,.644,1.),(.373,.597),7.12,85.)
    # Metallic highlights on the folded textile come from shaped light, not
    # over-bright concentrated reflection on the raised forearm.
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        name=label(m.name)
        if not name.startswith(('r2 · s / structural knit','r2 · s / crimson','r2 · s / compression')):continue
        bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if bs:
            bs.inputs['Specular IOR Level'].default_value=.136
            bs.inputs['Sheen Weight'].default_value=.027
        dye=m.node_tree.nodes.get('Tailoring · main and inset')
        if dye and 'structural knit' in name:
            if not dye.inputs[1].is_linked:dye.inputs[1].default_value=(.008,.0468,.122,1.)
            if not dye.inputs[2].is_linked:dye.inputs[2].default_value=(.281,.012,.022,1.)
    glass_chips(C)


def lift_weather(C):
    # The overhead section has a colder exposure than the distant sky. Reduce
    # the hot arm rim without dropping the broad north light on the joinery.
    for o in C.sc.objects:
        if o.type!='LIGHT':continue
        name=label(o.name)
        for key,amp in (('window | sun rim',.295),('window | sensor fill',.641),
                        ('window | floor bounce',.648),('window | open sky',.739)):
            if key in name and not o.data.animation_data:o.data.energy*=amp
    if C.sc.world and C.sc.world.use_nodes:
        for n in C.sc.world.node_tree.nodes:
            if n.type!='VALTORGB' or len(n.color_ramp.elements)!=3:continue
            for e in n.color_ramp.elements:
                r,g,b,a=e.color
                e.color=(r*.678,g*.746,b*.808,a)
    # Increase the apparent size of the broad exterior key. Left biceps
    # pass close to the light path; the old source concentrated a hot sliver.
    for o in C.sc.objects:
        if o.type!='LIGHT' or o.data.type!='AREA':continue
        if 'window | sun rim' in label(o.name):
            o.location+=V((-1.13,.47,.138))
            o.data.size*=1.42
            o.data.color=(.624,.841,.887)
    light(C,'60 • torn ledge',[60],(-2.63,-1.89,2.739),(-1.434,-.603,3.185),
        (.553,.766,.791),(.658,.529),12.27,95.)
    light(C,'60 • skylight in joint',[60],(-.231,-2.13,2.17),(-1.031,-.39,3.318),
        (.546,.661,.711),(1.344,.922),21.24,98.)
    # A separate, detached pair of steel joists extends the live ceiling.
    A.mat(mark('Weathered iron'),'222c34',.63,.43,'111419',(6.,31.,53.))
    A.mat(mark('Cold fascia'),'5a6767',.471,.68,'2b373a',(19.,73.,134.))
    A.mat(mark('Cord'),'0f1518',.51,.21)
    iron=mark('Weathered iron');rim=mark('Cold fascia');cord=mark('Cord')
    b=A.Batch(C.col,mark('60 • open web fascia'))
    for i in range(4):
        x=-2.891-.117*i
        b.box((x,.188,3.485-.027*i),(.102,6.678,.192),iron)
        b.box((x,.188,3.391-.027*i),(.142,6.74,.019),rim if i==3 else iron)
    for i in range(49):
        y=-3.11+.136*i
        b.box((-3.327,y,3.371),(.027,.023,.147),rim if i%4==2 else iron)
        if i%5==2:b.box((-3.04,y,3.358),(.568,.056,.034),iron)
    rng=Random(550198)
    for i in range(21):
        y=rng.uniform(1.21,2.29) if i<15 else rng.uniform(-3.1,-2.43)
        z=rng.uniform(2.507,3.103)
        x=rng.uniform(-3.107,-2.89);dx=rng.uniform(-.18,.244)
        dy=rng.uniform(.127,.52)
        for k in range(17):
            t=k/16.
            v=V((x+dx*t+.015*sin(pi*3.*t),y+dy*t,
                 3.436-(3.436-z)*sin(pi*t)**.69))
            if k:b.rod(previous,v,.0072 if i%3 else .0091,cord if i%2 else iron,6)
            previous=v
    b.finish()
    fog(C,'60 • cracked ceiling',60,'728e9b',.261,.041,(-1.43,.566,3.071),
        (.938,.832,.552),[(2829,(-.13,.09,.064),.036),(2834,(-.081,.049,.011),.109),
          (2838,(-.033,.024,-.006),.66),(2841,(.014,.011,-.087),.976),
          (2844,(.139,-.076,-.369),1.33),(2848,(.43,-.146,-.856),1.79)],5.92,1.429)
    fog(C,'60 • suspended veil',60,'6c94a0',.156,.027,(-.857,-.448,2.62),
        (1.66,.918,1.089),[(2829,(-.318,.131,.144),.819),(2838,(-.086,.06,.083),.94),
        (2843,(.077,.042,-.112),1.09),(2848,(.153,-.039,-.441),1.281)],2.1,1.963)


def grip_weather(C):
    light(C,'Dorsal • narrow edge',[63,65],(.729,.742,1.404),(.165,.027,.746),
        (.894,.953,1.),(.197,.518),[(2955,32.61),(2977,33.14),(3012,27.7),(3060,36.89),(3131,33.41)],83.)
    light(C,'Cloth • cool return',[63,65],(.628,-.566,1.462),(.287,-.048,.73),
        (.619,.829,1.),(.31,.467),9.7,71.)
    light(C,'Slab • warm leave',[63,65],(.96,-.219,1.569),(.439,-.147,.627),
        (1.,.814,.631),(.531,.433),19.61,62.)
    light(C,'62 • blind side',[62],(1.53,1.603,2.003),(-.441,.017,1.182),
        (.573,.763,.93),(.657,1.181),24.52)
    light(C,'64 • cheek bone',[64],(-.937,-1.218,2.738),(-.231,-.024,1.031),
        (.821,.956,1.),(.694,.713),20.8)
    for j in (63,65):
        a,b=TAKES[j]
        fog(C,str(j)+' • dust over shoulder',j,'8ca2aa',.071,.038,(-.14,.355,1.214),
              (.54,.576,.495),[(a,(.009,.157,.088),.91),(b,(-.12,-.071,-.096),1.073)],2.114,2.241)
    fog(C,'62 • stone veil',62,'7b9ead',.151,.078,(-.681,.217,1.233),
        (1.318,1.319,1.416),[(2919,(-.319,.127,-.023),.671),(2928,(-.118,.041,.023),.971),
               (2942,(.014,-.037,.101),1.216),(2954,(.097,-.153,.144),1.376)],3.86,1.98)
    fog(C,'64 • dust through the opening',64,'829598',.089,.047,(-.472,.183,1.012),
          (1.61,1.38,1.21),[(3013,(-.118,.019,-.013),.96),(3059,(.141,.114,.071),1.21)])


def apply(scene,ctx):
    take=str(ctx.get('take',''))
    if take not in CASES:return {'take':take,'version':VERSION,'skip':'Outside impact unit'}
    if scene.get(TAG):return {'take':take,'version':VERSION,'skip':'Already corrected'}
    a,b=CASES[take]
    if (a,b)!=(ctx.get('start'),ctx.get('end')) or scene.frame_start>a or scene.frame_end<b:
        return {'take':take,'version':VERSION,'skip':'Preserve partial edit'}
    saved=scene.frame_current
    sub=scene.frame_subframe
    try:
        C=Context(scene,ctx)
        if take=='Aftershock':
            aftershock(C)
            impact_weather(C)
        elif take=='Slab':
            lift(C)
            lift_weather(C)
        else:
            pressure(C)
            grip_weather(C)
        contours(C)
        if take=='Pressure':wrist_inlay(C)
        record=C.finish()
        print('TORSION',record,flush=True)
        return record
    finally:
        scene.frame_set(saved,subframe=sub)
        bpy.context.view_layer.update()
