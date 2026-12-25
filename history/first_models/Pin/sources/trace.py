"""Measure residual motion under the camera solve. A note, not a runtime plate."""
from stage import *
import cv2 as cv
cv.setNumThreads(1)
LANDMARKS={
63:dict(lens=(726,152),far=(636,108),crown=(713,64),chin=(688,225),
        fingers=(365,139),guard=(656,262),knuckle=(585,54),back=(461,161),frame=(845,117)),
64:dict(ear=(348,83),brow=(395,89),chin=(356,141),knuckles=(158,64),
        triceps=(341,207),wrist=(467,272),mask=(563,279),palm=(507,253),heel=(276,321),belt=(416,354),frame=(804,83)),
65:dict(lens=(597,209),far=(501,157),crown=(585,92),chin=(552,292),
        fingers=(308,86),guard=(536,368),knuckle=(499,47),back=(328,151),frame=(847,154))}
def delta(f,xy):
    a=TRACK[f-F0]
    c,s=np.cos(a['angle']),np.sin(a['angle'])
    return ((xy-V(480+a['x'],201+a['y']))@np.array([[c,-s],[s,c]]))/a['scale']+V(480,201)
def collect(shot,images,hero):
    labels=LANDMARKS[shot];base=images[hero]
    grouping=[];values=[]
    for label,(x,y) in labels.items():
        mask=np.zeros_like(base);cv.circle(mask,(x,y),32,255,-1)
        pts=cv.goodFeaturesToTrack(base,22,.002,3.,mask=mask,blockSize=5)
        if pts is None:pts=np.array([[[x,y]]],'f')
        values.extend(pts);grouping.extend([label]*len(pts))
    anchor=np.array(values,'f');groups=np.array(grouping)
    output={hero:{label:[0,0] for label in labels}}
    kwargs=dict(winSize=(25,25),maxLevel=3,criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,20,.01))
    for sign in [-1,1]:
        p=anchor.copy();before=base
        for f in range(hero+sign,(max(images)+1 if sign>0 else min(images)-1),sign):
            im=images[f]
            q,valid,error=cv.calcOpticalFlowPyrLK(before,im,p,None,**kwargs)
            back,valid2,error2=cv.calcOpticalFlowPyrLK(im,before,q,None,**kwargs)
            use=(valid[:,0]>0)&(valid2[:,0]>0)&(np.linalg.norm((p-back)[:,0,:],axis=1)<1.7)
            entry={}
            for label in labels:
                sel=groups==label;ok=sel&use
                if not ok.any():ok=sel
                disp=np.median(q[ok]-p[ok],axis=0)
                q[sel&~use]=p[sel&~use]+disp
                wrld=delta(f,q[sel,0])-anchor[sel,0]
                entry[label]=np.median(wrld,axis=0).round(3).tolist()
            output[f]=entry
            before=im;p=q
    return output
if __name__=='__main__':
    vid=cv.VideoCapture(str(PROJECT/'work/analysis_960.mp4'))
    vid.set(cv.CAP_PROP_POS_FRAMES,2954);traces={}
    for shot,first,last,hero in STAGES[1:]:
        bank={}
        for f in range(first,last+1):
            ok,b=vid.read();assert ok
            bank[f]=cv.cvtColor(b[69:471],cv.COLOR_BGR2GRAY)
        local=collect(shot,bank,hero);traces.update(local)
        names=list(LANDMARKS[shot]);print('shot',shot,*names)
        for f in sorted(set([first,hero,last,*range(first+6,last,11)])):
            print(f,' '.join('%d,%d'%tuple(np.rint(local[f][k]).astype(int)) for k in names))
    (ART/'residuals.json').write_text(json.dumps(traces,sort_keys=True,separators=(',',':')))
