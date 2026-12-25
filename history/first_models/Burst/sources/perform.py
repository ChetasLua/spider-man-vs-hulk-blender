"""Resolve all 98 articulated joints. Projected guides remain soft constraints;
limb length, floor exclusion and a continuous hand roll are solved in 3-D."""
from chase import *
def alongside(previous,newdir):
    z=norm(newdir);old=previous[:,2];axis=np.cross(old,z)
    if np.linalg.norm(axis)<1.e-7:return previous
    return rotate(axis,np.degrees(np.arccos(np.clip(old@z,-1.,1.))))@previous
def rot_between(start,end):
    a,b=norm(start),norm(end)
    c=np.cross(a,b)
    if np.linalg.norm(c)<1.e-7:return np.eye(3)
    return rotate(c,np.degrees(np.arccos(np.clip(a@b,-1.,1.))))
def transported(axis,radial,width):
    basis=[radial[0]]
    for i in range(1,len(axis)):basis.append(rot_between(axis[i-1],axis[i])@basis[-1])
    side=np.cross(axis,basis)
    u=np.unwrap(np.arctan2(dot(side,radial),dot(basis,radial)))
    angle=gaussian_filter1d(u,width,mode='nearest')
    return np.cos(angle[:,None])*basis+np.sin(angle[:,None])*side
def clean_roll(sk,poses):
    # Limbs can approach full extension where the plane of flexion is
    # ambiguous. Retain all endpoints and filter just axial torsion.
    basis=list(sk.bones);poses=np.array(poses)
    for n,width in [('UpperArm.R',1.14),('Forearm.R',1.03),('UpperArm.L',1.09),('Forearm.L',.95),('Shin.R',.76),('Shin.L',.76),('Thigh.R',.8),('Thigh.L',.8)]:
        j=basis.index(n);m=poses[:,j];B=m[:,:3,:3]@sk.axes[n]
        roll=np.zeros(len(poses))
        for i in range(1,len(roll)):
            z=B[i,:,2];u=alongside(B[i-1],z)[:,0];v=B[i,:,0]
            roll[i]=roll[i-1]+np.degrees(np.arctan2(z@np.cross(u,v),u@v))
        add=gaussian_filter1d(roll,width,mode='nearest')-roll
        for i,delta in enumerate(add):
            d=B[i,:,2];p=sk.origin[n];q=app(m[i],p)
            m[i]=move(rotate(d,delta)@m[i,:3,:3],p,q)
    return poses
def arch(f):
    t=body(f);q=TUBE[f-F0].copy();q[:3]=landmarks(H,HS,t)['pelvis']
    b=ramp(f,551,557)*(1-ramp(f,563,569))
    q[5]+=4.*b;q[6]+=17.*b;q[7]+=39.*b;q[8]-=4.*b
    q[1]-=.122*b;q[2]+=min(.059,max(1.42-q[2],0.))*b
    beat=ramp(f,586,593)*(1.-ramp(f,601,606))
    q[4]+=12*beat;q[7]+=9*beat;q[5]+=4*beat;q[6]-=7*beat
    q[0]+=.061*beat
    return upper(H,HS,q)
G=[arch(f) for f in TIMES];A=[redbody(f) for f in TIMES]
def carrier_distance(i,p):
    inv=np.linalg.inv(G[i]['Chest'])
    q=app(inv,p/HS)
    skull=landmarks(H,HS,G[i])['skull']
    return np.minimum(body_shell(q)*HS,np.linalg.norm(p-skull,axis=1)-.218)
def separate(i,p,dist):
    if i>56:return p
    rad=dist-carrier_distance(i,p[None,:])[0]
    if rad<=0:return p
    n=norm(carrier_distance(i,p+.005*np.eye(3))-carrier_distance(i,p-.005*np.eye(3)))
    return p+rad*n
def adjust_flex(i,r,w,p,a,b,margin,weight):
    axis=norm(w-r)
    e,end=ik(r,w,a,b,p)
    m=r+axis*(axis@(e-r))
    n=e-m;bend=np.cross(axis,n)
    # Resolve around the hinge circle without telescoping either limb.
    phi=np.deg2rad(np.arange(-165.,166.,7.5))
    pts=m+np.cos(phi[:,None])*n+np.sin(phi[:,None])*bend
    costs=(phi/weight)**2+np.minimum(0.,pts[:,2]-margin)**2/.011**2
    if i<=56:
        costs+=np.minimum(0.,carrier_distance(i,pts)-margin)**2/.018**2
    new=pts[costs.argmin()];return new
def arms(sk,sc,allposes,s):
    a=sfx(s)
    target=[];pole=[];settings=[];sh=[]
    for i,(f,t) in enumerate(zip(TIMES,allposes)):
        p=landmarks(sk,sc,t)['shoulder'+a];sh.append(p)
        if sk.h:
            w,e,v=transition(f,s,p)
            if s>0 and 551<f<567:
                h=ramp(f,551,556)*(1.-ramp(f,563,567))
                shoulderL=landmarks(H,HS,t)['shoulder.L']
                w=blend(w,shoulderL+V(-.344,-.042,.056),h)
                e=blend(e,shoulderL+V(-.618,.07,-.492),h)
            if s<0 and 595<=f<=603:
                # The power stroke skims the near deltoid during the roll.
                # Keep the arc continuous from windup to follow-through.
                strike=cues([(595,-.51,-.61,2.48,-.71,-.05,2.03),
                           (596,-.44,-.82,2.261,-.644,-.51,2.056),
                           (597,-.351,-1.064,1.752,-.731,-.702,1.95),
                           (598,-.244,-1.349,1.118,-.737,-1.127,1.584),
                           (599,-.202,-1.742,.803,-.657,-1.482,1.293),
                           (600,-.176,-2.169,.555,-.489,-1.882,1.064),
                           (602,-.211,-2.515,.548,-.421,-2.133,1.026)])[i]
                gain=ramp(f,595,597)*(1-ramp(f,600,603))
                w=blend(w,strike[:3],gain);e=blend(e,strike[3:],gain)
                v=v.copy();v[0]=blend(v[0],.84,gain)
        else:
            w,e,v=hold(f,s,t) if f<=570 else toss(f,s,t)
            if s>0 and 550<f<569:
                h=ramp(f,550,554)*(1.-ramp(f,565,569))
                # Local coordinate on the right trapezius as it rotates up.
                grip=landmarks(H,HS,G[i])['shoulder.R']+V(.188,-.117,.179)
                w=blend(w,grip,h)
                e=blend(e,(p+w)*.5+V(.295,.008,.103),h)
            w=separate(i,w,.037)
        target.append(w);pole.append(e);settings.append(v)
    sh=np.array(sh)
    width=.68 if sk.h else .57
    dst=gaussian_filter1d(target,width,axis=0,mode='nearest')
    ray=wind(dst-sh)
    wrist=sh+ray*np.clip(np.linalg.norm(dst-sh,axis=1),sc*(.282 if sk.h else .139),sc*(sk.upper+sk.lower)-.0026)[:,None]
    pole=gaussian_filter1d(pole,width,axis=0,mode='nearest')
    if not sk.h:
        pole=np.stack([adjust_flex(i,r,w,e,sk.upper*sc,sk.lower*sc,.067,.86) for i,(r,w,e) in enumerate(zip(sh,wrist,pole))])
    if not sk.h and s>0:
        for i,(f,r) in enumerate(zip(TIMES,sh)):
            if 551<f<568:
                h=ramp(f,551,556)*(1.-ramp(f,564,568))
                pole[i]=blend(pole[i],(.5*(wrist[i]+r))+V(.288,-.047,.022),h)
    v=pole-sh
    u=wind(v-ray*dot(v,ray)[:,None])
    u=transported(ray,u,1.43 if sk.h else 1.05)
    for i,(f,t) in enumerate(zip(TIMES,allposes)):
        root=sh[i];p=root+.6*u[i];w=wrist[i]
        g,k,yaw=settings[i]
        # A gripping wrist lies tangent to the shoulder, not an independent
        # hinge pointing into it. Forearm orientation fades into the overswing.
        guide=None;holdfactor=0.
        if not sk.h and f<=570:
            e,end=ik(root,w,S.upper*sc,S.lower*sc,p)
            n=norm(w-e)
            carrier=G[i]['Chest'][:3,:3]
            radial=norm(carrier@V(-.24 if s<0 else -.09,.79,.54))
            orient=norm(carrier@V(-.29 if s>0 else .24,-.61,-.58 if s<0 else .35))
            guide=frame_u(norm(n+.58*orient),radial,s)
            holdfactor=.83 if s>0 else .73*(1-ramp(f,554,558))+.53*ramp(f,565,570)
        arm(sk,sc,t,s,w,p,g,k,yaw,guide,holdfactor)
def legs(sk,sc,allposes,s):
    a=sfx(s)
    ankles=[];poles=[];hips=[];orientations=[]
    for i,(f,t) in enumerate(zip(TIMES,allposes)):
        hip=landmarks(sk,sc,t)['hip'+a];hips.append(hip)
        if sk.h:
            foot,angles,locked=FEET[s][i];heading=R(angles[0])
            pole=(hip+foot)*.5+heading@V(.128*s,-.576,.116)
            ang=R(*angles)
        else:
            foot,pole,ang=bind(f,s,t)
            foot=separate(i,foot,.103)
            pole=adjust_flex(i,hip,foot,pole,sk.thigh*sc,sk.calf*sc,.101,.74)
        ankles.append(foot);poles.append(pole);orientations.append(ang)
    roots=np.array(hips)
    goals=np.array(ankles) if sk.h else gaussian_filter1d(ankles,.69,axis=0,mode='nearest')
    axis=wind(goals-roots)
    r=np.array(poles)-roots
    radial=wind(r-axis*dot(r,axis)[:,None])
    radial=transported(axis,radial,.88 if sk.h else 1.10)
    for i,(f,t) in enumerate(zip(TIMES,allposes)):
        op=leg(sk,sc,t,s,goals[i],roots[i]+.51*radial[i],orientations[i])
        if not sk.h:
            foot=orientations[i];direction=norm(op['ankle']-op['knee'])
            # Limit plantar deviation when exchanging the lead ankle.
            c=rot_between(-foot[:,2],direction)
            amount=np.rad2deg(np.linalg.norm(Rotation.from_matrix(c).as_rotvec()))
            q=mix(np.eye(3),c,max(0.,1.-33./max(1.,amount)))@foot
            t['Foot'+a]=move(q,sk.origin['Foot'+a],op['ankle']/sc)
def entry(sk,sc,t,f):
    m=landmarks(sk,sc,t);coords={k:v.round(6).tolist() for k,v in m.items()}
    return dict(frame=int(f),world=coords,xy={k:uv(f,v).round(2).tolist() for k,v in m.items()})
def audit(actor):
    pts=actor['frames']
    for n in ('pelvis','skull','wrist.L','wrist.R','elbow.L','elbow.R','ankle.L','ankle.R','knee.L','knee.R'):
        xyz=np.array([i['world'][n] for i in pts])
        s=np.linalg.norm(np.diff(xyz,axis=0),axis=1);a=np.linalg.norm(np.diff(xyz,n=2,axis=0),axis=1)
        print(actor['label'],n,'max velocity',round(s.max(),3),int(s.argmax())+521,'acceleration',round(a.max(),3),int(a.argmax())+521,'min z',round(xyz[:,2].min(),3))
def export():
    actors=[];data=[]
    for sk,sc,poses in [(S,SS,A),(H,HS,G)]:
        for s in (-1,1):
            arms(sk,sc,poses,s)
            legs(sk,sc,poses,s)
        motion=[];record=[]
        for i,t in enumerate(poses):
            motion.append([t[n] for n in sk.bones]);record.append(entry(sk,sc,t,i+F0))
        m=clean_roll(sk,motion)
        assert np.isfinite(m).all()
        assert np.max(np.abs(np.linalg.det(m[:,:,:3,:3])-1.))<1.e-6
        data.append(m)
        actor=dict(label=sk.hero,scale=sc,bones=list(sk.bones),frames=record)
        audit(actor);actors.append(actor)
    np.save(ART/'motions.npy',np.array(data))
    (ART/'timing.json').write_text(json.dumps(dict(actors=actors),separators=(',',':')))
if __name__=='__main__':export()

