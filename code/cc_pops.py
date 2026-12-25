"""cc_pops.py SEGDIR : find single-frame pops, repeats and black frames inside shots from the small proxies."""
import sys,glob,json
import numpy as np
for j in sorted(glob.glob(sys.argv[1]+'/S*.json')):
    r=json.load(open(j));a=np.load(j[:-5]+'.npy').astype('f4')
    if len(a)<4:continue
    m=a.reshape(len(a),-1).mean(1);d=np.abs(np.diff(a,axis=0)).reshape(len(a)-1,-1).mean(1);s2=np.abs(a[2:]-a[:-2]).reshape(len(a)-2,-1).mean(1);out=[]
    for i in range(1,len(a)-1):
        if min(d[i-1],d[i])>1.8*s2[i-1]+1.2:out.append(('POP',r['first']+i,round(float(d[i-1]),1),round(float(d[i]),1),round(float(s2[i-1]),1)))
    out+=[('SAME',r['first']+i+1) for i in range(len(d)) if d[i]<1e-3]
    out+=[('DARK',r['first']+i,round(float(m[i]),1)) for i in range(len(m)) if m[i]<1.5]
    if out:print(r['shot'],r['take'],len(out),out[:8])
print('CHECKED',a.shape)
