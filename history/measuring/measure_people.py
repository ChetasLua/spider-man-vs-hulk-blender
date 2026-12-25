"""Local instance mattes and 2D joints for fitting, written as measurements only."""
from pathlib import Path
from time import monotonic
import argparse
import numpy as np
import cv2
import torch
from ultralytics import YOLO
cv2.setNumThreads(2)
torch.set_num_threads(3)
base=Path(__file__).resolve().parent.parent
ap=argparse.ArgumentParser()
ap.add_argument('--only',default='')
ap.add_argument('--device',default='mps')
ap.add_argument('--size',default=928,type=int)
ap.add_argument('--batch',default=4,type=int)
ap.add_argument('--from-frame',default=1,type=int)
ap.add_argument('--to-frame',default=3453,type=int)
ap.add_argument('--skip-pose',action='store_true')
ap.add_argument('--out',default='work/people')
opt=ap.parse_args()
dst=base/opt.out;dst.mkdir(exist_ok=True,parents=True)
clip=cv2.VideoCapture(str(base/'work/analysis_960.mp4'))
assert int(clip.get(7))==3577
net=YOLO(str(base/'work/models/yolo26m-seg.pt'))
det=None if opt.skip_pose else YOLO(str(base/'work/models/yolo26m-pose.pt'))
def find(seq, pictures):
    if not pictures:return
    kw={'verbose':False,'imgsz':opt.size,'device':opt.device,'max_det':4,
        'classes':[0],'conf':.13,'iou':.61,'half':False,'augment':False,'rect':True}
    results=net.predict(pictures,retina_masks=True,**kw)
    poses=det.predict(pictures,**kw) if det else [None]*len(pictures)
    for frame,x,hit,pose in zip(seq,pictures,results,poses):
        seg=hit.masks
        masks=np.zeros((0,402,960),np.uint8) if seg is None else seg.data.cpu().numpy().astype(np.uint8)
        joints=np.empty((0,17,3),np.float32) if pose is None else pose.keypoints.data.cpu().numpy()
        boxes=hit.boxes.data.cpu().numpy()
        kpboxes=np.empty((0,6),np.float32) if pose is None else pose.boxes.data.cpu().numpy()
        dstf=dst/f'{frame:04d}.npz';t=dstf.with_suffix('.part.npz')
        np.savez_compressed(t,boxes=boxes,masks=np.packbits(masks,axis=-1),keypoints=joints,pose_boxes=kpboxes)
        t.replace(dstf)
        if opt.only:
            for j,m in enumerate(masks):
                c=np.array([[00,200,250],[235,185,18],[193,70,200],[120,244,63]][j])
                x[m>0]=x[m>0]*.58+.42*c
            for line in joints:
                for a,b,prob in line:
                    if prob>.18:cv2.circle(x,(int(a),int(b)),3,(245,245,245),-1)
            cv2.imwrite(str(dst/f'view{frame:04d}.jpg'),x)
            print('Test',frame,len(masks),len(joints),boxes[:,4].round(2),flush=True)
    seq.clear();pictures.clear()
nums=list(map(int,opt.only.split(','))) if opt.only else range(opt.from_frame,opt.to_frame+1)
start=monotonic()
seq=[];xs=[];i=0;next_frame=1
for frame in nums:
    if (dst/f'{frame:04d}.npz').is_file() and not opt.only:continue
    if frame!=next_frame:clip.set(1,frame-1)
    valid,x=clip.read()
    if not valid:raise RuntimeError(frame)
    next_frame=frame+1
    xs.append(x[69:471].copy());seq.append(frame);i+=1
    if len(seq)>=opt.batch:
        find(seq,xs)
        if i<14 or not i%60:print('MATTES',i,frame,round(i/(monotonic()-start),2),'fps',flush=True)
find(seq,xs)
clip.release()
print('DONE',i,round(monotonic()-start,3))

