"""Fit the windup, two body blows, recovery and arrest in S62.
Manual depth priors resolve the out-of-frame impacts. COCO measurements are only
weak shoulder and elbow guides in this highly occluded section.
"""
from brace import *
def trunk(u):
    x,y,z,yp,yc,pc,rc,yh,ph,rh=u[:10]
    rot=[R(yp,pc*.335,rc*.28),R(.24*yp+.76*yc,pc*.792,rc*.77),R(yc,pc,rc),
          R(.35*yc+.65*yh,.43*pc+.57*ph,.30*rc+.70*rh),R(yh,ph,rh)]
    t=rest_torso(H,HS,rot)
    return translate(t,V(x,y,z)/HS)
def anchors(t):
    return landmarks(H,HS,t)
# Pelvis xyz, hips turn, chest az/elevation/bank, face angles. Leading 29 omitted.
def keys(rows):
    a=np.asarray(rows,float);a[:,0]+=2900
    return series(a)
BASE=keys([
(19,-1.555,-.013,.774,79,72,45,5,73,53,-3),
(22,-1.558,.014,.789,86,84,44,9,84,57,-1),
(24,-1.534,.051,.782,91,99,49,6,91,60,-5),
(26,-1.46,.082,.728,93,119,67,-19,98,60,-14),
(28,-1.49,.063,.736,93,110,64,-25,102,64,-13),
(30,-1.525,-.022,.755,84,93,54,-24,98,57,-15),
(33,-1.54,-.035,.773,82,84,43,-15,83,55,-7),
(37,-1.565,-.041,.784,81,80,38,-13,78,51,-4),
(41,-1.577,-.049,.802,79,78,37,-12,78,47,-3),
(44,-1.555,-.038,.805,78,80,40,-5,82,50,-4),
(46,-1.503,-.014,.772,80,84,52,10,86,54,-1),
(48,-1.50,.001,.747,82,84,54,12,87,53,3),
(51,-1.516,.012,.763,82,84,56,14,86,52,4),
(54,-1.541,.027,.783,84,86,56,13,86,49,3)])
# Left and right wrist screen x/y and positive optical depth. Hand L stays on
# the mask once the reach crosses the foreground rail.
WRISTS=keys([
(19,520,197,4.106,282,183,4.72),(20,524,227,3.995,302,132,4.65),
(21,537,245,4.02,300,86,4.69),(22,549,263,4.10,291,60,4.77),
(23,563,266,4.22,298,69,4.75),(24,612,246,4.31,296,110,4.60),
(25,672,172,4.38,356,234,4.24),(26,676,120,4.48,407,313,4.01),
(27,658,115,4.58,415,335,3.993),(28,648,99,4.61,393,330,4.10),
(29,631,91,4.55,381,317,4.135),(30,634,82,4.45,352,307,4.16),
(31,649,83,4.42,337,311,4.148),(32,663,88,4.39,322,302,4.123),
(33,662,93,4.35,301,289,4.10),(34,656,105,4.33,270,278,4.08),
(36,665,117,4.29,245,279,4.12),(38,670,134,4.26,231,271,4.23),
(40,680,154,4.21,215,256,4.33),(42,674,177,4.14,214,244,4.44),
(43,661,191,4.075,226,232,4.50),(44,624,235,4.04,227,220,4.52),
(45,573,284,3.988,225,185,4.55),(46,550,324,3.946,232,163,4.55),
(47,536,339,3.91,227,142,4.49),(48,537,331,3.90,244,133,4.48),
(50,537,323,3.90,231,144,4.42),(52,535,336,3.90,242,150,4.37),
(54,534,335,3.90,249,141,4.32)])
# Skull anchor, visible nose bridge; manual substitutes where shadow removes the face.
HEADS=keys([
(19,407,49,402,87),(21,421,49,430,85),(23,467,64,476,111),(24,494,92,497,137),
(25,522,122,532,169),(26,542,155,551,198),(27,524,179,528,212),
(28,496,155,497,187),(29,480,123,490,161),(30,479,94,480,142),(31,464,85,465,129),
(33,430,61,438,103),(35,416,51,423,87),(38,412,40,421,71),(41,416,36,424,69),
(43,419,42,427,74),(45,437,61,438,100),(47,436,74,437,113),(48,455,68,470,99),
(50,465,72,469,119),(52,467,76,466,129),(54,468,65,465,114)])
# Elbow radial guides. Poses in frames 2926–2929 are manually corrected.
POLES=keys([
(19,580,111,4.54,332,149,5.07),(21,602,163,4.56,346,71,5.06),
(23,652,206,4.57,314,43,4.99),(24,673,195,4.68,302,94,4.91),
(25,654,138,4.77,317,188,4.79),(26,622,94,4.85,366,281,4.66),
(27,611,82,4.89,374,299,4.61),(28,587,71,4.85,364,277,4.58),
(30,593,49,4.83,317,252,4.56),(32,604,51,4.73,266,242,4.57),
(33,610,66,4.69,248,247,4.63),(35,618,83,4.65,237,237,4.63),
(38,628,88,4.61,241,222,4.73),(41,637,105,4.55,242,205,4.84),
(43,650,135,4.48,243,194,4.91),(44,660,181,4.39,253,165,4.95),
(46,626,243,4.31,282,117,4.96),(47,604,254,4.27,280,98,4.98),
(49,610,249,4.29,295,86,4.96),(51,617,265,4.31,265,92,4.91),
(54,602,260,4.36,270,83,4.81)])
def targets(f,u):
    i=f-F0;src=WRISTS[i].copy();e=POLES[i]
    src[[2,5]]=u[10:12]
    r={}
    for sign,j in [(1,0),(-1,3)]:
        point=unproject(f,*src[j:j+3]);pole=unproject(f,*e[j:j+3])
        if sign==1:
            force=ramp(f,2944,2947.45)
            point=point*(1.-force)+force*hw
        r[sign]=(point,pole)
    return r
def guides(f):
    d=np.load(WORK/'people'/f'{f:04}.npz')['keypoints']
    if len(d)==0:return np.r_[V(521,106),V(358,111),V(468,291)]
    k=max(d,key=lambda v:v[[5,6],2].sum()*.90+(v[6,0]-v[5,0])**2*.00002)
    return np.r_[k[5,:2],k[6,:2],np.mean(k[11:13,:2],axis=0)]
def fit_body(f,q,base,key,prev):
    i=f-F0;t=trunk(q);a=anchors(t)
    h=uv(f,np.array([a['skull'],a['face'],a['shoulder.L'],a['shoulder.R'],a['pelvis']]))
    truth=np.r_[HEADS[i],key].reshape(-1,2)
    width=[6.5,10.,17.,17.,33.]
    if 2925<=f<=2930:width=[9.,13.,28.,28.,39.]
    s=np.array([.104,.122,.079,7.5,11.,9.,9.,11.,10.,8.,.19,.18])
    r=[*((h-truth)/np.array(width)[:,None]).ravel(),*((q-base)/s)]
    for sign,(w,pole) in targets(f,q).items():
        sh=a['shoulder'+sfx(sign)];d=np.linalg.norm(sh-w)
        el,wr=ik(sh,w,H.upper*HS,H.lower*HS,pole)
        r.extend((uv(f,el)-uv(f,pole)) / np.array([22.,22.]))
        r.extend([max(0.,d-HS*(H.upper+H.lower)+.008)/(.004 if f>=2945 and sign==1 else .016),max(0.,.435-d)/.06])
    # Protect the crouch, and preserve travel room for the right kneel.
    hip=a['hip.R'];high=.142+H.thigh*HS
    r+=[max(0.,hip[2]-high+.013)/.005,max(0.,.706-q[2])/.009]
    if prev is not None:r.extend((q-prev)/s*.56)
    return np.array(r)
def solve():
    records=[];priors=[]
    for f in range(F0,2955):
        i=f-F0;base=np.r_[BASE[i],WRISTS[i,[2,5]]]
        key=guides(f);prev=records[-1] if i else None
        fit=least_squares(lambda q:fit_body(f,q,base,key,prev),base,max_nfev=22,loss='soft_l1',f_scale=1.5)
        records.append(fit.x);priors.append(base)
    data=np.array(priors)+gaussian_filter1d(np.array(records)-priors,.84,axis=0,mode='nearest')
    for i,q in enumerate(data):
        f=i+F0;key=guides(f);base=priors[i]
        if f>=2945:
            fun=lambda u:np.r_[fit_body(f,u,base,key,None),(u-q)/np.array([.012,.021,.014,1.5,1.6,1.5,1.4,1.,1.,1.,.05,.05])]
            data[i]=least_squares(fun,q,max_nfev=9).x
    np.save(ART/'wide.npy',data)
    return data
if __name__=='__main__':
    data=solve()
    for i,u in enumerate(data):
        f=i+F0
        if f not in (2919,2921,2924,2926,2928,2933,2939,2944,2947,2954):continue
        t=trunk(u);m=anchors(t)
        print(f,'params',u.round(2),'xyz',m['skull'].round(3),'proj',uv(f,m['skull']).round(1),
            'reach',*[round(np.linalg.norm(value[0]-m['shoulder'+sfx(s)]),3) for s,value in targets(f,u).items()])
