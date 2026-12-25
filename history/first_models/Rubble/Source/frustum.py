"""Survey of the countershot set. Coordinates: unletterboxed source 960×402, origin at top left."""
from pathlib import Path
import json,numpy as np
BASE=Path(__file__).resolve().parents[1]
STUDIO=BASE.parent
STAGES=[json.loads((STUDIO/n/'sources/stage.json').read_text()) for n in ('Cornered','Pin')]
D={j['shot']:j for stage in STAGES for j in stage['cameras']}
T={o['frame']:o for j in D.values() for o in j['track']}
assert all(s['plane']==STAGES[0]['plane'] for s in STAGES)
PLANE=STAGES[0]['plane'];O=np.array(PLANE['origin']);N=np.array(PLANE['outward']);A=np.array(PLANE['along']);Y=np.array([0,1.,0]);B=np.stack((A,Y,N),axis=1)
def project(f,p):
    t=T[f];j=D[t['shot']]
    q=(np.asarray(p)-j['eye'])@np.asarray(j['matrix'])
    xy=q[...,:2]*[1.,-1.]*(j['lens']*t['scale']*960./36.)/-q[...,2:]
    c,s=np.cos(t['angle']),np.sin(t['angle'])
    return xy@np.array([[c,s],[-s,c]])+[480+t['x'],201+t['y']]
def world(f,u,v,d):
    t=T[f];j=D[t['shot']]
    c,s=np.cos(t['angle']),np.sin(t['angle'])
    x=u-480-t['x'];y=v-201-t['y'];scale=d/(j['lens']*960./36.*t['scale'])
    return np.asarray(j['eye'])+np.asarray(j['matrix'])@np.array([(x*c+y*s)*scale,(x*s-y*c)*scale,-d])
def surface(f,u,v,h=0.,local=False):
    eye=np.array(D[T[f]['shot']]['eye'])
    ray=world(f,u,v,1.)-eye
    d=((O-eye)@N+h)/(ray@N)
    point=eye+d*ray
    return (point-O)@B if local else point
def slab(u,v,h=0.):return O+u*A+v*Y+h*N
if __name__=='__main__':
    for f in [2814,2862,2933,2977,3025,3074]:
        print(f,'edge',project(f,[slab(a,b) for a in (-1.138,.787) for b in (-.55,.64)]).round().astype(int).tolist())
        print('rail / sill',project(f,[[.82,k,.95] for k in (-.55,.64)]+[[1.23,k,1.31] for k in (-.55,.64)]).round().astype(int).tolist())
    for a,b in [(115,131),(285,29),(388,184),(186,194),(335,14),(419,59)]:
        print('59',a,b,surface(2814,a*2,b*2,local=True).round(3))
    for a,b in [(445,72),(413,121),(150,23),(104,145)]:
        print('63',a,b,surface(2977,a*2,b*2,local=True).round(3))

