"""S32/34/35 • the second pass of the lariat.
All work happens at staging time; no handlers, imported images or external data.
The open side of the building is -Y. Positions below are in stage metres.
"""
from math import sin,cos,pi,radians
from random import Random
import bpy
import numpy as np
from mathutils import Quaternion
from movement import V,X,Y,Z,R,ease,beat,unit,Tracks,Camera,find_cast,suf
from air import axis_frame,focus
from loom import against_wall as original, expose
from lighting import area
import bound,roar,atrium as A,anatomy_hulk as skin
from roar import spline

SIDE=((1696,1718),(1817,1844))
BACK=((1791,1816),)
ALL=((1696,1718),(1791,1844))
_ANCHORS={}

def _stone(h):
    if h.f==1696 or _ANCHORS.get('actor') is not h.r:
        _ANCHORS.clear()
        _ANCHORS.update(actor=h.r,wall=bound.Pier(bpy.context.scene,{}))
        for o in bpy.context.scene.objects:
            if o.parent!=h.r.ob or o.type!='MESH':continue
            kind=skin._inspect(o,False,False)
            if kind and kind[1]=='hand':
                sd=-1 if 'hand r' in skin._normalize(o.name) else 1
                _ANCHORS[sd]=bound.PalmSkin(o)
    return _ANCHORS['wall']

def _press(h,sd,x,z,ray,pole,wall,weight):
    # Touch the pads to a real tile, even while the shoulder turns under the wire.
    goal=V(x,wall.y(x,z)-.105,z)
    nm=suf(sd)
    shoulder=h.at('UpperArm'+nm)
    def plant():
        h.ik(sd,False,goal,shoulder+pole,rebuild=True)
        delta=goal-h.at('Hand'+nm)
        h.wrist(sd,unit(ray+V(0.,max(0.,delta.y)*3.2,0.)),V(-.032*sd,-1.,.026))
        bound._seat_digits(h,sd,weight,wall,h.f)
    plant()
    pad=_ANCHORS.get(sd)
    if pad is not None:
        gap=pad.residual(h,wall)
        if abs(gap)<.042 and abs(gap+.002)>.001:
            goal.y-=gap+.002
            plant()

def _knees(h,f,wall,k):
    # A climbing stagger rather than a symmetric squat. The left toes
    # stay against the stone while the right instep kicks free of it.
    lift=beat(f,1791,1795,1798,1806) if k==34 else 0.
    for sd in (-1,1):
        near=sd<0
        nm=suf(sd)
        if near:
            rot=R(155.+5.*lift,58.+12.*lift,9.)
            goal=V(1.826+.029*lift,-1.131-.153*lift,.128+.125*lift)
        else:
            rot=R(202.,21.,-9.)
            goal=V(.966,-.106-bound._toe_extent(rot,sd),-.565)
        root=h.at('Thigh'+nm)
        # Turn the knee into the wall until the patella just clears it.
        lo,hi=.001,1.43
        for i in range(7):
            theta=(lo+hi)*.5
            p=root+V(-sd*cos(theta),sin(theta),-.11)
            h.ik(sd,True,goal,p,rebuild=True)
            knee=h.at('Shin'+nm)
            if knee.y>wall.y(knee.x,knee.z)-.182:hi=theta
            else:lo=theta
        h.rotate('Foot'+nm,rot)

def _shoulder(h,drop,turn):
    q=h.rot('Clavicle.R')
    h.rotate('Clavicle.R',R(turn,0.,drop)@q)

def _first(f,h,c,wall):
    # The camera stays registered to the horizontal joint. The *actor* recoils.
    d=ease(f,1704,1709)
    c.aim(V(1.398,-.103,1.76),V(-1.,-.022,-.009),2.326,36.65,
          704.-5.*d,146.+1.*d,-.23+.39*d)
    # Look away towards the broken light before turning back across the lens.
    y,z,yaw,pitch=spline(f,[
        (1696,-.993,1.793,55.,15.),(1697,-1.023,1.827,46.,11.),
        (1699,-1.137,1.859,29.,8.),(1701,-1.186,1.872,24.,5.),
        (1702,-1.133,1.894,15.,1.),(1704,-.756,1.937,4.,0.),
        (1706,-.396,1.914,0.,0.),(1708,-.277,1.853,0.,0.),
        (1709,-.28,1.867,0.,0.),(1712,-.278,1.878,0.,0.),
        (1715,-.27,1.867,0.,0.),(1718,-.277,1.857,0.,0.)])
    h.rotate('Head',Quaternion(Z,radians(yaw))@h.rot('Head')@Quaternion(X,radians(pitch)))
    old=bound.facial_landmarks(h,f)
    here=old['head'];tz=z-here.z
    pad=old['contact']
    # Keep the crushed cheek at its measured depth after crossing a bed joint.
    dy=wall.y(pad.x,pad.z+tz)-wall.y(pad.x,pad.z)
    release=1.-ease(f,1705,1708)
    h.move(V(0.,(y-here.y)*release+dy*(1.-release),tz))
    _shoulder(h,5.5+15.3*d,-4.+17.*d)
    _press(h,-1,1.926-.051*d,.988-.031*d,V(-.356,.024,.93),
           V(.512,-.661,-.264),wall,.965)
    _press(h,1,.857,1.435,V(.826,.027,.511),
           V(-.41,-.129,-.479),wall,.931)
    _knees(h,f,wall,32)
    focus(c,c.uv(bound.facial_landmarks(h,f)['eye.R']).z+.032,15.7)

def _wide(f,h,c,wall):
    # The opal sash on the floor below is the fixed horizon for this shot.
    c.aim(V(1.358,-.103,.908),V(.008,1.,-.012),9.73,38.,
          488.2-2.1*ease(f,1795,1806),201.,.21)
    focus(c,9.29,12.)
    rock=beat(f,1794,1798,1799,1804)
    tug=ease(f,1805,1816)
    h.move(V(.137+.047*tug-.059*rock,-.015,.132+.029*rock+.064*tug))
    _shoulder(h,5.1,-.8)
    _press(h,1,.856,1.611,V(-.36,.031,.92),
           V(-.495,-.811,.048),wall,.92)
    _press(h,-1,1.887,1.192,V(.171,.014,.97),
           V(.514,-.821,-.187),wall,.95)
    _knees(h,f,wall,34)

def _second(f,h,c,wall):
    # Rack onto the near cornea before the second pull, not the foreground wrist.
    reach=ease(f,1818,1823)
    _shoulder(h,17.9,17.)
    _press(h,-1,1.835,.919-.043*reach,V(-.277,.031,.94),
           V(.476,-.632,-.391),wall,.953)
    u,v,d,l,bank=spline(f,[
       (1817,392.,84.,1.082,58.,-2.8),(1818,408.,86.,1.073,58.3,-3.2),
       (1819,438.,92.,1.071,58.6,-3.8),(1820,514.,103.,1.078,59.1,-4.7),
       (1821,584.,126.,1.101,59.5,-5.4),(1823,589.,139.,1.118,60.2,-5.2),
       (1825,578.,123.,1.109,60.5,-5.),(1829,573.,89.,1.118,60.5,-5.8),
       (1833,571.,80.,1.125,60.8,-6.2),(1837,573.,94.,1.13,60.9,-6.),
       (1841,575.,108.,1.128,61.,-5.8),(1844,577.,113.,1.126,61.,-5.6)])
    eye=bound.facial_landmarks(h,f)['eye.R']
    c.aim(eye,V(-1.,-.011+.254*reach,.035),d,l,u+5.*(1.-reach),v,bank-1.7*reach)
    focus(c,d+.011,17.)

def against_wall(f,k,c,h,rec):
    if k not in (32,34,35):
        return original(f,k,c,h,rec)
    wall=_stone(h)
    for prop in ('shift_x','shift_y'):
        c.d.push(prop,f,(0.,),(getattr(c.ob.data,prop),))
    c.sx=c.sy=0.
    {32:_first,34:_wide,35:_second}[k](f,h,c,wall)
    h.write()
    pts=bound.facial_landmarks(h,f)
    if f in (1696,1697,1702,1709,1714,1796,1806,1818,1820,1838,1844):
        rec.setdefault('witness',{})[str(f)]={nm:([round(a,4) for a in c.uv(p)] if c.uv(p) is not None else None)
            for nm,p in pts.items() if nm in ('eye.R','head','mouth','ear.R','palm.R','palm.L')}
    return pts

def _gate(o,spans):
    for a,b in spans:expose(o,a,b)

def _douse(o,spans):
    for a,b in spans:
        for f,off in ((a-1,False),(a,True),(b,True),(b+1,False)):
            o.hide_render=o.hide_viewport=off
            o.keyframe_insert('hide_render',frame=f)
            o.keyframe_insert('hide_viewport',frame=f)
    A.constant(o)

def _flash(scene,cast,cam,bank):
    s=cast[0]
    # Give the red stunt two extra exposures to disappear through the embrasure.
    for o in scene.objects:
        if not (o.parent==s.ob or o.name.startswith('GX')):continue
        if not o.animation_data or not o.animation_data.action:continue
        act=o.animation_data.action
        for prop in ('hide_render','hide_viewport'):
            fc=act.fcurves.find(prop)
            if fc and fc.evaluate(1695)<.5 and fc.evaluate(1696)>.5:
                for f,value in ((1696,0.),(1697,0.),(1698,1.)):
                    key=fc.keyframe_points.insert(f,value)
                    key.interpolation='CONSTANT'
                fc.update()
    wrists={}
    for f in (1696,1697,1698,*range(1791,1804)):
        p=s.pose(f)
        if f<1700:
            root=V(-.104+.03*(f-1696),.151+.766*(f-1696),1.717-.036*(f-1696))
            base=axis_frame(V(.164,-1.,.067),-Z)
        else:
            ob=cam[34];cam34=Camera(ob,bank(ob),bank(ob.data),f)
            # A short, forward looping cast; the line stays on the right fist.
            u,v,d,roll=spline(f,[
                (1791,160.,31.,10.92,123.),(1793,161.,30.,9.61,125.),
                (1794,158.,30.,7.99,121.),(1795,78.,24.,5.21,107.),
                (1796,118.,46.,3.711,47.),(1797,227.,68.,3.17,31.),
                (1798,349.,113.,3.1,17.),(1799,468.,171.,3.28,-4.),
                (1801,811.,209.,4.98,-19.),(1803,991.,248.,6.51,-30.)])
            q=cam34.q
            root=cam34.p+q@V((u-240.)*d*cam34.width/(cam34.l*480.),
                              (100.5-v)*d*cam34.width/(cam34.l*480.),-d)
            a=radians(roll)
            base=q@axis_frame(V(cos(a),sin(a),.316),Z)
        chest=base@R(12.,-9.,2.)
        p.body(root,base@R(-6.,18.,-1.),chest,chest@R(21.,-24.,-11.))
        for sd in (-1,1):
            L=suf(sd);arm=p.at('UpperArm'+L)
            if f<1700:
                armvec=V(.083,-.528,.063) if sd>0 else V(-.17,.313,-.207)
                elbow=arm+V(.21*sd,-.097,-.466)
            else:
                armvec=q@(V(.294,-.287,-.191) if sd==1 else V(.212,-.021,-.492))
                elbow=arm+q@V(.21*sd,-.44,.093)
            p.ik(sd,False,arm+armvec,elbow,rebuild=True)
            p.wrist(sd,armvec,chest@X)
            p.fingers(sd,(.046,.87,.92,.057,.41) if sd<0 else (.19,.24,.346,.28,.29),8.)
            knee=root+base@V(.324*sd,-.347,-.391)
            ank=root+base@V(.411*sd,.258+.19*sd,-.61+.151*sd)
            if f>=1791:
                knee=root+q@V(-.342+.04*sd,-.087+.064*sd,.154+.095*sd)
                ank=root+q@V(.103+.109*sd,-.398+.057*sd,.039+.115*sd)
            p.ik(sd,True,ank,knee,rebuild=True)
            p.rotate('Foot'+L,base@R(11.*sd,28.+11.*sd,8.))
        p.write()
        wrists[f]=p.end('Hand.R')
    return wrists


class _Surface:
    """Height field in an anatomical plane. The points are the skinned
    surfaces of the current pose. No sensor space or camera data is used."""
    def __init__(self,xyz,mode):
        self.mode=mode
        if mode=='back':u,v,w=xyz[:,0],xyz[:,2],-xyz[:,1]
        else:u,v,w=xyz[:,1],xyz[:,2],xyz[:,0]
        self.scale=285. if mode=='brow' else 102.
        self.au=float(u.min())-.032;self.av=float(v.min())-.032
        i=np.rint((u-self.au)*self.scale).astype('i')
        j=np.rint((v-self.av)*self.scale).astype('i')
        a=np.full((int(i.max())+4,int(j.max())+4),-10.,'f')
        np.maximum.at(a,(i,j),w)
        for cost in (.0015,.004,.009,.018):
            b=a.copy()
            a[1:]=np.maximum(a[1:],b[:-1]-cost)
            a[:-1]=np.maximum(a[:-1],b[1:]-cost)
            a[:,1:]=np.maximum(a[:,1:],b[:,:-1]-cost)
            a[:,:-1]=np.maximum(a[:,:-1],b[:,1:]-cost)
        self.a=a
    def at(self,u,v):
        a=self.a
        i=round((u-self.au)*self.scale);j=round((v-self.av)*self.scale)
        if i<0 or j<0 or i>=a.shape[0] or j>=a.shape[1]:return -10.
        return float(a[i,j])

def _strand(batch,bank,material,name,paths,width,number=1,beads=0.,spread=.0013):
    # Shared knots carry the load; the secondary, fine plies turn around the core.
    frames=sorted(paths)
    lo,hi=frames[0],frames[-1]
    n=len(paths[lo])
    for p in range(number):
        cu=bpy.data.curves.new('Knot / '+name+' / %02d'%(p+1),'CURVE')
        cu.dimensions='3D';cu.bevel_resolution=1;cu.use_fill_caps=True
        cu.bevel_depth=width*(1. if p==0 else .332+.076*sin(p*2.03))
        cu.materials.append(material)
        spl=cu.splines.new('POLY');spl.points.add(n-1)
        ob=bpy.data.objects.new(cu.name,cu);batch.objects.link(ob)
        expose(ob,lo,hi)
        tr=bank(cu)
        for i,pt in enumerate(spl.points):
            t=i/(n-1.)
            pt.radius=(.84+.15*sin(i*7.3+p)+beads*max(0.,sin(i*2.164+p))**6)
            track=pt.path_from_id('co')
            for f in frames:
                a=paths[f][i].copy()
                if p:
                    ang=2.62*p+t*11.8+.021*f
                    v=V(.51*cos(ang),.64*sin(ang),cos(ang+.404))
                    a+=v*(spread*sin(t*pi)*(1.+.18*sin(.66*f+i)))
                tr.push(track,f,(*a,1.),tuple(pt.co))

def _span(u,v,n,sag=.0,phase=0.):
    out=[]
    for i in range(n):
        t=i/(n-1.)
        p=u.lerp(v,t)
        p.z+=(-sag+.0021*sin(phase+8.22*t))*sin(pi*t)
        p.y+=.0031*sin(phase+9.82*t)*sin(pi*t)
        out.append(p)
    return out

def _tension(points,axis,sign,slack=.0008):
    # A cord bridges dips between protruding muscles, rather than painting the surface.
    for rep in range(9):
        loads=[v[axis]*sign for v in points]
        for i in range(1,len(points)-1):
            points[i][axis]=sign*max(loads[i],.5*(loads[i-1]+loads[i+1])-slack)
    return points

def _cables(scene,cast,bank,wrists,r):
    # Suppress only the straight shortcuts from the preliminary wire rig.
    retired=0
    for o in list(scene.objects):
        if not o.name.startswith('Lines   /') or o.type!='CURVE':continue
        act=o.animation_data and o.animation_data.action
        fc=act and act.fcurves.find('hide_render')
        if not fc or all(fc.evaluate(f)>.5 for f in (1696,1791,1817)):continue
        if any(fc.evaluate(f)<.5 for f in (1661,1845,1874)):continue
        o.animation_data_clear()
        o.hide_render=o.hide_viewport=True
        retired+=1
    batch=bpy.data.collections.new('Knot   /   filaments under load')
    scene.collection.children.link(batch)
    damp=roar._loom_mat();damp.name='Knot   /   wet dragline'
    sh=damp.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Emission Color'].default_value=(.279,.347,.393,1.)
    sh.inputs['Emission Strength'].default_value=.57
    pearl=A.mat('Salt on the lace','d3d7d4',.44,.116,em=.414)
    actor=cast[1]
    mantle=roar._Mantle(actor.pose(1696),scene,bank)
    kind={}
    for o in scene.objects:
        if o.type=='MESH' and o.parent==actor.ob:
            tag=skin._inspect(o,False,False)
            if tag:kind[tag[1]]=o
    head=bound.Shell(kind['head'],bank)
    bands=[{},{}]
    # Sling on the upper arm, not across the eyes. It takes up slack as the
    # back rolls toward the stone, and slips down once he starts to push off.
    for f in range(1696,1719):
        h=actor.pose(f)
        pos=mantle.skin(h)
        socket=h.at('UpperArm.R')
        mask=(pos[:,0]>socket.x-.22)&(pos[:,2]>socket.z-.168)
        near=pos[mask] if np.any(mask) else pos
        limit=float(near[:,1].min())
        field=_Surface(pos,'sleeve')
        pickup=ease(f,1702,1708)
        slip=ease(f,1709,1718)
        for j,paths in enumerate(bands):
            edge=V(socket.x+.011,limit+.039+.194*pickup-.053*j,socket.z+.253-.112*j-.026*slip)
            # A short diagonal purchase on the turned deltoid.
            travel=.147+.464*pickup-.159*slip-.293*j
            contact=V(socket.x+.119,min(-.203,edge.y+travel),edge.z-.509)
            q=_span(edge,contact,23,.006,.26*f)
            for v in q:
                v.x=max(v.x,field.at(v.y,v.z)+.006)
            _tension(q,0,1)
            tie=V(2.09-.215*j,-.108,.397-.144*j)
            q+=_span(q[-1],tie,5,.004,.38*f)[1:]
            paths[f]=q
    for j,paths in enumerate(bands):
        _strand(batch,bank,pearl,'Deltoid %d'%j,paths,.00193 if j==0 else .00112,2,.59,.0022)
    # The reverse presents continuous trajectories across the entire facade.
    # The long tails exit through the neighbouring stone courses, and the
    # intermediate waypoints settle on the deformed shoulder blades.
    layout=[(1.548,-.289,.0041),(1.785,-.271,.0035),(1.296,.277,.00385),
            (1.072,.107,.00315),(1.88,-.128,.0033),(1.269,-.647,.0035)]
    runs=[{} for spec in layout]
    lash={};free={}
    for f in range(1791,1817):
        h=actor.pose(f)
        env=_Surface(mantle.skin(h),'back')
        for j,(z0,slope,radius) in enumerate(layout):
            if j==5 and f<1798:continue
            pulse=.028*sin(.461*f+j*.735)
            z0=z0+(.061*ease(f,1805,1816)+pulse if j in (1,2,4) else 0.)
            # The sixth wire lays down behind the passing wrist.
            if j==5:slope+=.166*(1.-ease(f,1798,1805))
            q=[]
            for i in range(33):
                x=-4.054 if i==0 else 6.813 if i==32 else 1.363+(i-16)*.084
                z=z0+slope*(x-1.363)
                if i in (0,32):
                    y=-.113
                else:
                    y=min(-.296,-env.at(x,z)-.014)
                q.append(V(x,y,z))
            # Taut unequal-length segments between the pins and the high
            # points on the scapulae. Compute lower hull, including the walls.
            hull=[]
            for i,p in enumerate(q):
                while len(hull)>1:
                    a,b=q[hull[-2]],q[hull[-1]]
                    if (p.y-b.y)*(b.x-a.x)>(b.y-a.y)*(p.x-b.x):break
                    hull.pop()
                hull.append(i)
            for a,b in zip(hull,hull[1:]):
                for i in range(a+1,b):
                    t=(q[i].x-q[a].x)/(q[b].x-q[a].x)
                    q[i].y=(1.-t)*q[a].y+t*q[b].y-.004*sin(pi*t)
            runs[j][f]=q
        if 1794<=f<=1801:
            # Use the hand reached by the stunt performer, not a nominal
            # off-camera launch point. Hold the other end at the broken sash.
            knot=V(.163,-.223,2.215)
            lash[f]=_span(knot,wrists[f],21,.019,.6*f)
            free[f]=_span(knot+V(.087,0.,.034),wrists[f],21,.035,.5*f)
    for j,paths in enumerate(runs):
        _strand(batch,bank,pearl,'Bay %d'%j,paths,layout[j][2],2,.4,.0079)
    _strand(batch,bank,pearl,'Exit loop',lash,.0051,3,.35,.021)
    _strand(batch,bank,pearl,'Loose end',free,.003,2,.33,.023)
    # A single, damp line above the eyebrow appears only on the second
    # impact. The first temple turn (1817–20) remains completely clean.
    temple={}
    for f in range(1821,1845):
        p=actor.pose(f)
        pts=bound.facial_landmarks(p,f)
        M,t=bound._basis_part(p,'Head')
        verts=bound._world(head.sample(f),M,t)
        env=_Surface(verts,'brow')
        ear=pts['ear.R'];eye=pts['eye.R']
        a=ear+V(.055,.008,.049)
        b=V(eye.x+.038,-.108,eye.z+.061+.014*ease(f,1822,1832))
        q=[]
        for i in range(51):
            w=i/50.
            v=a.lerp(b,w)
            skin_x=env.at(v.y,v.z)
            v.x=max(v.x,skin_x+.0039)
            v.z+=.00071*sin(1.73*i+.182*f)*sin(w*pi)
            q.append(v)
        temple[f]=_tension(q,0,1,.00017)
    _strand(batch,bank,damp,'Temple purchase',temple,.00122,3,1.18,.00274)
    r['silk']={'suppressed':retired,'laid':len(batch.objects),'outer_points':mantle.n,
               'temple_first':1821,'gross_cast_frames':[1794,1801]}

def _chips(scene):
    flakes=A.mat('Electric edge • fracture','d9eff4',.178,.575,em=.496)
    smoke=A.mat('Cold edge • fracture','53687b',.189,.821)
    rnd=Random(87)
    for i in range(22):
        size=rnd.uniform(.005,.029)
        b=A.Batch(scene.collection,'Edge fragment • %02d'%i)
        s=b.push([(-size,0.,size*.69),(.4*size,-.002,-.65*size),(.95*size,.001,.31*size),
                  (.013*size,-.0037,.19*size)])
        for u,v,w in ((0,1,2),(0,3,1),(1,3,2),(2,3,0)):
            b.poly([s+u,s+v,s+w],'Electric edge • fracture' if u%2==0 else 'Cold edge • fracture')
        o=b.finish()
        a=1696+i%3
        expose(o,a,a+9)
        p=V(rnd.uniform(.126,.57),-.11,rnd.uniform(1.655,1.89))
        d=V(rnd.uniform(-1.,1.41),rnd.uniform(-1.03,-.12),rnd.uniform(-.27,1.37))
        for f in range(a,a+11):
            t=(f-a)/24.
            o.location=p+d*t-Z*4.91*t*t
            o.rotation_euler=(.53*f+.18*i,.71*f+.18*i,.415*f-.46*i)
            o.keyframe_insert('location',frame=f)
            o.keyframe_insert('rotation_euler',frame=f)


def _sashes(scene):
    # A slightly raised storm sash to catch a rim on the Venetian blind,
    # the damaged stock on the far right and two occupied offices.
    def make(key,color,gloss=.48,metal=.21,emit=0.):
        A.mat(key,color,gloss,metal,em=emit)
    make('L / black reveal','142029',.64)
    make('L / return','67777a',.46,.53)
    make('L / bright stile','b8c5c2',.42,.37,.082)
    make('L / blind','546366',.58,.24)
    make('L / window shade','203444',.455,.36,.144)
    make('L / void','070e16',.77,.031)
    make('L / inside','384f57',.49,.183,.091)
    make('L / neon','e1f1e6',.515,.056,.62)
    make('L / apartment','ffc17a',.453,.153,3.69)
    make('L / light fall','b48650',.591,.22,.62)
    make('L / jagged edge','7b949c',.227,.612,.146)
    make('L / filler','838384',.77,.024)
    mat=next((m for m in bpy.data.materials if 'ashlar limestone' in skin._normalize(m.name)),None)
    if mat:A.MAT['L / filler']=mat
    b=A.Batch(scene.collection,'Spandrels • east elevation',bevel=.0031)
    r=Random(311)
    for col in range(-1,3):
        x=col*2.716
        # The returns are outside the existing casement. They cast real
        # shadows into the glazing cavity under the slab immediately above.
        b.box((x,-.182,.834),(1.278,.068,.852),'L / filler')
        b.box((x,-.168,.43),(1.307,.075,.045),'L / black reveal')
        b.box((x,-.214,.883),(1.265,.011,.009),'L / black reveal')
        for row in (0,-1):
            base=1.283+3.532*row
            height=2.645
            shattered=(col==2 and row==0)
            b.box((x,-.133,base+.5*height),(1.244,.038,height),
                  'L / void' if shattered else 'L / window shade')
            b.box((x,-.177,base), (1.354,.121,.061),'L / return')
            b.box((x,-.193,base+.014),(1.343,.084,.014),'L / bright stile')
            for sd in (-1,1):
                b.box((x+sd*.608,-.189,base+.5*height),(.061,.092,height),'L / black reveal')
                b.box((x+sd*.572,-.201,base+.5*height),(.028,.074,height),'L / return')
                b.box((x+sd*.566,-.241,base+.5*height),(.009,.014,height),'L / bright stile')
            if col in (0,1):
                for j in range(15):
                    z=base+height*(j+.5)/15.
                    b.box((x,-.159,z),(1.14,.009,.149),'L / inside' if j%3 else 'L / window shade')
                if col==0:
                    # Amber clerestory glow repeated below the breached window.
                    z=base+(.49 if row==0 else 2.086)
                    b.box((x-.467,-.168,z),(.168,.016,.405),'L / light fall')
                    b.box((x-.476,-.18,z),(.106,.019,.312),'L / apartment')
                    b.box((x-.429,-.191,z+.034),(.019,.014,.296),'L / blind')
                if col==1 and row==-1:
                    for i in range(23):
                        b.box((x,-.184,base+.756+i*.083),(1.13,.067,.028),'L / blind',(.417,0.,0.))
                if row==0:
                    for i in range(4):
                        b.box((x+.043*i,-.179,base+1.233),(.031,.025,.018),'L / neon')
            if not shattered:
                for j in range(1,7):
                    z=base+height*j/7.
                    if col==0 and row==0 and j in (1,2):
                        b.bar((x-.564,-.268,z),(x+.544,-.365,z+.061),.027,.024,'L / bright stile')
                        if j==1:
                            b.box((x,-.203,z+.196),(1.075,.014,.34),'L / return',(.045,-.041,0.))
                    else:
                        b.box((x,-.207,z),(1.155,.045,.033),'L / bright stile')
                        b.box((x,-.212,z-.023),(1.149,.03,.015),'L / black reveal')
                for j in (-1,1):
                    b.box((x+.375*j,-.197,base+height*.5),(.012,.016,height),'L / return')
            else:
                for j in range(1,6):
                    z=base+height*j/7.
                    for sd in (-1,1):
                        u=r.uniform(.114,.408)
                        b.bar((x+.571*sd,-.197,z),(x+(.571-u)*sd,-.29,z+.083*sd),.023,.021,'L / return')
                for j in range(34):
                    sd=(-1)**j;z=base+.016+r.uniform(.01,1.977)
                    u=x+.555*sd
                    k=b.push([(u,-.206,z),(u,-.205,z+.166),(u-sd*r.uniform(.027,.129),-.223,z+.048)])
                    b.poly([k,k+1,k+2],'L / jagged edge')
    o=b.finish()
    _gate(o,BACK)
    # On the end bay the deep reveal carries on towards the next
    # window, not into an empty blue void. Return the joint into the jamb.
    make('L / dressed edge','706e67',.77,.024)
    make('L / dull seal','292d2d',.841,.013)
    A.mat('L / pitted stool','777b7b',.731,.032,other='31353e',grain=(16.,31.,7.))
    b=A.Batch(scene.collection,'Cut stone • stop at the reveal',bevel=.0041)
    for j in (0,1,2,3):
        z=(j+.5)*.88
        b.box((2.246,.017,z),(.309,.239,.872),'L / filler')
        b.box((2.426,.008,z),(.054,.245,.873),'L / pitted stool')
        b.box((2.461,.013,z),(.025,.226,.872),'L / dull seal')
        b.box((2.491,.022,z),(.037,.226,.872),'L / pitted stool')
        b.box((2.531,.068,z),(.043,.247,.877),'L / bright stile')
        b.box((2.578,.081,z),(.041,.207,.877),'L / dull seal')
    b.box((2.754,.131,1.807),(.426,.026,2.267),'L / window shade')
    for k in range(5):
        b.box((2.742,.051,.694+k*.458),(.421,.093,.026),'L / return')
    _gate(b.finish(),((1696,1718),))
    # A narrow pressure joint visible along the terminal lift of his jaw.
    b=A.Batch(scene.collection,'Crush • inset joint')
    b.box((2.061,-.113,1.607),(.693,.009,.0058),'L / dull seal')
    b.box((2.064,-.114,1.602),(.693,.007,.0023),'L / dressed edge')
    _gate(b.finish(),((1817,1844),))

def _horizon(scene):
    # Exchange only the two portrait sight-lines for a lower district, well
    # behind the facade. Every building has a footprint, side faces and a roof.
    for o in list(scene.objects):
        name=skin._normalize(o.name)
        if o.type=='MESH' and (name.startswith(('south roof','west roof','metropolis parapets','park paths'))):
            _douse(o,SIDE)
    from metro import Streets
    rng=Random(119247);u=rng.uniform
    mats=[]
    for i,hexval in enumerate(['697b87','8a99aa','a5a4a1','816e68','596470','556d81',
                               'b3a699','9cabb3','73899d','6d879a','c5b5a7','c2c8c6']):
        a=A.mat('Haze • %02d'%i,hexval,.639,.08,em=.604)
        tree=a.node_tree;sh=tree.nodes.get('Principled BSDF')
        # Random window reflectance in world metres, shared by all elevations.
        coord=tree.nodes.new('ShaderNodeNewGeometry');coord.location=(-1110,714)
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.location=(-883,591)
        noise.inputs['Scale'].default_value=.67
        noise.inputs['Roughness'].default_value=.67
        tree.links.new(coord.outputs['Position'],noise.inputs['Vector'])
        ramp=tree.nodes.new('ShaderNodeValToRGB');ramp.location=(-646,681)
        rgb=A.rgb(hexval)
        for e,v,j in zip(ramp.color_ramp.elements,(.275,.713),(.652,1.18) if i in (8,9) else (.317,1.52)):
            e.position=v;e.color=tuple(j*x for x in rgb[:3])+(1.,)
        tree.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
        tree.links.new(ramp.outputs['Color'],sh.inputs['Base Color'])
        tree.links.new(ramp.outputs['Color'],sh.inputs['Emission Color'])
        a.cycles.emission_sampling='NONE'
        mats.append(a)
    city=bpy.data.collections.new('Knot   /   lower west side')
    scene.collection.children.link(city)
    b=Streets(city,mats)
    for row in range(62):
        d=194.+row*16.4
        pitch=6.9 if d<630 else 8.8
        for block in range(-int(.52*d/pitch)-2,5):
            x=-d+u(-2.2,2.2);y=block*pitch+u(-.77,.77)
            w=u(4.4,8.67);depth=pitch*u(.65,.97)
            z=u(-137.,-66.) if d<664. else u(-88.,-22.)
            idx=rng.choice((0,1,2,3,4,5,6,7,10)) if d<578. else rng.choice((5,8,9,9,9,8))
            b.box(x,y,(-149.+z)*.5,w,depth,149.+z,idx)
            b.box(x,y,z,w+.23,depth+.15,.384,7 if d<571. else 8)
            if row<34:
                b.box(x,y,z+.118,w-.512,depth-.52,.213,rng.choice((1,2,3,6,11)))
                for j in range(rng.randint(1,4)):
                    b.box(x+u(-1.88,1.88),y+u(-1.862,1.862),z+.599,
                          u(.927,3.21),u(.94,3.21),u(.613,2.369),rng.randrange(8))
                if row<14:
                    for j in range(0,int(143.+z),4):
                        b.box(x,y,z-2.-j,w+.089,depth+.04,1.61,rng.choice((3,4,5)))
            if rng.random()<.119:
                b.box(x+.68,y,z+3.1,.157,.144,8.493,1)
    b.done()
    for o in city.objects:
        o.name='Knot   /   railed roofs • depth to 950 m'
        o.visible_shadow=o.visible_diffuse=False
        _gate(o,SIDE)
    return len(b.v)

def _grades(socket,levels):
    """Gate a scalar control to these three takes and restore the source."""
    initial=socket.default_value
    for (a,b),v in zip(((1696,1718),(1791,1816),(1817,1844)),levels):
        for f,value in ((a-1,initial),(a,v),(b,v),(b+1,initial)):
            if f in (1816,1817) and value==initial:continue
            socket.default_value=value
            socket.keyframe_insert('default_value',frame=f)
    socket.default_value=initial

def _colour(material,bs,tag,tone,weight):
    tree=material.node_tree
    dest=bs.inputs['Base Color']
    node=tree.nodes.new('ShaderNodeMixRGB');node.label=tag;node.blend_type='MULTIPLY'
    node.location=(bs.location.x-202,bs.location.y+407)
    node.inputs[0].default_value=0.
    _grades(node.inputs[0],weight)
    if dest.is_linked:tree.links.new(dest.links[0].from_socket,node.inputs[1])
    else:node.inputs[1].default_value=dest.default_value
    node.inputs[2].default_value=(*tone,1.)
    tree.links.new(node.outputs[0],dest)
    return node

def _matte(mat,bs,label):
    # The shoulder in this light is chalked, not oiled. Keep pores and
    # colour in cast coordinates so neither swims with the moving arm.
    nt=mat.node_tree
    body=label in ('body','hand')
    rest=nt.nodes.new('ShaderNodeAttribute')
    rest.attribute_name=skin.REST
    rest.location=(-1530,1670)
    n=nt.nodes.new('ShaderNodeTexNoise');n.location=(-1309,1650)
    n.label='Chalk caught in the cuticle'
    n.inputs['Scale'].default_value=88. if body else 147.
    n.inputs['Detail'].default_value=3.74
    n.inputs['Roughness'].default_value=.667
    nt.links.new(rest.outputs['Vector'],n.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-1046,1640)
    lo,hi=ramp.color_ramp.elements
    lo.position=.277;lo.color=(.19,.221,.253,1.)
    hi.position=.691;hi.color=(1.694,1.573,1.385,1.)
    nt.links.new(n.outputs['Fac'],ramp.inputs['Fac'])
    dust=_colour(mat,bs,'Granular dust',(1.,1.,1.),(.822,.54,.836))
    dust.location=(-529,1671)
    nt.links.new(ramp.outputs['Color'],dust.inputs[2])
    rough=bs.inputs['Roughness']
    if rough.is_linked:
        m=nt.nodes.new('ShaderNodeMath')
        m.operation='ADD';m.use_clamp=True;m.location=(-23,-1071)
        nt.links.new(rough.links[0].from_socket,m.inputs[0])
        m.inputs[1].default_value=0.
        _grades(m.inputs[1],(.22,.108,.288) if body else (.114,.066,.146))
        nt.links.new(m.outputs[0],rough)

def _bite(o,bank,r):
    # The inferior arch is tucked inside the old lip; tip it forward with
    # the bite. Preserve root radii, tooth spacing and the existing jaw key.
    v=skin._basis(o.data)
    if len(v)!=3200:return
    q=v.reshape(16,200,3)
    d=np.zeros_like(q)
    for j,block in enumerate(q):
        x,y,z=block.T
        w=(z-z.min())/max(1.e-6,float(np.ptp(z)))
        if j%2==0:
            d[j,:,1]=-.0041-.0042*w
            d[j,:,2]=.0029+.0044*w
        else:
            d[j,:,1]=-.0019-.0011*(1.-w)
            d[j,:,2]=-.00052-.0025*(1.-w)
    from collections import Counter
    report={'shape_counts':Counter(),'largest_delta_mm':0.}
    # Tooth normals and edge wear come from the native arch. The amount of
    # reveal follows the jaw, not a separate animated surface in front of it.
    rows=[(1696,.23),(1707,.35),(1710,.726),(1713,1.),(1718,.753),
          (1817,.968),(1824,.99),(1828,1.),(1844,1.)]
    profile=[(f,spline(f,rows)[0]) for a,b in SIDE for f in range(a,b+1)]
    roar._path_key(o,'Knot / lifted incisors',d.reshape(-1,3),bank,profile,report,.021)
    r['dental_correction_mm']=report['largest_delta_mm']

def _look(scene,cast,bank,r):
    rig=cast[1].ob
    acted=set();painted=set()
    jawkeys=[
        (1696,.049,.183),(1699,.052,.19),(1702,.087,.37),
        (1704,.081,.37),(1707,.044,.65),(1710,.084,.42),
        (1713,.117,.36),(1716,.094,.31),(1718,.081,.39),
        (1817,.109,.52),(1819,.107,.63),(1821,.11,.885),
        (1824,.114,.992),(1825,.129,.954),(1827,.218,.55),
        (1829,.414,.369),(1833,.489,.342),(1837,.514,.354),
        (1840,.501,.367),(1844,.563,.379)]
    temple=bpy.data.collections.new('Knot   /   silver in temple')
    enamel=bpy.data.collections.new('Knot   /   return into mouth')
    for o in scene.objects:
        if o.type!='MESH' or o.parent!=rig:continue
        tag=skin._inspect(o,False,False)
        label=tag[1] if tag else ''
        if label in ('curl','scalp','grey','wisp','beard','head'):temple.objects.link(o)
        if label in ('teeth','cavity') or o.name.startswith('R3   /'):enamel.objects.link(o)
        if label=='teeth':_bite(o,bank,r)
        kb=o.data.shape_keys
        if kb and kb not in acted:
            acted.add(kb)
            for k in kb.key_blocks:
                if k.name.split(' ')[0]=='Jaw' or k.name==roar.JAW:ch=0
                elif k.name.split(' ')[0]=='Lids':ch=1
                else:continue
                for a,b in SIDE:
                    for f in range(a,b+1):
                        v=spline(f,jawkeys)[ch]
                        bank(kb).push(k.path_from_id('value'),f,(v,),(k.value,))
        for mat in o.data.materials:
            if mat is None or mat in painted or not mat.use_nodes:continue
            painted.add(mat)
            tone=skin._normalize(mat.name)
            for bs in list(mat.node_tree.nodes):
                if bs.type!='BSDF_PRINCIPLED':continue
                if label in ('body','hand','head','lip','beard','fold'):
                    body=label in ('body','hand')
                    _colour(mat,bs,'Dust at the wall',
                            (1.043,.883,.779) if body else (.284,.409,.494) if label=='lip'
                            else (.757,.702,.78),(.79,.34,.84))
                    if label in ('body','head'):_matte(mat,bs,label)
                    spec=bs.inputs.get('Specular IOR Level')
                    if spec is not None and not spec.is_linked:
                        _grades(spec,(.075,.154,.042) if body else (.121,.24,.117))
                    # Reduce the wet sheen on the rear shoulder, retaining all pores.
                    coat=bs.inputs.get('Coat Weight')
                    if body and coat is not None and coat.is_linked:
                        tree=mat.node_tree
                        mul=tree.nodes.new('ShaderNodeMath')
                        mul.operation='MULTIPLY';mul.label='Wetness • cleared by silk'
                        mul.location=(bs.location.x-225,bs.location.y-546)
                        tree.links.new(coat.links[0].from_socket,mul.inputs[0])
                        mul.inputs[1].default_value=1.
                        _grades(mul.inputs[1],(.152,.554,.084))
                        tree.links.new(mul.outputs[0],coat)
                if label=='white':
                    _colour(mat,bs,'In shadow beneath the brow',(.106,.109,.124),(.89,.31,.971))
                if label=='teeth':
                    _colour(mat,bs,'Wet shadow • top arch',(.541,.641,.771),(.79,.4,.851))
                if label in ('curl','scalp','grey','wisp'):
                    _colour(mat,bs,'Pale limestone in curls',(4.26,4.64,5.02),(.43,.18,.833))
                if any(w in tone for w in ('trouser','denim','canvas','pants','shorts','cotton','twill','weft','waist','selvedge','torn','khaki','fatigue','seam')):
                    _colour(mat,bs,'Charcoal frayed fabric',(.085,.117,.196),(.29,.956,.24))
                    if not bs.inputs['Specular IOR Level'].is_linked:
                        _grades(bs.inputs['Specular IOR Level'],(.161,.077,.168))
    for mat in bpy.data.materials:
        if mat.use_nodes and skin._normalize(mat.name).startswith('ashlar '):
            for bs in list(mat.node_tree.nodes):
                if bs.type=='BSDF_PRINCIPLED':
                    _colour(mat,bs,'Jamb in shade',(.374,.341,.312),(.73,.115,.29))
    # Small sources live just outside the wall, never camera-parented.
    lamps=[]
    for name,p,t,wh,pow,rgb,spread,spans in [
        ('White temple',(1.057,-.912,2.156),(1.632,-.405,1.794),(.31,.568),5.2,(.734,.869,1.),69,SIDE),
        ('Hollow of cheek',(2.611,-.624,1.774),(1.607,-.229,1.558),(.772,.533),2.75,(.698,.867,1.),78,SIDE),
        ('Wet teeth',(2.176,-.141,1.421),(1.707,-.179,1.529),(.173,.133),1.34,(.864,.94,1.),65,((1817,1844),)),
        ('Cold west ridge',(.611,-1.73,2.791),(1.215,-.684,1.613),(.476,1.21),19.7,(.832,.914,1.),82,BACK)]:
        tag=area(scene,'Knot   /   '+name,p,t,wh,pow,rgb,spread)[0]
        _gate(bpy.data.objects[tag],spans)
        if name in ('Wet teeth','White temple'):
            lamp=bpy.data.objects[tag]
            lamp.visible_glossy=False
            if hasattr(lamp,'light_linking'):
                lamp.light_linking.receiver_collection=temple if name=='White temple' else enamel
        lamps.append(tag)
    # Reduce the existing broad foreground kicker for the tight lens.
    for ob in scene.objects:
        if ob.type!='LIGHT' or 'Top trim' not in ob.name:continue
        l=ob.data;start=l.energy
        for f,x in ((1695,1.),(1696,.578),(1718,.578),(1719,1.),(1790,1.),(1791,.81),
                    (1816,.81),(1817,.156),(1844,.156),(1845,1.)):
            l.energy=start*x;l.keyframe_insert('energy',frame=f)
        for fc in l.animation_data.action.fcurves:
            if fc.data_path=='energy':
                for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
    r.update(lamps=lamps,acting_surfaces=len(acted))

def finish(scene,r):
    """Bake the detail passes after loom has committed the two FK performers."""
    if scene.get('Knot / baked'):return {}
    cuts={int(m.frame) for m in scene.timeline_markers if m.camera}
    cameras={int(m.camera.name[:2]):m.camera for m in scene.timeline_markers if m.camera}
    if not {32,34,35}.issubset(cameras):return {}
    rec={'actors':[],'preserved':[]}
    tracks={}
    def bank(data):
        if data not in tracks:tracks[data]=Tracks(data,1601,1894,cuts)
        return tracks[data]
    cast=find_cast(scene,bank,rec)
    if not {0,1}.issubset(cast):return {}
    _ANCHORS.clear()
    wrists=_flash(scene,cast,cameras,bank)
    _look(scene,cast,bank,rec)
    _cables(scene,cast,bank,wrists,rec)
    _chips(scene)
    _sashes(scene)
    rec['roof_vertices']=_horizon(scene)
    rec['baked_keys']=sum(t.commit() for t in tracks.values())
    scene['Knot / baked']=True
    r['knot']=rec
    scene.frame_set(1601)
    print('KNOT | wet dragline / three cuts',rec,flush=True)
    return rec

