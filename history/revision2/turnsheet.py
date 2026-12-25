"""QC contact sheets for three fresh Blender views of the same stage.
Uses stage test renders only. No movie or reference input."""
from pathlib import Path
import cv2 as cv,numpy as np,json,sys,hashlib
cv.setNumThreads(1)
root=Path(__file__).resolve().parents[1];D=root/'critique/Turntable'
def put(p,x,y,t,size=.47,col=(194,194,194),fat=1):
    cv.putText(p,t,(x,y),cv.FONT_HERSHEY_DUPLEX,size,col,fat,cv.LINE_AA)
def tile(f):
    q=cv.imread(str(f));h,w=q.shape[:2];hh=min(h,int(round(w/2.4)));i=(h-hh)//2
    return cv.resize(q[i:i+hh],(576,240),interpolation=cv.INTER_AREA)
cases=[]
for f in D.glob('*.json'):
    v=json.loads(f.read_text());n=v['stage']+'_%04d'%v['frame']
    if len(sys.argv)>2 and v['stage'] not in sys.argv[2:]:continue
    cases.append((int(v['frame']),n,v))
cases.sort()
tag=sys.argv[1]
assert cases
p=np.zeros((154+277*len(cases),1784,3),np.uint8);p[:]=(21,18,17);accent=(90,184,242)
put(p,22,42,'SPIDER-MAN  /  HULK',.825,(243,242,237),2)
put(p,1433,41,'CAMERA TESTS     /     3D',.625,accent)
cv.line(p,(22,68),(1762,68),(68,59,56))
for j,title in enumerate(['01    PRODUCTION LENS','02    ORBIT    /    MATERIALS','03    REVERSE ORBIT    /    CLAY']):
    put(p,22+582*j,99,title,.507,accent)
for i,(fr,name,d) in enumerate(cases):
    y=114+i*277
    for j,shot in enumerate(d['cameras']):
        x=22+j*582
        im=tile(D/(name+'_'+str(j)+'.png'));p[y:y+240,x:x+576]=im
        if j==0:note='F %04d     /     %s'%(fr,d['stage'])
        else:note=('%+.1f degrees'%shot['angle']) + ('    /    rig-bound pieces' if j==2 else '')
        put(p,x,y+260,note,.446,(206,202,193))
put(p,22,len(p)-12,'BLENDER CYCLES    /    Same frame, different cameras.  Clay isolates geometry attached to the rigs.  Test renders only.',.434,(183,174,168))
cv.imwrite(str(D/(tag+'.jpg')),p,[1,95]);print('VIEWS',tag,[k for _,k,q in cases])
