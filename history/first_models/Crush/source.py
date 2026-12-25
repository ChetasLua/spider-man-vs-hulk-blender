"""Guide frames and fitted color samples from the attached source; not an animation backplate."""
from pathlib import Path
import cv2,json,sys,numpy as np
cv2.setNumThreads(1)
BASE=Path(__file__).resolve().parent
WORK=BASE/'build'
WORK.mkdir(exist_ok=True)
CAPTURE=BASE/'reference'
CAPTURE.mkdir(exist_ok=True)
ref=BASE/'../../../Spider-Man-vs-Hulk_4K_QuickTime.mp4'
proxy=BASE/'../../work/analysis_960.mp4'
def extract(file,frames,out,name):
    cap=cv2.VideoCapture(str(file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2]);assert cap.isOpened()
    position=-200
    for f in sorted(frames):
        fn=out/(name+str(f)+'.png')
        if fn.exists():continue
        if f-position>25:cap.set(cv2.CAP_PROP_POS_FRAMES,f-1);position=f
        while position<f:assert cap.grab();position+=1
        ok,pix=cap.read();assert ok
        cv2.imwrite(str(fn),pix,[cv2.IMWRITE_PNG_COMPRESSION,1]);position+=1
    cap.release()
def montage(name,frames,w=379,n=3):
    items=[]
    for f in frames:
        q=cv2.imread(str(WORK/('f'+str(f)+'.png')))[69:471]
        q=cv2.resize(q,(w,round(402*w/960)),interpolation=cv2.INTER_AREA)
        q=cv2.LUT(q,np.uint8(np.clip((np.arange(256)/255.)**.81*255,0.,255.)))
        cv2.rectangle(q,(0,0),(52,21),(10,10,10),-1)
        cv2.putText(q,str(f),(3,15),cv2.FONT_HERSHEY_SIMPLEX,.48,(90,221,250),1,cv2.LINE_AA)
        items.append(q)
    while len(items)%n:items.append(items[0]*0)
    cv2.imwrite(str(WORK/(name+'.jpg')),np.vstack([np.hstack(items[k:k+n]) for k in range(0,len(items),n)]),[cv2.IMWRITE_JPEG_QUALITY,95])
if __name__=='__main__':
    if len(sys.argv)>1:extract(ref,[int(a) for a in sys.argv[1:]],WORK,'r')
    else:
        extract(proxy,list(range(2747,2806)),WORK,'f')
        montage('A',[2747,2748,2749,2750,2751,2753,2755,2757,2759,2761,2763,2765,2767,2769,2771,2773,2776,2778])
        montage('B',[2779,2781,2783,2785,2787,2789,2791,2792,2793,2794,2795,2796,2797,2798,2799,2800,2802,2805])

