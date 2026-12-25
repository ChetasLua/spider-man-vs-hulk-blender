"""Catch: per-frame optical and hand constraints, using the physical Standoff joint lengths."""
from pathlib import Path
import sys,json,numpy as np
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'Unit'));sys.dont_write_bytecode=True
from motion import *
BASE=Path(__file__).resolve().parent
A=1.075
# Skull x/y, wrist x/y, wrist depth offset, independently keyed neck and chest yaw, gaze.
MARKS=[(1151,446,182,142,278,-.225,2,42,15,-3),
       (1152,440,186,158,258,-.216,3,41,18,-1),
       (1153,442,196,166,242,-.242,5,38,17,1),
       (1154,461,210,169,228,-.267,5,34,14,1),
       (1155,481,226,168,202,-.244,7,28,14,2),
       (1156,511,238,158,198,-.188,9,27,11,3),
       (1157,529,238,161,224,-.157,8,23,8,4),
       (1158,552,235,176,231,-.12,10,17,5,4),
       (1159,565,237,185,217,-.097,14,13,3,5),
       (1160,588,232,195,208,-.075,18,-6,-1,5),
       (1161,584,228,210,204,-.088,18,-25,-3,5),
       (1162,591,210,213,193,-.082,12,-31,-5,4),
       (1163,592,206,216,187,-.076,8,-35,-7,6),
       (1164,582,198,218,187,-.073,6,-44,-8,4),
       (1165,590,194,224,186,-.076,8,-44,-9,5),
       (1166,608,196,236,181,-.081,7,-50,-11,6),
       (1167,615,199,235,179,-.076,3,-58,-11,6)]
def take21(f):
    u,v,x,y,d,yaw,gaze,tip,bank=take(f,MARKS)
    spin=eased(f,1151,1159)
    t=torso(S,V(.035+spin*.07,0.,.923),R(9.,.7,-3.),R(yaw,4.-spin*6.,-2.+spin*5.),R(gaze,tip,bank))
    skull=app(t['Head'],V(.0,-.053,1.658))*A
    for side in [-1,1]:leg(S,t,side,V(.085+side*.269,.163*side,.083),V(.07+side*.35,-.49,.424),toe=V(.323*side,-.78,-.042))
    F=1712.-92.*spin
    Q=view_matrix(-7.+spin*11.,6.+spin*4.,-5.45+spin*2.1)
    dist=2.256-spin*.171;e=skull-Q@V((u-480.)*dist/F,dist,(270.-v)*dist/F)
    def from_px(x,y,d):return e+Q@V((x-480.)*d/F,d,(270.-y)*d/F)
    wrist=from_px(x,y,dist+d)
    a,b,c,dx,dy,dz,grip=take(f,[(1151,.734,-.481,.186,-.15,-.38,.76,.763),(1153,.77,-.395,.39,-.154,-.21,.81,.579),
        (1155,.383,-.32,.729,-.72,.18,.47,.389),(1157,.314,-.226,.932,-.94,.41,.2,.329),
        (1159,.137,-.13,.986,-.777,.563,.39,.218),(1161,.124,-.04,.989,-.79,.367,.27,.154),
        (1164,.079,.076,.99,-.791,.521,.08,.076),(1167,.057,.13,.99,-.795,.63,.02,.042)])
    w=arm(S,t,-1,wrist/A,from_px(x-73,y+274,dist+d+.032)/A,dorsal=V(dx,dy,dz),distal=V(a,b,c),curls=grip,spread=6.-spin*3.,thumb=-7.)*A
    arm(S,t,1,V(.692,.125,-.083)+shoulder(S,t,1)+V(-.23*spin,.01,-.12),V(1.,.27,1.18),dorsal=-Y,distal=V(.749,-.28,-.544),curls=.36)
    row={'eye':e.tolist(),'axes':Q.tolist(),'lens':F*.0375,'skull':skull.tolist(),'wrist':w.tolist(),'depth':dist}
    print(f,np.round(w,3),'residual (mm)',round(np.linalg.norm(w-wrist)*1000,1))
    return [flatten(S,t)],row
if __name__=='__main__':
    seq=range(1151,1168);poses=[];data={}
    for f in seq:
        u,v=take21(f);data[f]=v;poses.append(u)
    np.savez_compressed(BASE/'catch.npz',poses=np.asarray(poses),frames=np.asarray(seq))
    (BASE/'catch.json').write_text(json.dumps(data,indent=1))

