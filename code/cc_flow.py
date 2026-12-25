"""cc_flow.py OUT STEP FIRST LAST : every STEPth frame of the finished film from the small proxies, numbered (as many columns as needed)."""
import sys,glob,json
import numpy as np,cv2 as cv
o,st,a,b=sys.argv[1],*map(int,sys.argv[2:5]);T=[]
for j in sorted(glob.glob('work/cc/fin/S*.json'),key=lambda p:json.load(open(p))['first']):
    r=json.load(open(j))
    if r['last']<a or r['first']>b:continue
    p=np.load(j[:-5]+'.npy')
    for n in range(r['first'],r['last']+1):
        if a<=n<=b and (n-r['first'])%st==0:T.append(cv.putText(cv.resize(p[n-r['first']],(312,130),interpolation=cv.INTER_AREA),'%d/%d'%(r['shot'],n),(5,14),0,.42,(0,255,255),1,cv.LINE_AA))
C=6
while len(T)%C:T.append(np.zeros((130,312,3),'u1'))
cv.imwrite(o,np.vstack([np.hstack(T[i:i+C]) for i in range(0,len(T),C)]),[1,88]);print(len(T))
