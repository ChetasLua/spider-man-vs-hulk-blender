"""Quick geometric diagnostic against the 401px actor mattes, not a texture or render.
Uses a sparsified linear skin rather than Blender's DQS; edges are indicative only.
"""
from rig_spec import *
import json,sys
import cv2 as cv
from fit_performance import project
cv.setNumThreads(1)
class Proxy:
    def __init__(self,actor):
        self.skel=Skeleton(actor);self.pack=np.load(OUT/(actor+'.npz'))
        self.parts=json.loads(str(self.pack['manifest']))
        self.bones=list(self.skel.bones)
        self.orig=[];self.weights=[]
        for i,q in enumerate(self.parts):
            if q['material'] in ('skin','suit','hair','red','cloth','face','rim'):
                verts=self.pack[f'{i}_vertices'];weight=self.pack[f'{i}_weights'].astype('f')/128
                w=np.zeros((len(verts),len(self.bones)),dtype='f')
                for j,b in enumerate(q['groups']):w[:,self.bones.index(b)]=weight[:,j]
                step=1 if len(verts)<100000 else 2
                if q['material'] in ('hair','face'):step=4
                self.orig.append(verts[::step]);self.weights.append(w[::step])
        self.orig=np.concatenate(self.orig);self.weights=np.concatenate(self.weights)
        self.bits=[]
        for j,k in enumerate(self.bones):
            m=self.weights[:,j]>.00001
            if m.any():
                q=self.orig[m]
                self.bits.append((j,np.flatnonzero(m),np.column_stack([q,np.ones(len(q),'f')])*self.weights[m,j,None]))
    def skin(self,mats):
        pts=np.zeros_like(self.orig)
        for idx,ids,w in self.bits:pts[ids]+=w@mats[idx,:3].T
        return pts
    def silhouette(self,mats,f):
        pts=self.skin(mats);xy=np.rint(project(f,pts)).astype(int)
        mask=np.zeros((402,960),'uint8')
        x,y=xy.T;valid=(x>=0)&(x<960)&(y>=0)&(y<402)
        mask[y[valid],x[valid]]=1
        kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
        mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,kernel)
        return mask
def assess(poses,selection):
    agents=[Proxy('Spider-Man'),Proxy('Hulk')]
    out=[];rows=[]
    for i,f in enumerate(selection):
        mattes=cv.imread(str(WORK/'mattes'/f'{f:04}.png'),0)
        labels=np.zeros((402,960,3),'uint8');labels[:]=(36,30,24)
        for j,actor in enumerate(agents):
            st=actor.silhouette(poses[j,f-1],f)
            ref=np.pad(mattes==j+1,((0,1),(0,0)))
            observed=st.astype(bool);both=ref&observed;either=ref|observed
            labels[ref&~observed]=(70,102,244)
            labels[observed&~ref]=(211,185,43)
            labels[both]=(164,159,146)
            iou=both.sum()/either.sum()
            rows.append([f,j+1,iou])
        x,y=np.where(labels[:,:,2]!=24)
        labels=np.hstack([labels[:,70:276],labels[:,304:922]])
        labels=cv.resize(labels,(660,322),interpolation=cv.INTER_AREA)
        cv.putText(labels,f'{f:03}  S {rows[-2][2]:.3f}  H {rows[-1][2]:.3f}',(9,24),0,.5,(236,245,250),1,cv.LINE_AA)
        out.append(labels)
    count=3
    for j in range((-len(out))%count):out.append(np.zeros_like(out[0]))
    grid=np.vstack([np.hstack(out[i:i+count]) for i in range(0,len(out),count)])
    cv.imwrite(str(OUT/'silhouette_check.png'),grid)
    arr=np.array(rows)
    for j,name in enumerate(('Spider-Man','Hulk')):print(name,'IoU',np.round(np.percentile(arr[arr[:,1]==j+1,2],[0,10,50,90,100]),3))
if __name__=='__main__':
    M=np.load(ROOT/'sources/performance.npy').astype('f')
    frames=[int(x) for x in sys.argv[1:]] or [1,12,25,40,57,70,85,92,101,113,124,131]
    assess(M,frames)
