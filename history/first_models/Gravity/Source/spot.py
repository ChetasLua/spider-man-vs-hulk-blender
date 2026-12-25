"""Derive 480 x 201 lay-in measurements. These are diagnostics not a renderer."""
import sys,os
from pathlib import Path
import json, cv2, numpy as np
here=Path(__file__).resolve().parent
base=here.parents[2]
sys.path.insert(0,str(base/'scripts'))
from capture_joints import detections
cv2.setNumThreads(1)
result={}
for f in range(2188,2342):
    m=cv2.imread(str(base/'work/final/mask'/f'{f:04d}.png'),0)
    pose={actor:pts for score,actor,k,pts,box,conf in detections(f,m)}
    record=[]
    for n in range(1,4):
        y,x=np.where(m==n)
        if len(y)<9:record.append(None);continue
        k=dict(center=[round(.5*np.mean(v),1) for v in [x,y]],extent=[int(a//2) for a in [x.min(),y.min(),x.max(),y.max()]],volume=len(y))
        if n-1 in pose:k['pose']=np.round(pose[n-1]*[.5,.5,1.],2).tolist()
        record.append(k)
    result[f]=record
(here/'measurements.json').write_text(json.dumps(result,indent=0))
for f,rec in result.items():
    if f%4 and f<2292:continue
    fields=[]
    for a in rec:
        if not a:fields.append('  - ');continue
        x,y=a['center'];u,v,r,b=a['extent']
        fields.append('%i %i %ix%i%s'%(x,y,r-u,b-v,'*' if 'pose' in a else ''))
    print(f,*fields,sep=' | ')

