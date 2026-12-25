"""R3 • Breakfall / contact edits for the west rooms and the second-room pin.
The input is the native R2 scene, post sculpt. Nothing reads a plate at build
or render time. Bones, chip geometry, shutter guards, keys and camera optics
remain editable; no runtime scripts, solvers, projection or handler required.
"""
from math import pi, radians, sin, cos, sqrt, exp
import random
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix
import movement as M
import tracks
from movement import V, X, Y, Z, unit, sat, ease, rail, beat, suf, limit

STAMP = 'R3 / Breakfall 1.1'
SHOTS = {
    'Collision':[(49,2342,2389,2385),(50,2390,2467,2451),(51,2468,2517,2497)],
    'Aftershock':[(59,2806,2828,2814),(61,2849,2918,2862)],
    'Hammer':[(62,2919,2954,2933)],
    'Pressure':[(63,2955,3012,2977),(64,3013,3059,3025),(65,3060,3131,3074)]}

def clip(x,a,b):return max(a,min(x,b))
def dist(p,a):return (p-a).length
def point(p,b,offset):return p.at(b)+(p.rot(b)@offset)*p.world.to_scale().x
def eye(p,x):return point(p,'Head',V(x,-.146,1.677)-p.r.rest['Head'].translation)
def bump(p,b,axis,degrees):
    if abs(degrees)>1.e-5:p.rotate(b,Quaternion(unit(axis),radians(degrees))@p.rot(b))

def face(p,goal,strength,deg):
    """Aim from the current skull; cap the swing, preserve pre-existing twist."""
    if strength<.0001:return
    rot=p.rot('Head')
    dq=(rot@(-Y)).rotation_difference(unit(goal))
    gain=sat(strength)*min(1.,radians(deg)/max(.00001,dq.angle))
    p.rotate('Head',dq@rot,gain)

def swivel(p,sd,degrees):
    """Rigid hinge about the shoulder–wrist line. Both distal pads stay put."""
    if abs(degrees)<1.e-5:return
    a,b,w=M.chain(sd,False)
    v=p.at(w)-p.at(a)
    if v.length<.025:return
    step=Quaternion(v.normalized(),radians(degrees))
    qa,qb,qc=p.rot(a),p.rot(b),p.rot(w)
    p.rotate(a,step@qa);p.rotate(b,step@qb);p.rotate(w,qc)

def pull(p,sd,c,xy,maximum,depth,pole,strength):
    """Fit a free wrist with true-length IK. Never used for a constrained hand."""
    if strength<.0001:return
    a,b,k=M.chain(sd,False)
    wrist=p.at(k);u=c.uv(wrist)
    if u is None:return
    off=limit(c.back(xy[0]-u.x,xy[1]-u.y,u.z),maximum)+c.q@Z*depth
    p.ik(sd,False,wrist+off,p.at(b)+c.q@V(*pole),sat(strength),keep_tip=True)

def west(j,f,s,h,c):
    if not h:return
    right,up,out=c.q@X,c.q@Y,c.q@Z
    if j==49:
        # Airborne recovery, then a delayed head dip one beat after both palms.
        tension=beat(f,2342,2346,2349,2355)
        caught=beat(f,2354,2359,2363,2371)
        load=beat(f,2372,2378,2385,2390)
        slump=rail(f,[(2342,0.),(2349,-3.),(2354,1.),(2359,10.2),(2364,-1.7),
                      (2372,2.7),(2380,9.6),(2385,8.),(2389,5.)])[0]
        bump(h,'Head',h.rot('Head')@X,slump)
        bump(h,'Neck',h.rot('Neck')@X,slump*.42)
        bump(h,'Head',out,2.9*tension-4.1*caught+2.3*load)
        for sd in (-1,1):
            swivel(h,sd,sd*(5.6*tension-6.75*caught+5.15*load))
            if tension>.0001:
                h.fingers(sd,(.104,.184,.248,.28,.35),8.7,tension*.69)
                bump(h,'Hand'+suf(sd),right,sd*tension*6.3)
        if s: bump(s,'Head',up,2.6*caught-3.2*load)
    elif j==50:
        # The ankle catch drives the sternum FORWARD first; the eyes catch up
        # after the shoulders brake. Keep the original opposed footprints.
        strain=beat(f,2440,2448,2454,2464)
        lead=beat(f,2438,2445,2451,2460)
        back=beat(f,2451,2458,2460,2467)
        heave=rail(f,[(2390,0.),(2397,.86),(2406,-.73),(2414,1.11),(2421,-.55),
                      (2428,.35),(2436,-1.31),(2441,.52),(2448,1.),(2455,-.31),(2467,0.)])[0]
        # Camera +X corresponds to a forward pitch in the near-frontal shot.
        bump(h,'Chest',right,9.6*lead-3.4*back+1.9*heave)
        bump(h,'Chest',out,-3.8*strain+2.2*heave)
        bump(h,'Neck',right,2.1*lead-2.5*strain)
        face(h,out-up*.21+right*.125,strain,19.4)
        bump(h,'Head',out,2.55*strain-1.69*back-1.31*heave)
        u=c.uv(h.skull())
        for sd in (-1,1):
            w=beat(f,2439+sd*.52,2449+sd*.42,2454,2466)
            if w>.0001 and u:
                bump(h,'Clavicle'+suf(sd),out,sd*7.74*w)
                # Flared elbows and wrists trailing the forward-jutting jaw.
                goal=(u.x+(-199 if sd<0 else 142),u.y+(120 if sd<0 else 110))
                pull(h,sd,c,goal,.266,-.111,(sd*.107,.061,-.127),.91*w)
                h.wrist(sd,c.q@V(sd*.097,-.834,-.533),c.q@V(sd*.838,.019,.491),.46*w)
                h.fingers(sd,(.792,.893,.925,.91,.761),2.55,.941*w)
            swivel(h,sd,sd*(2.35*heave+4.27*back))

def disarm(j,f,s,h,c):
    if not s:return
    right,up,out=c.q@X,c.q@Y,c.q@Z
    if j==59:
        # Slab impact. The palm and four contact tips are locked by R2.
        # Let only the mask and the non-bearing arm absorb this short impulse.
        hit=beat(f,2808.3,2811.2,2814.4,2821.)
        lag=beat(f,2812.,2816.,2818.,2825.)
        face(s,c.q@V(-.183,.783,.596),hit*.95,17.6)
        bump(s,'Head',out,2.23*hit-3.09*lag)
        swivel(s,1,5.63*hit-2.33*lag)
    elif j==61:
        urge=beat(f,2852,2860,2864,2874)
        follow=beat(f,2857,2864,2868,2879)
        fold=beat(f,2875,2881,2884,2894)
        hide=beat(f,2901,2905,2907,2915)
        recoil=beat(f,2888,2892,2896,2904)
        face(s,c.q@V(-.682,.448,.579),urge,10.5)
        bump(s,'Head',out,-2.7*urge+4.1*follow-3.7*fold+2.29*recoil-1.9*hide)
        skull=c.uv(s.skull())
        # The near gauntlet is a bent shield, not the leading palm.
        if skull and urge>.0001:
            pull(s, 1,c,(skull.x-224,skull.y-54),.125,.017,(-.052,-.024,.028),.856*urge)
            pull(s,-1,c,(skull.x-326,skull.y-63),.098,-.014,(-.028,-.019,-.039),.73*urge)
        w=.79*urge+.372*fold+.311*hide
        if w>.001:
            s.fingers(1,(.807,.891,.863,.90,.644),2.25,w)
            s.fingers(-1,(.159,.22,.308,.426,.424),6.2,.7*w)
            bump(s,'Hand.L',out,-6.61*urge+2.72*follow-4.05*fold)
            bump(s,'Hand.R',out,3.71*urge-2.0*follow)
        swivel(s,1,3.25*follow-3.4*fold+5.1*hide)
        swivel(s,-1,2.32*follow-1.71*fold-3.32*hide)

def hammer(j,f,s,h,c):
    if not h:return
    right,up,out=c.q@X,c.q@Y,c.q@Z
    if j==62:
        arc=beat(f,2920,2928,2935,2945)
        follow=beat(f,2929,2934,2936,2943)
        openhand=beat(f,2934.3,2939.8,2944.,2951.)
        reach=beat(f,2922,2930,2941,2949)
        # Upper arm supinates along its closed chain, then the knuckles unfold
        # progressively. Hands stay at their established collision coordinates.
        swivel(h,-1,-8.7*arc+5.6*follow+5.55*openhand)
        swivel(h,1,5.3*reach-4.7*openhand)
        if reach>.0001:
            h.fingers(1,(.194,.249,.342,.417,.321),8.4,.834*reach)
        closing = beat(f,2923,2928,2933,2937)
        if closing>.0001:
            h.fingers(-1,(.774,.852,.888,.893,.712),2.5,closing*.77)
        if openhand>.0001:
            h.fingers(-1,(.282,.373,.42,.49,.353),5.84,.924*openhand)
        face(h,c.q@V(.121,-.516,.849),arc*.666+openhand*.64,11.2)
        bump(h,'Head',out,-5.5*arc+3.3*openhand)
        bump(h,'Head',right,4.8*follow-2.43*openhand)
    elif j in (63,64,65):
        # Never propagate any motion into the paired temple/jaw grip or the
        # mask. Minor closed-chain forearm rotation gives the brace resistance.
        effort=rail(f,[(2955,.13),(2966,.54),(2976,1.),(2981,.794),(2988,.415),
                       (3002,.86),(3012,.67),(3021,.74),(3027,1.),(3034,.51),
                       (3044,.721),(3051,.397),(3060,.72),(3075,.968),(3082,.679),
                       (3094,.449),(3103,.645),(3113,.79),(3124,.49),(3131,.45)])[0]
        if s:
            swivel(s,-1,1.95*effort)
            swivel(s,1,-2.84*effort)
        if j==64:
            lift=beat(f,3012,3022,3029,3041)
            wind=beat(f,3033,3041,3045,3058)
            skull=c.uv(h.skull())
            if skull:
                pull(h,-1,c,(skull.x-204,skull.y-40),.219,.173,
                     (-.073,.033,.081),.831*lift)
            swivel(h,-1,-5.77*lift+7.13*wind)
            h.fingers(-1,(.871,.923,.914,.887,.81),1.9,.692*effort)
            bump(h,'Hand.R',right,-5.19*lift+5.33*wind)
            if s:face(h,s.skull()-h.skull(),.896*effort,11.8)
            bump(h,'Head',out,-2.96*lift+2.11*wind)
        else:
            swivel(h,-1,2.4*effort)

def yaw_turn(h,c):
    """Rotate the WHOLE landing, rather than turning a head through the chest.
    Tangents and planted arcs follow the same rigid transform after touchdown."""
    pivot=h.at('Pelvis')
    run=h.at('Head')-pivot;run.z=0.
    towards=c.q@V(.651,0.,-.759);towards.z=0.
    a=unit(run,X);b=unit(towards,X)
    from math import atan2
    return pivot,clip(atan2(a.cross(b).z,a.dot(b)),-2.67,2.67)

def tip(h,f,turn):
    center,angle=turn
    t=ease(f,2342,2353.5)
    q=Quaternion(Z,angle*t)
    # Keep landing scale, depth and screen travel over cuts. During the
    # rotational part the pivot follows the actor; it then locks to the set.
    org=h.at('Pelvis')
    target=org.lerp(center,ease(f,2348.,2355.))
    coord=target + q@(org-target)
    h.rotate('Pelvis',q@h.rot('Pelvis'))
    h.move(coord-org)
    # Compression pivots above the hips. Re-solve each arm to the same palm,
    # so even the last phalanx is stationary. Reduce the lean near extension.
    angle=rail(f,[(2342,0.),(2352,0.),(2358,15.9),(2364,8.6),(2372,15.3),
                  (2379,25.7),(2385,29.2),(2389,25.4)])[0]
    if not angle:return target,q,0.
    axis=unit((h.at('Head')-coord).cross(-Z),h.rot('Spine')@X)
    spine=h.rot('Spine');origin=h.at('Spine')
    points=[]
    for sd in (-1,1):
        a,b,k=M.chain(sd,False)
        x,y,z=h.at(a),h.at(b),h.at(k)
        points.append((sd,x,y,z,h.rot(k),dist(x,y)+dist(y,z)-.00057))
    def ready(alpha):
        p=Quaternion(axis,radians(alpha))
        return all(dist(origin+p@(x-origin),z)<L for sd,x,y,z,rot,L in points)
    n=0.
    for k in range(1,21):
        trial=angle*k/20.
        if not ready(trial):break
        n=trial
    if n>0 and n<angle:
        step=angle/20.
        for k in range(6):
            step*=.5
            if ready(n+step):n+=step
    if n>0:
        p=Quaternion(axis,radians(n))
        h.rotate('Spine',p@spine)
        for sd,x,y,z,rot,L in points:
            pole=y.lerp(origin+p@(y-origin),.41)
            h.ik(sd,False,z,pole,keep_tip=True)
            h.rotate('Hand'+suf(sd),rot)
    return target,q,n

def lift_back(h,c,f):
    """Solve a higher loaded hip with four fixed supports. The admissible
    translations form the intersection of the four limb-length balls. Work
    there directly, then reconstruct the elbows and knees with measured lengths.
    """
    w=rail(f,[(2342,0.),(2361,0.),(2366,.078),(2374,.561),
        (2381,.887),(2385,1.),(2389,.909)])[0]
    if w<.0001:return 0.
    chains=[]
    for sd in (-1,1):
        for leg in (False,True):
            a,b,k=M.chain(sd,leg)
            x,y,z=h.at(a),h.at(b),h.at(k)
            L=dist(x,y)+dist(y,z)
            if L<.19:return 0.
            chains.append((sd,leg,a,b,k,y,z,h.rot(k),L-.00081))
    axis=unit((h.at('Head')-h.at('Pelvis')).cross(-Z),h.rot('Spine')@X)
    old=h.rot('Spine')
    h.rotate('Spine',Quaternion(axis,radians(11.*w))@old)
    shift=(Z*.293+c.q@X*.091)*w
    corrections=[V(0.,0.,0.) for _ in chains]
    for i in range(32):
        for k,(_,_,a,_,_,_,z,_,reach) in enumerate(chains):
            anchor=z-h.at(a)
            trial=shift+corrections[k]
            shift=anchor+limit(trial-anchor,reach)
            corrections[k]=trial-shift
    error=max(dist(h.at(a)+shift,z)-reach for _,_,a,_,_,_,z,_,reach in chains)
    if error>.00016 or shift.z<0.:
        h.rotate('Spine',old)
        return 0.
    h.move(shift)
    for sd,leg,a,b,k,y,z,rot,L in chains:
        pole=y+.429*shift
        if leg:
            pole+=c.q@X*(w*.067)
        h.ik(sd,leg,z,pole,keep_tip=True)
        h.rotate(k,rot)
    return shift.z


def anchors(j,s,h,c):
    """Manual anatomical targets in the 960 by 401 composition gate.
    Each returned point is an animated metric bone landmark, never a texture."""
    rows=[]
    def add(k,p,x,y,w=1.):
        if p is None:return
        row=c.uv(p)
        if row and row.z>.09 and -480<row.x<1440 and -301<row.y<702:
            rows.append((k,row.x,row.y,x,y,w))
    if j==49 and h:
        add('waist',h.at('Pelvis'),207,128,1.6)
        add('neck',h.at('Neck'),332,191,.79)
        add('shoulder',h.at('UpperArm.L').lerp(h.at('UpperArm.R'),.5),311,172,.54)
        if s:add('emitter',s.at('Hand.R'),719,250,1.65)
    if j==50 and h:
        add('head',h.skull(),473,95,2.1)
        add('R shoulder',h.at('UpperArm.R'),342,131,.93)
        add('L shoulder',h.at('UpperArm.L'),561,126,.93)
        add('R fist',h.at('Hand.R').lerp(h.end('Hand.R'),.59),265,247,.9)
        add('L fist',h.at('Hand.L').lerp(h.end('Hand.L'),.59),612,238,.9)
    if j==51 and h:
        add('heel',point(h,'Foot.R',V(0.,.072,-.039)),150,143,.64)
        add('ankle',h.at('Foot.R'),213,132,.65)
        add('toe',h.end('Foot.R'),362,317,2.26)
        add('back ankle',h.at('Foot.L'),752,167,1.03)
    if j==59 and s:
        add('head',s.skull(),550,128,2.1)
        add('brace',s.at('Hand.R'),278,124,1.58)
        add('elbow',s.at('Forearm.R'),241,205,.91)
        add('sternum',s.at('Chest'),443,365,.36)
    if j==61 and s:
        add('head',s.skull(),519,161,2.)
        add('inside wrist',s.at('Hand.L'),257,85,.75)
        add('forearm',s.at('Forearm.L'),182,156,.99)
        add('far wrist',s.at('Hand.R'),171,104,.44)
    if j==62 and h:
        add('head',h.skull(),428,81,2.)
        add('R shoulder',h.at('UpperArm.R'),324,153,.97)
        add('L shoulder',h.at('UpperArm.L'),550,86,1.)
        add('hammer',h.at('Hand.R'),256,286,.58)
        add('lead',h.at('Hand.L'),647,96,1.31)
    if j in (63,65) and s and h:
        a=j==63
        add('lens',eye(s,.047),726 if a else 597,150 if a else 208,2.7)
        add('index',h.end('Index.03.L'),654 if a else 596,49 if a else 51,.74)
        add('cuff',s.at('Hand.R'),270 if a else 180,177 if a else 114,1.36)
        add('jaw',h.end('Thumb.03.L'),646 if a else 497,244 if a else 341,.54)
        add('temple',s.skull(),694 if a else 562,169 if a else 205,1.2)
    if j==64 and s and h:
        add('head',h.skull(),363,90,2.1)
        add('pin',h.at('Hand.L'),466,267,.74)
        add('mask',s.skull(),552,292,1.9)
        add('hammer',h.end('Hand.R'),153,64,.72)
    return rows

# Prior field-of-view ratio, confidence, min/max, physical sensor guard.
# A stable per-shot fit lets actor motion survive. No tracked 2D comp warp.
LIMITS={49:(1.247,1.75,1.126,1.337,125.,52.),
        50:(1.194,2.7,1.131,1.244,58.,83.),
        51:(.979,3.54,.94,1.029,28.,31.),
        59:(1.058,2.14,.983,1.114,23.,24.),
        61:(1.015,1.55,.958,1.081,44.,36.),
        62:(1.105,1.34,1.023,1.156,33.,49.),
        63:(.993,3.33,.95,1.049,26.,28.),
        64:(1.051,1.64,.993,1.087,31.,46.),
        65:(1.017,2.7,.956,1.075,36.,24.)}

def fit(j,rows,c):
    if len(rows)<2:return (1.,0.,0.),{}
    scale,prior,lo,hi,mx,my=LIMITS[j]
    w=sum(r[-1] for r in rows)
    x,y,u,v=(sum(r[k]*r[-1] for r in rows)/w for k in range(1,5))
    top=sum(((a-x)*(i-u)+(b-y)*(q-v))*wt for _,a,b,i,q,wt in rows)
    bot=sum(((a-x)**2+(b-y)**2)*wt for _,a,b,i,q,wt in rows)
    z=clip((top/max(bot,1.)+prior*scale)/(1.+prior),lo,hi)
    ox,oy=480.-960.*c.sx,200.5+960.*c.sy
    dx=clip((u-ox-z*(x-ox))*.935,-mx,mx)
    dy=clip((v-oy-z*(y-oy))*.935,-my,my)
    result={'frame':c.f,'sensor_delta_px':[round(dx,2),round(dy,2)],'ratio':round(z,5),'samples':[]}
    e0=e1=0.
    for name,a,b,i,q,wt in rows:
        r=ox+z*(a-ox)+dx;t=oy+z*(b-oy)+dy
        e0+=wt*((a-i)**2+(b-q)**2);e1+=wt*((r-i)**2+(t-q)**2)
        result['samples'].append([name,*[round(x,2) for x in (a,b,r,t,i,q)]])
    result.update(before_rms=round(sqrt(e0/w),3),estimate_rms=round(sqrt(e1/w),3))
    return (z,dx,dy),result

def iris(j,c,params):
    f=c.f;z,dx,dy=params
    w=1.
    if j==49:w=rail(f,[(2342,0.),(2354,.05),(2368,.472),(2381,1.)])[0]
    if j==50:w=rail(f,[(2390,.11),(2406,.2),(2426,.379),(2437,.577),(2449,1.),(2456,1.),(2467,.66)])[0]
    if j==61:w=rail(f,[(2849,.338),(2859,1.),(2867,1.),(2884,.43),(2902,.21),(2918,.086)])[0]
    if j==62:w=rail(f,[(2919,.42),(2927,.88),(2932,1.),(2941,.975),(2954,.43)])[0]
    z=1.+(z-1.)*w;dx*=w;dy*=w
    if j==65:
        # Slow pan over the press; the far lens climbs as the resistance fails.
        u,v=rail(f,[(3060,15.,8.),(3066,11.,6.),(3074,0.,0.),(3089,12.,-7.),
                    (3102,22.,-17.),(3118,15.,-9.),(3131,5.,-5.)])
        dx+=u;dy+=v
    events={49:((2357.,1.45,3.67),(2376.,-.75,1.67)),50:((2419.,.41,.88),(2448.,.7,2.18)),
            51:((2486.,.34,1.13),(2512.,-.67,1.68)),59:((2810.5,1.59,3.18),),
            61:((2858.,.83,1.46),(2904.,-.71,1.79)),62:((2927.,-1.21,3.281),(2932.,.7,2.3)),
            63:((2958.,.72,.86),),64:((3034.,.76,1.18),),65:((3085.,.41,.64),)}
    for onset,a,b in events.get(j,()):
        t=f-onset
        if 0<=t<16:
            dx+=a*exp(-t*.35)*sin(1.26*t)
            dy+=b*exp(-t*.39)*sin(1.64*t)
    c.write(l=c.l*z)
    c.sx-=dx/960.;c.sy+=dy/960.
    c.d.push('shift_x',f,(c.sx,),(c.ob.data.shift_x,))
    c.d.push('shift_y',f,(c.sy,),(c.ob.data.shift_y,))

def soles(scene,frames,bank,report):
    """Probe the actual sole, not the ankle pivot. The dense rigidly weighted
    underside may absorb a few mm; the ankle, toenails, heel wrap, upper side,
    shin and airborne toes cannot be displaced by these correctives.
    """
    if not frames:return
    rig=next(iter(frames.values())).r
    body=next((o for o in scene.objects if o.type=='MESH' and 'sculpted musculature' in o.name.lower()
               and any(m.type=='ARMATURE' and m.object==rig.ob for m in o.modifiers)),None)
    if not body or body.library or body.data.library or body.data.users!=1:
        report['preserved'].append('No local single-user plantar skin')
        return
    rest=rig.ob.matrix_world.inverted()@body.matrix_world
    if rest.translation.length>.001 or (rest.to_3x3()@X-X).length>.001:
        report['preserved'].append('Noncoincident foot rest spaces')
        return
    keys=body.data.shape_keys
    if keys and not keys.use_relative:return
    bas=keys.reference_key.data if keys else body.data.vertices
    co=np.empty(len(bas)*3,dtype=np.float32)
    bas.foreach_get('co',co)
    co=co.reshape(-1,3)
    info=report['sole']={}
    seq=sorted(frames)
    for sd in (-1,1):
        k='Foot'+suf(sd);g=body.vertex_groups.get(k)
        if g is None:continue
        choice=np.flatnonzero((sd*co[:,0]>.124)&(co[:,2]<.099)&(co[:,1]<.16))
        chosen=[int(i) for i in choice if any(q.group==g.index and q.weight>.916 for q in body.data.vertices[int(i)].groups)]
        if len(chosen)<24:continue
        pts=co[chosen].astype(np.float64)
        r=pts-np.asarray(tuple(rig.rest[k].translation))
        z=pts[:,2]
        power=np.clip((.068-z)/.042,0.,1.)
        power=power*power*(3.-2.*power)
        vals=[];log={};worst=0.;n=0
        for f in seq:
            h=frames[f]
            up=np.asarray(tuple(h.rot(k).inverted()@Z))
            scale=h.world.to_scale().x
            heights=(r@up)*scale+h.at(k).z
            gap=float(np.percentile(heights,.44))
            pad=power[heights<=gap+.0025]
            hold=ease(abs(gap-.0018),.023,.010)
            if sd<0:hold*=ease(f,2478.,2483.)
            hold*=ease(float(np.mean(pad)) if pad.size else 0.,.09,.71)
            adjust=hold*clip(.0017-gap,-.012,.0094)
            if abs(adjust)>.0003:n+=1
            worst=max(worst,abs(adjust))
            vals.append(up*adjust/(.014*scale))
            if f in (2475,2481,2483,2486,2487,2497,2509,2512,2513,2517):
                log[f]=[round(1000.*gap,2),round(1000.*adjust,2)]
        info[k]=dict(rigid_points=len(pts),active_frames=n,max_relief_mm=round(worst*1e3,3),
                     gap_and_change_mm=log)
        if not n:continue
        if not keys:
            body.shape_key_add(name='Basis',from_mix=False);keys=body.data.shape_keys
        bv=bank(keys)
        if not bv.ok:continue
        vals=np.asarray(vals)
        # Short support filter: no discrete stepping as different toes load.
        padded=np.pad(vals,((1,1),(0,0)),mode='edge')
        vals=.118*padded[:-2]+.764*vals+.118*padded[2:]
        for i in range(3):
            if np.max(np.abs(vals[:,i]))<.009:continue
            key=body.shape_key_add(name='R3 / bearing pad '+k+' '+'XYZ'[i],from_mix=False)
            key.slider_min=-1.;key.slider_max=1.
            target=co.copy()
            target[chosen,i]+=power*.014
            key.data.foreach_set('co',target.ravel())
            path=key.path_from_id('value')
            for f,y in zip(seq,vals[:,i]):
                bv.push(path,f,(float(y),),(0.,))
        body.data.update()

def grit(scene,events,report):
    """Dry pieces of concrete, fully modelled with true angular momentum.
    Closed-form gravity flight, impact-normal restitution, sliding friction.
    No particles/cache files. Short shot gates leave no flakes in other takes.
    """
    if not events:return
    root=bpy.data.collections.new('R3  •  Abrasion / physical fragments')
    scene.collection.children.link(root)
    mats=[]
    for j,col in enumerate(((.081,.073,.06),(.167,.14,.111),(.072,.091,.099),(.267,.233,.186))):
        mat=bpy.data.materials.new('R3 / freshly broken edge %d'%j)
        mat.use_nodes=True
        b=mat.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value=(*col,1.)
        b.inputs['Roughness'].default_value=.795
        mats.append(mat)
    fps=float(scene.render.fps)/max(.01,scene.render.fps_base)
    steps=[]
    for j,f,last,origin,normal,dir1,count,sizes,vel,spread in events:
        rng=random.Random(228831+f)
        N=unit(normal);A=unit(dir1-N*dir1.dot(N),X);B=N.cross(A)
        grav=-Z*9.81
        for i in range(count):
            t0=f+rng.randint(0,2)
            if t0+2>last:continue
            rad=sizes[0]+rng.random()**2*(sizes[1]-sizes[0])
            a=2*pi*rng.random()
            direct=A*cos(a)+B*sin(a)
            speed=rng.uniform(*vel)
            origin_i=origin+direct*rng.uniform(.012,spread)
            speedv=direct*(speed*rng.uniform(.41,.98))+N*(speed*rng.uniform(.32,1.13))
            a0=rng.random()*pi*2
            verts=[]
            rings=rng.randint(4,6)
            for l in range(2):
                for k in range(rings):
                    phi=2*pi*k/rings+a0+l*.078
                    r=rad*rng.uniform(.58,1.15)*(1.-.243*l)
                    verts.append((r*cos(phi),r*sin(phi)*.768,rad*(-.281 if l==0 else rng.uniform(.163,.516))))
            faces=[tuple(reversed(range(rings))),tuple(range(rings,2*rings))]
            for k in range(rings):
                q=(k+1)%rings;faces.append((k,q,rings+q,rings+k))
            label='R3 • %02d / %d / flake %02d'%(j,f,i+1)
            me=bpy.data.meshes.new(label)
            me.from_pydata(verts,[],faces);me.update()
            me.materials.append(mats[rng.randrange(3)]);me.materials.append(mats[rng.randint(1,3)])
            me.polygons[rng.randint(1,len(faces)-1)].material_index=1
            ob=bpy.data.objects.new(label,me)
            root.objects.link(ob)
            ob.rotation_mode='QUATERNION'
            axis=unit(V(rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1)))
            base=Z.rotation_difference(N)@Quaternion(Z,a0)
            omega=rng.uniform(-27.,27.)
            for k,off in ((t0-1,True),(t0,False),(last,False),(last+1,True)):
                ob.hide_render=off;ob.hide_viewport=off
                ob.keyframe_insert('hide_render',frame=k);ob.keyframe_insert('hide_viewport',frame=k)
            # Settle after at most two short bounces. Update the base at
            # exact impact times, independent of scene sampling rate.
            times=[];elapsed=0.;start=origin_i;v=speedv;angle=0.
            for n in range(3):
                dt=2.*v.dot(N)/max(1.,-grav.dot(N))
                times.append((elapsed,elapsed+dt,start,v,angle,omega))
                start=start+v*dt+grav*(.5*dt*dt)
                v=v+grav*dt
                v=.58*(v-N*v.dot(N))-.288*N*v.dot(N)
                angle+=omega*dt;omega*=-.513;elapsed+=dt
            end=min(last,t0+int(elapsed*fps+2.))
            old=None
            for frame in range(t0,end+1):
                time=(frame-t0)/fps
                ix=next((k for k,q in enumerate(times) if time<=q[1]),None)
                if ix is None:
                    loc=start+N*rad*.282;rotation=base
                else:
                    x,y,where,w,beg,spin=times[ix]
                    t=time-x;theta=beg+spin*t
                    loc=where+w*t+.5*grav*t*t+N*rad*.54
                    rotation=Quaternion(axis,theta)@base
                    if ix==2:rotation=rotation.slerp(base,ease(t,0.,y-x))
                if old is not None and rotation.dot(old)<0:rotation.negate()
                old=rotation.copy()
                ob.location=loc;ob.rotation_quaternion=rotation
                ob.keyframe_insert('location',frame=frame)
                ob.keyframe_insert('rotation_quaternion',frame=frame)
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation='CONSTANT' if fc.data_path.startswith('hide_') else 'LINEAR'
        steps.append([j,f,count])
    report['chips']=steps

def events(j,f,end,s,h,c,out):
    right=c.q@X
    if j==49 and h and f in (2358,2376):
        p=h.at('Hand.R' if f==2358 else 'Hand.L');p.z=.016
        out.append((j,f,end,p,Z,right,16,(.0048,.028),(.96,3.72),.327))
    if j==50 and h and f in (2445,2449):
        p=h.at('Foot.R' if f==2445 else 'Foot.L');p.z=.014
        out.append((j,f,end,p,Z,right,18,(.005,.028),(.94,4.21),.315))
    if j==51 and h and f in (2486,2512):
        p=h.end('Foot.R');p.z=.007
        p-=right*.049
        out.append((j,f,end,p,Z,right,22,(.0018,.0087),(.287,1.476),.178))
    if j in (59,61) and s and f in (2810,2857,2863):
        n=unit(V(-.412,0.,1.))
        top=V(.372,0.,.55)
        p=s.at('Hand.R')-right*.084 if j==59 else s.at('Chest')-right*.045
        p-=n*(p-top).dot(n)
        p+=n*(.022 if j==59 else .071)
        out.append((j,f,end,p,n,Y,14 if j==59 else 12,(.0028,.0114),(.536,1.674),.15))
    if j==62 and h and f in (2927,2932):
        p=h.end('Hand.R');p.z=clip(p.z-.27,.278,.66)
        out.append((j,f,end,p,Z,right,19,(.007,.037), (1.93,5.19),.333))

def wire_rig(scene,j,bank):
    cables=[]
    prefix='S%02d'%j
    for inst in scene.objects:
        if not (inst.name.startswith(prefix) and 'Strain' in inst.name and inst.instance_collection):continue
        to_set=inst.matrix_world@Matrix.Translation(-inst.instance_collection.instance_offset)
        for o in inst.instance_collection.objects:
            if o.type!='CURVE' or o.parent or len(o.constraints) or len(o.data.splines)!=1:continue
            lower=o.name.lower()
            bone=next((v for k,v in [('chest','Chest'),('wrist','Hand.R'),('boot','Foot.R'),('heel','Foot.L')]
                       if k in lower),None)
            if not bone:continue
            if j==50 and bone.startswith('Foot'):continue
            if o.data.users>1 and not o.library:o.data=o.data.copy()
            data=o.data
            b=bank(data)
            if not b.ok:continue
            spline=data.splines[0]
            if len(spline.points)<2:continue
            params=[('splines[0].points[%d].co'%k,tuple(pt.co)[:3]) for k,pt in enumerate(spline.points)]
            if (params[0][0],0) not in b.curves:continue
            mat=to_set@o.matrix_world
            cables.append((bone,b,params,mat,mat.inverted()))
            if data.bevel_depth>0. and not (('bevel_depth',0) in b.curves):
                factor=1.88 if j==49 else 1.32
                data.bevel_depth=min(data.bevel_depth*factor,max(data.bevel_depth,.0035))
    return cables

def carry_wire(f,cables,before,after):
    """Carry ONLY the animated actor end of a tension fan. Respect subframes,
    arc detail and separation of original strands. Never move the remote end."""
    residual=motion=0.
    for k,b,params,A,B in cables:
        path,base=params[0]
        x=Vector(b.read(path,f,base))
        q=A@x
        qx=after.M(k)@(before.M(k).inverted()@q)
        delta=B@qx-x
        motion=max(motion,(qx-q).length)
        last=len(params)-1
        for i,(path,base) in enumerate(params[:-1]):
            u=i/last
            p=Vector(b.read(path,f,base))
            m=p+delta*(1.-u)
            if i==0:residual=max(residual,(A@m-qx).length)
            b.push(path,f,m,base)
    return residual,motion

def protected(j,f,s,h):
    locks=[]
    if h:
        locks.extend((h,k) for k in ('Foot.R','Foot.L'))
        if j==49 and f>=2355:locks.extend((h,k) for k in ('Hand.R','Hand.L','Index.03.L','Thumb.03.R'))
        if j==62:locks.extend((h,k) for k in ('Hand.L','Hand.R'))
        if j in (63,64,65):locks.extend((h,k) for k in ('Hand.L','Index.03.L','Thumb.03.L'))
    if s:
        locks.extend((s,k) for k in ('Foot.R','Foot.L'))
        if j!=61:
            locks.extend((s,k) for k in ('Hand.R','Hand.L','Index.03.L','Index.03.R','Thumb.03.L','Thumb.03.R'))
        if j in (63,64,65):locks.append((s,'Head'))
    return [(p,k,p.at(k),p.end(k)) for p,k in locks]

def apply(scene,ctx):
    take=str(ctx['take'])
    report={'version':STAMP,'take':take,'preserved':[],'actors':[],'keys':0,'lenses':{},
            'locks':0,'max_error_mm':0.,'wires':{},'pose_frames':0,
            'note':'Manual 960 x 401 gate • per-landmark [input x/y, estimate x/y, target x/y]. '
                   'Pin errors and soles are in mm. F49 compares after the rigid landing reorientation.'}
    if take not in SHOTS:return report
    if scene.get(STAMP)==take:
        report['preserved'].append('Already baked')
        return report
    a0=int(scene.frame_start);b0=int(scene.frame_end)
    a=max(a0,int(ctx.get('start',a0)));b=min(b0,int(ctx.get('end',b0)))
    todo=[(j,max(a,u),min(b,v),mid) for j,u,v,mid in SHOTS[take] if u<=b and v>=a]
    if not todo:return report
    saved=int(scene.frame_current);fraction=float(scene.frame_subframe)
    tracks.apply(scene,dict(ctx,start=a,end=b))
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda x:x[0])
    cuts={k for k,_ in marks}|{u for j,u,v,f in SHOTS[take]}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,a0,b0,cuts)
        return banks[o]
    cast=M.find_cast(scene,bank,report)
    if not cast:return report
    def camera(f):
        ob=scene.camera
        for t,m in marks:
            if t>f:break
            ob=m
        return M.Camera(ob,bank(ob),bank(ob.data),f) if ob and ob.type=='CAMERA' else None
    fx=[];pads={}
    for j,start,end,hero in todo:
        hero=clip(hero,start,end)
        focus=camera(hero)
        if not focus or not focus.usable:
            report['preserved'].append('Protected camera / '+str(j))
            continue
        cams=[];params=None
        cables=wire_rig(scene,j,bank) if j in (49,50) else []
        if cables:report['wires'][j]=dict(strands=len(cables),end_residual_mm=0.,max_travel_m=0.)
        if j==49 and 1 in cast:
            turn=yaw_turn(cast[1].pose(hero),focus)
            report['turn']={'angle':round(turn[1]*180/pi,3),'samples':[]}
        for f in range(start,end+1):
            c=camera(f)
            if not c or not c.usable:continue
            cams.append(c)
            h=cast[1].pose(f) if 1 in cast else None
            s=cast[0].pose(f) if 0 in cast else None
            fixed=protected(j,f,s,h)
            origin=Vector((0.,0.,0.));rot=Quaternion((1.,0.,0.,0.))
            if j==49 and h:
                origin,rot,sag=tip(h,f,turn)
                raised=lift_back(h,c,f)
                if f in (2342,2355,2361,2368,2376,2385,2389):
                    report['turn']['samples'].append([f,round(sag,3),round(raised*1000,2),*[round(x,3) for x in h.at('Pelvis')]])
            if j in (49,50):west(j,f,s,h,c)
            elif j==51 and h:pads[f]=h
            elif j in (59,61):disarm(j,f,s,h,c)
            elif j in (62,63,64,65):hammer(j,f,s,h,c)
            peak=0.
            for p,k,x,y in fixed:
                if j==49 and p is h:x,y=origin+rot@(x-origin),origin+rot@(y-origin)
                err=max(dist(x,p.at(k)),dist(y,p.end(k)))*1000
                peak=max(peak,err)
                report['locks']+=1
            if peak>.43:
                # Never sacrifice a pin, set contact or release for a new pose.
                report['preserved'].append('F%d closure guard %.4f mm'%(f,peak))
                s=cast[0].pose(f) if s else None;h=cast[1].pose(f) if h else None
            else:
                report['max_error_mm']=round(max(report['max_error_mm'],peak),6)
                if cables and h:
                    d,q=carry_wire(f,cables,cast[1].pose(f),h)
                    r=report['wires'][j]
                    r['end_residual_mm']=round(max(d*1000,r['end_residual_mm']),6)
                    r['max_travel_m']=round(max(q,r['max_travel_m']),5)
                changed=False
                for p in (s,h):
                    if p and p.dirty:p.write();changed=True
                if changed:report['pose_frames']+=1
            if f==hero:
                params,summary=fit(j,anchors(j,s,h,c),c)
                report['lenses'][j]=summary
            events(j,f,end,s,h,c,fx)
        if params:
            for c in cams:iris(j,c,params)
    if pads:soles(scene,pads,bank,report)
    for value in banks.values():report['keys']+=value.commit()
    if fx:grit(scene,fx,report)
    scene[STAMP]=take
    scene.frame_set(saved,subframe=fraction)
    print('BREAKFALL',take,report['keys'],'keys',report['locks'],'locks',
          report['max_error_mm'],'mm',report['preserved'],flush=True)
    return report

