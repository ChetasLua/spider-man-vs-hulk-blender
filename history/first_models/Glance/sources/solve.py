"""S15 running look-back, 35 live frames. Metric closed-body performance.
The camera rides a metrically constrained head framing, never a screen plate."""
from pathlib import Path
import sys,math,json,numpy as np
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';SCR=BASE/'scratch';PRJ=BASE.parent.parent
sys.path.insert(0,str(BASE.parent/'Pin/sources'))
sys.path.insert(0,str(BASE.parent/'Standoff/sources'))
from rig_spec import *
from stage import rest_torso,landmarks,translate,SV
from hand import ik,armature,fingers,frame_u,mix
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
S=Skeleton('Spider-Man');SS=1.075;F0=840;F1=874;TIMES=np.arange(840,875);COUNT=len(TIMES)
def series(rows):
    a=np.asarray(rows,float)
    return PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.clip(TIMES,a[0,0],a[-1,0]))
def ramp(x,a,b):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)
def mixv(a,b,t):return a+t*(b-a)
def along(start,end):
    d=norm(start);e=norm(end)
    if np.linalg.norm(np.cross(d,e))<1.e-7:return np.eye(3)
    return rotate(np.cross(d,e),np.rad2deg(np.arccos(np.clip(d@e,-1.,1.))))
# Skull pixels, desired optical distance, vanishing point, then head yaw,
# inclination and bank; independent chest yaw, dive and counter-bank.
GUIDE=series([
(840,336,174,.978,827,122,  10,4,1,   -11,16,-4),
(841,340,169,.979,827,121,  11,6,3,   -20,17,-3),
(843,355,196,.991,826,123,  15,8,4,   -27,18,6),
(845,361,214,1.028,821,125, 17,7,2,   -18,21,9),
(847,349,178,1.061,819,125, 9,4,1,    -2,19,7),
(848,347,157,1.054,815,131,-3,3,0,    8,17,4),
(849,362,162,1.048,807,129,-22,2,-2, 14,17,1),
(850,364,147,.994,811,127,-52,2,-2,   14,20,-4),
(851,334,119,.919,813,139,-77,3,-4,    6,20,-7),
(852,290,88,.899,815,143,-89,4,-6,    -9,19,-8),
(853,284,93,.912,816,149,-94,4,-5,   -26,17,-6),
(854,288,121,.927,812,149,-98,4,0,   -41,15,-3),
(855,311,141,.953,811,150,-102,3,2,  -47,16,1),
(856,339,168,.961,809,155,-107,4,3,  -53,21,3),
(857,367,183,.951,806,154,-112,5,5,  -56,22,4),
(858,392,180,.941,808,154,-119,4,7,  -54,22,6),
(859,401,153,.937,814,163,-130,3,7,  -51,20,7),
(860,379,134,.944,819,163,-135,0,4,  -48,18,6),
(861,355,119,.946,831,161,-138,-3,2, -47,18,3),
(862,346,111,.959,834,164,-137,-5,0, -50,16,-1),
(863,324,113,.971,841,165,-136,-5,-3,-52,15,-4),
(864,304,118,.981,843,164,-132,-5,-5,-51,14,-6),
(865,287,108,.974,857,164,-123,-6,-8,-38,14,-8),
(866,266,95,.958,866,171,-106,-8,-9,-23,15,-9),
(867,259,94,.958,873,173,-88,-8,-7,  -8,17,-8),
(868,270,134,.968,882,176,-62,-6,-4,  5,20,-6),
(869,294,176,.983,893,175,-39,-4,0,   12,23,-2),
(870,328,208,.988,907,172,-26,1,3,    17,23,2),
(871,375,204,.983,919,171,-18,5,6,    17,21,6),
(872,417,174,.972,922,170, -9,7,7,     10,17,9),
(873,462,157,.964,924,172, -3,7,8,     -3,15,10),
(874,486,157,.964,926,176,  2,7,6,    -14,15,10)])
TRACE=json.loads((PRJ/'analysis/camera.json').read_text())[839:874]
# A stride is ~1.5 m. Each support ankle has an explicit, separate plant
# and recovery. This world path continues towards the next shot at y=-11.
PADS=[(837,1),(843,-1),(849,1),(855,-1),(861,1),(867,-1),(873,1),(879,-1)]
def pelvis(f):
    b=2*np.pi*(f-844)/12.
    return V(-.062+.058*math.sin(b+.5)+.028*math.cos(b*.3),-3.222-.2274*(f-840),
              .932-.061*math.cos(2*b)+.015*math.cos(b+.15))
def torso(i):
    f=int(TIMES[i]);U,V_,d,u,v,y,p,z,t,h,a=GUIDE[i]
    b=ramp(f,864,868)*(1-ramp(f,868,873))
    y+=47.*b;t+=10.*b
    a+=9.8*(1.-ramp(f,840,848))
    step=math.sin((f-845)*np.pi/6.)
    hip=-11.7*step
    Q=[R(hip,h*.32,-3.4*step),R(hip*.56+t*.44,h*.785,a*.62),R(t,h,a),R(.54*y+.46*t,.53*p+.47*h,.48*a+.52*z),R(y,p,z)]
    return translate(rest_torso(S,SS,Q),pelvis(f)/SS)
TORSOS=[torso(i) for i in range(COUNT)]
# Horizontal +X projects to the left while the runner advances toward -Y.
def camera(i):
    x,y,d,u,v=GUIDE[i,:5];d*=1.155;lens=33.;f=lens*(960/36.)
    yaw=math.atan((u-480.)/f);pitch=math.atan((v-201.)/f)
    direction=V(math.sin(yaw),-math.cos(yaw),0.)
    right=norm(np.cross(direction,Z))
    M=mat3(right,math.cos(pitch)*Z-math.sin(pitch)*direction,-math.cos(pitch)*direction-math.sin(pitch)*Z)
    M=M@R(np.rad2deg(TRACE[i]['angle'])*.53)
    goal=landmarks(S,SS,TORSOS[i])['skull']
    return goal-M@V((x-480)*d/f,(201-y)*d/f,-d),M,lens
RAW=[camera(i) for i in range(COUNT)]
EYES=gaussian_filter1d(np.stack([p[0] for p in RAW]),.91,axis=0,mode='nearest')
CAM=[(mixv(p[0],EYES[i],.65),p[1],p[2]) for i,p in enumerate(RAW)]
def uv(i,pts):
    eye,M,l=CAM[i];v=(np.asarray(pts)-eye)@M
    return V(480.,201.)+v[...,0:2]*V(1,-1)*(l*960./36.)/(-v[...,2:])
def lift(i,row):
    x,y,d=row;eye,m,l=CAM[i]
    return eye+m@V((x-480.)*d*36/(960*l),(201-y)*d*36./(960*l),-d)
def aimfoot(f,s):
    ticks=[q for q,side in PADS if side==s]
    if f<ticks[0]:ticks.insert(0,ticks[0]-12)
    if f>=ticks[-1]:ticks.append(ticks[-1]+12)
    anchor=max(q for q in ticks if q<=f)
    target=anchor+12
    def pad(q):return pelvis(q)+V(.144*s,.026,.076*SS-pelvis(q)[2])
    u=(f-anchor)/12.
    if u<.17:return pad(anchor),R(5*s)
    if u>.912:return pad(target),R(5*s)
    v=(u-.17)/(.912-.17);b=math.sin(np.pi*v)
    point=mixv(pad(anchor),pad(target),ramp(v,.05,.968))
    point+=V(.042*s,b*(.27+.25*math.sin(np.pi*(v+.364))),.551*b+.132*math.sin(2*np.pi*v))
    return point,R(4*s,-43*b-19*math.sin(2*np.pi*v),7*s*b)
def leg(t,f,s):
    a=sfx(s);b='Thigh'+a;c='Shin'+a;d='Foot'+a
    hip=app(t['Pelvis'],S.origin[b])*SS
    foot,rot=aimfoot(f,s)
    pole=hip+V(.155*s,-.621,-.218)
    knee,end=ik(hip,foot,S.thigh*SS,S.calf*SS,pole)
    bend=norm(norm(knee-hip)-norm(end-knee))
    for n,p,q in [(b,hip,knee),(c,knee,end)]:
        t[n]=move(frame(p,q,s,bend)@S.axes[n].T,S.origin[n],p/SS)
    t[d]=move(rot,S.origin[d],end/SS)
# Every reverse hand beat is specified; the far arm performs the opposite
# swing and clears before the face turns across the rear three-quarter view.
HAND=series([
(840,523,567,1.136,551,698,.898,.68),
(843,574,493,.953,550,605,.72,.66),
(846,551,647,1.208,601,641,1.272,.59),
(849,581,555,1.42,624,731,1.034,.38),
(851,497,321,1.21,648,505,.912,.32),
(852,460,263,1.12,655,441,.867,.35),
(854,481,426,1.18,561,511,.928,.38),
(856,461,448,1.12,552,566,.996,.41),
(857,552,297,.998,658,497,.918,.33),
(858,566,220,.91,667,435,.935,.28),
(859,615,212,.867,630,464,.85,.29),
(860,590,288,.87,670,475,.846,.33),
(861,544,478,.974,644,558,.855,.45),
(863,481,536,1.086,588,605,.867,.56),
(865,505,313,.914,612,487,.771,.43),
(866,469,234,.855,594,357,.715,.45),
(867,423,252,.818,591,371,.649,.52),
(868,472,377,.889,582,483,.732,.58),
(869,510,518,1.04,614,553,.869,.62),
(870,541,603,1.138,633,637,.839,.64),
(871,578,462,1.021,655,621,.767,.46),
(872,586,297,.884,701,502,.710,.29),
(873,627,266,.85,721,461,.732,.28),
(874,654,298,.868,747,479,.72,.34)])
def handguide(i,t,s):
    f=int(TIMES[i]);a=sfx(s);m=landmarks(S,SS,t);sh=m['shoulder'+a]
    if s<0:
        q=HAND[i].copy()
        h=ramp(f,870,873)
        q[:6]=mixv(q[:6],V(682.,278.,1.154,698.,645.,.843),h)
        q[0]+=34.*ramp(f,855,858)*(1-ramp(f,859,861))
        q[2]+=.095*ramp(f,855,858)*(1-ramp(f,859,861))
        return sh,lift(i,q[:3]),lift(i,q[3:6]),q[6]
    q=math.sin((f-843)*math.pi/6.)
    d=V(.16,-.336*q,-.359+.09*q+.051*math.cos((f-846)*.351))
    w=sh+t['Chest'][:3,:3]@d
    pole=sh+V(.359,.214-.087*q,-.182)
    return sh,w,pole,.449+.161*q
def armset(s):
    guides=[handguide(i,t,s)for i,t in enumerate(TORSOS)]
    axes=[];raw=[];wrist=[]
    for sh,w,p,g in guides:
        e,x=ik(sh,w,S.upper*SS,S.lower*SS,p)
        v=norm(x-sh);axes.append(v);rad=e-sh;raw.append(norm(rad-v*(rad@v)));wrist.append(x)
    basis=[raw[0]]
    for i in range(1,COUNT):basis.append(along(axes[i-1],axes[i])@basis[-1])
    beta=np.unwrap([math.atan2(a@np.cross(c,b),c@b) for a,b,c in zip(axes,raw,basis)])
    for i,(t,a,b,gamma,q) in enumerate(zip(TORSOS,axes,basis,gaussian_filter1d(beta,.87,mode='nearest'),guides)):
        sh,w,p,g=q;target=wrist[i];p=sh+rotate(a,np.rad2deg(gamma))@b*.47
        e,x=ik(sh,target,S.upper*SS,S.lower*SS,p)
        m=norm(x-e);fore=s*norm(np.cross(m,e-sh))
        yaw=(-22+17*math.sin(.51*i)) if s<0 else 4.+22.*math.cos(.55*i)
        dorsal=rotate(m,yaw)@fore;rot=frame_u(m,dorsal,s)
        if s<0:
            u=ramp(i,15,17)*(1-ramp(i,19,21))+ramp(i,30,32)
            z=norm(m+.61*Z+.31*X)
            rot=mix(rot,frame_u(z,-X,s),u*.646)
        armature(t,S,SS,s,sh,target,p,rot,fingers(g,2.9 if g<.4 else 1.4))
def export():
    for s in [-1,1]:
        armset(s)
        for i,f in enumerate(TIMES):leg(TORSOS[i],int(f),s)
    data=[];frames=[];tracks=[]
    for i,(f,t) in enumerate(zip(TIMES,TORSOS)):
        m=landmarks(S,SS,t);q=CAM[i]
        if i%3==0:
            print(f,'eye',q[0].round(3),'head + wrist + doors',np.rint(uv(i,[m['skull'],m['wrist.R'],V(2.05,-14.72,1.79),V(2.05,-14.72,0)])).astype(int).tolist())
        frames.append(dict(frame=int(f),xy={k:uv(i,v).round(3).tolist() for k,v in m.items()},world={k:v.round(7).tolist() for k,v in m.items()}))
        tracks.append(dict(frame=int(f),eye=q[0].tolist(),matrix=q[1].tolist(),lens=q[2]))
        data.append([t[n] for n in S.bones])
    assert np.isfinite(data).all()
    np.save(ART/'motions.npy',np.asarray([data]))
    (ART/'timing.json').write_text(json.dumps(dict(actors=[dict(label=S.hero,scale=SS,bones=list(S.bones),frames=frames)]),separators=(',',':')))
    (ART/'stage.json').write_text(json.dumps(dict(sensor_width=36,dimensions=[3840,1608],cameras=[dict(shot=15,start=840,end=874,hero=857,track=tracks)]),indent=1))
if __name__=='__main__':export()

