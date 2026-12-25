"""First encounter / feet on the measured floor; wrist, ankle and shoulder locks."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parents[1]/'Unit'))
from motion import *
from math import sin,cos,pi
cuts={s['id']:(s['start'],s['end'],s['title']) for s in json.loads((ROOT/'analysis/shots.json').read_text()) if 2<=s['id']<=6}
def pose(j,f):
    e=lambda x,y:eased(f,x,y)
    grab=e(231,273);recoil=e(292,314)*(1-e(358,387));buckle=e(314,332)*(1.-e(351,395));ride=e(354,393)
    g=take(f,[(132,.42,1.2,1.243,-2.,2.,-7.),(199,.46,1.313,1.282,0.,5.,1.),
        (221,.231,.74,1.061,-13.,13.,2.),(248,.153,.64,.914,-11.,31.,-8.),
        (270,.079,.38,.872,-18.,31.,-7.),(284,.044,.376,1.21,31.,3.,12.),
        (292,.041,.364,1.198,61.,-9.,16.),(303,.019,.316,1.237,103.,-15.,11.),
        (315,-.058,.39,1.119,114.,11.,-11.),(330,-.31,.167,.743,124.,47.,-12.),
        (350,-.31,.154,.716,128.,53.,-16.),(366,-.127,.139,.841,104.,38.,-13.),
        (394,.112,.226,1.173,86.,16.,7.),(411,.171,.369,1.164,44.,15.,4.),(436,.174,.34,1.021,9.,22.,3.),(455,.119,.417,.938,3.,26.,-5.)])
    base=g[:3];h=spine(H,base,g[3:],[7.*sin(f*.057),7.3+5.2*grab,-3.26],[-12.+17.*cos(.147*f),-6.+4.*sin(f*.138),-7.])
    target=take(f,[(132,-.9,.1,.614),(225,-.871,-.231,.552),(248,-.72,-.356,.381),(270,-.737,-.425,.127),(276,-.866,-.371,.68),
        (286,-.571,-.512,2.484),(298,.164,-.426,2.607),(306,.721,-.143,2.394),(312,.423,.133,1.882),
        (323,-.219,.313,.176),(338,.018,.15,.176),(367,.093,-.673,.28),(392,.09,-.84,1.981),(418,-.548,-.614,2.097),(455,-.717,-.372,.993)])
    for sd in [-1,1]:
        foot=V(.178+.627*sd,.47-.17*sd,.136)
        if f<258:foot[1]+=.64*(1.-e(195,251))+.24*sin(f*.114)
        leg(H,h,sd,foot,base+h['Pelvis'][:3,:3]@V(sd*.586,-.633,-.321),h['Pelvis'][:3,:3]@V(sd*.1,-1.,-.47))
        origin=shoulder(H,h,sd)
        pole=origin+h['Chest'][:3,:3]@V(sd*.76,-.12,-.741)
        w=origin+h['Chest'][:3,:3]@V(sd*.521,.1,-.964)
        if sd==-1:w=interp(w,target,e(225,266))
        elif f>=289:w=interp(w,origin+V(.687,.773,-.44),recoil)
        arm(H,h,sd,w,pole,curls=.46+.423*grab if sd<0 else .58,spread=3.41)
    palm=end(H,h,'Hand.R');head=at(h,'Head',V(0.,-.116,2.617));chest=at(h,'Chest',V(0.,.163,2.136))
    s0=V(-.61-.179*sin(f*.1),-.812+.086*cos(f*.127),.912+.012*sin(f*.16))
    p=s0;ang=(176.+6.*sin(.087*f),-3.,-3.)
    wind=e(270,282);swing=e(286,315);land=e(307,324);pull=e(337,364)
    if f>=270:
        ang=take(f,[(270,171.,-5.,-4.),(278,62.,73.,117.),(286,113.,151.,167.),(300,21.,38.,241.),(313,-27.,104.,239.),
            (325,-71.,73.,119.),(342,-84.,76.,81.),(361,-20.,48.,-43.),(375,74.,36.,-23.),(395,99.,17.,7.),(413,43.,8.,-11.),
            (430,19.,-11.,13.),(455,13.,7.,11.)])
        q=R(*ang);hook=palm+q@V(.069,.031,.653)
        p=interp(s0,hook,wind);p=interp(p,V(-.151,.969,.261),land)
        p=interp(p,base+V(-.233,.317,.323),pull)
        p=interp(p,chest+h['Chest'][:3,:3]@V(0.,.186,.241),e(350,386))
    shot=e(429,449)
    t=spine(S,p,ang,[5.1*sin(f*.24),6.+12.*pull,7.],[-4.+15.*sin(f*.113),-21.+24.*ride-7.*shot,-4.])
    q=t['Pelvis'][:3,:3];ray=t['Chest'][:3,:3]
    for sd in [-1,1]:
        foot=V(sd*.173+p[0],p[1]+.03+sd*.16,.087)
        if f>=270:
            foot=interp(foot,p+q@V(sd*.373,.351,-.513),wind)
            if sd==-1:foot=interp(foot,palm,e(270,275)*(1.-e(316,334)))
            foot=interp(foot,chest+h['Chest'][:3,:3]@V(sd*.411,.191,-.583),e(355,386))
        leg(S,t,sd,foot,p+q@V(sd*.358,-.37,-.217),q@V(.0,-.741,-.584))
        sh=shoulder(S,t,sd)
        w=sh+ray@V(sd*.147,-.037,-.587)
        pole=sh+ray@V(sd*.353,.19,-.301)
        if f>=270:
            w=interp(w,sh+ray@V(sd*.484,-.132,.362),wind)
            w=interp(w,head+h['Chest'][:3,:3]@V(sd*.256,-.07,-.17),e(337,369))
            w=interp(w,sh+ray@V(sd*.507,-.379,-.14),e(412,434))
            if sd<0:w=interp(w,sh+V(-.29,-.504,.183),shot)
        curl=[.27,.16,.84,.83,.14] if sd<0 and f>=443 else .349+.331*ride
        arm(S,t,sd,w,pole,curls=curl,spread=9.-2.*ride)
    lens=at(t,'Head',V(0.,-.074,1.717))
    if j==2:
        p0=lens;az=183.-6*e(133,192);tilt=-17.-7.*e(151,177);roll=1.;d=2.16-.134*e(132,195);mm=37.;uv=V(231.+27.*sin(.122*f),56.)
    elif j==3:
        p0=V(.0,.17,1.306);az=-11.+8.*e(195,267);tilt=8.;roll=-1.4;d=5.73+.94*e(195,267);mm=29.;uv=V(212.,91.)
    elif j==4:
        p0=interp(lens,V(-.71,-.079,1.612),e(273,283));az=163.+42.*wind;tilt=-31.+63.*wind;roll=-51.*wind;d=2.11;mm=32.;uv=V(227.,91.)
    elif j==5:
        p0=V(-.051,.179,1.476-.481*buckle);az=69.+11.*recoil;tilt=7.-8.7*buckle;roll=-11.*cos(f*.071);d=5.07+.526*sin(f*.136);mm=26.;uv=V(227.,116.)
    else:
        p0=lens;az=21.-23.*shot;tilt=24.-8.*shot;roll=-8.+12.*shot;d=1.493+.466*shot;mm=31.;uv=V(241.+17.*sin(.18*f),73.)
    v=view_matrix(az,tilt,roll);eye,q=cam(p0,uv+V(.81*cos(f*1.821),.871*sin(2.01*f)),d,mm*480/36.,v)
    row=dict(frame=f,shot=j,eye=eye.tolist(),axes=q.tolist(),lens=mm,wrist=end(S,t,'Hand.R').tolist(),face=lens.tolist(),head=head.tolist(),focus=d)
    return row,[flatten(S,t),flatten(H,h)]
stage=[];poses=[]
for j,(f0,f1,_) in cuts.items():
    for f in range(f0,f1+1):
        r,m=pose(j,f);stage.append(r);poses.append(m)
(here/'stage.json').write_text(json.dumps(dict(takes=cuts,data=stage)))
np.savez_compressed(here/'motion.npz',frames=[r['frame'] for r in stage],poses=poses)
for k in [135,199,254,277,296,341,362,409,436,455]:
    r=stage[k-132];print(k,np.round(r['eye'],2),np.round(r['face'],2))
