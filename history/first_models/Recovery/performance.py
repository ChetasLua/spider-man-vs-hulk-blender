"""The shoulder ride. Standoff coordinates in meters, constrained to both hand anchors.
Run with system Python (numpy & scipy); output references stay in the project folder.
"""
from pathlib import Path
import sys,json,numpy as np
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'Unit'));sys.dont_write_bytecode=True
from motion import *
from common import finger_local
BASE=Path(__file__).resolve().parent
SS=1.075;HS=1.135
# Upper body drive is continuous with Burst frame 520 at the outgoing cut.
def spine5(sk,scale,p,r):
    t={'Pelvis':move(r[0],sk.pel,p/scale)}
    for i,k in enumerate(['Spine','Chest','Neck','Head'],1):
        n,x,_=sk.bones[k];t[k]=move(r[i],x,app(t[n],x))
    for s in ['.L','.R']:t['Clavicle'+s]=t['Chest'].copy()
    return t
def roll(f):
    x,y,z,az,turn,bend,bank,view,pitch,tilt=take(f,[
     (472,-.426,10.92,1.345,184,195,43,5,203,53,3),
     (478,-.387,11.041,1.298,182,188,51,4,195,55,4),
     (482,-.36,11.155,1.332,179,177,49,1,182,47,-7),
     (488,-.245,11.289,1.39,176,173,46,-5,175,45,-10),
     (493,-.233,11.42,1.37,174,174,54,1,186,66,5),
     (499,-.252,11.53,1.349,175,179,61,6,203,72,11),
     (506,-.217,11.62,1.336,178,188,64,10,199,71,11),
     (510,-.201,11.739,1.305,185,196,60,8,207,70,8),
     (513,-.182,11.79,1.344,188,202,53,4,202,71,-2),
     (516,-.163,11.844,1.412,182,192,45,-5,183,48,-6),
     (520,-.15433,11.9326,1.3482,177.074,181.982,51.994,-2.02,176.062,64.7,-3.796)])
    car=spine5(H,HS,V(x,y,z),[R(az,bend*.28,bank*.53),R(az+.725*(turn-az),bend*.793,bank*.864),R(turn,bend,bank),R(.48*turn+.52*view,.55*bend+.45*pitch,.49*bank+.51*tilt),R(view,pitch,tilt)])
    a,b,h,turn,bend,bank,gaze,pitch,tilt=take(f,[
      (472,.042,.394,1.996,165,32,-9,141,48,-8),
      (475,.069,.381,1.972,143,32,-3,116,48,3),
      (478,.126,.383,2.007,134,37,-3,114,39,-1),
      (481,.272,.47,2.091,240,77,-4,117,43,2),
      (486,.31,.461,2.09,237,77,5,116,41,-4),
      (490,.284,.424,2.102,235,78,-2,123,40,-6),
      (496,.206,.411,2.141,202,85,-7,129,49,2),
      (505,.138,.397,2.164,207,78,-8,142,52,6),
      (511,.111,.4,2.201,208,74,-4,147,49,1),
      (515,-.098,.452,2.343,211,73,-2,165,52,5),
      (520,-.285,.421,2.415,214,84,4,190,45,8)])
    p=app(car['Chest'],V(a,b,h))*HS
    t=spine5(S,SS,p,[R(turn,bend*.73,bank*.82),R(turn,bend*.927,bank*.97),R(turn,bend,bank),R(.55*turn+.45*gaze,.75*bend+.25*pitch,.55*bank+.45*tilt),R(gaze,pitch,tilt)])
    C=lambda x,y,z:app(car['Chest'],V(x,y,z))*HS
    for side in [-1,1]:
        # Clamp knees around the scapulae, ankles trailing.
        leg(S,t,side,C(side*.454,.233,1.645)/SS,C(side*.428,-.139,2.111)/SS,toe=(0,.46,-.83))
        leg(H,car,side,V(x-side*.56,y-side*.244,.135)/HS,V(x-side*.464,y+.711,.604)/HS,toe=(.16,.84,-.12))
        base=shoulder(H,car,side)
        arm(H,car,side,base+V(-side*.217,.285,-.768),base+V(-side*.48,-.322,-.43),curls=.698)
    arm(S,t,1,C(.289,.227,2.30)/SS,C(.664,.389,2.241)/SS,dorsal=Z,distal=V(.43,.79,-.128),curls=.184)
    chest=car['Chest'][:3,:3]
    if f<=480:
        u,v,w=take(f,[(472,.341,.332,-.246),(474,.389,.295,-.201),(476,.494,.151,-.162),(478,.463,.122,-.022),(480,.409,.121,-.001)])
        d=norm([.71,.34,-.377]);b=norm([-.2,.52,.92])
        q=arm(S,t,-1,shoulder(S,t,-1)+V(u,v,w),shoulder(S,t,-1)+V(.33,-.249,-.106),dorsal=b,distal=d,curls=[.05,.53,.51,.095,.3] if f<=478 else [.39,.33,.35,.3,.48],spread=6,thumb=-8)*SS
        module=q+d*.105-b*.036
        base=R(125,48,9)
    else:
        # Start at the raised pinch; track to the upward-facing trapezius.
        u,v,w,dx,dy,dz,ox,oy,oz=take(f,[
         (481,-.53,.59,2.336,-1.,-.1,.22,.0,.45,.64),
         (483,-.485,.58,2.362,-.85,.11,.54,.1,.72,.41),
         (486,-.354,.568,2.344,-.632,.261,.61,.38,.86,.17),
         (490,-.261,.559,2.255,-.39,.0,.91,.15,.86,.0),
         (493,-.218,.535,2.233,-.43,.0,.91,.18,.61,.18),
         (495,-.186,.432,2.258,-.71,-.16,.66,.11,.86,.34),
         (497,-.154,.295,2.259,-.63,-.19,.66,.12,.99,.33),
         (507,-.154,.295,2.259,-.691,-.144,.647,.123,.97,.41),
         (511,-.154,.295,2.259,-.753,-.125,.622,.1,.88,.42),
         (514,-.407,.447,2.446,-.725,-.17,.73,.11,.81,.33),
         (517,-.656,.412,2.657,-.113,-.249,.753,.21,.87,.37),
         (520,-.663,.177,2.651,.174,-.348,.728,-.32,.796,.51)])
        u+=.044*(1.-eased(f,489,497))
        d=chest@norm([dx,dy,dz]);b=chest@norm([ox,oy,oz])
        cu=interp(np.array([.121,.18,.21,.205,.34]),np.array([.543,.587,.694,.707,.61]),eased(f,481,484))
        cu=interp(cu,np.array([.128,.171,.216,.195,.286]),eased(f,511,515))
        Q=localframe(d,b,-1)
        reach=.5*(finger_local(S,-1,'Index',cu[0],spread=1.18)[-1][-1]+finger_local(S,-1,'Thumb',cu[4],thumb=-12.)[-1][-1])
        offset=Q@reach*SS
        W=C(u,v,w)-offset
        anchor=shoulder(S,t,-1)*SS
        pole=anchor+chest@V(-.21,.28,-.56)
        q=arm(S,t,-1,W/SS,pole/SS,dorsal=b,distal=d,curls=cu,spread=1.18,thumb=-12.)*SS
        module=q+offset
        contact=C(-.154,.295,2.259)
        module=interp(module,contact,eased(f,495,498))
        base=chest@R(0,-97,4)
        base=blend(chest@R(-6,-65,-26),base,eased(f,491,497))
    skull=app(t['Head'],V(0,-.047,1.661))*SS
    neck=app(car['Head'],V(0,-.122,2.542))*HS
    if f<=480:
        cx,cy,angle,tilt,r,distance,F=take(f,[
            (472,603,158,137,17.,-4.,2.031,858),
            (474,609,158,135,18.,-5.,2.038,854),
            (476,618,143,130,18.,-5.,2.007,853),
            (478,651,150,128,16.,-5.,1.939,848),
            (480,674,160,122,16.,-4.,1.957,843)])
        point=skull
    else:
        cx,cy,angle,tilt,r,distance,F=take(f,[
           (481,688,242,27,-3,1,1.067,886),
           (482,662,231,30,-2,2,.952,878),
           (484,552,197,33,-3,3,.715,875),
           (486,529,213,30,-5,2,.659,882),
           (488,464,207,25,-6,2,.616,895),
           (490,354,218,18,-5,1,.569,886),
           (492,300,193,11,-6,-1,.573,884),
           (494,376,229,9,-6,-1,.594,884),
           (496,539,299,16,-2,1,.618,891),
           (498,569,274,15,-4,2,.663,895),
           (500,514,265,12,-8,3,.704,895),
           (503,478,248,9,-7,3,.751,895),
           (507,458,212,5,-5,3,.809,913),
           (510,441,213,4,-8,4,.853,909),
           (512,546,204,7,-7,7,.866,905),
           (514,796,268,20,0,11,.91,918),
           (516,941,349,36,1,10,1.052,951),
           (519,961,379,61,-4,6,1.264,987)])
        point=module
    if f>=481:
        aa,tt,dd=take(f,[(481,23,-29,.0),(485,32,-33,.0),(490,41,-35,.0),(495,43,-39,.05),(501,49,-43,.0),(512,55,-42,.0),(514,57,-28,.08),(516,-6,-38,.11),(519,-13,-38,.075)])
        angle=aa;tilt=tt;distance+=dd
    else:
        angle+=17;tilt+=9.
    Q=view_matrix(angle,tilt,r)
    eye=point-Q@V((cx-480.)*distance/F,distance,(270.-cy)*distance/F)
    if f>=514:
        px,py,dd=take(f,[(514,86,226,.725),(515,209,258,.81),(516,269,302,.842),(518,367,345,.91),(519,402,346,.933)])
        eye=interp(eye,skull-Q@V((px-480.)*dd/F,dd,(270.-py)*dd/F),eased(f,513,515))
    if 481<=f<=514:
        # Fine adjustment in optical coordinates: carry the near arm across the dorsal plane,
        # not foreshortened into the taking lens. Both hands remain articulated.
        pull=eased(f,481,485)
        ax,ay,az,turn,tip=take(f,[(481,-.481,-.082,.076,27,-4),(484,-.417,-.044,.085,15,-7),(489,-.401,-.078,.086,-11,-7),
                                  (493,-.412,-.242,.063,-19,-7),(498,-.517,-.105,.079,-11,-9),(505,-.524,-.086,.104,-13,-6),
                                  (510,-.529,-.135,.099,-9,-6),(513,-.48,-.22,.124,-6,-5),(514,-.24,-.3,.14,1,-1)])
        blend_p=1.-eased(f,512,515)
        old=shoulder(S,t,-1)*SS
        new=q+Q@V(ax,az,ay)
        new=interp(old,new,blend_p)
        A=rotate(Q[:,2],turn*blend_p)@rotate(Q[:,0],tip*blend_p)
        t=rotate_about(t,old/SS,A,(new-old)/SS)
        if f<=491:
            anchor_head=app(t['Head'],V(0,-.047,1.661))*SS
            px,py,pd=take(f,[(481,135,205,1.328),(484,47,200,.917),(487,88,193,.912),(489,-76,215,.875),(491,-149,203,.921)])
            pt0=eye+Q@V((px-480.)*pd/F,pd,(270.-py)*pd/F)
            head_shift=blend(np.eye(3),align(anchor_head-new,pt0-new),.245*eased(f,482,485)*(1.-eased(f,488,491)))
            t=rotate_about(t,new/SS,head_shift)
            for side in [-1,1]:leg(S,t,side,C(side*.37,.241,1.84)/SS,C(side*.441,-.171,2.11)/SS,toe=(0,.46,-.83))
        pole=.79*new+.21*q+Q@V(-.321,-.063,-.275)
        arm(S,t,-1,q/SS,pole/SS,dorsal=b,distal=d,curls=cu,spread=1.18,thumb=-12.)
        arm(S,t,1,C(.309,.239,2.31)/SS,C(.598,.389,2.273)/SS,dorsal=Z,distal=V(.43,.79,-.128),curls=.184)
        skull=app(t['Head'],V(0,-.047,1.661))*SS
        # Held edge peeks past the thumb instead of vanishing into the glove.
        u1=1.-eased(f,492,497)
        U=take(f,[(481,.013,-.013,.005,6.),(484,.007,-.043,.023,-16.),(488,.004,-.042,.024,-22.),(492,.002,-.042,.029,-18.),(495,.004,-.025,.003,-14.),(497,.015,-.004,-.021,5.)])
        module+=Q@U[:3]*(1.-eased(f,498,505))
        base=blend(base,Q@R(0,91,-18)@R(U[3],0,0),u1)
    def proj(q):
        v=(q-eye)@Q
        return np.array([480.+v[0]*F/v[1],270.-v[2]*F/v[1],v[1]])
    data={'eye':eye.tolist(),'axes':Q.tolist(),'lens':F*.0375,'depth':float(distance),'module':module.tolist(),'socket':base.tolist(),'hand':q.tolist(),'head':skull.tolist(),'H':neck.tolist()}
    if f in (472,476,479,481,484,487,492,495,498,507,512,515,519):
        print(f,' '.join('%d:%d/%.2f'%tuple(proj(a)) for a in [skull,q,module,neck]),'arm',(np.linalg.norm(q-shoulder(S,t,-1)*SS)).round(3),'backcm',((app(np.linalg.inv(car['Chest']),module/HS))*100).round(1))
    return [flatten(S,t),flatten(H,car)],data
if __name__=='__main__':
    dest=BASE/'reference';dest.mkdir(exist_ok=True)
    poses=[];data={}
    for f in range(472,520):
        t,q=roll(f);poses.append(t);data[f]=q
    np.savez_compressed(dest/'poses.npz',frames=np.arange(472,520),poses=np.array(poses))
    (dest/'bearing.json').write_text(json.dumps(data,indent=1))

