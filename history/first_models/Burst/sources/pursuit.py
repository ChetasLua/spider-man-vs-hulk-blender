"""Body and extremity solve for the pursuer. No per-frame meshes or image planes."""
from drive import *
TUBE=np.load(ART/'drive.npy');TIMES=np.arange(F0,F1+1);COUNT=len(TIMES)
def body(f):
    q=TUBE[f-F0].copy()
    change=ramp(f,524,531)-ramp(f,562,572)
    q[0]-=.488*change
    q[1]+=.0282*change
    q[2]-=.032*change
    return upper(H,HS,q)
def angle(v,d):return np.degrees(np.arccos(np.clip(v@d,-1.,1.)))
def leg(sk,sc,t,s,foot,pole,angles):
    a=sfx(s);b='Thigh'+a;c='Shin'+a;d='Foot'+a;hip=app(t['Pelvis'],sk.origin[b])*sc
    knee,ankle=ik(hip,foot,sk.thigh*sc,sk.calf*sc,pole)
    bend=norm(norm(knee-hip)-norm(ankle-knee))
    for n,p,q in [(b,hip,knee),(c,knee,ankle)]:
        t[n]=move(frame(p,q,s,bend)@sk.axes[n].T,sk.origin[n],p/sc)
    rot=R(*angles) if np.asarray(angles).ndim==1 else angles
    t[d]=move(rot,sk.origin[d],ankle/sc)
    return dict(reach=np.linalg.norm(ankle-foot),knee=knee,ankle=ankle,flex=angle(norm(knee-hip),norm(ankle-knee)))
def front(Q):return -Q[:,1]
def arm(sk,sc,t,s,w,pole,grip,spread,roll,orient=None,hold=0.,locked=False,ctrl=None):
    a=sfx(s);root=app(t['Clavicle'+a],sk.origin['UpperArm'+a])*sc
    e,end=ik(root,w,sk.upper*sc,sk.lower*sc,pole)
    short=norm(end-e);long=norm(e-root)
    normal=s*norm(np.cross(short,long))
    axis=rotate(short,roll)@normal
    M=frame_u(short,axis,s)
    if orient is not None:M=mix(M,orient,hold)
    controls=fingers(grip,spread) if ctrl is None else ctrl
    a0=armature(t,sk,sc,s,root,w if locked else end,pole,M,controls)
    return dict(reach=np.linalg.norm(end-w),elbow=e,bend=a0['bend'],glide=a0['glide'])
# Optical wrist and elbow guides. At the wall cut the same world marks are
# re-expressed in the passing corridor camera; the armature stays continuous.
def guide(rows):return cues(rows)
LEFT=guide([
(520,1028,354,3.70,854,414,3.73,.31,3.3,24),(523,981,371,3.48,824,455,3.58,.36,4.5,12),
(525,923,403,3.25,807,421,3.32,.55,2.6,-21),(527,771,385,3.18,697,374,3.37,.74,1.5,-31),
(529,671,329,3.40,643,278,3.83,.76,1.2,-16),(531,637,282,3.73,612,227,4.02,.79,1.1,-11),
(532,634,216,3.90,589,193,4.03,.72,1.2,-19),(534,653,113,4.11,605,145,4.24,.57,1.3,-29),
(536,681,91,4.32,600,139,4.41,.61,1.0,-33),(538,689,172,4.17,612,167,4.41,.64,1.4,-18),
(540,706,252,4.07,645,208,4.34,.75,.6,-9),(542,717,217,4.02,664,195,4.35,.75,.5,-21),
(544,712,155,4.33,649,154,4.56,.76,.3,-26),(546,687,117,4.49,617,136,4.83,.8,.7,-12),
(548,611,45,4.52,589,103,4.77,.83,.5,8),(550,465,12,4.52,516,92,4.88,.87,.32,13),
(552,408,67,4.31,478,110,4.87,.84,.6,16),(554,392,38,4.25,436,108,4.73,.8,.8,12),
(556,382,21,4.15,425,92,4.57,.73,1.1,21),(558,396,-18,4.07,465,76,4.53,.71,1.2,28),
(560,475,-39,4.09,506,51,4.58,.71,1.5,35),(561,523,-26,4.17,533,56,4.51,.76,1.2,44),
(562,572,2,4.12,583,57,4.57,.81,.6,41),(564,659,36,4.01,629,113,4.33,.91,.7,31),
(566,658,114,3.84,675,176,4.09,.95,.4,17),(568,666,158,3.61,676,242,3.89,.94,.35,-1),
(570,704,212,3.49,692,256,3.92,.87,.72,-11),
(571,426,201,4.63,364,186,4.43,.87,.72,-11),
(574,469,212,4.53,412,189,4.21,.71,1.8,-18),(577,542,251,4.33,480,201,4.19,.62,2.8,-25),
(580,558,224,4.19,523,189,4.18,.64,2.4,-20),(583,560,192,4.15,534,155,4.34,.49,3.1,-13),
(585,580,201,4.06,556,168,4.42,.48,3.2,-7),(587,594,252,4.03,581,211,4.43,.51,3.4,-7),
(589,575,318,4.11,570,233,4.54,.42,4.7,-13),(591,573,276,4.32,562,209,4.86,.38,4.6,-25),
(593,557,287,4.76,540,219,5.24,.32,4.8,-41),(595,549,337,5.13,526,232,5.66,.26,4.6,-49),
(597,557,348,5.56,534,243,5.95,.28,4.3,-56),(600,557,336,5.82,562,245,6.18,.36,3.8,-47),
(603,524,303,5.94,508,227,6.11,.37,3.3,-28),(606,505,261,5.87,514,202,6.17,.49,2.8,-9),
(609,512,140,5.84,509,119,6.31,.53,3.5,5),(611,528,99,5.92,503,76,6.34,.52,3.6,28),
(613,526,41,6.02,489,63,6.28,.56,3.7,36),(615,505,45,6.00,474,56,6.13,.54,3.1,25),
(617,522,74,5.63,492,69,5.86,.47,3.0,13),(619,571,122,5.16,548,86,5.55,.4,3.5,-17),
(622,649,203,4.65,605,171,5.17,.34,4.1,-21)])
RIGHT=guide([
(520,1091,362,2.66,913,427,2.50,.48,4.,38),(523,966,363,2.57,853,443,2.53,.56,3.7,34),
(525,836,392,2.62,701,438,2.49,.55,3.2,28),(527,695,390,2.55,551,404,2.41,.56,3.1,29),
(529,511,297,2.58,444,339,2.85,.59,2.3,26),(530,323,201,2.78,349,283,3.19,.67,1.8,35),
(532,194,334,3.23,246,307,3.72,.75,1.2,18),(534,219,398,3.52,259,311,3.77,.81,.6,5),
(537,301,364,3.67,282,305,3.84,.77,.91,-8),(539,381,365,3.59,326,310,3.76,.74,1.3,-18),
(541,481,318,3.31,410,330,3.42,.78,.84,-19),(543,658,201,3.07,536,297,3.11,.83,.61,-27),
(545,772,97,3.04,632,171,3.10,.71,1.5,-32),(547,789,107,3.32,673,137,3.23,.70,1.6,-20),
(549,735,139,3.61,656,162,3.39,.65,2.3,-12),(551,708,182,3.71,649,194,3.41,.63,2.,-7),
(553,690,159,3.54,667,233,3.32,.69,1.4,-4),(555,764,197,3.21,693,218,3.14,.73,.9,-14),
(557,788,239,3.04,662,233,3.14,.76,.7,-27),(559,714,291,2.79,643,258,3.03,.77,.7,-33),
(561,598,330,2.76,572,274,2.99,.74,1.2,-31),(563,550,370,2.81,536,278,3.07,.77,1.1,-12),
(565,581,299,2.76,546,265,2.95,.85,.7,-4),(567,631,235,2.81,563,243,2.94,.91,.41,9),
(569,667,205,2.63,601,248,2.78,.88,.45,13),(570,665,178,2.54,594,240,2.70,.81,.9,11),
(571,624,126,4.47,590,161,4.14,.8,1.,11),(574,586,154,4.52,583,211,4.32,.72,1.7,4),
(577,441,213,4.58,395,199,4.27,.64,2.3,-4),(579,374,216,4.44,333,199,4.36,.58,2.8,-13),
(581,357,214,4.06,318,176,4.31,.53,3.8,-27),(583,373,174,3.88,316,163,4.21,.57,3.4,-42),
(585,365,192,3.89,315,177,4.29,.61,3.1,-51),(589,322,303,4.21,310,228,4.56,.48,3.9,-37),
(591,283,267,4.63,303,199,4.92,.46,4.,-3),(593,320,118,5.18,319,157,5.34,.53,3.71,16),
(595,363,59,5.56,366,109,5.82,.61,3.2,32),(597,381,88,5.44,362,125,5.84,.64,2.8,45),
(598,358,137,5.32,372,126,5.89,.61,3.2,41),(600,379,250,5.21,383,193,5.82,.5,3.4,13),
(602,384,298,5.38,378,214,5.88,.42,3.5,-6),(605,367,272,5.71,365,203,6.12,.4,3.8,-15),
(608,348,258,5.83,336,199,6.29,.39,4.3,-18),(611,336,264,5.85,311,189,6.35,.39,4.6,-21),
(613,327,242,5.69,302,172,6.12,.41,4.1,-29),(616,357,222,5.39,326,166,5.76,.44,3.2,-36),
(619,321,236,4.97,325,178,5.44,.41,3.7,-33),(622,332,284,4.66,344,204,5.07,.42,3.8,-27)])
def raw(f,s):
    a=body(f);row=(LEFT if s>0 else RIGHT)[f-F0]
    dst=unproject(f,*row[:3]);pole=unproject(f,*row[3:6])
    return dst,pole,row[6:]
def transition(f,s,sh):
    w,p,v=raw(f,s)
    if 570<f<580:
        prev=body(570);next_=body(580)
        q0=landmarks(H,HS,prev)['shoulder'+sfx(s)]
        q1=landmarks(H,HS,next_)['shoulder'+sfx(s)]
        u,p0,_=raw(570,s);x,p1,_=raw(580,s)
        M=body(f)['Chest'][:3,:3];A=M@prev['Chest'][:3,:3].T;B=M@next_['Chest'][:3,:3].T
        w0=sh+A@(u-q0);w1=sh+B@(x-q1)
        e0=sh+A@(p0-q0);e1=sh+B@(p1-q1)
        t=ramp(f,570,580);smooth_w=blend(w0,w1,t);smooth_e=blend(e0,e1,t)
        a=.35*math.sin(np.pi*(f-570)/10)
        w=blend(smooth_w,w,a);p=blend(smooth_e,p,a)
    return w,p,v
def impacts():
    # Stance intervals are distinct from the faster ungrounded recoil beats.
    return {-1:[(520,523,176),(527,530,143),(537,540,151),(547,550,191),(557,560,177),(566,570,175),
                (575,580,102),(585,592,12),(597,601,8),(608,612,-12),(619,622,6)],
             1:[(520,525,182),(532,535,138),(542,545,168),(552,555,187),(562,564,174),(571,575,139),
                (580,585,49),(590,596,11),(604,608,-7),(614,617,3),(622,622,16)]}
def feet():
    poses=[body(f) for f in TIMES]
    m=[landmarks(H,HS,t) for t in poses];out={}
    for s,beats in impacts().items():
        path=[];a=sfx(s)
        for i,(lo,hi,yaw) in enumerate(beats):
            # Root-to-ankle direction at push-off and recovery.
            address=[q['hip'+a] for q in m[lo-F0:hi-F0+1]]
            aim=np.mean(address,axis=0);n=R(yaw)
            offset=(.125 if lo>580 else .057)*s*n[:,0]
            if i==0:offset=offset-.159*s*n[:,1]
            if 571<=lo<=585:offset+=n[:,0]*s*.098
            aim+=offset;aim[2]=H.ankle*HS
            path.append((lo,hi,yaw,aim))
        out[s]=[]
        for f in TIMES:
            i=max([k for k,(a,b,c,d) in enumerate(path) if a<=f])
            lo,hi,yaw,goal=path[i];angles=V(yaw,0,0);locked=f<=hi or i==len(path)-1
            if not locked:
                ta,tb,ty,tip=path[i+1]
                u=(f-hi)/(ta-hi)
                factor=u*u*(3.-2*u)
                phase=math.sin(np.pi*u)
                goal=blend(goal,tip,factor)
                goal[2]+=(.24+.245*min(1.,np.linalg.norm(tip-path[i][3])*.91))*phase
                angles=V(blend(yaw,ty,factor),22*math.sin(2*np.pi*u),3.*s*phase)
            out[s].append((goal,angles,locked))
    return out
FEET=feet()
def giant(f):
    i=f-F0;t=body(f);m=landmarks(H,HS,t);checks={}
    for s in (-1,1):
        a=sfx(s);sh=m['shoulder'+a]
        w,p,(g,k,yaw)=transition(f,s,sh)
        d=arm(H,HS,t,s,w,p,g,k,yaw)
        checks['hand'+a]=[d['reach'],d['bend']]
        foot,angles,locked=FEET[s][i];heading=R(angles[0])
        hip=m['hip'+a];pole=(hip+foot)*.5+heading@V(.128*s,-.576,.116)
        d=leg(H,HS,t,s,foot,pole,angles)
        checks['foot'+a]=[d['reach'],int(locked),d['flex']]
    return t,checks
if __name__=='__main__':
    seq=[];check=[]
    for f in TIMES:
        t,c=giant(f);seq.append(landmarks(H,HS,t));check.append(c)
    for n in ('wrist.R','wrist.L','elbow.R','elbow.L','ankle.R','ankle.L','knee.R','knee.L'):
        pts=np.array([r[n] for r in seq]);vel=np.linalg.norm(np.diff(pts,axis=0),axis=1)
        accel=np.linalg.norm(np.diff(pts,n=2,axis=0),axis=1)
        print(n,'speed',round(vel.max(),2),F0+1+vel.argmax(),'accel',round(accel.max(),2),F0+1+accel.argmax())
    for a in ('.R','.L'):
        feet_=np.array([c['foot'+a] for c in check]);contact=feet_[:,0]*feet_[:,1]
        print('stance',a,'slips',[(int(F0+j),round(q,3)) for j,q in enumerate(contact) if q>.0001])
