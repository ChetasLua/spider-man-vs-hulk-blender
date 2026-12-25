"""V2 / performance pass. Blender 4.5, baked editable FK. No handlers, dependency on
motion-capture plugins, render-time scripts, footage, bitmaps or screen-space geometry.

The sampler reads unmodified action channels throughout the solve. Only after all
poses are solved are the changed channels written. Feet, wrists, collar pressure
and two-shot geography take precedence over noisy one-camera detections. Uses
metric rest lengths and geometric pole vectors; never stretches bones.
"""
from pathlib import Path
from math import sin, cos, radians, degrees, pi, sqrt, isfinite
import bpy
from mathutils import Matrix, Quaternion, Vector, Euler
import numpy as np

X,Y,Z = Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
O = Vector((0,0,0))
def V(x,y,z): return Vector((x,y,z))
def R(yaw=0,pitch=0,roll=0):
    return Quaternion(Z,radians(yaw)) @ Quaternion(X,radians(pitch)) @ Quaternion(Y,radians(roll))
def sat(x): return max(0.,min(1.,float(x)))
def ease(f,a,b):
    t=sat((f-a)/(b-a))
    return t*t*(3.-2.*t)
def beat(f,a,b,c,d):
    return ease(f,a,b)*(1.-ease(f,c,d))
def rail(f,rows):
    if f<=rows[0][0]:return rows[0][1:]
    for a,b in zip(rows,rows[1:]):
        if f<=b[0]:
            u=ease(f,a[0],b[0]);return tuple(x+(y-x)*u for x,y in zip(a[1:],b[1:]))
    return rows[-1][1:]
def unit(v,default=Z):
    return v.normalized() if v.length>1e-7 else default.copy()
def planar(v,axis):
    a=v-axis*v.dot(axis)
    if a.length<1e-6:
        a=axis.cross(Z if abs(axis.z)<.93 else X)
    return unit(a)
def align(v,w):
    return unit(v).rotation_difference(unit(w))
def limit(v,d):
    if v.length>d:return v*(d/v.length)
    return v.copy()
def suf(sd):return '.R' if sd<0 else '.L'
def rigpath(key,prop='rotation_quaternion'):return 'pose.bones["'+key+'"].'+prop

class Tracks:
    """One-slot Blender 4.5 native action. Preserve unedited F-curves and guard keys.
    Missing axes, e.g. originally static fingers, acquire rest guards on both sides."""
    def __init__(self,ob,first,last,cuts):
        self.ob=ob;self.first=first;self.last=last;self.cuts=cuts
        ad=ob.animation_data
        self.action=ad.action if ad else None
        self.ok=not ob.library and not (self.action and len(self.action.slots)>1)
        self.curves={(c.data_path,c.array_index):c for c in self.action.fcurves} if self.action else {}
        self.writes={};self.base={};self.qprev={}
    def read(self,path,f,default):
        out=[]
        for i,b in enumerate(default):
            c=self.curves.get((path,i))
            out.append(c.evaluate(f) if c and not c.mute else float(b))
        return tuple(out)
    def qread(self,path,f,base):
        q=Quaternion(self.read(path,f,base))
        q.normalize()
        return q
    def push(self,path,f,vals,base):
        if not self.ok:return
        if not all(isfinite(v) and abs(v)<1e6 for v in vals):raise ValueError((self.ob.name,path,f))
        if not self.first<=f<=self.last:raise ValueError(('frame outside case',f))
        if isinstance(vals,Quaternion):
            vals=vals.normalized()
            p=self.qprev.get(path)
            ref=p[1] if p and 0<=f-p[0]<=1 and f not in self.cuts else self.qread(path,f,base)
            if vals.dot(ref)<0: vals.negate()
            self.qprev[path]=(f,vals.copy())
        for i,v in enumerate(vals):
            key=(path,i);self.base[key]=float(base[i])
            self.writes.setdefault(key,{})[int(f)]=float(v)
    def commit(self):
        if not self.writes:return 0
        ob=self.ob
        # Copy-on-write also covers the case where make_local remapped the
        # armature but left it pointing to a single-slot library action.
        if self.action and (self.action.library or self.action.users>1):
            self.action=self.action.copy()
            self.action.name="V2  /  "+ob.name
            ob.animation_data.action=self.action
            if self.action.slots:ob.animation_data.action_slot=self.action.slots[0]
            self.curves={(c.data_path,c.array_index):c for c in self.action.fcurves}
        if self.action is None:
            ob.animation_data_create()
            self.action=bpy.data.actions.new("V2   /   "+ob.name)
            ob.animation_data.action=self.action
        n=0
        for (path,i),vals in self.writes.items():
            old=self.curves.get((path,i));base=self.base[path,i]
            def initial(f):return float(old.evaluate(f)) if old else base
            if all(abs(x-initial(f))<1e-7 for f,x in vals.items()):continue
            v=dict(vals)
            for f in vals:
                if f-1>=self.first and f-1 not in v:v[f-1]=initial(f-1)
                if f+1<=self.last and f+1 not in v:v[f+1]=initial(f+1)
                # Some actions have existing half-frame keys to freeze both
                # sides of a cut during the virtual shutter interval.
                if f in self.cuts and f>self.first:v[f-.5]=vals[f]
            fc=old
            if fc is None:
                group=path.split('"')[1] if path.startswith('pose.bones[') else 'V2  /  Staging'
                fc=self.action.fcurves.new(path,index=i,action_group=group)
                if not ob.animation_data.action_slot:
                    ob.animation_data.action_slot=self.action.slots[0]
            for k in fc.keyframe_points:
                t=float(k.co[0])
                if t in v:
                    k.co[1]=v.pop(t)
                    k.interpolation='CONSTANT' if k.interpolation=='CONSTANT' or t+1 in self.cuts or t+.5 in self.cuts else 'LINEAR'
            for t,x in sorted(v.items()):
                k=fc.keyframe_points.insert(float(t),x,options={'FAST'})
                k.interpolation='CONSTANT' if t+1 in self.cuts or t+.5 in self.cuts else 'LINEAR'
            fc.update();n+=len(vals)
        self.action.update_tag()
        ob.update_tag()
        return n

class Rig:
    def __init__(self,ob,bank):
        self.ob=ob;self.bank=bank
        self.rest={};self.offset={};self.parents={};self.ql={};self.dl={}
        W=ob.matrix_world
        self.scale=float(W.to_scale().x)
        self.mat=W.copy()
        self.bad=None
        b=ob.pose.bones
        self.animated=any(p in ('location','rotation_euler','rotation_quaternion','scale') for p,i in bank.curves)
        if (not bank.ok or ob.parent or len(ob.constraints) or min(W.to_scale())<.0001 or max(W.to_scale())-min(W.to_scale())>.0001):
            self.bad='linked, constrained, parent-driven or non-uniform rig'
        if self.animated:
            if (ob.rotation_mode=='AXIS_ANGLE' or ob.delta_location.length>.00001 or
                Vector(ob.delta_rotation_euler).length>.00001 or abs(ob.delta_rotation_quaternion.w-1.)>.00001 or
                (ob.delta_scale-V(1.,1.,1.)).length>.00001):
                self.bad='compound object transform'
        if ob.animation_data and any(not k.mute for k in ob.animation_data.nla_tracks):
            self.bad='layered animation'
        for pb in b:
            k=pb.name
            if len(pb.constraints) or pb.rotation_mode!='QUATERNION':self.bad='not direct FK'
            self.parents[k]=pb.parent.name if pb.parent else None
            self.rest[k]=pb.bone.matrix_local.copy()
            self.offset[k]=(pb.parent.bone.matrix_local.inverted() @ self.rest[k]) if pb.parent else self.rest[k]
            self.ql[k]=tuple(pb.rotation_quaternion)
            self.dl[k]=tuple(pb.location)
        self.giant=self.rest['Head'].translation.z>2.0
        self.role=int(self.giant)
        self.kind='Hulk' if self.giant else 'Spider'
    def world(self,f):
        if not self.animated:return self.mat
        ob=self.ob;bank=self.bank
        loc=Vector(bank.read('location',f,ob.location))
        scale=Vector(bank.read('scale',f,ob.scale))
        if max(scale)-min(scale)>.0001 or min(scale)<.0001:
            raise ValueError(('non-uniform animated scale',ob.name,f))
        if ob.rotation_mode=='QUATERNION':
            rot=bank.qread('rotation_quaternion',f,ob.rotation_quaternion)
        else:
            rot=Euler(bank.read('rotation_euler',f,ob.rotation_euler),ob.rotation_mode).to_quaternion()
        return Matrix.LocRotScale(loc,rot,scale)
    def pose(self,f):return Pose(self,f)

class Pose:
    def __init__(self,rig,f):
        self.r=rig;self.f=f;self.world=rig.world(f);self.cache={};self.q={};self.d={};self.dirty=set()
    def local(self,b):
        if b not in self.q:
            self.q[b]=self.r.bank.qread(rigpath(b),self.f,self.r.ql[b])
            self.d[b]=Vector(self.r.bank.read(rigpath(b,'location'),self.f,self.r.dl[b]))
        return self.q[b]
    def base(self,b):
        p=self.r.parents[b]
        return (self.M(p) if p else self.world) @ self.r.offset[b]
    def M(self,b):
        if b not in self.cache:
            m=self.local(b).to_matrix().to_4x4();m.translation=self.d[b]
            self.cache[b]=self.base(b) @ m
        return self.cache[b]
    def at(self,b):return self.M(b).translation
    def rot(self,b):return self.M(b).to_quaternion() @ self.r.rest[b].to_quaternion().inverted()
    def end(self,b):
        return self.M(b) @ V(0,self.r.ob.data.bones[b].length,0)
    def skull(self):
        return self.at('Head')+self.rot('Head') @ (V(0,-.025,.156) if self.r.giant else V(0,-.015,.101))*self.world.to_scale().x
    def setq(self,b,q,w=1.):
        old=self.local(b)
        self.q[b]=old.slerp(q.normalized(),sat(w))
        self.dirty.add(b);self.cache.clear()
    def rotate(self,b,rotation,w=1.):
        q0=self.base(b).to_quaternion().inverted()
        self.setq(b,q0 @ rotation @ self.r.rest[b].to_quaternion(),w)
    def move(self,v):
        b='Pelvis';self.local(b)
        self.d[b]+=self.base(b).to_3x3().inverted() @ v
        self.dirty.add('root');self.cache.clear()
    def write(self):
        for b in sorted(self.dirty):
            if b=='root':
                self.r.bank.push(rigpath('Pelvis','location'),self.f,self.d['Pelvis'],self.r.dl['Pelvis'])
            else:self.r.bank.push(rigpath(b),self.f,self.q[b],self.r.ql[b])
    def body(self,root,a,b,c):
        for key,q in [('Pelvis',a),('Spine',a.slerp(b,.58)),('Chest',b),('Neck',b.slerp(c,.49)),('Head',c)]:
            self.rotate(key,q)
        if root is not None:self.move(root-self.at('Pelvis'))
    def wrist(self,sd,direction,dorsal,w=1.):
        name='Hand'+suf(sd)
        d0=unit(self.r.ob.data.bones[name].tail_local-self.r.ob.data.bones[name].head_local)
        o0=unit((-Y).cross(d0))*sd
        d=unit(direction);o=planar(dorsal,d)
        source=Matrix((o0,d0.cross(o0),d0))
        target=Matrix((o,d.cross(o),d)).transposed()
        self.rotate(name,(target @ source).to_quaternion(),w)
    def fingers(self,sd,curls,spread,w=1.):
        # Dorsal / index-side / distal convention of the rest hand. The right
        # hand's basis is reflected; converting both sides keeps a proper rotation.
        k='Hand'+suf(sd);h=self.rot(k)
        d=unit(self.r.ob.data.bones[k].tail_local-self.r.ob.data.bones[k].head_local)
        o=unit((-Y).cross(d))*sd
        B=Matrix((o,sd*d.cross(o),d)).transposed()
        for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
            strength=sat(curls[j]);bend=0.
            for n in range(3):
                key=name+'.0'+str(n+1)+suf(sd)
                if key not in self.r.rest:continue
                if j==4:
                    a=Quaternion(X,radians((32,53,74)[n]*strength+4))
                    q=a @ Quaternion(Y,-radians((26,41,53)[n]*strength+6))
                else:
                    bend+=(68,87,60)[n]*strength**.9
                    q=Quaternion(Y,-radians(bend)) @ Quaternion(X,-radians((1.5-j)*spread))
                self.rotate(key,h @ (B @ q.to_matrix() @ B.transposed()).to_quaternion(),w)
    def ik(self,sd,leg,goal,pole,w=1.,rebuild=False,keep_tip=False):
        # Geometric two-bone IK with the original segment lengths. Never writes scale
        # or translations on joints. Pole = world-space knee/elbow preference.
        if w<=0:return
        a,b,c=chain(sd,leg)
        root=self.at(a);mid=self.at(b);tip=self.at(c)
        l=(mid-root).length;m=(tip-mid).length
        if min(l,m)<.08:return
        direction=goal-root;axis=unit(direction,unit(tip-root))
        d=max(abs(l-m)+.007,min(direction.length,l+m-.0005))
        depth=(l*l-m*m+d*d)/(2*d)
        height=sqrt(max(0.,l*l-depth*depth))
        e=root+axis*depth+planar(pole-root,axis)*height;j=root+axis*d
        endQ=self.rot(c);oldQ=self.rot(b)
        if rebuild:
            basis=self.rot('Pelvis' if leg else 'Chest')
            x=basis @ (self.r.rest[b].translation-self.r.rest[a].translation)
            y=basis @ (self.r.rest[c].translation-self.r.rest[b].translation)
            q1=align(x,e-root) @ basis;q2=align(y,j-e) @ basis
        else:
            q1=align(mid-root,e-root) @ self.rot(a)
            q2=align(tip-mid,j-e) @ oldQ
        # Blend in world space so elbow and wrist do not compound their turns.
        q2=oldQ.slerp(q2,sat(w));self.rotate(a,q1,w);self.rotate(b,q2)
        if keep_tip:self.rotate(c,endQ)

def chain(sd,leg):
    return tuple(k+suf(sd) for k in (('Thigh','Shin','Foot') if leg else ('UpperArm','Forearm','Hand')))

class Camera:
    def __init__(self,ob,bank,data,f):
        self.ob=ob;self.t=bank;self.d=data;self.f=f
        self.usable=(ob.parent is None and not len(ob.constraints) and ob.data.type=='PERSP' and bank.ok and data.ok)
        self.p=Vector(bank.read('location',f,ob.location))
        self.q=bank.qread('rotation_quaternion',f,ob.rotation_quaternion) if ob.rotation_mode=='QUATERNION' else ob.matrix_world.to_quaternion()
        self.l=data.read('lens',f,(ob.data.lens,))[0]
        self.sx=data.read('shift_x',f,(ob.data.shift_x,))[0]
        self.sy=data.read('shift_y',f,(ob.data.shift_y,))[0]
        self.width=ob.data.sensor_width
        if ob.rotation_mode!='QUATERNION' and any(p=='rotation_euler' for p,i in bank.curves):self.usable=False
    def uv(self,point):
        v=self.q.inverted() @ (point-self.p)
        if v.z>=-.025:return None
        t=-self.l*960./(v.z*self.width)
        return V(480-960*self.sx+v.x*t,200.5+960*self.sy-v.y*t,-v.z)
    def back(self,du,dv,d):
        return self.q @ V(du,-dv,0)*(d*self.width/(self.l*960))
    def write(self,p=None,q=None,l=None):
        if not self.usable:return
        if p is not None:
            self.p=p;self.t.push('location',self.f,p,self.ob.location)
        if q is not None and self.ob.rotation_mode=='QUATERNION':
            self.q=q;self.t.push('rotation_quaternion',self.f,q,self.ob.rotation_quaternion)
        if l is not None:
            self.l=float(l);self.d.push('lens',self.f,(self.l,),(self.ob.data.lens,))
    def aim(self,target,direction,depth,lens,x,y,roll=0.):
        if not self.usable or self.ob.rotation_mode!='QUATERNION':return
        q=unit(direction).to_track_quat('-Z','Y') @ Quaternion(Z,radians(roll))
        ray=V((x-480.+960*self.sx)*depth*self.width/(960.*lens),
              (200.5-y+960*self.sy)*depth*self.width/(960.*lens),-depth)
        self.write(target-q @ ray,q,lens)

# ---- Exterior / high-wire unit --------------------------------------------

def wall_pair(f,s,h,c,stats):
    """Three consecutive plates with NO camera crossing the building. Stage
    coordinates: wall face Y=-0.10, exterior Y<0, positive X along the coping.
    Keep Hulk's right hand on the carrier's collar, with the left on the pier.
    World-space hit positions are shared across the reverse and release cuts."""
    turn=ease(f,1321,1344)
    wind=beat(f,1312,1326,1328,1338)
    drive=ease(f,1330,1341)
    release=ease(f,1375,1381)
    crush=beat(f,1354,1363,1373,1377)
    pull=beat(f,1369,1375,1376,1381)
    # Floor 0 of the curtain wall; leave the acting marks on the exterior.
    vals=rail(f,[
        (1294,1.33,-1.91,1.21,58,-8,19),(1299,.89,-1.23,1.04,64,2,14),
        (1304,.45,-.709,.815,81,7,4),(1307,.32,-.778,.776,91,4,2),
        (1314,.31,-.733,.817,79,7,3),(1322,.227,-.729,.781,66,4,4),
        (1328,.17,-.928,.621,73,8,13),(1333,.159,-1.178,.687,112,11,8),
        (1338,.154,-1.157,.757,139,10,-1),(1341,.131,-1.123,.811,148,14,-4),
        (1344,.119,-1.176,.744,154,11,1),(1350,.123,-1.102,.773,149,14,3),
        (1357,.143,-1.116,.741,146,10,3),(1365,.196,-1.114,.785,151,17,1),
        (1373,.172,-1.15,.771,147,11,-3),(1376,.153,-1.254,.684,135,9,6),
        (1380,.178,-.954,.82,64,11,-7),(1383,.276,-.751,.882,49,4,-12),
        (1391,.314,-.691,.741,69,7,5)])
    x,y,z,yaw,fold,cant=vals
    hp=V(x,y,z)
    h.body(hp,R(yaw-13.,fold*.53,cant*.86),R(yaw,fold,cant),
           R(yaw-19.-wind*23.-43.*release,fold-8.+13.*crush,cant*.46-7.*turn))
    # Giant left foot and hand hold their masonry marks. Right leg absorbs
    # the catch and swings below the stone before the throw.
    stamp=ease(f,1294,1307)
    for sd in (-1,1):
        knee=hp+V(.73,.04*sd-.03,-.53)
        dest=V(.053,-.242,-.105) if sd>0 else hp+V(.62-.319*turn,-.624+.318*turn,-.907+.33*wind)
        foot=(hp+V(.41*sd,-.774,-.71)).lerp(dest,stamp)
        h.ik(sd,True,foot,knee+V(.07,-.39 if sd<0 else .22,0),rebuild=True)
        h.rotate('Foot'+suf(sd),R(151 if sd>0 else 79-40*release,12 if sd>0 else 29,sd*7))
    brace=V(-.711,-.218,2.146)
    h.ik(1,False,(hp+V(-.86,.37,1.5)).lerp(brace,stamp),hp+V(-.994,-.04,.96),rebuild=True)
    h.wrist(1,V(-.16,.044,1),-Y)
    h.fingers(1,(.21,.26,.36,.44,.43),8.)
    # Red stunt: the neck is our contact socket, not the moving root.
    tx,ty,tz,ya,pa,ro,look,dip,tilt=rail(f,[
        (1294,1.18,-2.74,1.51,49,21,-61,84,-8,-41),
        (1302,1.212,-1.86,1.76,86,13,-26,96,-14,-9),
        (1308,1.214,-1.773,1.675,73,23,22,88,8,14),
        (1316,1.112,-2.041,1.91,62,-5,-24,80,-9,-14),
        (1321,1.027,-2.099,1.913,71,4,-32,86,-15,-27),
        (1327,1.123,-2.202,1.665,78,9,-41,105,-13,-23),
        (1331,1.277,-1.949,1.631,94,-1,-54,106,-9,-30),
        (1336,1.304,-.912,1.846,149,11,-33,144,-17,-22),
        (1339,1.064,-.39,1.799,153,8,-13,130,-11,-16),
        (1341,.996,-.269,1.833,145,14,-3,146,5,-8),
        (1343,.998,-.344,1.788,139,7,6,118,-4,-1),
        (1347,.967,-.308,1.761,144,8,3,134,8,3),
        (1352,.952,-.294,1.729,141,7,-5,141,17,-8),
        (1359,.974,-.283,1.711,144,9,-7,136,11,-9),
        (1365,.994,-.274,1.731,146,11,-4,145,13,-6),
        (1369,.983,-.289,1.762,141,8,-7,135,9,-8),
        (1374,.969,-.286,1.778,141,12,-9,142,13,-10),
        (1376,1.097,-.683,1.695,123,4,-28,109,2,-23),
        (1378,1.354,-1.544,1.858,91,-19,-54,90,-24,-52),
        (1381,1.331,-2.804,2.157,41,-84,-71,54,-79,-63),
        (1386,.745,-4.72,2.136,-17,-213,-85,-29,-198,-82),
        (1391,-.168,-6.797,1.183,-76,-327,-114,-63,-301,-105)])
    neck=V(tx,ty,tz)
    # Finish the release as a free ballistic arc rather than repeatedly
    # braking at the spline knots.
    if f>=1378:
        dt=(f-1378)/24.
        neck=V(1.354-.382*dt-3.61*dt*dt,-1.544-9.64*dt,1.858+1.693*dt-4.903*dt*dt)
    s.body(None,R(ya-9,pa-8,ro-4),R(ya,pa,ro),R(look,dip,tilt))
    s.move(neck-s.at('Head'))
    # Palm centre at the collar. Keep the contacts coincident if the arm
    # would be too short: translate the free body, never scale the arm.
    ahead=unit(V(.016,.18+.82*turn,1.-turn*1.074))
    pad=V(.116,-.024,-.052)
    hook=neck+pad
    wrist=hook-ahead*.185
    sh=h.at('UpperArm.R')
    reach=(h.at('Forearm.R')-sh).length+(h.at('Hand.R')-h.at('Forearm.R')).length-.002
    correction=limit(wrist-sh,reach)-(wrist-sh)
    if f<1378:
        s.move(correction);neck+=correction;hook+=correction;wrist+=correction
    free=ease(f,1377,1381)
    wrist=wrist.lerp(sh+V(.394,-.893,.239-.52*ease(f,1382,1391)),free)
    h.ik(-1,False,wrist,sh+V(.609,-.672,-.748),rebuild=True)
    h.wrist(-1,ahead,X)
    if free:h.wrist(-1,V(.35,-.91,.05),V(.81,.13,.54),free)
    foldhand=.54+.074*crush-.35*free
    h.fingers(-1,(foldhand-.17,foldhand,foldhand+.07,foldhand+.112,.46-.25*free),6.+4.*free)
    if f<1378:
        contact=h.at('Hand.R')+ahead*.185
        stats['collar_max_mm']=max(stats.get('collar_max_mm',0.),round((contact-hook).length*1000.,3))
    # Guide the nearer fingers to the wall, and let the far arm counterweight
    # the shoulder blow. Both boots whip out independently at release.
    B=s.rot('Chest');P=s.rot('Pelvis')
    hip=s.at('Pelvis');squeeze=beat(f,1333,1341,1374,1378)
    flare=beat(f,1297,1302,1308,1319)
    for sd in (-1,1):
        a=s.at('UpperArm'+suf(sd))
        if sd>0:
            lead=V(.818,-.20,1.627-.071*crush)
            d=a+B @ V(.517,-.148,.066+flare*.312-.221*wind)
            dst=d.lerp(lead,squeeze)
            s.ik(sd,False,dst,a+V(-.18,-.328,-.35),rebuild=True)
            axis=unit(dst-s.at('Forearm.L'))
            s.wrist(sd,axis,V(.71,-.16,.49))
            s.wrist(sd,V(.142,.293,.953),V(.84,-.31,.16),squeeze)
            s.fingers(sd,(.12,.18,.22,.31,.46),10.-4.*squeeze)
        else:
            d=a+B @ V(-.47,-.334,.117+.172*wind-.451*flare)
            dst=d.lerp(V(1.272,-.411,1.432-.08*pull),squeeze)
            s.ik(sd,False,dst,a+V(.384,-.464,-.226),rebuild=True)
            s.wrist(sd,unit(dst-s.at('Forearm.R')),X)
            s.wrist(sd,V(-.462,.612,.747),V(.91,.17,.04),squeeze)
        kick=beat(f,1304,1319,1321,1334) if sd<0 else beat(f,1317,1329,1330,1340)
        heel=hip+P @ V(sd*(.29+.132*release),-.094-.52*kick,-.705+.413*kick+.467*release*(sd>0))
        brace=V(.372 if sd>0 else 1.374,-.313 if sd>0 else -.445,.554+.326*(sd>0)+.127*crush)
        heel=heel.lerp(brace,squeeze)
        pole=hip+P @ V(sd*.41,-.581,-.068)
        pole=pole.lerp(hip+V(sd*(-.467),-.341,-.21),squeeze)
        s.ik(sd,True,heel,pole,rebuild=True)
        s.rotate('Foot'+suf(sd),P @ R(19*sd,18+16*kick,-12*sd))
    # Angular tracking remains outboard even at impact. Keep the glass to
    # screen right. Camera local +Z is back, Blender local -Z is the ray.
    if c is None:return
    if f<=1338:
        a=ease(f,1294,1306);b=ease(f,1321,1338)
        point=hp.lerp(neck,.31)+V(.0,.0,.357)
        c.aim(point,V(-1.,.397-.166*a,.51-.303*a),6.12-1.46*a-.441*b,26.4,
              493.+52.*a,215.+39.*a,-14.+11.*a+6.*b)
    elif f<=1374:
        point=s.skull()
        lens,dist,u,v,roll=rail(f,[(1339,37.,.996,439,174,-7),(1341,40.,.778,374,134,-11),
            (1343,40.,.852,388,149,-6),(1349,43.,.84,374,163,-3),
            (1359,44.,.793,358,171,-2),(1367,45.,.817,376,168,-4),
            (1374,45.,.811,381,171,-4)])
        c.aim(point,V(-1.,.289-.043*crush,-.064),dist,lens,u,v,roll)
        stats['wall_head_clearance_mm']=min(stats.get('wall_head_clearance_mm',1e6),round((-point.y-.099-.094)*1000.,2))
        stats['wall_camera_gap_m']=min(stats.get('wall_camera_gap_m',1e6),round(-c.p.y-.099,4))
    else:
        a=ease(f,1375,1391);k=hp+V(0,-.26,.841)
        c.aim(k,V(-1.,.191+.169*a,.121-.068*a),4.71+2.64*a,28.,
              553.+201.*a,198.-13.*a,2.-3.*a)

def glass_exit(f,s,h,c,stats):
    """Under the header at Z=3.36 and then outside before the rise.
    This replaces the former 2.77 m one-frame clipping jump."""
    if f<1195 or f>1221 or c is None:return
    a=beat(f,1195,1201,1215,1221)
    if not a:return
    x,y,z,roll=rail(f,[(1195,2.27,2.157,1.55,-4.),(1201,1.454,3.402,2.528,16.),
        (1205,.864,2.263,2.914,16.),(1207,.574,1.362,2.968,13.),
        (1209,.426,.273,3.044,12.),(1210,.292,-.348,3.153,13.),
        (1212,-.082,-1.147,4.102,17.),(1216,-.524,-1.828,5.076,25.),
        (1221,-.263,-1.801,4.834,33.)])
    eye=V(x,y,z);point=h.at('Pelvis').lerp(s.at('Pelvis'),.32)+V(-.071,0,.299)
    q=unit(point-eye).to_track_quat('-Z','Y') @ Quaternion(Z,radians(roll))
    p=c.p.lerp(eye,a)
    c.write(p,c.q.slerp(q,a),c.l*(1.-.079*a))
    if 1202<=f<=1215:
        stats['exit_track'].append([f]+[round(float(t),3) for t in p])

def escape_shards(stats):
    """Keep a channel for the camera among flying muntin chips, using the 
    original spins, release times and gravity. Modifies only named Break meshes."""
    count=0
    for ob in bpy.data.objects:
        if ob.library or ob.type!='MESH':continue
        parts=ob.name.split('/')
        if len(parts)!=2 or parts[0].strip()!='Break':continue
        try:n=int(parts[1].strip().split('.')[0])
        except ValueError:continue
        if n<0 or n>=167 or not ob.animation_data or not ob.animation_data.action:continue
        act=ob.animation_data.action
        if act.library or len(act.slots)>1:continue
        paths=[act.fcurves.find('location',index=i) for i in range(3)]
        if not all(paths) or not len(paths[0].keyframe_points):continue
        t0=paths[0].keyframe_points[0].co[0]
        if not 1199<=t0<=1208:continue
        k=.477+.33*((n*71+11)%167)/166.
        ob.delta_scale=ob.delta_scale*k
        # Away from both the following lens and the central hand silhouette.
        dx=paths[0].evaluate(t0)-.36
        if abs(dx)<.83:
            amount=(1.-abs(dx)/.83)*(.327+.287*((n*37)%17)/16.)
            for p in paths[0].keyframe_points:
                p.co[1]+=amount*(1 if dx>0 else -1)*ease(p.co[0],t0,t0+6)
            paths[0].update();act.update_tag()
        ob.update_tag();count+=1
    stats['shard_trajectories']=count

def camera_wipe(f,s,c,stats):
    # The actor moves *past* the lens. Move off his hip, do not remove him
    # with a 0.88 m near plane. Preserve the right-to-left fabric wipe at 622.
    if not c or f<611:return
    end=s.at('Pelvis')
    lateral,back,up=rail(f,[(611,0,0,0),(615,-.034,.033,-.008),
        (618,-.086,.094,-.022),(619,-.104,.117,-.038),
        (620,-.087,.149,-.037),(621,-.04,.169,-.027),(622,-.014,.172,-.011)])
    p=c.p+c.q @ V(lateral,up,back)
    # Camera-to-body clearance against three trunk capsules, including
    # the intervening lumbar arc. Radius is in world metres.
    gap=1e5
    for a,b,radius in [('Pelvis','Spine',.168),('Spine','Chest',.156),('Chest','Neck',.187),('Neck','Head',.12)]:
        x=s.at(a);d=s.at(b)-x;foot=x+d*sat((p-x).dot(d)/max(1e-7,d.length_squared))
        gap=min(gap,(foot-p).length-radius)
    if gap<.044:p+=c.q @ V(-.027,0,.045-gap)
    c.write(p)
    if f>=617:
        stats['wipe_track'].append([f,round((p-end).length,4),round(gap,4)])

# ---- Mark-driven performance and support ----------------------------------

def foot_plant(p,sd,goal,yaw,pole,weight=1.,tilt=0.,fresh=False):
    if weight<=.0001:return
    p.ik(sd,True,goal,pole,weight,rebuild=fresh)
    p.rotate('Foot'+suf(sd),R(yaw,tilt,0.),weight)

def opening(f,s,h,c,stats):
    if f<270:
        # The original blocking put the knees in the opposite boots when
        # Spider turned 180 degrees. Set two individual footprints and shift
        # weight through the ankles, retaining the authored upper-body motion.
        anticipation=ease(f,224,264)
        lean=beat(f,144,164,176,197)
        original=s.at('Pelvis')
        p=V(-.621+.045*lean+.057*anticipation,-.813+.068*anticipation,.896-.075*anticipation)
        p+=limit((original-V(-.61,-.812,.912))*.241,.034)
        influence=1.-ease(f,264,275)
        s.move((p-original)*influence)
        for sd in (-1,1):
            foot=V(-.607-.174*sd,-.79-.08*sd,.079)
            foot_plant(s,sd,foot,175+sd*8,p+V(-sd*.32,.614,-.207),1.,fresh=True)
        if f<195:
            # Let the lenses find the opponent before the chin finishes rising.
            tilt=rail(f,[(132,1.,-6.,-2.),(146,2.,-10.,2.),(158,3.,-14.,1.),
                         (171,5.,-12.,-3.),(187,10.,-14.,-3.),(194,9.,-13.,-1.)])
            s.rotate('Head',R(176+tilt[0],tilt[1],tilt[2]),.64)
            s.rotate('Neck',R(176+tilt[0]*.7,tilt[1]*.64,tilt[2]*.5),.51)
        if f>=195 and h:
            # Near foot steps first; the new contact carries the later
            # compression while the opposite heel catches up. No skating.
            for sd in (-1,1):
                step=ease(f,202,219) if sd<0 else ease(f,221,244)
                lift=beat(f,202,210,211,219) if sd<0 else beat(f,221,232,233,244)
                initial=V(.428+.499*sd,1.204-.109*sd,.132)
                destination=V(.147+.585*sd,.532-.129*sd,.132)
                k=initial.lerp(destination,step)+Z*(.156*lift)
                foot_plant(h,sd,k,sd*14.-7.,h.at('Pelvis')+V(.71*sd,-.74,-.28),1.,8.*lift,True)
            h.rotate('Head',h.rot('Head') @ R(-5.*anticipation,6.*anticipation,-3*anticipation))
    if 270<=f<=333 and h:
        # Contact path is attached to Hulk's palm rather than an interpolation
        # between two absolute trajectories. Keep the free boot reacting later.
        pinch=ease(f,270,275)*(1.-ease(f,316,331))
        hit=h.end('Hand.R')
        hip=s.at('Thigh.R')
        v=hit-hip
        d=(s.at('Shin.R')-hip).length+(s.at('Foot.R')-s.at('Shin.R')).length
        s.move((v-limit(v,d-.005))*pinch)
        pole=s.at('Shin.R')+s.rot('Pelvis') @ V(-.072,-.173,.0)
        s.ik(-1,True,hit,pole,pinch)
        follow=beat(f,276,289,299,313)
        p=s.at('Pelvis');basis=s.rot('Pelvis')
        s.ik(1,True,p+basis @ V(.471,-.139,-.452),p+basis @ V(.39,-.615,.11),.71*follow)
        s.fingers(1,(.086,.12,.156,.31,.38),9.,beat(f,270,277,296,318))
        if 281<=f<=324:h.fingers(-1,(.431,.568,.641,.664,.593),4.,beat(f,281,286,316,324))
    if 310<=f<=379:
        lower=min(s.skull().z-.11,s.at('Pelvis').z-.122,s.at('Chest').z-.103,
                  s.at('UpperArm.R').z-.08,s.at('UpperArm.L').z-.08)
        if lower<0:s.move(Z*min(.48,-lower)*beat(f,310,317,362,379))
        recoil=beat(f,313,324,334,356)
        if recoil>0:
            s.rotate('Head',s.rot('Head') @ R(7.,11.,-8.),recoil)
            # Brace with the free palm on the hard surface.
            a=s.at('UpperArm.L');b=s.at('Hand.L')
            palm=V(b.x+.042,b.y+.017,.061)
            s.ik(1,False,palm,a+V(-.247,.341,.18),.81*recoil)
            s.wrist(1,V(.451,.887,-.093),Z,.88*recoil)
            s.fingers(1,(.09,.11,.119,.21,.36),8.,recoil)
    if 276<=f<=315 and h:
        dist=(s.at('Foot.R')-h.end('Hand.R')).length
        stats['ankle_grip_max_mm']=max(stats.get('ankle_grip_max_mm',0.),round(dist*1000.,4))
    if 411<=f<=455:
        # Curl the middle pair against the web switch. The palm and emitted
        # fibre positions, keyed separately in the scene, are NOT moved.
        press=ease(f,433,444)
        s.fingers(-1,(.052,.88,.887,.096,.288),10.,press)
        s.rotate('Head',s.rot('Head') @ R(-5.,-8.,4.),beat(f,417,433,447,457))

def hand_reaction(p,sd,f,a,b,c,d,curls,spread):
    w=beat(f,a,b,c,d)
    if w:p.fingers(sd,curls,spread,w)

def running(f,s,h,stats):
    if h and 2390<=f<=2467:
        # The original charge moved both heels during the planted part of
        # the stride. Stage independent footprints and a violent ankle-pull.
        keyframes={
           -1:[(2390,-.28,.131,0.),(2394,-.28,.131,0.),(2400,-.783,.254,17.),
               (2405,-1.12,.131,0.),(2418,-1.12,.131,0.),(2422,-1.197,.153,3.),
               (2425,-1.216,.131,0.),(2435,-1.216,.131,0.),(2440,-1.673,.297,22.),
               (2446,-2.209,.131,0.),(2449,-2.107,.182,11.),(2452,-1.319,.247,20.),
               (2457,-.975,.151,5.),(2463,-.864,.186,9.),(2467,-.8,.21,16.)],
            1:[(2390,.44,.131,0.),(2402,.44,.131,0.),(2406,.046,.253,18.),
               (2413,-.91,.28,12.),(2419,-1.758,.131,0.),(2436,-1.758,.131,0.),
               (2442,-1.803,.158,4.),(2448,-1.891,.131,0.),(2453,-1.891,.131,0.),
               (2459,-2.042,.151,-3.),(2463,-2.079,.131,0.),(2467,-2.079,.131,0.)]}
        for sd in (-1,1):
            y,z,tilt=rail(f,keyframes[sd])
            x=.472*sd
            if sd<0:x+=.08*ease(f,2448,2467)
            foot_plant(h,sd,V(x,y,z),sd*10.,h.at('Thigh'+suf(sd))+V(sd*.648,-.751,-.12),
                       beat(f,2389,2393,2464,2468),tilt)
        yanked=beat(f,2443,2449,2451,2461)
        h.rotate('Head',h.rot('Head') @ R(-11.,-13.,7.),yanked)
        h.fingers(1,(.219,.337,.379,.451,.37),8.,yanked)
        h.fingers(-1,(.263,.407,.514,.55,.48),5.,yanked)
    if s and 2567<=f<=2605:
        # Free hand opens as he pushes off the floor; the prop-bearing
        # right forearm is left intact for the animated emitter.
        hand_reaction(s,1,f,2567,2573,2591,2604,(.16,.11,.14,.211,.437),7.5)
        s.rotate('Head',s.rot('Head') @ R(-7.,-4.,3.),beat(f,2581,2590,2597,2605))
    if s and 2606<=f<=2666:
        # Opposed runner footfalls. Each stance lasts 6–8 frames. Forefoot
        # rotation precedes heel lift, then the knee drives into the air.
        tracks={
          -1:[(2606,-6.466,.08,0.),(2616,-6.466,.08,0.),(2619,-6.484,.146,17.),
              (2622,-6.226,.359,38.),(2626,-5.53,.18,15.),(2629,-5.302,.079,0.),
              (2635,-5.302,.079,0.),(2638,-5.343,.162,16.),(2641,-4.839,.34,37.),
              (2645,-4.136,.18,11.),(2647,-3.953,.08,0.),(2650,-3.953,.08,0.),
              (2652,-3.964,.188,26.),(2657,-4.013,.673,31.)],
           1:[(2606,-7.207,.082,0.),(2611,-7.207,.082,0.),(2614,-7.193,.215,33.),
              (2618,-6.469,.329,29.),(2621,-5.968,.113,-7.),(2623,-5.881,.08,0.),
              (2627,-5.881,.08,0.),(2632,-5.841,.28,34.),(2637,-4.794,.285,23.),
              (2640,-4.447,.08,0.),(2644,-4.447,.08,0.),(2647,-4.416,.281,32.),
              (2651,-3.716,.618,16.),(2657,-3.167,1.151,12.)]}
        support=beat(f,2606,2614,2651,2657)
        left=s.at('Pelvis')
        for sd in (-1,1):
            y,z,k=rail(f,tracks[sd])
            heel=V((.108 if sd<0 else -.327),y,z)
            foot_plant(s,sd,heel,178+sd*6.,left+V(-.248*sd,.91,.05),support,k,True)
        launch=beat(f,2648,2655,2662,2667)
        s.ik(1,True,left+V(-.429,.541,-.33),left+V(-.39,.613,.331),launch*.794)
        s.ik(-1,True,left+V(.324,-.448,-.61),left+V(.24,.331,-.184),launch*.556)
        s.fingers(1,(.146,.195,.261,.339,.428),9.,launch)

def aerial(f,s,h,c,stats):
    # Deliberately independent silhouette beats during the flight / tether.
    # IMPORTANT: web & device points are keyed to endpoints of the source
    # action. Do not move those joints while those effects are firing.
    if 1168<=f<=1224:
        flight=beat(f,1186,1204,1208,1224)
        p=s.at('Pelvis');b=s.rot('Pelvis')
        s.ik(-1,True,p+b @ V(-.234,-.316,-.427),p+b @ V(-.31,-.671,.184),.8*flight)
        s.ik(1,True,p+b @ V(.452,.251,-.663),p+b @ V(.21,-.31,-.245),.66*flight)
        hand_reaction(s,1,f,1191,1204,1212,1221,(.063,.15,.224,.39,.318),10.)
    if 1225<=f<=1293:
        # A line paid out under tension: hold both attached wrists and
        # articulate the distal legs. Hulk's formerly rigid falling pose
        # develops from flailing to a hooked knee and extended opposing boot.
        if h:
            p=h.at('Pelvis');b=h.rot('Pelvis')
            hook=beat(f,1225,1240,1249,1268)
            kick=beat(f,1241,1261,1273,1294)
            h.ik(-1,True,p+b @ V(-.421,-.236,-.515),p+b @ V(-.46,-.831,.178),hook*.78)
            h.ik(1,True,p+b @ V(.711,.322,-.903),p+b @ V(.613,-.709,-.282),kick*.74)
            a=h.at('UpperArm.L')
            h.ik(1,False,a+b @ V(.637,-.45,.542),a+b @ V(.75,.433,.541),kick*.68)
            h.fingers(1,(.295,.284,.325,.41,.378),8.,max(hook,kick))
        # The tether remains on the right wrist.
        s.fingers(-1,(.07,.83,.86,.109,.35),9.,beat(f,1224,1235,1281,1294))
    if 1392<=f<=1516:
        reach=beat(f,1418,1455,1479,1501)
        # The glove and flying relay have independent animation. Free hand
        # foreshortens toward the tracking lens, closes just after the hit.
        a=s.at('UpperArm.L')
        if c and c.usable:
            end=a+c.q @ V(.311,-.171,.432)
            pole=a+c.q @ V(.351,-.327,-.121)
            s.ik(1,False,end,pole,.72*reach)
            s.wrist(1,c.q @ V(.411,-.623,.635),c.q @ V(-.16,.72,.53),.77*reach)
        s.fingers(1,(.072,.099,.165,.283,.26),10.,reach)
        s.fingers(1,(.71,.841,.893,.916,.732),3.,beat(f,1482,1494,1500,1516))
        s.rotate('Head',s.rot('Head') @ R(15.,11.,-5.),reach)
    if 1517<=f<=1563:
        b=s.rot('Pelvis');p=s.at('Pelvis')
        brake=beat(f,1517,1543,1557,1564)
        for sd in (-1,1):
            dst=p+b @ V(.21*sd,-.614,-.318 if sd>0 else -.467)
            s.ik(sd,True,dst,p+b @ V(.268*sd,-.463,.174),.91*brake)
        s.fingers(-1,(.051,.901,.861,.075,.31),8.,brake)
    if 1564<=f<=1600 and h:
        grab=beat(f,1563,1573,1583,1600)
        h.fingers(-1,(.63,.708,.73,.767,.614),3.,grab)
        h.rotate('Head',h.rot('Head') @ R(-13.,8.,-6.),grab)
    if 1601<=f<=1894:
        # Optical end of web lines is attached to Hand.R and to the head,
        # elbow and chest of the victim. No shoulder, hip or head adjustment
        # on Hulk while bound. Free wrist reacts, powered hand stays aligned.
        events=[(1600,1607,1612,1617,-1),(1616,1629,1642,1661,1),
            (1660,1669,1679,1696,-1),(1718,1733,1763,1791,1),
            (1790,1798,1809,1817,1),(1844,1854,1863,1874,-1),(1873,1881,1888,1895,1)]
        for a,b,k,d,side in events:
            w=beat(f,a,b,k,d)
            if w<=0:continue
            hip=s.at('Pelvis');Q=s.rot('Pelvis')
            s.ik(side,True,hip+Q @ V(.316*side,-.508,-.25),hip+Q @ V(.316*side,-.53,.183),.759*w)
            s.ik(-side,True,hip+Q @ V(-.391*side,.168,-.719),hip+Q @ V(-.268*side,-.516,-.124),.823*w)
            sh=s.at('UpperArm.L')
            s.ik(1,False,sh+s.rot('Chest') @ V(.39,-.044,.401),sh+Q @ V(.49,.1,.057),.63*w)
            s.fingers(1,(.088,.134,.195,.274,.336),10.,w)
            if a in (1660,1790,1873):s.fingers(-1,(.067,.914,.865,.096,.289),7.,w)
    if 2188<=f<=2341:
        # Leave the four-frame shoulder/glove contact and both web roots
        # intact; give the leading boot an extension and free fingers a snap.
        hand_reaction(s,1,f,2260,2273,2283,2291,(.061,.93,.89,.053,.154),9.)
        hand_reaction(s,1,f,2317,2325,2334,2341,(.093,.93,.89,.12,.074),8.)
        if 2228<=f<=2291:
            p=s.at('Pelvis');q=s.rot('Pelvis')
            s.ik(-1,True,p+q @ V(-.162,.18,-.782),p+q @ V(-.223,-.386,-.144),
                 .46*beat(f,2249,2265,2279,2292))
        if h and 2313<=f<=2341:
            w=beat(f,2312,2318,2324,2342)
            h.fingers(-1,(.11,.184,.225,.248,.26),9.,w)
            h.fingers(1,(.078,.193,.242,.33,.322),10.,w)

def accents(take,f,s,h):
    if take=='Window' and s and h:
        # Eyeline and closing fist as the standoff settles.
        h.fingers(1,(.541,.63,.688,.705,.536),4.,beat(f,38,61,94,132)*.73)
        h.fingers(-1,(.282,.421,.54,.583,.42),5.,beat(f,66,84,103,132)*.77)
        s.rotate('Head',s.rot('Head') @ R(-3.,-4.,-2.),beat(f,58,84,110,132))
    elif take=='Burst' and s:
        # Peel the fingertips from the trapezius before the shoulder toss.
        hand_reaction(s,1,f,549,554,560,568,(.618,.671,.734,.688,.552),3.)
        hand_reaction(s,-1,f,553,559,562,569,(.124,.156,.19,.265,.33),8.)
        hand_reaction(s,-1,f,575,580,593,598,(.072,.12,.14,.198,.372),9.)
        hand_reaction(s,1,f,600,608,614,620,(.096,.17,.207,.248,.33),10.)
    elif take=='Corridor' and s and h:
        hand_reaction(s,1,f,639,648,659,674,(.119,.143,.19,.281,.34),9.)
        hand_reaction(s,-1,f,654,666,680,694,(.06,.879,.812,.071,.227),9.)
        # Release through the fingers before the roar; keep the wrapped
        # upper arms keyed to the original silk rails.
        for sd in (-1,1):
            h.fingers(sd,(.527,.617,.68,.742,.51),4.,beat(f,751,769,777,787))
            h.fingers(sd,(.214,.299,.349,.444,.452),9.,beat(f,777,789,799,819))
        strain=beat(f,765,775,780,788)
        h.rotate('Head',h.rot('Head') @ R(-5.,4.,2.),strain)
    elif take=='Glance' and s:
        s.rotate('Head',s.rot('Head') @ R(-6.,-2.,-4.),beat(f,846,852,857,868))
    elif take=='Clap' and s:
        for sd in (-1,1):hand_reaction(s,sd,f,893,905,911,923,(.217,.276,.319,.371,.421),9.)
    elif take=='Regency' and s:
        for sd in (-1,1):
            hand_reaction(s,sd,f,925,936,941,947,(.114,.151,.241,.329,.377),8.)
            hand_reaction(s,sd,f,990,1002,1014,1034,(.204,.236,.327,.382,.436),6.)
    elif take=='Recovery' and s:
        hand_reaction(s,1,f,471,476,479,484,(.147,.24,.32,.372,.421),9.)
    elif take=='Breach' and s and h:
        # Both right hands, shell, sparks and web emitters are locked.
        # Spider braces his left against the grip during the second effort.
        hand_reaction(h,1,f,2667,2677,2688,2701,(.711,.773,.816,.86,.624),3.)
        hand_reaction(s,1,f,2669,2675,2677,2682,(.084,.176,.233,.312,.26),9.)
    elif take=='Aftershock' and s:
        hand_reaction(s,-1,f,2806,2812,2817,2828,(.079,.119,.151,.209,.268),10.)
        hand_reaction(s,-1,f,2849,2861,2868,2885,(.446,.531,.576,.649,.432),5.)
    elif take=='Pressure' and h and s:
        # Free hand loading vs clamped hand. Do not move the left palm,
        # mask, or Spider's already registered knuckles while pinned.
        hand_reaction(h,-1,f,2919,2926,2929,2934,(.838,.863,.894,.91,.709),3.)
        hand_reaction(h,-1,f,2933,2938,2944,2954,(.886,.904,.918,.933,.726),3.)
        hand_reaction(h,-1,f,3013,3026,3041,3059,(.822,.91,.923,.94,.724),3.)
    elif take=='Collapse' and h:
        # Sill gives way; fingers uncurl after the stone, never before.
        hand_reaction(h,-1,f,2103,2116,2122,2134,(.171,.24,.283,.366,.423),9.)
        hand_reaction(h,1,f,2109,2123,2137,2161,(.122,.138,.219,.276,.32),10.)

# ---- Measurement-constrained, rest-length retargeting --------------------

# Each entry: inclusive range, Spider's and Hulk's FREE chains.
# l/r = anatomical left/right arm, L/R = left/right leg. Any chain not
# named here is deliberately hard protected from the landmark solver.
FREE = [
 (1,131,'lr','lr'),(132,194,'lr',''),(195,223,'lr','lr'),(224,269,'lr','l'),
 (270,285,'lrL',''),(286,311,'lrL','l'),(312,335,'rL','l'),
 (336,364,'lr','l'),(365,410,'','l'),(411,432,'lr','l'),(433,455,'l','l'),
 (520,550,'','lr'),(551,568,'r','lr'),(572,597,'l','lr'),(598,609,'r','lr'),
 (610,618,'','l'),(629,680,'LR','lr'),(681,710,'','lr'),
 (881,922,'lr',''),(925,940,'lrLR',''),
 (1168,1190,'lrLR','lrLR'),(1191,1224,'lrLR','lrLR'),
 (1225,1293,'lLR','lLR'),(1294,1334,'lLR',''),(1382,1391,'lrLR',''),
 (1392,1516,'lLR','lrLR'),(1517,1563,'lLR',''),(1564,1600,'LR','L'),
 (1601,1616,'lLR',''),(1617,1660,'lLR',''),(1661,1695,'lLR','L'),
 (1719,1790,'lLR',''),(1791,1816,'lLR',''),(1845,1873,'lLR',''),
 (1874,1894,'lLR',''),(1895,1923,'l','l'),(2028,2066,'','R'),
 (2116,2123,'L','R'),(2124,2187,'lLR','lLR'),(2188,2227,'LR','lrLR'),
 (2228,2291,'LR',''),(2292,2308,'LR','lrLR'),(2314,2341,'LR','lrLR'),
 (2342,2354,'lLR','lrLR'),(2395,2467,'','lr'),
 (2618,2649,'lr','lr'),(2650,2665,'l','l'),
 (2667,2674,'L','l'),(2806,2810,'l',''),(2849,2872,'r',''),
 (2919,2954,'',''),(3013,3059,'','')]
# Recompose only where the first unit used approximate lens bearings.
AIM=[(132,194,0,.68),(195,269,1,.37),(286,410,1,.41),
     (1168,1190,1,.36),(1225,1293,1,.39),(1294,1332,1,.42),
     (1392,1516,0,.31),(1517,1563,0,.34),(1617,1660,0,.28),
     (1661,1695,0,.26),(1791,1816,1,.46),(1874,1894,0,.24),
     (2390,2467,1,.55),(2567,2605,0,.38),(2606,2666,0,.36)]

class Measured:
    def __init__(self,root,stat):
        self.good=False;self.stat=stat;self.nudges={}
        path=Path(root)/'analysis'/'joints.npz'
        if not path.is_file():
            stat['landmarks']='unavailable; physical keying only'
            return
        with np.load(str(path),allow_pickle=False) as source:
            self.start=int(source['start'])
            # Consume numerical COCO coordinates only. No depths, capture
            # calibration, appearance pixels, masks or cutout geometry.
            self.eye=source['image'].astype(float)
            self.score=source['detection'].astype(float)
            self.gap=source['imputed'].astype(bool)
            self.labels=list(map(str,source['joints']))
        assert self.eye.shape[1:]==(2,17,3) and self.labels[5:9]==['shoulder.L','shoulder.R','elbow.L','elbow.R']
        assert self.gap.shape==self.eye.shape[:3]
        self.stop=self.start+len(self.eye)-1
        self.good=True;stat['landmarks']='COCO 960 x 401 / body coordinates + detection and imputation confidence only'
    def pts(self,f,who,indices,a,b):
        # Require persistent support, not just a single bright detection.
        if not self.good or f<self.start or f>self.stop:return
        a=max(a,self.start);b=min(b,self.stop)
        t=f-self.start
        if self.score[t,who]<.44:return
        row=self.eye[t,who,indices,:]
        if not np.isfinite(row).all() or (row[:,2]<.235).any():return
        if np.any(row[:,:2]<1.) or np.any(row[:,:2]>[958.,399.]):return
        if self.gap[t,who,indices].sum()>1:return
        support=0.;total=0.;coords=np.zeros((len(indices),2))
        # Estimate the motion *innovation* near this exposure. Do not touch
        # any stock curve, and do not admit samples from across an edit.
        for j,w in [(-2,.15),(-1,.48),(0,1.),(1,.48),(2,.15)]:
            if not a<=f+j<=b:continue
            sample=self.eye[t+j,who,indices,:]
            conf=float(sample[:,2].min())
            if not np.isfinite(sample).all() or conf<.20:continue
            if self.score[t+j,who]<.37:continue
            delta=np.linalg.norm(row[:,:2]-sample[:,:2],axis=-1).max()
            if delta>86*max(1,abs(j)):continue
            mult=(.48 if self.gap[t+j,who,indices].any() else 1.)*conf*w
            if j:support+=mult
            coords+=sample[:,:2]*mult;total+=mult
        if support<.086 or total<.29:return
        trust=sat((float(row[:,2].min())-.21)/.46)*sat(support/.47)
        trust*=sat((float(self.score[t,who])-.40)/.35)
        if self.gap[t,who,indices].any():trust*=.52
        if trust<.052:return
        return coords/total,trust
    def compose(self,c,p,a,b,weight):
        if not self.good or not c or not c.usable or c.ob.rotation_mode!='QUATERNION':return
        if p is None:return
        t=p.f;role=p.r.role
        segment=self.nudges.setdefault((a,b,c.ob),{})
        segment[t]=(c,None)
        q=self.pts(t,role,[5,6],a,b)
        if q is None:return
        xy,w=q
        sh=[p.at('UpperArm.L'),p.at('UpperArm.R')];uv=[c.uv(x) for x in sh]
        if any(u is None for u in uv):return
        px,py=xy.mean(axis=0);mx,my=(uv[0].x+uv[1].x)*.5,(uv[0].y+uv[1].y)*.5
        actual=(Vector(uv[0][:2])-Vector(uv[1][:2])).length
        if actual<22 or not .52<np.linalg.norm(xy[0]-xy[1])/actual<1.88:return
        if (px-mx)**2+(py-my)**2>158.**2:return
        d=V(float(px-mx),float(py-my),0.)
        d=limit(d,77.)*(w*weight)
        if d.length<.18:return
        root=(sh[0]+sh[1])*.5
        point=c.uv(root)
        if point is None:return
        ray=root-c.p;wanted=ray+c.back(d.x,d.y,point.z)
        swing=align(wanted,ray)
        if swing.angle>radians(4.8):return
        segment[t]=(c,swing.axis*swing.angle)
    def conform(self):
        # Fit the small measured *residual* only. Never filter a camera,
        # its authored moves, or the pose curves. Bracket missing detections
        # with corroborating measurements to avoid single-frame pan pops.
        for (a,b,_),segment in self.nudges.items():
            for f,(c,_) in sorted(segment.items()):
                obs=[(i,segment[i][1]) for i in range(f-6,f+7) if i in segment and segment[i][1] is not None]
                if len(obs)<3:continue
                median=Vector(tuple(float(np.median([v[k] for j,v in obs])) for k in range(3)))
                wsum=0.;total=O.copy()
                for i,v in obs:
                    r=(v-median).length
                    w=(1.-abs(i-f)/7.)**2/(1.+(r/.016)**2)
                    wsum+=w;total+=v*w
                if wsum<.35:continue
                delta=total*(sat((wsum-.35)/2.94)/wsum)
                if delta.length<1e-5:continue
                swing=Quaternion(unit(delta),delta.length)
                c.write(q=swing @ c.q)
                self.stat['pan_refinements']+=1
    def fit(self,c,p,a,b,limbs):
        if not c or not c.usable or not limbs or not self.good:return
        role=p.r.role
        for kind in limbs:
            leg=kind.isupper();sd=-1 if kind.lower()=='r' else 1
            indices=[11,13,15] if leg else [5,7,9]
            if sd<0:indices=[k+1 for k in indices]
            target=self.pts(p.f,role,indices,a,b)
            if target is None:continue
            xy,w=target
            root,joint,tip=chain(sd,leg)
            A,B,C=map(p.at,(root,joint,tip))
            m,n,o=map(c.uv,(A,B,C))
            if any(t is None for t in (m,n,o)):continue
            if min(m.z,n.z,o.z)<.63 or max(m.z,n.z,o.z)>32:continue
            if min(m.x,n.x,o.x)<-32 or max(m.x,n.x,o.x)>992:continue
            if min(m.y,n.y,o.y)<-56 or max(m.y,n.y,o.y)>457:continue
            found=np.asarray((m[:2],n[:2],o[:2]),float)
            expected=c.l*960./c.width*((B-A).length+(C-B).length)/m.z
            if expected<14:continue
            if np.linalg.norm(xy[0]-found[0])>min(121.,.75*expected+11.):continue
            lengths=np.linalg.norm(np.diff(xy,axis=0),axis=1)
            if lengths.min()<4. or lengths.sum()>1.71*expected:continue
            # Use relative joint rays, preserving the planted shoulder/hip.
            # This is not a 2D translation of either actor.
            relative=xy-xy[0]
            wanted=relative+found[0]
            errors=wanted[1:]-found[1:]
            if np.linalg.norm(errors,axis=1).max()>expected*.88+9.:continue
            trust=w*(.56 if leg else .62)
            if p.f not in (a,b):trust*=.75+.25*sat(min(p.f-a,b-p.f)/3.)
            before=float(np.sqrt(np.mean(errors**2)))
            if before<1.1:continue
            r0=p.local(root).copy();r1=p.local(joint).copy()
            old=p.rot(joint)
            # Bounded turn of the proximal bone and independent adjustment
            # of the distal axis. Preserve the outgoing wrist's local twist.
            u=c.back(*errors[0],n.z)
            v=c.back(*errors[1],o.z)
            proximal=align(B-A,B-A+limit(u,(B-A).length*.46))
            p.rotate(root,proximal @ p.rot(root),trust)
            J=p.at(joint)
            bend=(C+v*trust-J)-(C-B)
            adv=align(C-B,C-B+limit(bend,(C-B).length*.31))
            p.rotate(joint,adv @ old)
            J=p.at(joint);E=p.at(tip);u,v=c.uv(J),c.uv(E)
            ok=(u is not None and v is not None)
            if ok:
                after=float(np.sqrt(np.mean((np.asarray((u[:2],v[:2]))-wanted[1:])**2)))
                ok=after<before and (E-C).length<(0.33 if role else .212)
                # No new floor penetration in interior shots.
                if p.f<1168 or 2342<=p.f<=2954:
                    ok=ok and min(J.z,E.z)>=min(B.z,C.z,.062)-.006
            if not ok:
                p.setq(root,r0);p.setq(joint,r1)
            else:
                rows=self.stat['joint_fit']
                data=rows.setdefault(p.r.kind,{'limb_frames':0,'sum_pre':0.,'sum_post':0.,'max_move_mm':0.})
                data['limb_frames']+=1;data['sum_pre']+=before;data['sum_post']+=after
                data['max_move_mm']=max(data['max_move_mm'],round((E-C).length*1000.,3))

# ---- Keyed facial choices and mechanism ----------------------------------

# frame, jaw, lids, brow, gaze. Selected beats replace the original sine
# placeholders on the high-wire and first strike units. The dramatic close-ups
# made with the separate portrait rigs do not use these keys.
EXPR={
 'FirstStrike':[(195,.11,.22,.61,-.33),(211,.14,.19,.77,-.36),(227,.22,.18,.85,-.37),
     (234,.19,.32,.922,-.43),(246,.15,.21,.99,-.416),(258,.443,.16,.91,-.32),
     (269,.54,.19,.92,-.27),(286,.481,.14,.83,-.54),(297,.615,.167,.94,.075),
     (306,.847,.162,1.,.514),(314,.92,.26,.988,.221),(319,.761,.72,1.,.073),
     (322,.337,.81,.98,-.11),(326,.228,.303,.877,-.21),(339,.272,.21,.846,-.162),
     (355,.331,.2,.824,-.392),(371,.621,.152,.91,-.47),(387,.743,.342,.982,-.16),
     (396,.463,.291,.899,.493),(410,.384,.21,.781,.51),(430,.426,.219,.83,.42),
     (455,.561,.24,.914,.175)],
 'Breakout':[(1168,.378,.198,.884,-.331),(1193,.644,.144,.899,-.15),
     (1200,.689,.241,.952,-.077),(1204,.317,.84,.98,.071),(1207,.49,.57,.931,.077),
     (1212,.748,.182,.928,.172),(1224,.834,.109,.824,.251),(1237,.684,.08,.841,.418),
     (1251,.481,.191,.778,-.274),(1278,.316,.174,.844,-.375),(1293,.27,.133,.96,-.451),
     (1294,.378,.143,.91,-.397),(1304,.643,.792,.941,-.451),(1307,.572,.213,.856,-.414),
     (1319,.384,.154,.94,-.45),(1329,.298,.28,.971,-.632),(1338,.711,.317,.99,-.389),
     (1341,.878,.481,1.,-.36),(1347,.347,.168,.938,-.392),(1356,.257,.241,.99,-.641),
     (1368,.531,.146,.956,-.734),(1376,.683,.281,.99,-.811),(1379,.881,.19,.972,-.737),
     (1386,.694,.204,.918,-.526),(1391,.42,.173,.876,-.413)],
 'Inversion':[(1392,.598,.211,.858,-.204),(1438,.334,.25,.882,-.551),
     (1467,.487,.17,.863,-.616),(1489,.713,.207,.952,-.49),(1516,.596,.148,.937,-.37),
     (1564,.491,.183,.841,-.542),(1571,.191,.317,.902,-.491),(1584,.735,.165,.968,-.472),
     (1591,.824,.191,.994,-.574),(1600,.693,.223,.938,-.314)],
 'Lattice':[(1661,.238,.21,.81,.31),(1684,.419,.27,.91,-.672),(1696,.398,.189,.832,-.447),
     (1702,.292,.37,.941,-.317),(1711,.146,.297,.968,-.201),(1718,.324,.18,.814,.38),
     (1791,.371,.23,.921,.413),(1803,.68,.188,.918,-.576),(1816,.481,.297,.967,-.624),
     (1817,.564,.266,.889,-.624),(1822,.652,.531,.94,-.423),(1826,.527,.708,.997,-.381),
     (1831,.603,.294,.921,-.274),(1838,.951,.303,.991,-.561),(1844,.717,.274,.98,-.38),
     (1874,.469,.153,.884,-.5),(1887,.614,.211,.922,-.637),(1894,.423,.212,.904,-.417)]
}
POWER={
 'Breakout':[(1168,.39,.58),(1195,.51,.712),(1207,.82,.882),(1217,.592,.678),
             (1230,.478,.66),(1293,.373,.51),(1305,.516,.63),(1323,.414,.56),
             (1341,.73,.822),(1345,.381,.51),(1374,.298,.42),(1383,.41,.55),(1391,.315,.564)],
 'Inversion':[(1392,.39,.611),(1443,.468,.671),(1454,.724,.844),(1476,.653,.851),
              (1489,.96,.989),(1494,.998,1.),(1503,.742,.86),(1524,.41,.578),
              (1532,.654,.709),(1563,.41,.636),(1600,.406,.438)],
 'Lattice':[(1601,.417,.56),(1658,.31,.526),(1668,.643,.744),(1695,.417,.574),
            (1719,.39,.568),(1753,.531,.741),(1782,.875,.864),(1788,.267,.614),
            (1796,.681,.893),(1810,.507,.78),(1854,.36,.612),(1880,.68,.837),(1894,.424,.614)]}

def expressions(scene,take,getbank,first,last):
    if take not in EXPR:return 0
    keys=set();count=0
    for ob in scene.objects:
        if ob.type!='MESH' or not ob.data.shape_keys:continue
        m=ob.data.shape_keys
        if m in keys or not m.animation_data or not m.animation_data.action:continue
        keys.add(m);bank=getbank(m)
        if not bank.ok:continue
        for sk in m.key_blocks:
            role=sk.name.split(' ')[0]
            if role not in ('Jaw','Lids','Brow','Gaze'):continue
            col=('Jaw','Lids','Brow','Gaze').index(role)
            path=sk.path_from_id('value')
            if (path,0) not in bank.curves:continue
            rows=EXPR[take]
            for f in range(max(first,rows[0][0]),min(last,rows[-1][0])+1):
                value=rail(f,rows)[col]
                bank.push(path,f,(max(sk.slider_min,min(sk.slider_max,value)),),(sk.value,))
            count+=1
    return count

def drive(scene,take,getbank,first,last):
    if take not in POWER:return 0
    count=0
    for ob in scene.objects:
        if not ob.name.startswith('GX | CONTROL') or ob.library:continue
        bank=getbank(ob)
        for col,prop in enumerate(('charge','panel')):
            key='["'+prop+'"]'
            if (key,0) not in bank.curves or prop not in ob:continue
            for f in range(first,last+1):
                bank.push(key,f,(sat(rail(f,POWER[take])[col]),),(float(ob[prop]),))
            count+=1
    return count

def find_cast(scene,bank,stats):
    result={}
    for ob in scene.objects:
        if ob.type!='ARMATURE' or len(ob.pose.bones)!=49:continue
        if any(k not in ob.pose.bones for k in ('Pelvis','Chest','UpperArm.L','Hand.R','Head','Foot.R','Foot.L','Index.01.R')):continue
        rig=Rig(ob,bank(ob))
        if rig.bad:
            stats['preserved'].append(ob.name+': '+rig.bad)
            continue
        if rig.role in result:
            stats['preserved'].append(ob.name+': secondary cast')
            continue
        result[rig.role]=rig
        stats['actors'].append({'role':rig.kind,'rig':ob.name,'scale':round(rig.scale,4),'bones':49,'animated_object':rig.animated})
    return result

def apply(scene,ctx):
    """Author movement in the supplied scene ONLY. No operators, file writes,
    material, plate, render, timebase or camera-marker changes. Caller saves."""
    take=str(ctx['take'])
    first=max(int(ctx['start']),int(scene.frame_start))
    last=min(int(ctx['end']),int(scene.frame_end))
    report={'take':take,'range':[first,last],'actors':[],'preserved':[],'keys':0,
            'joint_fit':{},'pan_refinements':0,'exit_track':[],'wipe_track':[],
            'measurement':'Accepted relative elbow/wrist and knee/ankle RMSE, at 960 x 401. Not a photometric score.'}
    if first>last:
        report['preserved'].append('scene outside requested range')
        return report
    if scene.get('V2 / movement')==take:
        report['preserved'].append('pass already baked')
        return report
    # Dedicated macro and POV rigs have authored non-human controls and/or
    # fragile parent-space hand/relay solves. Keep them explicitly intact.
    if take not in {'Window','FirstStrike','Recovery','Burst','Corridor','Glance','Clap','Regency',
                    'Breakout','Inversion','Lattice','Arrival','Collapse','Gravity',
                    'Collision','Rush','Breach','Aftershock','Pressure'}:
        report['preserved'].append('independent insert, portrait, fixed contact or end hold')
        return report
    markers=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda i:i[0])
    cuts={f for f,c in markers}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,first,last,cuts)
        return banks[o]
    cast=find_cast(scene,bank,report)
    if not cast:
        report['preserved'].append('no compatible direct FK skeleton')
        return report
    measuring=Measured(ctx['root'],report)
    saved=int(scene.frame_current);fraction=float(scene.frame_subframe)
    protected_before=[]
    all_frames=set()
    for f in range(first,last+1):
        sp=cast[0].pose(f) if 0 in cast else None
        hu=cast[1].pose(f) if 1 in cast else None
        active=scene.camera
        for t,cam in markers:
            if t>f:break
            active=cam
        c=Camera(active,bank(active),bank(active.data),f) if active and active.type=='CAMERA' else None
        # Conservatively refuse to touch the original FX-bearing limb chains
        # below. Record world positions before and after for a numeric audit.
        fixed=[]
        if take=='Breach':
            if sp:fixed.append((sp,'Hand.R'))
            if hu:fixed.append((hu,'Hand.R'))
        if take=='Pressure' and hu:fixed.append((hu,'Hand.L'))
        if take=='FirstStrike' and f>=446 and sp:fixed.append((sp,'Hand.R'))
        if take=='Gravity' and sp:fixed.append((sp,'Hand.R'))
        if take in ('Inversion','Lattice') and sp:fixed.append((sp,'Hand.R'))
        if take=='Breakout' and 1225<=f<=1293 and hu and sp:
            fixed.extend([(sp,'Hand.R'),(hu,'Hand.R')])
        locked=[(p,n,p.at(n),p.end(n)) for p,n in fixed]
        if take=='FirstStrike' and sp:opening(f,sp,hu,c,report)
        if take in ('Collision','Rush'):running(f,sp,hu,report)
        if take=='Burst' and sp:camera_wipe(f,sp,c,report)
        if take=='Breakout' and sp and hu:
            if f>=1294:wall_pair(f,sp,hu,c,report)
            else:glass_exit(f,sp,hu,c,report)
        if take in ('Breakout','Inversion','Lattice','Gravity') and sp:aerial(f,sp,hu,c,report)
        accents(take,f,sp,hu)
        for a,b,role,w in AIM:
            if a<=f<=b:
                measuring.compose(c,hu if role else sp,a,b,w)
                break
        for a,b,small,big in FREE:
            if a<=f<=b:
                if sp:measuring.fit(c,sp,a,b,small)
                if hu:measuring.fit(c,hu,a,b,big)
                break
        for p,n,old,new in locked:
            delta=max((old-p.at(n)).length,(new-p.end(n)).length)
            protected_before.append(delta)
            if delta>.00045:raise AssertionError(('protected endpoint moved',f,n,delta))
        for p in (sp,hu):
            if p and p.dirty:
                p.write();all_frames.add(f)
    measuring.conform()
    report['protected_endpoints']=len(protected_before)
    report['protected_max_mm']=round(1000.*max(protected_before,default=0.),5)
    report['pose_frames']=len(all_frames)
    report['facial_channels']=expressions(scene,take,bank,first,last)
    report['mechanism_channels']=drive(scene,take,bank,first,last)
    if take=='Breakout':escape_shards(report)
    for item in banks.values():report['keys']+=item.commit()
    for row in report['joint_fit'].values():
        for k in ('pre','post'):
            row['mean_'+k+'_px']=round(row.pop('sum_'+k)/row['limb_frames'],3)
    if report['keys']:
        scene['V2 / movement']=take
        scene.frame_set(saved,subframe=fraction)
    return report
