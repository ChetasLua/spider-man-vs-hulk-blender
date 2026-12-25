"""Joint and timing guides from local source proxy. No renderer imports these frames."""
from burst_stage import *
import cv2 as cv
cv.setNumThreads(1)
def evidence(f):
    people=np.load(PRJ/'work/people'/f'{f:04}.npz')
    key=people['keypoints'];mask=cv.imread(str(PRJ/'work/mattes'/f'{f:04}.png'),0)
    actors=[]
    for j in [1,2]:
        obs=(mask==j).astype(np.uint8)
        count=cv.countNonZero(obs)
        dist=cv.distanceTransform(1-obs,cv.DIST_L2,3)
        score=[]
        for k in key:
            x,y=np.rint(k[:,:2]).astype(int).T
            proxy=np.exp(-dist[y.clip(0,400),x.clip(0,959)]/19.)*k[:,2]
            score.append(proxy.sum())
        chosen=np.argmax(score) if len(score) and np.max(score)>1.05 else -1
        actors.append(dict(visible=count,box=list(cv.boundingRect(obs)),kp=key[chosen].round(3).tolist() if chosen>=0 else None,idx=int(chosen)))
    if actors[0]['idx']>=0 and actors[0]['idx']==actors[1]['idx']:
        small=min(actors,key=lambda q:q['visible']);small['kp']=None
    return actors
def survey():
    evid={}
    video=cv.VideoCapture(str(PRJ/'work/analysis_960.mp4'));video.set(cv.CAP_PROP_POS_FRAMES,F0-1)
    board=[];guides=[]
    for f in range(F0,F1+1):
        ok,im=video.read();assert ok
        im=im[69:471];cv.imwrite(str(SCR/f'ref{f}.png'),im)
        evid[f]=evidence(f);row=[]
        for j,item in enumerate(evid[f]):
            if not item['kp']:row.append('-');continue
            pts=np.array(item['kp']);row.append(' '.join([f'{round(x)},{round(y)}' if c>.36 else '-' for x,y,c in pts[[0,5,6,7,8,9,10,11,12,13,14,15,16]]]))
        guides.append(str(f)+' S '+row[0]+' / H '+row[1])
        v=cv.resize(im,(430,180),interpolation=cv.INTER_AREA)
        cv.putText(v,str(f),(4,17),cv.FONT_HERSHEY_SIMPLEX,.48,(116,249,255),1,cv.LINE_AA)
        board.append(v)
    video.release()
    for n,idx in enumerate([list(range(520,551,2)),list(range(551,567))+[568,569],list(range(571,601,2)),list(range(601,622))]):
        a=[board[i-F0] for i in idx]
        while len(a)%3:a.append(np.zeros_like(a[0]))
        cv.imwrite(str(SCR/f'grid{n}.jpg'),np.vstack([np.hstack(a[i:i+3]) for i in range(0,len(a),3)]))
    (SCR/'markers.txt').write_text('\n'.join(guides)+'\n')
    (ART/'markers.json').write_text(json.dumps(evid,separators=(',',':')))
if __name__=='__main__':survey()
