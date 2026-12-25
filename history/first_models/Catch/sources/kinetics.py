"""Solve paired performance in metric space. A shared carrier pins the powered fist.
Anchored soles and analytic two-bone arcs preserve physical reach in off-axis views.
"""
from track import *
import time
SIDES=(-1,1)
CONTACT=2676
ADJUST=np.zeros((2,N,2,4,3))
BRACE=np.zeros((N,4))
def _ankle(f,s,h):
    i=f-START
    if h:
        pos=V(-2.35,-1.188,H.ankle*HS) if s<0 else V(-1.095,.170,H.ankle*HS)
        yaw=(4. if s<0 else 64.);pitch=0.
        xy=HGUIDE[i][10:12] if s<0 else HGUIDE[i][12:14]
        pole=unproject(f,*xy,7.02 if s<0 else 8.12)
    else:
        data=(SLEG_R if s<0 else SLEG_L)[i]
        x,y,d,xk,yk,dk,yaw,pitch=data
        if s<0:
            back=smooth(f,2680,2684)*(1.-smooth(f,2689,2693))
            d+=.26*back;dk+=.32*back;yk+=33*back;y+=23*back;x+=6.*back
        else:
            curl=smooth(f,2683,2687)*(1.-smooth(f,2689,2692))
            yk-=7*curl;x+=4*curl;d+=.031*curl;dk+=.05*curl
        pos=unproject(f,x,y,d);pole=unproject(f,xk,yk,dk)
        if s==1 and f>=2695:pos=V(.575,-1.329,S.ankle*SS)
        if f>=2693 and not (s==1 and f>=2695):
            a=np.radians(pitch)
            # Heel and distal boot, including a few mm of separation.
            toe=max(.082,.252*np.sin(a)+.071*np.cos(a))+.010
            pos[2]=max(toe,pos[2])
    return pos,pole,yaw,pitch
def ankle(f,s,h):
    pos,pole,yaw,pitch=_ankle(f,s,h)
    a=ADJUST[int(h),f-START,int(s>0)]
    if not h and not (s>0 and f>=2695):
        pos+=a[0]
        if f>=2693:
            theta=np.radians(pitch)
            pos[2]=max(pos[2],max(.082,.252*np.sin(theta)+.071*np.cos(theta))+.010)
    return pos,pole+a[1],yaw,pitch
def _limb_targets(f,h,s):
    i=f-START
    if h:
        q=HREACH[i];wrist=unproject(f,*q[0:3]);pole=unproject(f,*q[3:6])
        if s==1:wrist=unproject(f,*q[6:9]);pole=unproject(f,*q[9:12])
        if s<0 and f>=CONTACT:wrist=coupling(f)[3];pole[2]-=.146
    else:
        q=SREACH[i];wrist=unproject(f,*q[:3]);pole=unproject(f,*q[3:6])
        if s<0:
            wrist=coupling(f)[1]
            pole=wrist-coupling(f)[2][:,0]*SS*S.lower
        else:
            pole[1]-=.12
            if 2683<=f<=2691:
                pole[2]-=.105
                v=smooth(f,2683,2686)*(1.-smooth(f,2689,2692))
                wrist+=v*V(.017,-.027,-.054);pole[0]-=.040*v
    return wrist,pole
def limb_targets(f,h,s):
    wrist,pole=_limb_targets(f,h,s)
    a=ADJUST[int(h),f-START,int(s>0)]
    if s>0 or (h and f<CONTACT):wrist+=a[2]
    pole=pole+a[3]
    if not h and s>0 and BRACE[f-START,3]>0:
        value=BRACE[f-START,3]
        wrist=(1.-value)*wrist+value*BRACE[f-START,:3]
        pole=(1.-value)*pole+value*(wrist+V(-.068,-.138,-.214))
    return wrist,pole
def residual(f,h,u,prior):
    i=f-START;sk=H if h else S;sc=HS if h else SS
    guide=HGUIDE[i] if h else SGUIDE[i]
    t=core(sk,sc,u);sh,hips,top,nose,center=anchors(sk,sc,t)
    p=np.stack([u[:3],top if h else center,nose,sh['.R' if h else '.L'],sh['.L' if h else '.R']])
    scale=[10.,6.,8.,11.,15.] if h else [7.,5.,7.,8.,9.]
    e=(pixel(f,p)-guide[:10].reshape(-1,2))/np.array(scale)[:,None]
    sig=np.array([.123,.179,.132,9.,8.,8.,7.,10.,11.,7.]) if h else np.array([.10,.147,.12,9.,12.,10.,8.,10.,14.,12.])
    r=[*e.ravel(),*((u-prior)/sig)]
    for s in SIDES:
        key=sfx(s);target,pole=limb_targets(f,h,s);shoulder=sh[key]
        l=np.linalg.norm(shoulder-target);armmax=(sk.upper+sk.lower)*sc
        strict=s<0 and (not h or f>=CONTACT)
        r+=[max(0,l-armmax+.005)/(.003 if strict else .035),max(0,armmax*.42-l)/.09]
        bend,tip=ik_joint(shoulder,target,sk.upper*sc,sk.lower*sc,pole)
        r.extend((pixel(f,bend)-pixel(f,pole))/(30. if h else 26.))
        pos,dir,yaw,pitch=ankle(f,s,h)
        legmax=(sk.thigh+sk.calf)*sc
        r+=[max(0.,np.linalg.norm(pos-hips[key])-legmax+.006)/(.003 if h or (s>0 and f>=2695) else .052)]
        knee,end=ik_joint(hips[key],pos,sk.thigh*sc,sk.calf*sc,dir)
        r.extend((pixel(f,knee)-pixel(f,dir))/(20. if h else 25.))
    return np.array(r)
def solvebody(h):
    hh=HBASE if h else SBASE;target=HGUIDE if h else SGUIDE;rows=[];priors=[]
    for i,f in enumerate(range(START,END+1)):
        u0=np.r_[unproject(f,*target[i,:2],hh[i,0]),hh[i,1:]]
        priors.append(u0)
        fit=least_squares(lambda u:residual(f,h,u,u0),u0,max_nfev=24,loss='soft_l1',f_scale=2.2)
        rows.append(fit.x)
    # Smooth the fit corrections rather than filtering out contact on frame 2676.
    raw=np.array(rows)-np.array(priors)
    du=gaussian_filter1d(raw,1.25,axis=0,mode='nearest')
    a=np.array(priors)+du
    for i,f in enumerate(range(START,END+1)):
        old=a[i].copy()
        sig=np.array([.022,.025,.022,1.8,2.2,1.8,1.6,1.9,1.9,1.9])
        fit=least_squares(lambda u:np.r_[residual(f,h,u,priors[i]),(u-old)/sig],old,max_nfev=12)
        a[i]=fit.x
    return a
def skinned_leg(sk,sc,t,root,f,s):
    h=sk.h;a=sfx(s);goal,pole,yaw,pitch=ankle(f,s,h)
    knee,foot=ik_joint(root,goal,sk.thigh*sc,sk.calf*sc,pole)
    # Bend-plane frame and a restrained twist toward the foot heading.
    forward=norm(knee-(root+foot)*.5)
    if h:forward=norm(.6*forward+.4*(R(yaw)@(-Y)))
    if np.linalg.norm(np.cross(forward,foot-knee))<.14:forward=R(yaw)@(-Y)
    for name,p,q in [('Thigh',root,knee),('Shin',knee,foot)]:
        k=name+a;B=frame(p,q,s,forward)
        t[k]=move(B@sk.axes[k].T,sk.origin[k],p/sc)
    k='Foot'+a
    t[k]=move(R(yaw,pitch),sk.origin[k],foot/sc)
    return knee,foot,goal
def skinned_arm(sk,sc,t,shoulder,f,s):
    i=f-START;h=sk.h;a=sfx(s);target,pole=limb_targets(f,h,s)
    contact,sw,gm,hw,hb=coupling(f)
    if s==-1 and (not h or f>=CONTACT):
        # A few mm of clavicular glide prevent a tiny gap at full extension.
        vec=target-shoulder;need=max(0.,np.linalg.norm(vec)-(sk.upper+sk.lower)*sc+.001)
        if need:
            shoulder=shoulder+norm(vec)*need
            t['Clavicle'+a]=move(t['Chest'][:3,:3],sk.origin['UpperArm'+a],shoulder/sc)
    elbow,wrist=ik_joint(shoulder,target,sk.upper*sc,sk.lower*sc,pole)
    d1=norm(elbow-shoulder);d2=norm(wrist-elbow)
    flex=norm(d2-d1*(d1@d2));U=norm(np.cross(flex,d1))*s
    upper=mat3(U,flex,d1);fore=mat3(U,np.cross(d2,U)*s,d2)
    thumb=0.;bias=None
    if h and s<0:
        _,_,c0,th,bias0=unpack(GRIP)
        if f>=CONTACT:
            orient=hb
            v=smooth(f,2675.6,2678)
            curls=(.09*(1-v)+v*c0);spread=7.6*(1-v)+.7*v;thumb=th*v;bias=bias0*v
        else:
            aim=localframe(V(.87,-.05,.483),V(-.27,-.83,.35),-1)
            orient=blend(fore,aim,smooth(f,2673.2,2676.15))
            bend=area_angle(d2,orient[:,2])
            if bend>61.:orient=blend(fore,orient,60.0/bend)
            v=smooth(f,2672.,2675.);curls=(1.-v)*np.array([.93,.98,.98,.97,.94])+v*.14
            spread=.6+v*5.
    elif h:
        orient=fore;curls=[.88,.91,.97,.92,.9];spread=.8
    elif s<0:
        orient=mat3(gm[:,2],gm[:,1],gm[:,0])
        curls=[.93,.96,.97,.96,.88];spread=.3
    else:
        # The unarmed palm recovers to the back of the catching hand and slips free.
        v=smooth(f,2682.,2686.)*(1.-smooth(f,2689.,2693.))
        g=norm(hw+hb@V(.071,.015,.183)*HS-wrist)
        at=localframe(g,V(.04,-1,.02),1)
        orient=blend(fore,at,v*.88)
        strength=np.interp(f,[2667,2674,2677,2682,2687,2693,2697,2701],[.06,.12,.25,.35,.33,.69,.80,.79])
        bridge=BRACE[i,3]
        if bridge>0:
            new=localframe(V(-.146,.387,.91),V(.085,-.998,.145),1)
            orient=blend(orient,new,bridge)
            strength=(1.-bridge)*strength+bridge*.211
        curls=np.array([.83,.91,1.,1.03,.89])*strength;spread=4.5*(1-strength)
    # Distribute hand pronation into the forearm without rotating the elbow off its path.
    a0=norm(orient[:,0]-d2*(orient[:,0]@d2))
    angle=np.degrees(np.arctan2(d2@np.cross(U,a0),U@a0))
    angle=92*np.sin(np.radians(angle))
    fore=rotate(d2,angle*.62)@fore
    key='UpperArm'+a;t[key]=move(upper@sk.axes[key].T,sk.origin[key],shoulder/sc)
    key='Forearm'+a;t[key]=move(fore@sk.axes[key].T,sk.origin[key],elbow/sc)
    hand(sk,sc,t,s,wrist,orient,curls,spread,thumb,bias)
    return shoulder,elbow,wrist,target,orient
def encode(f,h,u):
    sk=H if h else S;sc=HS if h else SS;t=core(sk,sc,u)
    sh,hips,top,nose,center=anchors(sk,sc,t)
    landmarks={'hip':u[:3],'head':center,'top':top,'nose':nose}
    checks={}
    for s in SIDES:
        a=sfx(s);leg=skinned_leg(sk,sc,t,hips[a],f,s);arm=skinned_arm(sk,sc,t,sh[a],f,s)
        landmarks.update({'shoulder'+a:arm[0],'elbow'+a:arm[1],'wrist'+a:arm[2],'thigh'+a:hips[a],'knee'+a:leg[0],'ankle'+a:leg[1]})
        checks['glide'+a]=np.linalg.norm(arm[0]-sh[a])
        checks['hand_err'+a]=np.linalg.norm(arm[2]-arm[3])
        checks['foot_err'+a]=np.linalg.norm(leg[1]-leg[2])
        checks['wrist_bend'+a]=area_angle(arm[2]-arm[1],arm[4][:,2])
    contact,sw,gm,hw,hb=coupling(f)
    landmarks['crown']=contact
    xy={k:pixel(f,q).round(2).tolist() for k,q in landmarks.items()}
    return dict(frame=f,body=u.round(5).tolist(),xy=xy,world={k:v.round(6).tolist() for k,v in landmarks.items()},
                checks=checks),np.stack([t[k] for k in sk.bones])
def clean_roll(sk,poses):
    # Smooth torsion in a parallel-transport frame, never joint positions.
    # An IK pole flips close to full extension. Filtering global Euler values
    # would pull the hands apart; filtering roll preserves both endpoints.
    basis=list(sk.bones)
    poses=np.array(poses)
    for n,width in [('UpperArm.R',1.14),('Forearm.R',1.03),('UpperArm.L',1.09),('Forearm.L',.95),
                    ('Shin.R',.76),('Shin.L',.76),('Thigh.R',.8),('Thigh.L',.8)]:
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
def export(data,folder=ART):
    records=[];motions=[]
    for j,sk in enumerate((S,H)):
        poses=[];frames=[]
        for i,u in enumerate(data[j]):
            meta,pose=encode(START+i,sk.h,u);frames.append(meta);poses.append(pose)
        records.append(dict(label=sk.hero,scale=HS if sk.h else SS,frames=frames,bones=list(sk.bones)))
        motions.append(clean_roll(sk,poses))
    gxs=[]
    for f in range(START,END+1):
        c,w,M,hw,hb=coupling(f)
        gxs.append(dict(frame=f,origin=w.tolist(),matrix=M.tolist(),contact=c.tolist(),hw=hw.tolist(),hb=hb.tolist()))
    np.save(folder/'motions.npy',np.stack(motions))
    (folder/'timing.json').write_text(json.dumps(dict(camera=CAM,eye=EYE.tolist(),lens=37,actors=records,gx=gxs),separators=(',',':')))
    return records
def report(items):
    for cast in items:
        fs=cast['frames'];print(cast['label'])
        for k in fs[0]['checks']:
            vals=np.array([q['checks'][k] for q in fs])
            print(k,np.round(np.percentile(vals,[0,50,100]),4),'peak',START+np.argmax(vals))
        for f in (2667,2674,2676,2677,2680,2687,2695,2701):
            q=fs[f-START];pts=q['xy']
            print(f,'xyz',np.round(q['body'][:3],3),'angles',np.rint(q['body'][3:]).astype(int),'targets',' '.join('%s:%d,%d'%(k,*np.rint(pts[k]).astype(int)) for k in ['top','nose','shoulder.R','elbow.R','wrist.R','hip','ankle.L']))
if __name__=='__main__':
    a=[]
    for h in (False,True):
        start=time.monotonic();data=solvebody(h);print(h,'fitted in',time.monotonic()-start,flush=True);a.append(data)
    a=np.array(a);np.save(CACHE/'body.npy',a)
    items=export(a,CACHE);report(items)
