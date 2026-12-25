"""red suit hue: reference, raw render, graded, per shot. Numbers only."""
import glob,json,sys
from measure import index,np
S=index('Original')
def sat(v,s):
    y=(v*np.array([.2126,.7152,.0722])).sum(-1,keepdims=True);return np.clip(y+s*(v-y),0,1)
for j in sorted(sum([glob.glob(d+'/S*.json') for d in sys.argv[1:]],[])):
    r=json.load(open(j));p=np.load(j[:-5]+'.npy');a,b=r['first'],r['last'];st=max(1,(b-a)//12);f=list(range(a,b+1,st));g=r['trim']
    R=np.concatenate([S[n-1][::2,::2,::-1].reshape(-1,3) for n in f])/255.;N=np.concatenate([p[n-a][::2,::2,::-1].reshape(-1,3) for n in f])/255.
    G=sat(N,g['saturation']);G=np.stack([np.interp(G[:,i],g['x'],g['rgb'][i]) for i in range(3)],1)
    def red(v):
        m=(v[:,0]>.22)&(v[:,0]>1.9*v[:,1])&(v[:,0]>1.5*v[:,2]);q=v[m];return (len(q)*100//len(v),(q.mean(0)*255).round().astype(int).tolist(),round(float((q[:,2]/q[:,1].clip(.01)).mean()),2)) if len(q)>150 else None
    x,y,z=red(R),red(N),red(G)
    if x and z:print('S%02d ref %s raw %s graded %s'%(r['shot'],x,y,z))
