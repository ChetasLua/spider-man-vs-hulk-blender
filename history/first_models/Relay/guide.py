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
    for shot,a,b,g in [('A',1924,1958,[1924,1926,1928,1930,1933,1935,1938,1940,1942,1944,1946,1948,1950,1952,1955,1958]),
      ('B',1985,2027,[1985,1987,1989,1992,1994,1997,2001,2003,2006,2008,2011,2014,2018,2021,2024,2027]),
      ('C',456,519,[456,460,465,471,472,475,478,480,481,484,487,490,496,502,512,519])]:
        extract(proxy,range(a,b+1),WORK,'f');montage(shot,g,337,4)
